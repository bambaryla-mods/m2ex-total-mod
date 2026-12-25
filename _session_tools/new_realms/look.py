"""Textured z-buffer preview of battle models in their bind pose (texture rule u < 0.5 body sheet, else attachment).
render(mesh, body, att, groups=None, mode="primary", ...) -> Image with front, side and back view.
One group per category is drawn (pick = which variant)."""
import os, sys
import numpy as np
from PIL import Image
from . import common as C
sys.path.insert(0, os.path.join(C.ST, "unit_models"))
import texio
from m2mesh import Mesh


def _tex(t):
    return np.asarray((t if isinstance(t, Image.Image) else texio.load(t)[0]).convert("RGB")).astype(float)


def groups_for(m, mode, pick=0, skip=()):
    by = {}
    for g in m.groups:
        c = g.cat.lower()
        if len(g.tris) <= 1 or c.startswith("no") or c in skip:
            continue
        if c.startswith("secondaryactive" if mode == "primary" else "primaryactive"):
            continue
        by.setdefault(c, []).append(g)
    return [v[pick % len(v)] for v in by.values()]


def render(mesh, body, att, mode="primary", pick=0, size=520, box=None, skip=(), views=("front", "side", "back")):
    m = mesh if isinstance(mesh, Mesh) else Mesh(mesh)
    P = m.positions().astype(float); UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2).astype(float)
    T = (_tex(body), _tex(att))
    tris = np.array([t for g in groups_for(m, mode, pick, skip) for t in g.tris])
    box = box or (-1.3, -1.0, 1.3, 1.6)
    out = Image.new("RGB", (size * len(views), size))
    for k, v in enumerate(views):
        R = {"front": P, "side": P[:, [2, 1, 0]] * [1, 1, -1], "back": P * [-1, 1, -1]}[v]
        x = (R[:, 0] - box[0]) / (box[2] - box[0]) * size; y = (box[3] - R[:, 1]) / (box[3] - box[1]) * size; z = R[:, 2]
        img = np.full((size, size, 3), (70., 90, 120)); zb = np.full((size, size), -1e9)
        for t in tris:
            X, Y = x[t], y[t]
            x0, x1 = max(int(X.min()), 0), min(int(X.max()) + 1, size - 1); y0, y1 = max(int(Y.min()), 0), min(int(Y.max()) + 1, size - 1)
            den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
            if x1 < x0 or y1 < y0 or abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            a = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / den
            b = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / den
            c = 1 - a - b; inn = (a >= -.01) & (b >= -.01) & (c >= -.01)
            zz = a * z[t[0]] + b * z[t[1]] + c * z[t[2]]
            sub = zb[y0:y1 + 1, x0:x1 + 1]; hit = inn & (zz > sub)
            if not hit.any():
                continue
            sub[hit] = zz[hit]
            uv = (a[..., None] * UV[t[0]] + b[..., None] * UV[t[1]] + c[..., None] * UV[t[2]])[hit]
            half = int(UV[t].mean(0)[0] >= 0.5); tx = T[half]; H, W = tx.shape[:2]
            col = tx[((uv[:, 1] % 1) * H).astype(int) % H, (((2 * uv[:, 0] - half) % 1) * W).astype(int) % W]
            nrm = np.cross(R[t[1]] - R[t[0]], R[t[2]] - R[t[0]]); nrm /= np.linalg.norm(nrm) + 1e-12
            img[y0:y1 + 1, x0:x1 + 1][hit] = np.clip(col * (0.75 + 0.6 * abs(nrm @ np.array([.35, .45, .82]))), 0, 255)
        out.paste(Image.fromarray(img.astype("uint8")), (k * size, 0))
    return out
