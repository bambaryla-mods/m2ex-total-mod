"""File paths named inside mod files, found without parsing the files properly.

battle_models.modeldb stores every string as ``<length> <text>``, and the text
may contain spaces (``final adv eng light_teutonic_order_diff.texture``). Taking
exactly ``length`` characters after each number gives every path, even in a
file the strict parser rejects (MEDM_1185's has one broken entry).
"""
from __future__ import annotations

import re
from typing import Set

MODEL_EXTS = (".mesh", ".texture", ".dds", ".spr")
# what descr_engines / descr_projectile / descr_mount name: models, textures,
# animations, and the engine sidecars (bone maps, reference points, collision)
TEXT_EXTS = ("mesh", "cas", "cmi", "texture", "dds", "tga", "evt", "ms3d", "spr", "xml",
             "modelreferencepoints", "modeltraversablenetwork")

_LEN = re.compile(r"(\d+) ")
# no spaces: free-text descr lines cannot say where a path with spaces ends
_TEXT = re.compile(r"[A-Za-z0-9_./\\-]+\.(?:" + "|".join(TEXT_EXTS) + r")\b", re.I)
_MOD_PREFIX = re.compile(r"^mods/[^/]+/data/")


def norm(rel: str) -> str:
    """Lower case, forward slashes, no leading ``data/`` or ``mods/<mod>/data/``."""
    r = rel.strip().strip('"').replace("\\", "/").lstrip("/").lower()
    r = _MOD_PREFIX.sub("", r)
    return r[5:] if r.startswith("data/") else r


def modeldb_paths(text: str) -> Set[str]:
    out: Set[str] = set()
    for m in _LEN.finditer(text):
        n = int(m.group(1))
        if n < 5 or n > 400:
            continue
        s = text[m.end():m.end() + n]
        if len(s) == n and s.lower().endswith(MODEL_EXTS) and "\n" not in s:
            out.add(norm(s))
    return out


def text_paths(text: str) -> Set[str]:
    return {norm(m.group(0)) for m in _TEXT.finditer(text)}
