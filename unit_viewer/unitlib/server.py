"""The unit viewer's local web server (127.0.0.1 only).

Routes (all GET):
  /                         the page (viewer_web/index.html) and its static files
  /api/sources              [{name, kind, units}]
  /api/units[?source=]      unit rows, each with "source"
  /api/orphans?source=      model entries no unit uses
  /api/unit?source=&type=   one unit: row + description + raw EDU + own-card factions
  /card?source=&type=&kind=card|info[&faction=]   PNG (404 when there is none)
  /api/model?source=&entry= LODs and skins of a model entry (+ how to bind each skin)
  /api/model/geometry?source=&entry=&lod=         the mesh as the M2GT payload
  /model_texture?source=&main=[&attach=]          PNG; main|attach glued when attach given
  /api/model/anims?source=&entry=                 the entry's skeletons and their filled slots
  /api/model/anim?source=&skel=&slot=             one slot's animation (bones, key times, keys)
  /api/marks                                      units marked "to delete" (config/to_delete.json)
  /api/notes                                      unit comments (config/comments.json); POST {source,type,name,comment}
  /api/tiers                                      tiers picked in the viewer (config/tiers.json); POST {source,type,name,tier}
  /api/tags                                       unit tags: the groups, the picks (config/tags.json) and the guesses
                                                  (config/tag_prefill.json); POST {source,type,name,group,value}
  /api/ss63meta                                   SS6.3 list filters: schools/peoples, subregions, per unit
POST:
  /api/marks  {source, type, name, on}            mark or unmark one unit
"""
from __future__ import annotations

import json
import re
import os
import mimetypes
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import parse_qs, urlparse

from unittransfer import gamepack, icons, mesh, modelexport

from . import anims, cards, index, marks, ss63meta, stattables, tags
from .sources import Source, by_name, discover

TK = Path(__file__).resolve().parents[1]
WEB = TK / "viewer_web"
TEXTURE_MAX = 1024


#: the decoded-image cache grows with every card and skin looked at
CACHE_HIGH = 2 * 1024 ** 3
CACHE_LOW = 1 * 1024 ** 3


def prune_cache(folder: Path, high: int = CACHE_HIGH, low: int = CACHE_LOW) -> int:
    """Over ``high`` bytes, delete the oldest files until under ``low``.
    Returns how many files went."""
    files = []
    for d, _dirs, names in os.walk(folder):
        for n in names:
            p = Path(d) / n
            try:
                st = p.stat()
            except OSError:
                continue
            files.append((st.st_mtime, st.st_size, p))
    total = sum(f[1] for f in files)
    if total <= high:
        return 0
    removed = 0
    for _mt, size, p in sorted(files):
        if total <= low:
            break
        try:
            p.unlink()
            total -= size
            removed += 1
        except OSError:
            pass
    return removed


class Bad(Exception):
    def __init__(self, code: int, msg: str):
        super().__init__(msg)
        self.code = code


class State:
    def __init__(self, game: Path):
        self.game = Path(game)
        self.lock = threading.Lock()
        threading.Thread(target=prune_cache, args=(TK / "config" / "icon_cache",), daemon=True).start()
        self.icons = icons.IconCache(TK / "config" / "icon_cache")
        self.refresh()

    def refresh(self) -> None:
        with self.lock:
            self.sources: Dict[str, Source] = by_name(discover(self.game))
            self._units: Dict[str, dict] = {}
            self._runs: Dict[str, tuple] = {}
        cards.forget()

    def source(self, name: str) -> Source:
        s = self.sources.get(name)
        if s is None:
            raise Bad(404, f"unknown source {name!r}")
        return s

    def unit(self, src: Source, type_: str):
        index.load(src)                 # notices edits (throttled) and reloads the source
        key = (src.name, id(src.mod))
        with self.lock:
            m = self._units.get(key)
        if m is None:
            m = {u.type.lower(): u for u in src.mod.edu.units}
            with self.lock:
                self._units = {k: v for k, v in self._units.items() if k[0] != src.name}
                self._units[key] = m
        u = m.get((type_ or "").lower())
        if u is None:
            raise Bad(404, f"no unit {type_!r} in {src.name}")
        return u

    def runs(self, src: Source) -> dict:
        """{unit type (lower): its armour-level models (tags.level_runs)} for every unit of the source"""
        rows = index.units(src)
        key = (src.name, id(src.mod), id(rows))
        with self.lock:
            hit = self._runs.get(src.name)
        if hit and hit[0] == key:
            return hit[1]
        by = {r["type"].lower(): r for r in rows}
        runs = {u.type.lower(): tags.level_runs(_groups(src, u, by.get(u.type.lower(), {}))["levels"])
                for u in src.mod.edu.units}
        with self.lock:
            self._runs[src.name] = (key, runs)
        return runs

    def entry(self, src: Source, name: str):
        entries, _skipped, _err = src.models()
        e = entries.get((name or "").lower())
        if e is None:
            raise Bad(404, f"no model entry {name!r} in {src.name}")
        return e


def _file(src: Source, rel: str) -> Optional[Path]:
    clean = (rel or "").replace("\\", "/").strip()
    if not clean or ".." in clean.split("/") or ":" in clean or clean.startswith("/"):
        raise Bad(400, "bad path")
    path, _where = gamepack.lookup(clean, src.mod)
    return path


_LEVELS = re.compile(r"(?m)^\s*armour_ug_levels\s+([^\r\n;]*)")


def _groups(src: Source, un, row: dict) -> dict:
    """The unit's models by role for the side-by-side views: its armour levels
    in order (with level numbers), its officers, its mount."""
    m = _LEVELS.search(un.raw or "")
    nums = [int(x) for x in m.group(1).replace(",", " ").split() if x.isdigit()] if m else []
    if row.get("by_name"):
        levels = [{"level": nums[0] if nums else 0, "model": row["by_name"]}]
    elif un.armour_ug_models:
        levels = [{"level": nums[i] if i < len(nums) else i, "model": name}
                  for i, name in enumerate(un.armour_ug_models)]
    elif un.soldier_model:
        levels = [{"level": 0, "model": un.soldier_model}]
    else:
        levels = []
    mount = ""
    if un.mount:
        try:
            mount = src.mod.mount_model(un.mount) or ""
        except Exception:
            mount = ""
    return {"levels": levels, "officers": list(un.officers), "mount": mount}


def _shared(st: "State", src: Source) -> dict:
    """What the user picked for the same body on another unit, for every unit of the source
    (tags.shared_guesses); {} when it cannot be worked out."""
    try:
        twins = marks.load_model_twins()
        twin = twins["twin"] if twins["source"].lower() == src.name.lower() else {}
        return tags.shared_guesses(st.runs(src), marks.load_tags()["tags"], twin, source=src.name)
    except Exception:
        return {}


def _prefill(st: "State") -> dict:
    """The guesses file as the page gets it: a row that a pick on another unit with the same body settles is
    no longer one of the unsure rows."""
    pre = marks.load_tag_prefill()
    src = next((s for n, s in st.sources.items() if n.lower() == pre["source"].lower()), None)
    shared = _shared(st, src) if src is not None and pre["unsure"] else {}
    unsure = {t: [g for g in groups if g not in shared.get(t, {}).get("guess", {})]
              for t, groups in pre["unsure"].items()}
    return dict(pre, unsure={t: groups for t, groups in unsure.items() if groups})


def _unit_tags(st: "State", src: Source, un, row: dict) -> dict:
    """The unit's tag rows that depend on its models: one armour + helmet row per armour level model
    (tag_levels), and the guess for every row (tag_guess): what the user picked for the same body on another
    unit (tag_from says which unit, by row), else the prefill file's guess; each later level without one is
    guessed from the level before it, the user's picks counted in."""
    runs = tags.level_runs(_groups(src, un, row)["levels"])
    pre = marks.load_tag_prefill()
    key = (src.name.lower(), un.type.lower())
    mine = pre["source"].lower() == key[0]
    base = dict(pre["units"].get(key[1]) or {}) if mine else {}
    shared = _shared(st, src).get(key[1], {}) if mine else {}
    base.update(shared.get("guess", {}))
    picks = {t["group"]: t["value"] for t in marks.load_tags()["tags"]
             if (str(t.get("source", "")).lower(), str(t.get("type", "")).lower()) == key}
    base.update(tags.level_guesses(runs, picks, base))
    return {"tag_levels": runs, "tag_guess": base, "tag_from": shared.get("from", {})}


def _skin_binding(view: dict) -> None:
    """How the page binds each skin (see web viewer3d.js's long note):
    a real pair is glued and halved; no attachment at all is halved; an
    attachment that is the main again or is missing is the main at full u."""
    for s in view["skins"]:
        main, att = (s.get("rel") or "").lower(), (s.get("attach") or "").lower()
        if att and att != main and s.get("attach_exists"):
            s["glue"], s["uscale"] = s["attach"], 0.5
        elif not att or att == "0":
            s["glue"], s["uscale"] = "", 0.5
        else:
            s["glue"], s["uscale"] = "", 1.0


class Handler(BaseHTTPRequestHandler):
    state: State = None  # set by make_server

    def log_message(self, fmt, *args):  # quiet
        pass

    def _send(self, code: int, body: bytes, ctype: str, headers: Optional[dict] = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200, headers: Optional[dict] = None) -> None:
        self._send(code, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8", headers)

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 1_000_000:
                raise Bad(413, "too large")
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                raise Bad(400, "body is not JSON")
            if u.path == "/api/same":
                need = ("source", "type", "model", "same_as")
                if not isinstance(body, dict) or not all(body.get(k) for k in need) \
                        or not str(body.get("index", "")).lstrip("-").isdigit():
                    raise Bad(400, "source, type, index, model and same_as are required")
                action = str(body.get("action") or "same")
                if action not in ("same", "remove"):
                    raise Bad(400, "action must be same or remove")
                return self._json(marks.set_same(str(body["source"]), str(body["type"]), int(body["index"]),
                                                 str(body["model"]), str(body["same_as"]), bool(body.get("on")),
                                                 action))
            if u.path == "/api/notes":
                if not isinstance(body, dict) or not body.get("source") or not body.get("type"):
                    raise Bad(400, "source and type are required")
                return self._json(marks.set_note(str(body["source"]), str(body["type"]),
                                                 str(body.get("name") or ""), str(body.get("comment") or "")))
            if u.path == "/api/tiers":
                if not isinstance(body, dict) or not body.get("source") or not body.get("type"):
                    raise Bad(400, "source and type are required")
                tier = str(body.get("tier") or "")
                if tier and tier.lower() not in marks.TIER_IDS:
                    raise Bad(400, f"tier must be one of {', '.join(marks.TIER_IDS)} or empty")
                return self._json(marks.set_tier(str(body["source"]), str(body["type"]),
                                                 str(body.get("name") or ""), tier))
            if u.path == "/api/tags":
                if not isinstance(body, dict) or not body.get("source") or not body.get("type"):
                    raise Bad(400, "source and type are required")
                try:
                    marks.set_tag(str(body["source"]), str(body["type"]), str(body.get("name") or ""),
                                  str(body.get("group") or ""), str(body.get("value") or ""))
                except ValueError as e:
                    raise Bad(400, str(e))
                out = marks.load_tags()
                try:                                   # the unit's guesses as they are after this pick
                    src = self.state.source(str(body["source"]))
                    un = self.state.unit(src, str(body["type"]))
                    row = next((r for r in index.units(src) if r["type"].lower() == un.type.lower()), {})
                    mine = _unit_tags(self.state, src, un, row)
                    out["guess"], out["from"] = mine["tag_guess"], mine["tag_from"]
                except Exception:
                    pass
                out["unsure"] = _prefill(self.state)["unsure"]      # a pick here settles rows of its twins
                return self._json(out)
            if u.path == "/api/marks":
                if not isinstance(body, dict) or not body.get("source") or not body.get("type"):
                    raise Bad(400, "source and type are required")
                return self._json(marks.set_mark(str(body["source"]), str(body["type"]),
                                                 str(body.get("name") or ""), bool(body.get("on"))))
            if u.path.startswith("/api/stats/"):
                self._stats_guard()
                return self._stats_post(u.path[len("/api/stats/"):], body if isinstance(body, dict) else {})
            raise Bad(404, "not found")
        except Bad as e:
            self._json({"error": str(e)}, e.code)
        except Exception as e:
            traceback.print_exc()
            self._json({"error": f"{type(e).__name__}: {e}"}, 500)

    def _stats_tools(self):
        """SS6.3's _session_tools (the stat generator's home; env UV_STAT_TOOLS for a test instance)"""
        return stattables.tools_dir(self.state.source("SS6.3").mod.root)

    def _stats_guard(self) -> None:
        """the stat routes write the game's files: JSON posts from this viewer's own pages only (a form or a page of
        another site cannot send them; final review 2026-12-09)"""
        if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
            raise Bad(415, "send JSON (Content-Type: application/json)")
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).hostname not in ("127.0.0.1", "localhost", "::1"):
            raise Bad(403, "only this viewer's own pages may change the stat tables")

    def _stats_post(self, action: str, body: dict) -> None:
        """the stat tables tab (SS6.3 docs/superpowers/specs/2026-12-09-stat-tables-tab-design.md); one generator
        run or save at a time"""
        tools = self._stats_tools()
        drafts = body.get("drafts") or {}
        if not isinstance(drafts, dict) or not all(isinstance(d, dict) for d in drafts.values()):
            raise Bad(400, "drafts must be {table: {rows | text}}")
        force = bool(body.get("force"))
        with stattables.LOCK:
            if action == "preview":
                return self._json(stattables.preview(tools, drafts))
            if action == "save":
                r = stattables.save(tools, drafts, body.get("hashes") or {})
                return self._json(r, 409 if r.get("conflict") else 400 if "error" in r else 200)
            if action == "write":
                return self._json(stattables.write(tools, force))
            if action == "undo-change":
                return self._json(stattables.undo_change(tools, force, bool(body.get("drop"))))
            if action == "old-stats":
                return self._json(stattables.old_stats(tools, force))
        raise Bad(404, "not found")

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query, keep_blank_values=True).items()}
        try:
            self.route(u.path, q)
        except Bad as e:
            self._json({"error": str(e)}, e.code)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            traceback.print_exc()
            self._json({"error": f"{type(e).__name__}: {e}"}, 500)

    def route(self, path: str, q: dict) -> None:
        st = self.state
        if path in ("/", "/index.html"):
            return self._static("index.html")
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        if path == "/api/stats/tables":
            tools = self._stats_tools()
            folder = stattables.tables_dir(tools)
            hist, hist_error = stattables.read_history(tools)
            return self._json({"groups": stattables.GROUPS,
                               "tables": {n: stattables.read_table(folder, n) for n in stattables.NAMES},
                               "history": hist, "history_error": hist_error,
                               # a test instance (env UV_STAT_TOOLS): the browser test refuses to run on any other
                               "sandbox": bool(os.environ.get("UV_STAT_TOOLS"))})
        if path == "/api/sources":
            if q.get("refresh") == "1":
                st.refresh()
            return self._json([{"name": s.name, "kind": s.kind} for s in st.sources.values()])
        if path == "/api/units":
            names = [q["source"]] if q.get("source") else list(st.sources)
            rows, errors = [], {}
            hidden = marks.hidden_set()
            for n in names:
                src = st.source(n)
                try:
                    rs = index.units(src)
                except Exception as e:   # one unreadable source must not empty the list
                    if q.get("source"):
                        raise
                    errors[n] = f"{type(e).__name__}: {e}"[:300]
                    continue
                rows.extend(dict(r, source=n) for r in rs
                            if (n.lower(), r["type"].lower()) not in hidden)
            return self._json(rows, headers={"X-Source-Errors": json.dumps(errors)} if errors else None)
        if path == "/api/same":
            return self._json(marks.load_same())
        if path == "/api/ss63meta":           # SS6.3-only list filters (schools, peoples, subregions)
            src = st.sources.get("SS6.3")
            if not src or src.kind != "live":
                return self._json({"groups": [], "subregions": [], "tiers": [], "units": {}})
            return self._json(ss63meta.load(src.mod.root))
        if path == "/api/marks":
            return self._json(marks.load())
        if path == "/api/notes":
            return self._json(marks.load_notes())
        if path == "/api/tiers":
            return self._json(marks.load_tiers())
        if path == "/api/tags":
            return self._json({"groups": marks.tag_groups(), "tags": marks.load_tags()["tags"],
                               "prefill": _prefill(st)})
        if path == "/api/orphans":
            return self._json(index.orphan_entries(st.source(q.get("source", ""))))
        if path == "/api/unit":
            src = st.source(q.get("source", ""))
            un = st.unit(src, q.get("type", ""))
            row = next((r for r in index.units(src) if r["type"].lower() == un.type.lower()), {})
            try:
                le = src.mod.loc.get(un.dictionary)
            except Exception:
                le = None
            try:
                own = src.mod.own_card_factions(un)
            except Exception:
                own = []
            entries, skipped, err = src.models()
            return self._json(dict(row, source=src.name, type=un.type, raw=un.raw.strip("\n"),
                                   groups=_groups(src, un, row), **_unit_tags(st, src, un, row),
                                   descr=(le.descr if le else "") or "",
                                   descr_short=(le.descr_short if le else "") or "",
                                   card_factions=own, model_error=err, skipped_models=skipped))
        if path == "/card":
            src = st.source(q.get("source", ""))
            un = st.unit(src, q.get("type", ""))
            p = cards.find_card(src.mod, un, "info" if q.get("kind") == "info" else "card",
                                q.get("faction", ""))
            if p is None or not Path(p).is_file():
                raise Bad(404, "no card")
            return self._send(200, st.icons.png_bytes(Path(p), 0), "image/png")
        if path == "/api/model":
            src = st.source(q.get("source", ""))
            e = st.entry(src, q.get("entry", ""))
            view = mesh.entry_view(e, src.mod.data, src.mod)
            _skin_binding(view)
            return self._json(view)
        if path == "/api/model/geometry":
            try:
                i = int(q.get("lod", "0") or 0)
            except ValueError:
                raise Bad(400, "lod must be a number")
            src = st.source(q.get("source", ""))
            e = st.entry(src, q.get("entry", ""))
            lods = [rel for rel, _d in e.lods if rel]
            if not lods or not 0 <= i < len(lods):
                raise Bad(404, "no such LOD")
            p = _file(src, lods[i])
            if p is None:
                raise Bad(404, f"mesh not found: {lods[i]}")
            return self._send(200, mesh.geometry_payload(mesh.read_mesh(p)), "application/octet-stream")
        if path == "/api/model/anims":
            src = st.source(q.get("source", ""))
            return self._json(anims.actions(src, st.entry(src, q.get("entry", ""))))
        if path == "/api/model/anim":
            try:
                slot = int(q.get("slot", ""))
            except ValueError:
                raise Bad(400, "slot must be a number")
            src = st.source(q.get("source", ""))
            try:
                return self._json(anims.animation(src, q.get("skel", ""), slot))
            except anims.AnimMissing as e:
                raise Bad(404, str(e))
        if path == "/model_texture":
            src = st.source(q.get("source", ""))
            main = _file(src, q.get("main", ""))
            if main is None:
                raise Bad(404, "texture not found")
            try:
                png = st.icons.png_bytes(main, TEXTURE_MAX, strict=True)
                if q.get("attach"):
                    att = _file(src, q["attach"])
                    if att is not None:
                        png = modelexport.glue(png, st.icons.png_bytes(att, TEXTURE_MAX, strict=True))
            except icons.ArtUnreadable as e:
                raise Bad(415, str(e))
            return self._send(200, png, "image/png")
        raise Bad(404, "not found")

    def _static(self, rel: str) -> None:
        p = (WEB / rel).resolve()
        if WEB.resolve() not in p.parents or not p.is_file():
            raise Bad(404, "not found")
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self._send(200, p.read_bytes(), ctype)


def make_server(game: Path, port: int = 8757) -> ThreadingHTTPServer:
    handler = type("BoundHandler", (Handler,), {"state": State(game)})
    for p in ([port] + list(range(port + 1, port + 20)) if port else [0]):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), handler)
            httpd.daemon_threads = True
            return httpd
        except OSError:
            continue
    raise OSError("no free port")
