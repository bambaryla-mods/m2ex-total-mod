"""Shallow coastal shelf where land drops straight into deep water (2026-12-04).

When the sea vertex next to a coast is deep (heights blue ~185 = ~1750 m; blue = 255 - depth/25), the shoreline
falls exactly on the mesh vertices and the water shows the raw triangles ("jagged seas"). A normal coast has
blue ~242 and shallow-sea ground (196,0,0) there. This raises the sea vertices near land to a shelf
(blue 252 at the shore, -4 per vertex outward, never deeper than they were) and paints shallow-sea ground within
SHALLOW_V vertices of land. The effect fades out over FADE vertices at the box edge. Idempotent (max).

usage: sea_shelf.py <base> <name> [--apply]      boxes in BOXES (tiles x0, x1, row0, row1 inclusive)
"""
import os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worldlib import tga_read, tga_write, is_, SEA_SH, SEA_DEEP

BOXES = {
    "texas": (370, 402, 550, 606),          # both Mexico - Middle-earth necks and the bay between them
    "veracruz": (402, 436, 488, 542),       # the Veracruz - Marrakesh join, both coasts
}
SHORE, SLOPE, SHALLOW_V, FADE = 252, 4.0, 8, 12


def main():
    base, name = sys.argv[1], sys.argv[2]
    x0, x1, r0, r1 = BOXES[name]
    hp, gp = os.path.join(base, "map_heights.tga"), os.path.join(base, "map_ground_types.tga")
    hei, hh, ht = tga_read(hp)
    gro, gh, gt = tga_read(gp)
    vs = (hei[..., 0] == 0) & (hei[..., 1] == 0)
    d = ndimage.distance_transform_edt(vs)                 # vertices to the nearest land vertex
    VH, VW = vs.shape
    vy0, vy1, vx0, vx1 = 2 * r0, 2 * r1 + 2, 2 * x0, 2 * x1 + 2
    yy, xx = np.mgrid[0:VH, 0:VW]
    edge = np.minimum.reduce([yy - vy0, vy1 - 1 - yy, xx - vx0, vx1 - 1 - xx]).astype(float)
    w = np.clip(edge / FADE, 0, 1)                         # 0 outside the box, 1 deeper than FADE inside
    b = hei[..., 2].astype(float)
    target = SHORE - SLOPE * (d - 1) - 255 * (1 - w)        # the shelf sinks away toward the box edge
    nb = np.where(vs & (w > 0), np.maximum(b, target), b)
    nb = np.clip(np.rint(nb), 0, 255).astype(np.uint8)
    changed = vs & (nb != hei[..., 2])
    new_h = hei.copy(); new_h[..., 2] = np.where(vs, nb, hei[..., 2])
    shallow = vs & (w >= 0.5) & (d <= SHALLOW_V) & is_(gro, SEA_DEEP)
    new_g = gro.copy(); new_g[shallow] = SEA_SH
    m = vs & (w > 0) & (d < 1.5)
    print(f"{name}: {int(changed.sum())} sea vertices raised, {int(shallow.sum())} ground deep->shallow; "
          f"shore blue mean {b[m].mean():.0f} -> {nb[m].mean():.0f}")
    if "--apply" in sys.argv:
        tga_write(hp, new_h, hh, ht)
        tga_write(gp, new_g, gh, gt)
        print("written map_heights.tga, map_ground_types.tga")


if __name__ == "__main__":
    main()
