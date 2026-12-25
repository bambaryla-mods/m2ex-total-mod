"""Baltic coast (2026-12-14): the original map paints the Vistula delta and the Baltic spits "impassable land", whose
ground texture is snowy rock. The delta becomes swamp (as the ground around it); the spits and the Ruegen patch become
dense forest, which armies cannot enter either. Idempotent. Delete map.rwm afterwards.

usage: baltic_impassable.py <base>
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worldlib import tga_read, tga_write, is_, IMPASS, SWAMP, DENSE, SEA_R

# tiles x0, row0, x1, row1 (inclusive)
DELTA = (828, 184, 840, 195)
SPITS = [(820, 180, 826, 183), (840, 182, 842, 183), (849, 172, 860, 178), (746, 186, 748, 188)]  # Hel, Vistula, Curonian, Ruegen

path = os.path.join(sys.argv[1], "map_ground_types.tga")
g, head, tail = tga_read(path)
sea = is_(tga_read(os.path.join(sys.argv[1], "map_regions.tga"))[0], SEA_R)
imp = is_(g, IMPASS)


def box(b):
    m = np.zeros(imp.shape, bool)
    m[2 * b[1]:2 * b[3] + 3, 2 * b[0]:2 * b[2] + 3] = True
    return m & imp


spit = np.zeros(imp.shape, bool)
for b in SPITS:
    spit |= box(b)
delta = box(DELTA) & ~spit
ys, xs = np.where(delta)                       # delta tiles the sea region owns are the spit's root: keep them closed
own_sea = sea[np.minimum(ys // 2, sea.shape[0] - 1), np.minimum(xs // 2, sea.shape[1] - 1)]
spit[ys[own_sea], xs[own_sea]] = True
delta &= ~spit
g[spit], g[delta] = DENSE, SWAMP
tga_write(path, g, head, tail)
print("dense forest", int(spit.sum()), "swamp", int(delta.sum()))
