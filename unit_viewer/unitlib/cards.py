"""A unit's card or info card, the game's way first, then from any folder.

The game looks in ``ui/units/<faction>/#<dictionary>.tga`` (and the info card in
``ui/unit_info/<faction>/<dictionary>_info.tga``) for the factions the unit
names. Some mods file cards elsewhere (1648 keeps Ottoman cards under
``osmanen`` for units owned by other factions); the viewer still wants to show
them. Order: the toolkit's lookup in the mod, then the base game's packs for
the same folders (as the game falls back), then any subfolder of the mod.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Dict, Optional

from unittransfer import gamepack

_LOCK = threading.Lock()
_INDEX: Dict[str, Dict[str, Path]] = {}


def _folder_index(base: Path) -> Dict[str, Path]:
    key = str(base).lower()
    with _LOCK:
        hit = _INDEX.get(key)
        if hit is not None:
            return hit
    out: Dict[str, Path] = {}
    if base.is_dir():
        for d, _dirs, files in os.walk(base):
            for f in sorted(files):
                stem, ext = os.path.splitext(f)
                if ext.lower() in (".tga", ".dds"):
                    out.setdefault(stem.lower(), Path(d) / f)
    with _LOCK:
        _INDEX[key] = out
    return out


def forget() -> None:
    with _LOCK:
        _INDEX.clear()


def find_card(mod, unit, kind: str = "card", faction: str = "") -> Optional[Path]:
    """``kind`` is ``"card"`` or ``"info"``."""
    try:
        p = mod.find_unit_card(unit, faction) if kind == "card" else mod.find_unit_info(unit, faction)
    except Exception:
        p = None
    if p is not None:
        return Path(p)
    # the base game, as the game itself falls back to it: the same folders the
    # toolkit tried, read out of the game's packs (a library copy is not under
    # mods/, so the toolkit's own pack fallback does not reach it)
    dirs = ([faction] if faction else []) + list(unit.card_dirs() if kind == "card" else unit.info_dirs())
    stem = f"#{unit.dictionary}" if kind == "card" else f"{unit.dictionary}_info"
    folder = "ui/units" if kind == "card" else "ui/unit_info"
    for d in dirs:
        for ext in (".tga", ".dds"):
            try:
                hit, _where = gamepack.lookup(f"{folder}/{d}/{stem}{ext}", mod)
            except Exception:
                hit = None
            if hit is not None:
                return Path(hit)
    if kind == "card":
        return _folder_index(mod.data / "ui" / "units").get(f"#{unit.dictionary}".lower())
    return _folder_index(mod.data / "ui" / "unit_info").get(f"{unit.dictionary}_info".lower())
