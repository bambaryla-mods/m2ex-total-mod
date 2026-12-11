"""Check a library copy against its source mod, without trusting the copy plan.

The gather's own verify only proves the planned files arrived; a file the plan
never thought of would pass it. This walks the SOURCE the way the game and the
toolkit read it and asks, for everything a unit can reach, "it is in the
source - is it in the library?":

* units: the toolkit's own roster count (EDU + M2TWEOP files) matches;
* models: every file every model entry names (read with the toolkit's parser,
  not the gather's length-token scan), with .dds/.texture siblings;
* cards: every card and info card the source shows, the library shows;
* descr files: every path token in the engine/projectile/mount/skeleton files
  (``mods/<x>/data/`` prefixes, ``.CAS`` -> ``.cmi`` collision files);
* binaries: texture names inside engine meshes, projectile .cas and sprites;
* sprite pages: ``<stem>_NNN.texture`` beside every ``.spr``.

Files the source itself does not have are not the library's problem.
"""
from __future__ import annotations

import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set

from unittransfer.mod import Mod

from . import cards
from .modeldb_lenient import read_modeldb
from .paths import norm
from .plan import SCANNED, _packed_index, _strip_pack_name

DESCR = tuple(SCANNED) + ("descr_skeleton.txt",)
_PATHTOK = re.compile(r"[^\s,;\"]+[/\\][^\s,;\"]*\.[A-Za-z0-9]{2,24}")
_BIN = re.compile(rb"[A-Za-z0-9_ ./\\#-]{1,150}?\.(?:texture|dds|tga)", re.I)
_PAGE = re.compile(r"_\d{3}\.(texture|dds)$")
TEX_VARIANTS = (".texture", ".dds", ".tga", ".tga.dds")


def _walk(base: Path) -> Dict[str, Path]:
    out: Dict[str, Path] = {}
    for d, _dirs, files in os.walk(base):
        for f in files:
            p = Path(d) / f
            out[p.relative_to(base).as_posix().lower()] = p
    return out


def _variants(rel: str) -> List[str]:
    b, e = os.path.splitext(rel)
    if rel.endswith(".tga.dds"):
        b, e = rel[:-8], ".tga.dds"
    if e in TEX_VARIANTS:
        return [b + x for x in TEX_VARIANTS]
    if e == ".cas":
        return [rel, b + ".cmi"]
    return [rel]


def audit(src_root: Path, lib_root: Path) -> Dict[str, List[str]]:
    """``{problem kind: [rel paths or unit names]}``; empty means the copy is whole."""
    src_root, lib_root = Path(src_root), Path(lib_root)
    src = _walk(src_root / "data")
    for rel, _hit in _packed_index(src_root).items():
        src.setdefault(rel, None)          # present, inside the mod's own .pack
    lib = _walk(lib_root / "data")
    problems: Dict[str, Set[str]] = defaultdict(set)

    def need(kind: str, rels) -> None:
        """Of these alternatives, every one the source has must be in the library."""
        for r in rels:
            if r in src and r not in lib:
                problems[kind].add(r)

    # units, as the toolkit counts them (EDU + EOP)
    smod, lmod = Mod(src_root), Mod(lib_root)
    try:
        s_units = smod.edu.units
    except Exception:
        s_units = []
    try:
        l_units = lmod.edu.units
    except Exception:
        l_units = []
    if len(s_units) != len(l_units):
        problems["unit_count"].add(f"source {len(s_units)} != library {len(l_units)}")

    # every model entry's files, through the toolkit's parser
    db = src_root / "data" / "unit_models" / "battle_models.modeldb"
    if db.is_file():
        _strict, entries, _skipped = read_modeldb(db)
        for e in entries.values():
            for rel in list(e.mesh_files()) + list(e.texture_files()):
                r = norm(rel or "")
                if r and r != "0":
                    need("model_files", _variants(r))

    # cards and info cards
    by_type = {u.type.lower(): u for u in l_units}
    for u in s_units:
        lu = by_type.get(u.type.lower())
        for kind in ("card", "info"):
            p = cards.find_card(smod, u, kind)
            if p is None or (src_root / "data") not in Path(p).parents:
                continue
            if lu is None or cards.find_card(lmod, lu, kind) is None:
                problems["cards"].add(f"{u.type} ({kind})")

    # paths named in the descr files
    for f in DESCR:
        p = src_root / "data" / f
        if not p.is_file():
            continue
        for line in p.read_text(encoding="latin-1", errors="replace").splitlines():
            for tok in _PATHTOK.findall(line.split(";")[0]):
                need("descr_" + f, _variants(norm(tok)))

    # texture names inside engine meshes, projectile .cas files and sprites
    for rel, path in lib.items():
        if not (rel.endswith((".mesh", ".cas")) and rel.startswith(("siege_engines/", "models_missile/",
                                                                     "models_engine/"))):
            continue
        raw = path.read_bytes()
        for s in set(_BIN.findall(raw)):
            name = norm(s.decode("latin-1"))
            base = name.rsplit("/", 1)[-1]
            here = rel.rsplit("/", 1)[0]
            for cand in {name, f"{here}/{base}", f"{here}/textures/{base}",
                         f"siege_engines/textures/{base}", f"models_missile/textures/{base}"}:
                need("inside_binaries", _variants(cand))

    # sprite pages
    for rel in [r for r in lib if r.endswith(".spr")]:
        stem = rel[:-4]
        need("sprite_pages", [k for k in src if k.startswith(stem + "_") and _PAGE.fullmatch(k[len(stem):])])

    return {k: sorted(v) for k, v in problems.items() if v}
