"""One row per unit for the viewer's list, cached on disk per source."""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path
from collections import Counter
from typing import Dict, List

from unittransfer import gamepack

from . import cards
from .sources import Source

CACHE_VERSION = 7
#: units sharing one soldier model before it counts as a stand-in
PLACEHOLDER_SHARE = 10
CACHE_DIR = Path(__file__).resolve().parents[1] / "config" / "index_cache"


def _sig(src: Source) -> list:
    """What the rows depend on: the unit, text, mount and model files, and the card folders."""
    d = src.mod.data
    parts = []
    for rel in ("export_descr_unit.txt", "text/export_units.txt", "text/export_units.txt.strings.bin",
                "descr_mount.txt", "unit_models/battle_models.modeldb"):
        p = d / rel
        try:
            st = p.stat()
            parts.append([rel, st.st_size, st.st_mtime_ns])
        except OSError:
            parts.append([rel, None, None])
    # rows only record whether a card exists, so the card folders count by
    # their file names (folder mtimes on Windows lag behind the files)
    for folder in ("ui/units", "ui/unit_info"):
        h = hashlib.sha1()
        base = d / folder
        for dirpath, dirs, files in os.walk(base):
            dirs.sort()
            h.update(os.path.relpath(dirpath, base).lower().encode("utf-8", "replace"))
            for f in sorted(files):
                h.update(f.lower().encode("utf-8", "replace") + b"\0")
        parts.append([folder, None, h.hexdigest()])
    return [CACHE_VERSION, src.kind, str(d)] + parts


def _cache_path(src: Source) -> Path:
    return CACHE_DIR / f"{src.name}.json"


def _mount_models(src: Source) -> Dict[str, str]:
    try:
        return {k.lower(): (v or "").lower() for k, v in src.mod.mounts.items()}
    except Exception:
        return {}


def _never_merged(u) -> bool:
    """Ships and artillery: their model is the crew, the vessel or engine is
    what tells them apart, so they never share a row."""
    cat, cls = (u.category or "").lower(), (u.class_type or "").lower()
    return cat in ("ship", "siege", "handler") or "artillery" in cls or bool(u.engine) or bool(u.ship)


_MESH_HASH: Dict[str, str] = {}
_MESH_LOCK = threading.Lock()


def _mesh_key(src: Source, entry) -> "str | None":
    """What the unit looks like: a fingerprint of its LOD0 mesh's bytes, so
    the same model under another name or in another mod matches."""
    if entry is None or not entry.lods:
        return None
    rel = (entry.lods[0][0] or "").strip()
    if not rel:
        return None
    try:
        path, _where = gamepack.lookup(rel, src.mod)
    except Exception:
        path = None
    if path is None:
        return None
    try:
        st = Path(path).stat()
    except OSError:
        return None
    k = f"{str(path).lower()}|{st.st_size}|{st.st_mtime_ns}"
    with _MESH_LOCK:
        hit = _MESH_HASH.get(k)
    if hit is None:
        hit = hashlib.sha1(Path(path).read_bytes()).hexdigest()[:20]
        with _MESH_LOCK:
            _MESH_HASH[k] = hit
    return hit


def _build(src: Source) -> dict:
    mod = src.mod
    entries, skipped, err = src.models()
    try:
        loc = mod.loc
    except Exception:
        loc = None
    mounts = _mount_models(src)
    rows: List[dict] = []
    used = set()
    units = list(mod.edu.units)
    # a soldier model shared by many units is a stand-in (Aurei Imperii points
    # 327 units at Arab_Archer); its real model is the entry named after the unit
    shared = Counter((u.soldier_model or "").lower() for u in units)
    for u in units:
        models = list(u.model_names())
        by_name = ""
        soldier = (u.soldier_model or "").lower()
        own = {m.lower() for m in models}
        # only when the stand-in is ALL the unit names: armour_ug_models with
        # models of their own are what the game shows (MEDM's EE Spearmen)
        if soldier and shared[soldier] >= PLACEHOLDER_SHARE and own <= {soldier}:
            for cand in (u.type.lower(), (u.dictionary or "").lower()):
                if cand and cand in entries and cand not in (m.lower() for m in models):
                    by_name = cand
                    models.insert(0, cand)
                    break
        # the game shows the first armour_ug_models model, not the soldier line
        if not by_name and u.armour_ug_models:
            vis_name = u.armour_ug_models[0]
            models = [vis_name] + [m for m in models if m.lower() != vis_name.lower()]
        vis = None if _never_merged(u) else _mesh_key(src, entries.get(models[0].lower()) if models else None)
        if u.mount and mounts.get(u.mount.lower()):
            models.append(mounts[u.mount.lower()])
        used.update(m.lower() for m in models)
        le = loc.get(u.dictionary) if loc is not None else None
        card = cards.find_card(mod, u, "card") is not None
        info = cards.find_card(mod, u, "info") is not None
        rows.append({
            "type": u.type,
            "dictionary": u.dictionary,
            "name": (le.name if le and le.name else u.type),
            "category": u.category,
            "class": u.class_type,
            "factions": list(u.ownership),
            "mount": u.mount,
            "card": card,
            "info": info,
            "models": models,
            "model_ok": bool(models) and all(m.lower() in entries for m in models),
            "by_name": by_name,
            "vis": vis,
        })
    used.update(mounts.values())
    orphans = sorted(n for n in entries if n not in used and n != "blank")
    return {"rows": rows, "orphans": orphans, "skipped": skipped, "model_error": err}


#: seconds between re-checks of a source's files within one viewer run (a card
#: grid asks for hundreds of units a second)
THROTTLE = 2.0
_SEEN: Dict[str, tuple] = {}      # source name -> (checked at, sig, data, id(mod))
_SEEN_LOCK = threading.Lock()


def load(src: Source) -> dict:
    """The source's rows and model-only entries, from cache when nothing changed.

    When the files changed since this process last looked, the source is
    reloaded before rebuilding - its Mod caches the unit list, so building from
    it would write the OLD rows under the NEW signature."""
    now = time.monotonic()
    with _SEEN_LOCK:
        seen = _SEEN.get(src.name)
    if seen and seen[3] == id(src.mod) and now - seen[0] < THROTTLE:
        return seen[2]
    sig = _sig(src)
    if seen and seen[1] == sig and seen[3] == id(src.mod):
        with _SEEN_LOCK:
            _SEEN[src.name] = (now, sig, seen[2], id(src.mod))
        return seen[2]
    data = None
    if not seen:
        try:
            cached = json.loads(_cache_path(src).read_text(encoding="utf-8"))
            if cached.get("sig") == sig:
                data = cached["data"]
        except (OSError, ValueError, KeyError):
            pass
    if data is None:
        if seen:                       # changed while running: read it afresh
            src.reload()
        data = _build(src)
        try:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            cp = _cache_path(src)
            tmp = cp.with_suffix(".tmp")
            tmp.write_text(json.dumps({"sig": sig, "data": data}), encoding="utf-8")
            os.replace(tmp, cp)
        except OSError:
            pass
    with _SEEN_LOCK:
        _SEEN[src.name] = (now, sig, data, id(src.mod))
    return data


def units(src: Source) -> List[dict]:
    return load(src)["rows"]


def orphan_entries(src: Source) -> List[str]:
    return load(src)["orphans"]
