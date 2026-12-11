"""The places units are listed from: the library, SS6.3 (live) and the base game."""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from unittransfer import gamepack
from unittransfer.mod import Mod

from .modeldb_lenient import read_modeldb

LIVE = ("SS6.3",)
BASE_NAME = "Vanilla"


@dataclass
class Source:
    name: str
    kind: str                 # "library" | "live" | "base"
    mod: Mod
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _models: Optional[tuple] = field(default=None, repr=False)

    def modeldb_file(self) -> Optional[Path]:
        path, _where = gamepack.lookup("unit_models/battle_models.modeldb", self.mod)
        return path

    def models(self) -> tuple:
        """(entries by lower name, skipped entry names, error or "")."""
        with self._lock:
            if self._models is None:
                p = self.modeldb_file()
                if p is None:
                    self._models = ({}, [], "no battle_models.modeldb")
                else:
                    try:
                        _db, entries, skipped = read_modeldb(p)
                        self._models = (entries, skipped, "")
                    except Exception as e:  # a file nothing can read: list units anyway
                        self._models = ({}, [], f"{type(e).__name__}: {e}")
            return self._models

    def forget(self) -> None:
        with self._lock:
            self._models = None

    def reload(self) -> None:
        """Drop everything read so far: a fresh Mod (its unit list, text and
        mounts are cached properties) and no model entries."""
        with self._lock:
            self.mod = Mod(self.mod.root)
            self._models = None
        from . import cards
        cards.forget()


def discover(game: Path) -> List[Source]:
    game = Path(game)
    out: List[Source] = []
    lib = game / "UnitLibrary"
    if lib.is_dir():
        for d in sorted(lib.iterdir(), key=lambda p: p.name.lower()):
            if d.is_dir() and not d.name.startswith(".") and (d / "library.json").is_file():
                out.append(Source(d.name, "library", Mod(d)))
    for name in LIVE:
        d = game / "mods" / name
        if (d / "data").is_dir():
            out.append(Source(name, "live", Mod(d)))
    if (game / "data").is_dir() or (game / "packs").is_dir():
        out.append(Source(BASE_NAME, "base", Mod(game)))
    return out


def by_name(sources: List[Source]) -> Dict[str, Source]:
    return {s.name: s for s in sources}
