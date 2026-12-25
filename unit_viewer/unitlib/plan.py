"""What to copy out of one mod into the unit library.

Everything a unit needs and nothing else: the unit and model files whole, every
file the model database names (whether a unit uses that model or not), the
files the engine/projectile/mount files name, the card, sprite, animation,
siege-engine and projectile folders, and the mod's M2TWEOP unit files. A file
is taken from the mod's loose ``data/`` first, else from the mod's own
``packs/*.pack`` (CRPFR's name their files ``mods/teutonic/data/...``). Files
the mod borrows from the base game are not copied: the base game stays.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from unittransfer import gamepack

from .paths import modeldb_paths, norm, text_paths

WHOLE_FILES = (
    "export_descr_unit.txt",
    "unit_models/battle_models.modeldb",
    "descr_mount.txt",
    "descr_projectile.txt",
    "descr_engines.txt",
    "descr_mounted_engines.txt",
    "descr_engine_skeleton.txt",
    "descr_skeleton.txt",
    "descr_sm_factions.txt",
    "descr_animals.txt",
)
#: descr files whose path-like tokens are followed too
SCANNED = ("descr_mount.txt", "descr_projectile.txt", "descr_engines.txt",
           "descr_mounted_engines.txt", "descr_engine_skeleton.txt", "descr_animals.txt")
#: copied whole: cards, sprites, animations, the engine/projectile art whose
#: meshes and .cas files name their textures inside the binary, and the
#: blood/dirt/burn overlays painted onto soldiers and engines
FOLDERS = ("ui/units/", "ui/unit_info/", "unit_sprites/", "animations/",
           "siege_engines/", "models_missile/", "models_engine/", "overlaytextures/")
LOOKUP_TOPS = ("unit_models", "ui", "unit_sprites", "animations", "text", "siege_engines",
               "models_missile", "models_engine", "models_effects", "overlaytextures")
TEXT_PREFIX = "text/export_units"
#: when a named file is not there, the same file under these extensions is
SIBLINGS = {".texture": (".dds", ".tga"), ".dds": (".texture", ".tga"), ".cas": (".cmi",),
            ".tga": (".tga.dds", ".dds")}
#: meshes and .cas files that name their textures inside the binary
BINARY_TOPS = ("siege_engines/", "models_missile/", "models_engine/")
BINARY_TEX = re.compile(rb"[A-Za-z0-9_ ./\\#-]{1,150}?\.(?:texture|dds|tga)", re.I)
SPRITE_PAGE = re.compile(r"_\d{3}\.(texture|dds)$")
ENC = "latin-1"


@dataclass
class Item:
    rel: str                 # path under data/, as it will be written
    src: str                 # loose: absolute path; packed: the name inside the pack
    where: str               # "loose" | "packed"
    pack: Optional[str]      # the .pack file, when packed
    size: int


@dataclass
class Plan:
    mod_root: Path
    items: List[Item] = field(default_factory=list)
    named_missing: List[str] = field(default_factory=list)
    #: files and folders outside data/, copied to the same path (relative to
    #: the mod root) under the library source: the mod-root packs/ animation
    #: folders and the M2TWEOP unit files
    root_extra: List[Path] = field(default_factory=list)

    @property
    def bytes(self) -> int:
        return sum(i.size for i in self.items)


def _strip_pack_name(name: str) -> Optional[str]:
    n = name.replace("\\", "/").lower()
    if n.startswith("data/"):
        return n[5:]
    if n.startswith("mods/"):
        parts = n.split("/", 3)
        if len(parts) == 4 and parts[2] == "data":
            return parts[3]
    return None


def _packed_index(mod_root: Path) -> Dict[str, Tuple[str, str, int]]:
    """rel -> (pack path, name in pack, size) for the mod's own .pack files."""
    out: Dict[str, Tuple[str, str, int]] = {}
    pdir = mod_root / "packs"
    if not pdir.is_dir():
        return out
    for p in sorted(pdir.glob("*.pack")):
        gp = gamepack.GamePack(p)
        for name, (_o, _f, size, _p) in gp.entries.items():
            rel = _strip_pack_name(name)
            if rel and rel not in out:
                out[rel] = (str(p), name, size)
    return out


def _loose_index(data: Path) -> Dict[str, Path]:
    """lower rel -> real path, for the folders we look things up in."""
    out: Dict[str, Path] = {}
    for top in LOOKUP_TOPS:
        base = data / top
        if not base.is_dir():
            continue
        for dirpath, _dirs, files in os.walk(base):
            for f in files:
                p = Path(dirpath) / f
                out[p.relative_to(data).as_posix().lower()] = p
    for p in data.glob("*.txt"):
        out[p.name.lower()] = p
    return out


def _eop_files(mod_root: Path) -> List[Path]:
    """The M2TWEOP unit files the toolkit's Mod.edu reads, inside the mod."""
    try:
        from unittransfer import eop
        from unittransfer.mod import Mod
        files = [Path(f) for f in eop.unit_files(Mod(mod_root))]
    except Exception:
        files = []
    root = mod_root.resolve()
    return sorted(f for f in files if f.is_file() and root in f.resolve().parents)


def build_plan(mod_root: Path) -> Plan:
    mod_root = Path(mod_root)
    data = mod_root / "data"
    plan = Plan(mod_root)
    loose = _loose_index(data)
    packed = _packed_index(mod_root)
    seen: set = set()

    def resolve(key: str) -> Optional[Item]:
        p = loose.get(key)
        if p is None and "/" in key and not key.startswith(tuple(t + "/" for t in LOOKUP_TOPS)):
            cand = data / key        # an unusual folder: ask the disk
            p = cand if cand.is_file() else None
        if p is not None:
            return Item(p.relative_to(data).as_posix(), str(p), "loose", None, p.stat().st_size)
        hit = packed.get(key)
        if hit:
            return Item(key, hit[1], "packed", hit[0], hit[2])
        return None

    def take(key: str) -> bool:
        key = key.lower()
        if key in seen:
            return True
        it = resolve(key)
        if it is None:
            return False
        seen.add(key)
        plan.items.append(it)
        return True

    def take_named(rel: str) -> None:
        """A path a file names: it, else a sibling; and its siblings when there."""
        ext = next((e for e in sorted(SIBLINGS, key=len, reverse=True) if rel.endswith(e)), "")
        alts = [rel[: -len(ext)] + s for s in SIBLINGS.get(ext, ())] if ext else []
        found = take(rel)
        for a in alts:
            found = take(a) or found
        if not found:
            plan.named_missing.append(rel)

    def read_any(rel: str) -> str:
        if rel in loose:
            try:
                return loose[rel].read_text(encoding=ENC, errors="replace")
            except OSError:
                return ""
        if rel in packed:
            pk = packed[rel]
            return gamepack.GamePack(Path(pk[0])).read(pk[1]).decode(ENC, "replace")
        return ""

    for rel in WHOLE_FILES:
        take(rel)
    for key in sorted(set(loose) | set(packed)):
        if key.startswith(TEXT_PREFIX):
            take(key)

    named = modeldb_paths(read_any("unit_models/battle_models.modeldb"))
    for f in SCANNED:
        named |= text_paths(read_any(f))
    for rel in sorted(named):
        take_named(rel)

    for key in sorted(set(loose) | set(packed)):
        if key.startswith(FOLDERS):
            take(key)

    # textures an engine mesh names outside the folders above (WTW's siege
    # engines wear unit_models/ textures); one the mod lacks is not reported
    packs: Dict[str, gamepack.GamePack] = {}
    for it in list(plan.items):
        low = it.rel.lower()
        if not (low.startswith(BINARY_TOPS) and low.endswith((".mesh", ".cas"))):
            continue
        if it.where == "loose":
            raw = Path(it.src).read_bytes()
        else:
            if it.pack not in packs:
                packs[it.pack] = gamepack.GamePack(Path(it.pack))
            raw = packs[it.pack].read(it.src)
        for s in set(BINARY_TEX.findall(raw)):
            stem = os.path.splitext(norm(s.decode(ENC)))[0]
            for ext in (".texture", ".dds", ".tga", ".tga.dds"):
                take(stem + ext)

    # a sprite's pages sit beside it: <stem>_000.texture, _001 ...
    for it in list(plan.items):
        if it.rel.lower().endswith(".spr"):
            stem = it.rel.lower()[:-4]
            for key in loose:
                if key.startswith(stem + "_") and SPRITE_PAGE.fullmatch(key[len(stem):]):
                    take(key)

    plan.named_missing = sorted(set(plan.named_missing) - seen)
    pdir = mod_root / "packs"
    if pdir.is_dir():
        plan.root_extra = sorted(p for p in pdir.iterdir() if p.suffix.lower() != ".pack")
    plan.root_extra += _eop_files(mod_root)
    return plan
