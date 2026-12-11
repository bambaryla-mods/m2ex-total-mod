"""Coat fit check (2026-11-29): a coat sheet fits a body when the body's triangles do not sample empty (black) texels
of it. CRPFR's EN_Lmail_Hmail bodies use rows the vanilla-layout order sheets leave empty (the Templar bowmen came out
with a pure black surcoat). fit(mesh_path, sheet_path) -> share (0..1) of body-half triangles that sample black."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
from m2mesh import Mesh
import texio

_cache = {}


def _sheet(p):
    if p not in _cache:
        _cache[p] = np.asarray(texio.load(p)[0].convert("RGB")).astype(np.int32)
    return _cache[p]


def black_share(mesh_path, sheet_path):
    m = Mesh(mesh_path)
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    S = _sheet(sheet_path)
    H, W = S.shape[:2]
    n = bad = 0
    for g in m.groups:
        if len(g.tris) <= 1:
            continue
        for t in g.tris:
            uv = UV[list(t)]
            if not (uv[:, 0] < 0.5).all():
                continue                      # attachment half
            c = uv.mean(0)
            x = int(np.clip(2 * c[0] * W, 0, W - 1)); y = int(np.clip(c[1] * H, 0, H - 1))
            n += 1
            if S[y, x].sum() < 24:
                bad += 1
    return bad / n if n else 0.0
