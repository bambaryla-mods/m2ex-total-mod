"""Textured preview of an M2TW unit mesh, using the engine's UV rule:
    u <  0.5 -> BODY texture at (2u, v)
    u >= 0.5 -> ATTACHMENT texture at (2u - 1, v)
usage: python texpreview.py <mesh> <body.texture> <attachment.texture> <out.png> [primary|secondary|all]
  primary   : hide secondaryactive* groups (what the soldier shows with the main weapon)
  secondary : hide primaryactive* groups
Groups with a single degenerate triangle (hidden) are skipped. For variant categories only the first
group of each category is drawn, like one soldier."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh
import texio


def sampler(body, att):
    B = np.array(body.convert("RGB")).astype(float); A = np.array(att.convert("RGB")).astype(float)

    def f(u, v):
        T, x = (B, 2 * u) if u < 0.5 else (A, 2 * u - 1)
        H, W = T.shape[:2]
        return T[int(np.clip(v * H, 0, H - 1)), int(np.clip(x * W, 0, W - 1))]
    return f


def render(mesh_path, body_tex, att_tex, out, mode="all", size=480):
    m = Mesh(mesh_path); P = m.positions().astype(float); UV = np.frombuffer(m.array(0), '<f4').reshape(-1, 2)
    smp = sampler(texio.load(body_tex)[0], texio.load(att_tex)[0])
    tris, seen = [], set()
    for g in m.groups:
        if len(g.tris) <= 1:
            continue
        if g.cat.startswith("secondaryactive") and mode == "primary":
            continue
        if g.cat.startswith("primaryactive") and mode == "secondary":
            continue
        if g.cat in seen:
            continue
        seen.add(g.cat); tris += g.tris
    vs = sorted({i for t in tris for i in t}); lo, hi = P[vs].min(0), P[vs].max(0)
    sc = size / (max(hi - lo) * 1.05); c = (lo + hi) / 2
    panels = []
    for deg in (180, 90, 135):          # back, side, three-quarter
        a = np.radians(deg); R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        Q = (P - c) @ R.T
        im = Image.new("RGB", (size, size), (70, 80, 92)); d = ImageDraw.Draw(im)
        for t in sorted(tris, key=lambda t: -Q[list(t), 2].mean()):
            pts = Q[list(t)]; n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); ln = np.linalg.norm(n)
            sh = 0.55 + 0.45 * abs(n[2] / ln) if ln > 0 else 0.7
            col = np.mean([smp(*(UV[t[0]] + (UV[t[1]] - UV[t[0]]) * a1 + (UV[t[2]] - UV[t[0]]) * b1))
                           for a1, b1 in ((1 / 3, 1 / 3), (0.6, 0.2), (0.2, 0.6))], 0)
            d.polygon([(p[0] * sc + size / 2, size / 2 - p[1] * sc) for p in pts], fill=tuple(int(x * sh) for x in col))
        panels.append(im)
    W = Image.new("RGB", (size * 3, size))
    for i, p in enumerate(panels):
        W.paste(p, (i * size, 0))
    W.save(out)


if __name__ == "__main__":
    render(*sys.argv[1:5], mode=sys.argv[5] if len(sys.argv) > 5 else "all")
