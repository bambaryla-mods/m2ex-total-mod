"""Validate an edited SS6.3 campaign map against a backup of the base folder.
usage: python check_map.py <data/world/maps/base> <backup_dir_with_original_tgas>

Reports, for things that CHANGED versus the backup:
  - new enclosed sea pockets in map_heights (sea cut off from the ocean)
  - port pixels whose 3x3 hi-res block is mostly sea (engine: "move this port ... it is in the sea")
  - regions that split into more pieces
  - ground-type colours that did not exist before (M2EX treats unknown colours as fatal)
  - land/sea disagreements between heights and ground types
Exit code 1 if anything looks wrong.
"""
import sys, os
from collections import deque, Counter
import numpy as np
from PIL import Image

BASE, BAK = sys.argv[1], sys.argv[2]
SEA_R, PORT, SETTLE = (41, 140, 233), (255, 255, 255), (0, 0, 0)


def img(d, f):
    return np.array(Image.open(os.path.join(d, f)).convert("RGB")).astype(int)


def sea_h(h):
    return (h[..., 0] == 0) & (h[..., 1] == 0) & (h[..., 2] > 200)


def sea_g(g):
    return (g[..., 1] == 0) & (g[..., 2] == 0) & (g[..., 0] > 0)


def components(mask, conn8=True):
    lab = np.zeros(mask.shape, int); sizes = []
    H, W = mask.shape
    nb = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx)] if conn8 else [(1, 0), (-1, 0), (0, 1), (0, -1)]
    for y0, x0 in zip(*np.where(mask)):
        if lab[y0, x0]:
            continue
        n = len(sizes) + 1; lab[y0, x0] = n; q = deque([(y0, x0)]); c = 0
        while q:
            y, x = q.popleft(); c += 1
            for dy, dx in nb:
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n; q.append((yy, xx))
        sizes.append(c)
    return lab, sizes


bad = False
h, h0 = img(BASE, "map_heights.tga"), img(BAK, "map_heights.tga")
g, g0 = img(BASE, "map_ground_types.tga"), img(BAK, "map_ground_types.tga")
r, r0 = img(BASE, "map_regions.tga"), img(BAK, "map_regions.tga")

# 1. sea pockets
_, s_now = components(sea_h(h)); _, s_old = components(sea_h(h0))
new_small = sorted((Counter(s_now) - Counter(s_old)).elements())
print(f"sea bodies: {len(s_old)} -> {len(s_now)}; sizes only present now: {new_small[:10]}")
if len(s_now) > len(s_old):
    print("  !! a new enclosed sea body appeared - fill it or reconnect it"); bad = True

# 2. ports
S = sea_h(h)
for y, x in zip(*np.where((r == PORT).all(-1))):
    n = int(S[2 * y:2 * y + 3, 2 * x:2 * x + 3].sum())
    changed = not np.array_equal(h[2 * y:2 * y + 3, 2 * x:2 * x + 3], h0[2 * y:2 * y + 3, 2 * x:2 * x + 3]) or tuple(r0[y, x]) != PORT
    if n > 4 and changed:
        print(f"  !! port at tile ({x},{y}) [game ({x},{r.shape[0] - 1 - y})] has {n}/9 sea pixels - engine will drop it"); bad = True
    below = [tuple(r[yy, xx]) for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2)]
    if changed and SEA_R not in below:
        print(f"  !! port at ({x},{y}) has no adjacent sea tile"); bad = True

# 3. region pieces
cols_now = Counter(map(tuple, r.reshape(-1, 3)))
for c in cols_now:
    if c in (SEA_R, PORT, SETTLE):
        continue
    m, m0 = (r == c).all(-1), (r0 == c).all(-1)
    if np.array_equal(m, m0):
        continue
    _, p = components(m, conn8=False); _, p0 = components(m0, conn8=False) if m0.any() else (None, [])
    print(f"region {c}: tiles {int(m0.sum())} -> {int(m.sum())}, pieces {len(p0)} -> {len(p)}")
    if len(p) > max(1, len(p0)):
        print("  !! region split into more pieces"); bad = True

# 4. ground colours
newcols = set(map(tuple, g.reshape(-1, 3))) - set(map(tuple, g0.reshape(-1, 3)))
print("new ground colours:", newcols or "none")
if newcols:
    bad = True

# 5. land/sea agreement
mis, mis0 = int((sea_h(h) != sea_g(g)).sum()), int((sea_h(h0) != sea_g(g0)).sum())
print(f"heights/ground land-sea mismatches: {mis0} -> {mis}")
if mis > mis0:
    bad = True

print("RESULT:", "PROBLEMS FOUND" if bad else "ok")
sys.exit(1 if bad else 0)
