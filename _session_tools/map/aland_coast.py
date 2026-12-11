"""Stagger the straight south coast of Aland (rows 10/11, x 216..235).
usage: python aland_coast.py <base dir> [--dry]"""
import sys, os
from collections import deque
import numpy as np

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
src = open(os.path.join(os.path.dirname(__file__), "landbridge.py")).read()
exec(src[src.index("class Tga"):src.index("reg = Tga")])

SEA = (41, 140, 233)
NEW = (150, 210, 70)
DENSE, SPARSE = (0, 64, 0), (0, 128, 128)
PORT = (219, 11)

# last land row per column (currently 10 everywhere)
B = {216: 11, 217: 10, 218: 10, 219: 10, 220: 10, 221: 9, 222: 9, 223: 10, 224: 11, 225: 12,
     226: 11, 227: 10, 228: 9, 229: 10, 230: 11, 231: 11, 232: 10, 233: 9, 234: 9, 235: 10}

reg = Tga(os.path.join(BASE, "map_regions.tga"))
hei = Tga(os.path.join(BASE, "map_heights.tga"))
gro = Tga(os.path.join(BASE, "map_ground_types.tga"))
cli = Tga(os.path.join(BASE, "map_climates.tga"))
fea = Tga(os.path.join(BASE, "map_features.tga"))

# --- region tiles
R0 = reg.a.astype(int).copy()
for x, b in B.items():
    for r in range(9, 13):
        if (x, r) == PORT:
            continue
        cur = tuple(R0[r, x])
        want_land = r <= b
        is_sea = cur == SEA
        if want_land and is_sea:
            owner = tuple(reg.a[r - 1, x])
            assert owner not in (SEA, (255, 255, 255), (0, 0, 0)), (x, r, owner)
            assert tuple(fea.a[r, x]) == (0, 0, 0)
            reg.a[r, x] = owner
        elif not want_land and not is_sea:
            assert cur not in ((0, 0, 0), (255, 255, 255)), (x, r, cur)
            reg.a[r, x] = SEA

# --- hi-res coastline
H, W = hei.a.shape[:2]
h0 = hei.a.astype(int)
sea0 = (h0[..., 0] == 0) & (h0[..., 1] == 0) & (h0[..., 2] > 200)
rng = np.random.default_rng(11)
jit = (rng.random(W) < 0.4).astype(int)  # 1 -> pull coast in by one pixel
jit = np.maximum(jit, np.roll(jit, 1) & np.roll(jit, -1))  # fill single gaps
X0, X1 = 432, 471
KEEP = set(range(436, 443))  # port spit columns
changed_to_land, changed_to_sea = [], []
for X in range(X0, X1 + 1):
    if X in KEEP:
        continue
    x = X // 2
    c = 2 * B[x] + 2 - jit[X]
    for Y in range(17, 28):
        want_land = Y <= c
        if want_land and sea0[Y, X]:
            changed_to_land.append((X, Y))
        elif not want_land and not sea0[Y, X]:
            changed_to_sea.append((X, Y))


def nearest_sea_src(X, Y):
    for yy in range(Y, H):
        if sea0[yy, X] and yy > 27:
            return yy
    raise RuntimeError


for X, Y in changed_to_sea:
    ys = nearest_sea_src(X, Y)
    hei.a[Y, X] = hei.a[ys, X]; gro.a[Y, X] = gro.a[ys, X]; cli.a[Y, X] = cli.a[ys, X]
for X, Y in changed_to_land:
    yy = Y
    while sea0[yy, X] and yy > 0:
        yy -= 1
    gro.a[Y, X] = SPARSE if rng.random() < 0.25 else DENSE
    cli.a[Y, X] = cli.a[yy, X]
    hei.a[Y, X] = (6, 6, 6)
print("hi-res: to land", len(changed_to_land), "to sea", len(changed_to_sea))

# --- re-taper heights near the new coast
h = hei.a.astype(int)
sea = (h[..., 0] == 0) & (h[..., 1] == 0) & (h[..., 2] > 200)
dist = np.full((H, W), 99); dist[sea] = 0
for k in range(1, 4):
    s = dist < k; g = np.zeros_like(s)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            g |= np.roll(np.roll(s, dy, 0), dx, 1)
    dist[(dist == 99) & g] = k
win = np.zeros((H, W), bool); win[14:30, X0 - 1:X1 + 2] = True
for X in KEEP:
    win[:, X] = False
for Y, X in zip(*np.where(win & ~sea)):
    v = h[Y, X, 0]
    if dist[Y, X] == 1:
        v = 1
    elif dist[Y, X] == 2:
        v = min(max(v, 3), 3)
    elif dist[Y, X] == 3:
        v = max(min(v, 6), 4)
    hei.a[Y, X] = (v, v, v)

# --- checks
h = hei.a.astype(int); sea = (h[..., 0] == 0) & (h[..., 1] == 0) & (h[..., 2] > 200)
g = gro.a.astype(int); gsea = (g[..., 1] == 0) & (g[..., 2] == 0) & (g[..., 0] > 0)
print("ground/height mismatch in window:", int(((gsea != sea) & win).sum()))
R = reg.a.astype(int)
bad = []
for x in range(214, 238):
    for r in range(8, 14):
        c = tuple(R[r, x]); n = int(sea[2 * r:2 * r + 3, 2 * x:2 * x + 3].sum())
        if c == SEA and n < 3 or c not in (SEA, (255, 255, 255)) and n > 6:
            bad.append((x, r, c, n))
print("tile/pixel disagreements:", bad)
# pockets: every sea pixel in window must connect to a sea pixel below row 30
lab = np.zeros((H, W), bool); q = deque()
for X in range(X0 - 4, X1 + 5):
    if sea[30, X]:
        lab[30, X] = True; q.append((30, X))
while q:
    a, b2 = q.popleft()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            c2, d = a + dy, b2 + dx
            if 10 <= c2 <= 30 and X0 - 4 <= d <= X1 + 4 and sea[c2, d] and not lab[c2, d]:
                lab[c2, d] = True; q.append((c2, d))
pk = win & sea & ~lab
print("enclosed sea pixels:", [(int(x), int(y)) for y, x in zip(*np.where(pk))])
print("port tile sea px:", int(sea[22:25, 438:441].sum()), "below port:", int(sea[24:27, 438:441].sum()))

if not DRY:
    for t in (reg, hei, gro, cli):
        t.save()
    print("saved")
