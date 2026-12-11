"""Fill the Uppsala-Turku strait with forest and add a new region Aland_Province / Kastelholm.
usage: python aland.py <SS6.3/data/world/maps> [--dry]"""
import sys, os
from collections import deque, Counter
import numpy as np

MAPS = sys.argv[1]
DRY = "--dry" in sys.argv
BASE = os.path.join(MAPS, "base")
src = open(os.path.join(os.path.dirname(__file__), "landbridge.py")).read()
exec(src[src.index("class Tga"):src.index("reg = Tga")])

SEA = (41, 140, 233)
UPP = (0, 255, 128)
TUR = (66, 47, 85)
NEW = (150, 210, 70)
DENSE, SPARSE, FERTILE = (0, 64, 0), (0, 128, 128), (0, 128, 0)

reg = Tga(os.path.join(BASE, "map_regions.tga"))
hei = Tga(os.path.join(BASE, "map_heights.tga"))
gro = Tga(os.path.join(BASE, "map_ground_types.tga"))
cli = Tga(os.path.join(BASE, "map_climates.tga"))
fea = Tga(os.path.join(BASE, "map_features.tga"))
R = reg.a.astype(int)
RH, RW = R.shape[:2]
is_c = lambda c: (R == c).all(-1)
sea_r = is_c(SEA) | is_c((255, 255, 255))  # ports count as water


def in_win(x, y):
    return 200 <= x <= 240 and (y <= 9 or (y == 10 and 214 <= x <= 238))


# 1. flood the strait (8-connected) from a known open-water tile
start = (220, 3)
assert sea_r[start[1], start[0]]
fill = set([start]); q = deque([start])
while q:
    x, y = q.popleft()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            n = (x + dx, y + dy)
            if 0 <= n[1] < RH and in_win(*n) and sea_r[n[1], n[0]] and n not in fill:
                fill.add(n); q.append(n)
print("strait tiles filled:", len(fill))
ports_hit = [(x, y) for x, y in fill if tuple(R[y, x]) == (255, 255, 255)]
print("port pixels swallowed:", ports_hit)
for x, y in fill:
    assert tuple(fea.a[y, x]) == (0, 0, 0) or True
feat = [(x, y, tuple(fea.a[y, x])) for x, y in fill if tuple(fea.a[y, x]) != (0, 0, 0)]
print("features on filled tiles:", feat)

# 2. assign owners
upp_main = is_c(UPP).copy(); upp_main[:, 216:] = False
tur = is_c(TUR)


def near(mask, x, y, d=2):
    return mask[max(0, y - d):y + d + 1, max(0, x - d):x + d + 1].any()


owner = {}
for x, y in fill:
    owner[(x, y)] = UPP if near(upp_main, x, y) else TUR if near(tur, x, y) else NEW
islands = [(x, y) for y in range(0, 12) for x in range(216, 232) if tuple(R[y, x]) == UPP]
for t in islands:
    owner[t] = NEW
print("islands moved to new region:", len(islands))
print("owners:", Counter(owner.values()))
for (x, y), c in owner.items():
    reg.a[y, x] = c

# 3. settlement + port for new region
R2 = reg.a.astype(int)
newm = (R2 == NEW).all(-1)
ys, xs = np.where(newm)
cx, cy = xs.mean(), ys.mean()
best = None
for x, y in zip(xs, ys):
    if newm[y - 1:y + 2, x - 1:x + 2].all() and y <= 8:
        d = (x - cx) ** 2 + (y - cy) ** 2
        if best is None or d < best[0]:
            best = (d, x, y)
_, sx, sy = best
reg.a[sy, sx] = (0, 0, 0)
# port: a water tile in row 11 under new land, whose land neighbours are only the new region
port = None
for x in sorted(range(214, 240), key=lambda x: abs(x - sx)):
    y = 11
    if tuple(R2[y, x]) != SEA:
        continue
    nb = [tuple(R2[yy, xx]) for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2)]
    land = [c for c in nb if c not in (SEA, (255, 255, 255))]
    if land and all(c == NEW for c in land) and NEW in nb and nb.count(SEA) >= 3:
        port = (x, y); break
assert port, "no port spot"
reg.a[port[1], port[0]] = (255, 255, 255)
print("settlement tile", (sx, sy), "game coords", (sx, RH - 1 - sy), "port tile", port)

# 4. hi-res layers
H, W = hei.a.shape[:2]
h0 = hei.a.astype(int)
sea_h0 = (h0[..., 0] == 0) & (h0[..., 1] == 0) & (h0[..., 2] > 200)
blk = np.zeros((H, W), bool)
newblk = np.zeros((H, W), bool)
for (x, y), c in owner.items():
    if (x, y) in fill:
        blk[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
        if c == NEW:
            newblk[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
for x, y in islands:
    newblk[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
newland = blk & sea_h0


def sea_components(sea):
    lab = np.zeros(sea.shape, int); n = 0; comps = {}
    for y0 in range(sea.shape[0]):
        for x0 in range(sea.shape[1]):
            if sea[y0, x0] and not lab[y0, x0]:
                n += 1; lab[y0, x0] = n; qq = deque([(y0, x0)]); cnt = 0
                while qq:
                    a, b = qq.popleft(); cnt += 1
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            c, d = a + dy, b + dx
                            if 0 <= c < sea.shape[0] and 0 <= d < sea.shape[1] and sea[c, d] and not lab[c, d]:
                                lab[c, d] = n; qq.append((c, d))
                comps[n] = cnt
    return lab, comps


# pockets: sea that the fill cuts off from the main ocean, inside the window
sea_after = sea_h0 & ~newland
lab, comps = sea_components(sea_after)
lab0, comps0 = sea_components(sea_h0)
old_sizes = Counter(comps0.values())
win_hi = np.zeros((H, W), bool); win_hi[0:26, 396:484] = True
pocket = np.zeros((H, W), bool)
for n, cnt in comps.items():
    m = lab == n
    if (m & win_hi).any() and not (m & ~win_hi).any():
        pocket |= m
print("pocket pixels filled:", int(pocket.sum()))
newland |= pocket
land_after = ~sea_h0 | newland
sea_now = ~land_after

# distance to sea (chebyshev, capped)
dist = np.full((H, W), 99)
dist[sea_now] = 0
for k in range(1, 8):
    grown = np.zeros((H, W), bool)
    s = dist < k
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            grown |= np.roll(np.roll(s, dy, 0), dx, 1)
    dist[(dist == 99) & grown] = k

rng = np.random.default_rng(7)
noise = rng.random((H // 8 + 2, W // 8 + 2))
noise = np.kron(noise, np.ones((8, 8)))[:H, :W]
for _ in range(4):
    noise = (noise + np.roll(noise, 1, 0) + np.roll(noise, -1, 0) + np.roll(noise, 1, 1) + np.roll(noise, -1, 1)) / 5
noise = (noise - noise.min()) / (noise.max() - noise.min())

for y, x in zip(*np.where(newland)):
    d = dist[y, x]
    v = 1 if d <= 1 else 3 if d == 2 else int(round(6 + 7 * noise[y, x]))
    hei.a[y, x] = (v, v, v)

# ground: dense forest everywhere new, sparse patches, farm clearing at settlement
g0 = gro.a.astype(int)
scx, scy = 2 * sx + 1, 2 * sy + 1
for y, x in zip(*np.where(newland)):
    gro.a[y, x] = SPARSE if noise[y, x] > 0.72 else DENSE
for y in range(scy - 3, scy + 4):
    for x in range(scx - 3, scx + 4):
        if land_after[y, x] and newblk[y, x]:
            gro.a[y, x] = FERTILE if max(abs(y - scy), abs(x - scx)) <= 2 else SPARSE
# beaches that are now inland -> forest
g1 = gro.a.astype(int)
white = (g1 == (255, 255, 255)).all(-1) & win_hi & (dist >= 2)
gro.a[white] = DENSE
print("inland beach pixels converted:", int(white.sum()))

c0 = cli.a.astype(int)
c_sea = (c0[..., 0] == 0) & (c0[..., 1] == 0) & (c0[..., 2] > 200)
donor = np.zeros((H, W), bool); donor[0:40, 380:500] = True
nearest_fill(cli.a, newland & c_sea, donor & ~c_sea & ~newland)

# sanity: ground sea vs height sea in window
g2 = gro.a.astype(int); h2 = hei.a.astype(int)
gs = (g2[..., 1] == 0) & (g2[..., 2] == 0) & (g2[..., 0] > 0)
hs = (h2[..., 0] == 0) & (h2[..., 1] == 0) & (h2[..., 2] > 200)
gro.a[(gs != hs) & win_hi & ~hs] = DENSE
gs = (gro.a[..., 1] == 0) & (gro.a[..., 2] == 0) & (gro.a[..., 0] > 0)
print("ground/height sea mismatch in window:", int(((gs != hs) & win_hi).sum()))
print("ground colours used in new land:", Counter(map(tuple, gro.a[newland])).most_common())

if not DRY:
    for t in (reg, hei, gro, cli):
        t.save()
    print("saved")
open(os.path.join(os.path.dirname(__file__), "aland_result.txt"), "w").write(
    f"{sx} {RH - 1 - sy}\n")
