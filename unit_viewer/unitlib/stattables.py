"""SS6.3 stat tables tab (2026-12-09): read, save and run the stat generator's tables from the viewer.

Design: SS6.3 docs/superpowers/specs/2026-12-09-stat-tables-tab-design.md. The generator lives in
SS6.3/_session_tools/stat_generator and is run as its own program (`python -m stat_generator ...`), never imported:
the tab always runs the command line's code and a generator change needs no viewer restart.

Tables keep their bytes: a saved table keeps the header, column order, row order, every untouched row's line and
the file's line ending (they are read and diffed by hand too).
"""
import csv
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

#: (group label, [(table name, label)]) in the order the tab lists them
GROUPS = [
    ("Peoples", [("species", "Species"), ("nation", "Nations"), ("override", "Overrides (faction / nation)"),
                 ("speciality", "Specialities")]),
    ("Gear and mounts", [("weapon", "Weapons"), ("missile", "Missiles"), ("shield", "Shields"), ("mount", "Mounts"),
                         ("mount_words", "Mount words"), ("ridden", "Ridden animals"), ("beast", "Big Beasts")]),
    ("Tags", [("armour", "Armour"), ("helmet", "Helmet"), ("social", "Social"), ("kind", "Training kind"),
              ("level", "Training level"), ("homeland", "Homeland"), ("training", "Training points")]),
    ("Numbers", [("base", "Base man"), ("men", "Men per unit (men.json)")]),
]
NAMES = [n for _g, items in GROUPS for n, _l in items]
JSON_TABLES = {"men"}
_LINE = re.compile(r"[^\n]*\n|[^\n]+$")


def tools_dir(mod_root) -> Path:
    """SS6.3/_session_tools, or the folder in env UV_STAT_TOOLS (test instances point it at a sandbox)"""
    env = os.environ.get("UV_STAT_TOOLS")
    return Path(env) if env else Path(mod_root) / "_session_tools"


def tables_dir(tools) -> Path:
    return Path(tools) / "stat_generator" / "tables"


def file_name(name: str) -> str:
    if name not in NAMES:
        raise KeyError("no stat table %r" % name)
    return name + (".json" if name in JSON_TABLES else ".csv")


def _hash(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def _records(text: str):
    """[(cells, raw line)] of the file's lines (header first); blank lines dropped; ValueError when a record spans
    lines (a quoted cell with a line break: not written by hand here, refused rather than mangled). Found by parsing
    the whole text as the generator does, not by counting quotes: a lone " inside a note is just a character."""
    lines = _LINE.findall(text)
    records = list(csv.reader(io.StringIO(text, newline="")))
    if len(records) != len(lines):
        raise ValueError("a row spans several lines (a quoted cell holds a line break)")
    return [(cells, raw) for cells, raw in zip(records, lines) if raw.strip()]


def _pad(cells, n):
    """exactly n cells: short rows padded; a row with more cells than columns (a note with unquoted commas; the
    generator's DictReader ignores the extras) gets them folded back into its last cell"""
    cells = list(cells)
    if len(cells) > n > 0:
        return cells[:n - 1] + [",".join(cells[n - 1:])]
    return cells + [""] * (n - len(cells))


def read_table(folder, name: str) -> dict:
    path = Path(folder) / file_name(name)
    data = path.read_bytes()
    if name in JSON_TABLES:
        return {"name": name, "kind": "json", "hash": _hash(data), "text": data.decode("utf-8")}
    text = data.decode("utf-8")
    recs = _records(text[1:] if text.startswith("﻿") else text)      # a BOM is kept on save, not a column name
    columns = recs[0][0] if recs else []
    return {"name": name, "kind": "csv", "hash": _hash(data), "columns": columns,
            "rows": [_pad(cells, len(columns)) for cells, _raw in recs[1:]]}


def serialize(old: bytes, columns, rows) -> bytes:
    """the table file holding `rows`, from its old bytes: a row equal to an old row (same place first, else the
    first unused equal one) keeps that old line byte for byte; others are written by csv with the file's line
    ending. ValueError when the columns are not the file's."""
    text = old.decode("utf-8")
    bom = "﻿" if text.startswith("﻿") else ""
    recs = _records(text[len(bom):])
    if not recs or recs[0][0] != list(columns):
        raise ValueError("the columns of a table cannot change (%s)" % ", ".join(recs[0][0] if recs else []))
    head = recs[0][1]
    ending = head[len(head.rstrip("\r\n")):] or "\n"
    width = len(columns)
    old_rows = [(_pad(cells, width), raw) for cells, raw in recs[1:]]
    used, lines = set(), [head if head.endswith(ending) else head + ending]
    for i, row in enumerate(rows):
        if len(row) > width:
            raise ValueError("row %d has %d cells, the table %d" % (i + 1, len(row), width))
        row = _pad([str(c) for c in row], width)
        if any("\n" in c or "\r" in c for c in row):
            raise ValueError("row %d: a cell holds a line break (one line per row)" % (i + 1))
        j = i if i < len(old_rows) and i not in used and old_rows[i][0] == row else \
            next((k for k, (cells, _r) in enumerate(old_rows) if k not in used and cells == row), None)
        if j is not None:
            used.add(j)
            raw = old_rows[j][1]
            lines.append(raw if raw.endswith(("\n", "\r")) else raw + ending)
        else:
            buf = io.StringIO()
            csv.writer(buf, lineterminator=ending).writerow(row)
            lines.append(buf.getvalue())
    out = bom + "".join(lines)
    if not text.endswith("\n"):
        out = out[:len(out.rstrip("\r\n"))]
    return out.encode("utf-8")


# ------------------------------------------------------------------ the generator, saves, history, undo

#: one generator run (or save) at a time: two writes must never overlap
LOCK = threading.Lock()
BACKUPS = "_backup_stat_tables"
TAIL = 20
ERROR_NAMES = 10


def backup_root(tools) -> Path:
    return Path(tools) / BACKUPS


def history(tools) -> list:
    """[{"time", "folder", "tables", "hashes"}] of the saves, oldest first (Undo last change takes the last);
    ValueError when history.json cannot be read"""
    p = backup_root(tools) / "history.json"
    if not p.exists():
        return []
    try:
        h = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise ValueError("%s cannot be read (%s): fix or remove it" % (p, e))
    if not isinstance(h, list):
        raise ValueError("%s is not a list of saves: fix or remove it" % p)
    return h


def read_history(tools):
    """(history, "") or ([], the message) for the page"""
    try:
        return history(tools), ""
    except ValueError as e:
        return [], str(e)


def _save_history(tools, entries) -> None:
    root = backup_root(tools)
    root.mkdir(parents=True, exist_ok=True)
    tmp = root / "history.json.tmp"
    tmp.write_text(json.dumps(entries, indent=1), encoding="utf-8")
    os.replace(tmp, root / "history.json")


#: `python -m stat_generator` for the viewer's embedded runtime, whose python312._pth leaves the working folder off
#: sys.path (found 2026-12-09: "No module named stat_generator"): put it on, then run the module as __main__
_BOOT = ("import os, runpy, sys; sys.path.insert(0, os.getcwd()); "
         "runpy.run_module('stat_generator', run_name='__main__', alter_sys=True)")


def run(tools, args, timeout=600) -> dict:
    """`<this python> -m stat_generator *args` in `tools`: {"code", "out", "err"}"""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        r = subprocess.run([sys.executable, "-c", _BOOT] + list(args), cwd=str(tools), env=env,
                           capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"code": -1, "out": "", "err": "the generator took longer than %d s and was stopped" % timeout}
    return {"code": r.returncode, "out": r.stdout.decode("utf-8", "replace"),
            "err": r.stderr.decode("utf-8", "replace")}


def _tail(text) -> str:
    return "\n".join(text.strip().splitlines()[-TAIL:])


def _message(text) -> str:
    """the last line of a traceback ("ValueError: nation.csv: ...") or the text's tail"""
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return lines[-1] if lines else "the generator said nothing"


def _ending(data: bytes) -> str:
    return "\r\n" if b"\r\n" in data else "\n"


def _new_bytes(folder: Path, drafts: dict) -> dict:
    """{file name: new bytes} of the drafts against the files in `folder` (ValueError on a bad draft)"""
    out = {}
    for name, d in drafts.items():
        fn = file_name(name)
        if name in JSON_TABLES:
            text = d.get("text")
            if not isinstance(text, str):
                raise ValueError("%s: no text" % fn)
            try:
                json.loads(text)
            except ValueError as e:
                raise ValueError("%s is not valid JSON: %s" % (fn, e))
            # a textarea sends LF: the file keeps its own line ending (final review 2026-12-09)
            text = text.replace("\r\n", "\n")
            if _ending((folder / fn).read_bytes()) == "\r\n":
                text = text.replace("\n", "\r\n")
            out[fn] = text.encode("utf-8")
        else:
            rows = d.get("rows")
            if not isinstance(rows, list) or not all(isinstance(r, list) for r in rows):
                raise ValueError("%s: rows must be a list of rows" % fn)
            old = (folder / fn).read_bytes()
            out[fn] = serialize(old, read_table(folder, name)["columns"], rows)
    return out


def _preview_files(tools, files: dict) -> dict:
    """the generator's --preview-json on a temp copy of the tables with `files` ({file name: bytes}) put in"""
    tmp = Path(tempfile.mkdtemp(prefix="stat_preview_"))
    try:
        folder = tmp / "tables"
        shutil.copytree(tables_dir(tools), folder)
        for fn, data in files.items():
            (folder / fn).write_bytes(data)
        r = run(tools, ["--tables", str(folder), "--preview-json"])
        if r["code"] != 0:
            return {"error": _message(r["err"] or r["out"]), "detail": _tail(r["err"] or r["out"])}
        try:
            return json.loads(r["out"])
        except ValueError:
            return {"error": "the generator printed no JSON: " + _message(r["out"] or r["err"]),
                    "detail": _tail(r["out"] + "\n" + r["err"])}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def preview(tools, drafts: dict) -> dict:
    """what a write would change with the drafts in place: the generator's --preview-json on a temp copy of the
    tables; {"error", "detail"} when the drafts or the generator fail"""
    try:
        files = _new_bytes(tables_dir(tools), drafts)
    except (KeyError, ValueError) as e:
        return {"error": str(e).strip("'\""), "detail": ""}
    return _preview_files(tools, files)


def _unit_check(p: dict):
    """None, or the refusal for a preview with a generator error or units left without numbers"""
    if "error" in p:
        return {"error": p["error"], "detail": p.get("detail", "")}
    if p.get("errors"):
        names = ", ".join(e.get("name", e.get("type", "?")) for e in p["errors"][:ERROR_NAMES])
        more = " and %d more" % (len(p["errors"]) - ERROR_NAMES) if len(p["errors"]) > ERROR_NAMES else ""
        return {"error": "%d units would have no numbers (%s%s)" % (len(p["errors"]), names, more),
                "errors": p["errors"]}
    return None


def _stamp(root: Path, suffix="") -> Path:
    base = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S") + suffix
    d, n = root / base, 1
    while d.exists():
        n += 1
        d = root / ("%s_%d" % (base, n))
    d.mkdir(parents=True)
    return d


def _put(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _replace_all(folder: Path, new: dict, old_dir: Path) -> None:
    """write every file of `new` into `folder`, all or nothing: on a failure the files already written go back to
    their copies in `old_dir`, then the error is raised again"""
    done = []
    try:
        for fn, data in new.items():
            _put(folder / fn, data)
            done.append(fn)
    except Exception:
        for fn in done:
            try:
                _put(folder / fn, (old_dir / fn).read_bytes())
            except OSError:
                pass
        raise


def save(tools, drafts: dict, hashes: dict) -> dict:
    """save every drafted table together: refused when a file changed on disk since the page read it ("conflict"),
    when the generator refuses the drafts ("error") or when any unit would have no numbers ("errors"); else the old
    files go to a dated backup folder, the new files are written (all or none) and the history records the save"""
    if not drafts:
        return {"error": "nothing to save"}
    folder = tables_dir(tools)
    try:
        changed = [n for n in sorted(drafts) if read_table(folder, n)["hash"] != hashes.get(n)]
    except KeyError as e:
        return {"error": str(e).strip("'\"")}
    if changed:
        return {"error": "changed on disk since the tab read it (reload the table): " + ", ".join(changed),
                "conflict": changed}
    try:
        h = history(tools)
        new = _new_bytes(folder, drafts)
    except (KeyError, ValueError) as e:
        return {"error": str(e).strip("'\"")}
    refused = _unit_check(_preview_files(tools, new))
    if refused:
        return refused
    d = _stamp(backup_root(tools))
    for fn in new:
        shutil.copy2(folder / fn, d / fn)
    entry = {"time": datetime.datetime.now().isoformat(timespec="seconds"), "folder": d.name,
             "tables": sorted(drafts), "hashes": {n: _hash(new[file_name(n)]) for n in sorted(drafts)}}
    try:
        _replace_all(folder, new, d)
        try:
            _save_history(tools, h + [entry])
        except Exception:
            _replace_all(folder, {fn: (d / fn).read_bytes() for fn in new}, d)
            raise
    except Exception as e:
        shutil.rmtree(d, ignore_errors=True)
        return {"error": "not saved, the tables are as they were: %s: %s" % (type(e).__name__, e)}
    return {"saved": sorted(drafts), "backup": str(d)}


def write(tools, force=False, check=True) -> dict:
    """`--write [--force]`; first (check) the tables as they are must leave no unit without numbers: a write would
    put such a unit back to its pre-generator stats and report success"""
    if check:
        refused = _unit_check(_preview_files(tools, {}))
        if refused:
            return refused
    return run(tools, ["--write"] + (["--force"] if force else []))


def old_stats(tools, force=False) -> dict:
    """every unit back to its numbers from before the generator (`--undo`); the tables stay as they are"""
    return run(tools, ["--undo"] + (["--force"] if force else []))


def undo_change(tools, force=False, drop=False) -> dict:
    """one step back: the tables of the last save go back to how they were before it (their current versions kept in
    a "_before_undo" folder), the save leaves the history, and the generator writes again.
    Refused ("changed") when a table was edited since that save (force: undo anyway), refused when the tables put
    back would leave units without numbers, and ("missing") when the backup lacks a file (drop: forget that step)."""
    try:
        h = history(tools)
    except ValueError as e:
        return {"error": str(e)}
    if not h:
        return {"error": "nothing to undo: no saved change in the history"}
    entry = h[-1]
    if drop:
        _save_history(tools, h[:-1])
        return {"dropped": entry}
    src, folder = backup_root(tools) / entry["folder"], tables_dir(tools)
    names = {n: file_name(n) for n in entry["tables"]}
    missing = [fn for fn in names.values() if not (src / fn).exists()]
    if missing:
        return {"error": "the backup %s lacks %s: this step cannot be undone" % (src, ", ".join(missing)),
                "missing": True}
    saved = entry.get("hashes") or {}
    changed = [n for n in sorted(names) if n in saved and read_table(folder, n)["hash"] != saved[n]]
    if changed and not force:
        return {"error": "changed since that save (by hand?): %s; undo would drop those changes" % ", ".join(changed),
                "changed": changed}
    old = {fn: (src / fn).read_bytes() for fn in names.values()}
    refused = _unit_check(_preview_files(tools, old))
    if refused:
        return refused
    keep = _stamp(backup_root(tools), "_before_undo")
    for fn in old:
        shutil.copy2(folder / fn, keep / fn)
    try:
        _replace_all(folder, old, keep)
    except Exception as e:
        return {"error": "not undone, the tables are as they were: %s: %s" % (type(e).__name__, e)}
    _save_history(tools, h[:-1])
    return {"undone": entry, "kept": str(keep), "write": write(tools, check=False)}
