"""render selected groups of a mesh (UV rule textured, z-buffered painter) from front/side/back"""
import sys, os
sys.path.insert(0, r"c:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools/unit_models")
import numpy as np
from PIL import Image, ImageDraw
from m2mesh import Mesh
import texio

def render(mesh, body, att, groups, out, box=(-0.25, 0.45, 0.25, 1.05), size=420, mark_back=False):
    m = Mesh(mesh); P = m.positions().astype(float); UV = np.frombuffer(m.array(0), '<f4').reshape(-1, 2)
    B = np.array(texio.load(body)[0].convert('RGB')).astype(float); A = np.array(texio.load(att)[0].convert('RGB')).astype(float)
    def col(u, v):
        T, x = (B, 2*u) if u < 0.5 else (A, 2*u-1)
        H, W = T.shape[:2]; return T[int(np.clip(v*H,0,H-1)), int(np.clip(x*W,0,W-1))]
    tris = []
    for g in m.groups:
        if g.name in groups and len(g.tris) > 1: tris += [tuple(t) for t in g.tris]
    views = [('front', lambda p: (p[0], p[1], p[2])), ('side', lambda p: (p[2], p[1], -p[0])), ('back', lambda p: (-p[0], p[1], -p[2]))]
    sheet = Image.new('RGB', (size*3, size), (40, 60, 90))
    x0, y0, x1, y1 = box
    for k, (nm, f) in enumerate(views):
        im = Image.new('RGB', (size, size), (40, 60, 90)); d = ImageDraw.Draw(im)
        items = []
        for t in tris:
            q = [f(P[i]) for i in t]
            a, b, c = np.array(q)
            nz = np.cross(b - a, c - a)[2]
            uv = UV[list(t)].mean(0)
            cl = col(*uv)
            light = 0.55 + 0.45 * abs(np.cross(b-a, c-a)[2] / (np.linalg.norm(np.cross(b-a, c-a)) + 1e-9))
            if mark_back and nz < 0: cl = cl * 0.5 + np.array([255, 0, 255]) * 0.5   # backface seen = magenta tint
            items.append((np.mean([z for _, _, z in q]), [((x - x0) / (x1 - x0) * size, (y1 - y) / (y1 - y0) * size) for x, y, _ in q], tuple(int(v) for v in np.clip(cl * light, 0, 255))))
        for _, pts, c in sorted(items, key=lambda r: r[0]):
            d.polygon(pts, fill=c)
        sheet.paste(im, (k*size, 0))
    sheet.save(out)

if __name__ == '__main__':
    mesh, body, att, out = sys.argv[1:5]; groups = sys.argv[5].split(',')
    render(mesh, body, att, groups, out, mark_back='--back' in sys.argv)
