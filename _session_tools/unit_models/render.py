import sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, __file__.rsplit('/', 1)[0] if '/' in __file__ else '.')
from m2mesh import Mesh

def color_for(cat):
    c = cat.lower()
    if c.startswith('primaryactive'): return (220, 50, 50)
    if c.startswith('secondaryactive'): return (240, 200, 40)
    if c.startswith('shield'): return (60, 110, 230)
    return (170, 170, 170)

def render(mesh, out, only=None, views=('front', 'side'), size=420, title=None, pick=None):
    P = mesh.positions().astype(float)
    tris = []
    seen = set()
    for g in mesh.groups:
        if only and not only(g): continue
        if pick is not None:
            key = g.cat
            if key in seen and not g.cat.lower().startswith(('primary','secondary','shield')): continue
            seen.add(key)
        for t in g.tris:
            if t[0] == t[1] == t[2]: continue
            tris.append((t, color_for(g.cat)))
    used = sorted({i for t, _ in tris for i in t})
    Q = P[used]
    lo, hi = Q.min(0), Q.max(0)
    imgs = []
    for v in views:
        ax = (0, 1, 2) if v == 'front' else (2, 1, 0)  # (screen x, screen y, depth)
        sx, sy, dz = ax
        span = max(hi[sx] - lo[sx], hi[sy] - lo[sy]) * 1.05
        sc = size / span
        cx, cy = (hi[sx] + lo[sx]) / 2, (hi[sy] + lo[sy]) / 2
        im = Image.new('RGB', (size, size), (30, 30, 36)); d = ImageDraw.Draw(im)
        order = sorted(tris, key=lambda tc: -P[list(tc[0]), dz].mean() * (1 if v == 'front' else -1))
        for t, col in order:
            pts = P[list(t)]
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); ln = np.linalg.norm(n)
            shade = 0.45 + 0.55 * abs(n[dz] / ln) if ln > 0 else 0.5
            poly = [((p[sx] - cx) * sc + size / 2, size / 2 - (p[sy] - cy) * sc) for p in pts]
            d.polygon(poly, fill=tuple(int(c * shade) for c in col))
        d.text((6, 6), v, fill=(255, 255, 255))
        imgs.append(im)
    W = Image.new('RGB', (size * len(imgs), size + (18 if title else 0)), (30, 30, 36))
    for i, im in enumerate(imgs): W.paste(im, (i * size, 18 if title else 0))
    if title: ImageDraw.Draw(W).text((6, 3), title, fill=(255, 255, 255))
    W.save(out)
