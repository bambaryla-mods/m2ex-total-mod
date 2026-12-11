"""Remove units from a library source for good: their unit entries, their
cards and info cards, and the model entries and files only they used.

Anything a remaining unit still uses stays: a shared card (same dictionary),
a model entry another unit, a mount or a by-name match names, and any file a
remaining model entry names. The unit file keeps its own line endings. Only
ever run on UnitLibrary copies - never on SS6.3 or the base game, which the
viewer hides instead (:mod:`unitlib.marks`).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
from pathlib import Path
from typing import Iterable, Set

from unittransfer import edu as edu_mod
from unittransfer import modeldb as mdb
from unittransfer.mod import Mod

from .paths import norm

SIBLINGS = {".texture": ".dds", ".dds": ".texture"}


def _cards(data: Path, dictionaries: Set[str]) -> list:
    """Card and info-card files of these dictionaries, any faction folder."""
    out = []
    for kind, stem in (("units", "#{}"), ("unit_info", "{}_info")):
        want = {stem.format(d).lower() for d in dictionaries}
        base = data / "ui" / kind
        if not base.is_dir():
            continue
        for dirpath, _dirs, files in os.walk(base):
            for f in files:
                s, ext = os.path.splitext(f)
                if ext.lower() in (".tga", ".dds") and s.lower() in want:
                    out.append(Path(dirpath) / f)
    return out


def apply_marks(game: Path) -> dict:
    """Act on config/to_delete.json: library copies lose the marked units,
    any other source (base game, SS6.3) only hides them; done marks are cleared."""
    from . import marks
    game = Path(game)
    by_source: dict = {}
    for m in marks.load()["to_delete"]:
        by_source.setdefault(m["source"], []).append(m)
    out = {}
    for source, rows in by_source.items():
        lib = game / "UnitLibrary" / source
        if (lib / "library.json").is_file():
            out[source] = yeet_library(lib, {r["type"] for r in rows})
        else:
            for r in rows:
                marks.hide(source, r["type"])
            out[source] = {"hidden": len(rows)}
        for r in rows:
            marks.set_mark(source, r["type"], r.get("name", ""), False)
    return out


def yeet_library(lib_root: Path, types: Iterable[str]) -> dict:
    lib_root = Path(lib_root)
    data = lib_root / "data"
    want = {t.lower() for t in types}
    edu_path = data / "export_descr_unit.txt"
    raw = edu_path.read_bytes()
    crlf = b"\r\n" in raw
    e = edu_mod.parse_file(edu_path)
    if e.to_text().encode(edu_mod.ENCODING) != raw.replace(b"\r\n", b"\n"):
        raise RuntimeError(f"{edu_path}: the unit file does not read back to itself; not touching it")
    gone = [u for u in e.main_units if u.type.lower() in want]
    summary = {"units": len(gone), "cards": 0, "model_entries": 0, "files": 0, "bytes": 0, "notes": []}
    if not gone:
        return summary
    gone_ids = {id(u) for u in gone}
    kept = [u for u in e.units if id(u) not in gone_ids]

    # cards: dictionaries no remaining unit uses
    kept_dicts = {(u.dictionary or "").lower() for u in kept}
    dicts = {(u.dictionary or "").lower() for u in gone} - kept_dicts - {""}
    for p in _cards(data, dicts):
        summary["bytes"] += p.stat().st_size
        p.unlink()
        summary["cards"] += 1

    # model entries only the removed units name, and files only those entries name
    db_path = data / "unit_models" / "battle_models.modeldb"
    if db_path.is_file():
        text = db_path.read_text(encoding=mdb.ENCODING)
        try:
            db = mdb.parse_text(text)
        except ValueError as err:
            db = None
            summary["notes"].append(f"model database unreadable, models kept: {str(err)[:120]}")
        if db is not None:
            keep_names = set()
            for u in kept:
                keep_names |= {m.lower() for m in u.model_names()}
                keep_names |= {u.type.lower(), (u.dictionary or "").lower()}   # by-name matches
            try:
                keep_names |= {(m or "").lower() for m in Mod(lib_root).mounts.values()}
            except Exception:
                pass
            drop_names = set()
            for u in gone:
                drop_names |= {m.lower() for m in u.model_names()}
            drop_names -= keep_names
            dropped = [x for x in db.entries if x.name.lower() in drop_names]
            if dropped:
                db.entries = [x for x in db.entries if x.name.lower() not in drop_names]
                still = set()
                for x in db.entries:
                    still |= {norm(r) for r in list(x.mesh_files()) + list(x.texture_files()) if r and r != "0"}
                doomed = set()
                for x in dropped:
                    for r in list(x.mesh_files()) + list(x.texture_files()):
                        r = norm(r or "")
                        if not r or r == "0" or r in still:
                            continue
                        doomed.add(r)
                        ext = os.path.splitext(r)[1]
                        if ext in SIBLINGS:
                            sib = r[: -len(ext)] + SIBLINGS[ext]
                            if sib not in still:
                                doomed.add(sib)
                for r in sorted(doomed):
                    p = data / r
                    if p.is_file():
                        summary["bytes"] += p.stat().st_size
                        p.unlink()
                        summary["files"] += 1
                tmp = db_path.with_suffix(".tmp")
                tmp.write_text(db.to_text(), encoding=mdb.ENCODING)
                os.replace(tmp, db_path)
                summary["model_entries"] = len(dropped)

    # the unit file last, with its own line endings
    e.units = kept
    out = e.to_text()
    if crlf:
        out = out.replace("\r\n", "\n").replace("\n", "\r\n")
    tmp = edu_path.with_suffix(".tmp")
    tmp.write_bytes(out.encode(edu_mod.ENCODING))
    os.replace(tmp, edu_path)

    meta_p = lib_root / "library.json"
    try:
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    at = _dt.datetime.now().isoformat(timespec="seconds")
    meta.setdefault("yeeted", []).extend({"type": u.type, "dictionary": u.dictionary, "at": at} for u in gone)
    meta_p.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return summary
