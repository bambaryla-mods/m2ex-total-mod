"""Stagger the straight region edges along the old map's north (row 86) and east (x 1019.5) borders (2026-11-13).
usage: python stagger_edges.py <base_dir> [--dry] [--preview file.png]

Provinces that end on those lines against Wasteland grow into the Wasteland by a noisy depth (0..12 tiles), measured
as weighted geodesic distance through the Wasteland (impassable ground costs more but is allowed), so the edge
becomes a wandering contour. Region tiles only; terrain is untouched. Ports keep a clear 5x5 apron; regions stay
connected by construction (every grown tile is reached from its own region).
"""
import sys, os, heapq
import numpy as np
from scipy import ndimage

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
NORTH_ROW, EAST_X, BAND = 86, 1019.5, 24


def tga_read(path):
    raw = open(path, "rb").read()
    idlen = raw[0]
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20); off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    return (a.copy() if top else a[::-1].copy()), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header)
    b = a if hdr[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


reg, rh, rt = tga_read(os.path.join(BASE, "map_regions.tga"))
hei = tga_read(os.path.join(BASE, "map_heights.tga"))[0]
gro = tga_read(os.path.join(BASE, "map_ground_types.tga"))[0]
TH, TW = reg.shape[:2]
is_ = lambda a, c: (a == np.array(c, np.uint8)).all(-1)
SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
rng = np.random.default_rng(8686)


def nz(sigma):
    a = ndimage.gaussian_filter(rng.standard_normal((TH, TW)), sigma)
    return a / a.std()


cv = hei[1::2, 1::2][:TH, :TW]
land = ~is_(reg, SEA_R) & ~((cv[..., 0] == 0) & (cv[..., 1] == 0))
cg = gro[1::2, 1::2][:TH, :TW]
imp = np.zeros((TH, TW), bool)
for c in ((196, 128, 128), (98, 65, 65), (0, 64, 0), (64, 64, 64)):
    imp |= is_(cg, c)
waste = is_(reg, WASTE) & land
rows, cols = np.mgrid[0:TH, 0:TW]
# the Wasteland within BAND tiles of a province, in the north (above row 130) and along the old east edge
regt0 = land & ~is_(reg, WASTE) & ~is_(reg, SEA_R)
near_reg = ndimage.distance_transform_edt(~regt0) <= BAND
near_line = (rows < 130) | ((cols > 990) & (cols < 1060) & (rows < 330))
zone = waste & near_reg & near_line
for y, x in zip(*np.where(is_(reg, PORT))):                       # keep port aprons clear
    zone[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = False
regt = land & ~is_(reg, WASTE) & ~is_(reg, SETTLE) & ~is_(reg, PORT)
depth = np.clip(9.0 + 5.5 * nz(8) + 2.0 * nz(2.5), 1, 22)          # how far the edge may move here (tiles)
step = np.where(imp, 1.25, 1.0) * np.exp(0.35 * nz(2.5))
dist = np.full((TH, TW), np.inf); own = np.zeros((TH, TW, 3), np.uint8)
pq = []
src = regt & ndimage.binary_dilation(zone, structure=np.ones((3, 3)))
for y, x in zip(*np.where(src)):
    dist[y, x] = 0.0; own[y, x] = reg[y, x]; heapq.heappush(pq, (0.0, int(y), int(x)))
while pq:
    d, y, x = heapq.heappop(pq)
    if d > dist[y, x]:
        continue
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = (y + a, x + b)
            if (a or b) and 0 <= q[0] < TH and 0 <= q[1] < TW and zone[q]:
                nd = d + (1.414 if a and b else 1.0) * step[q]
                if nd < dist[q] and nd <= depth[q]:
                    dist[q] = nd; own[q] = own[y, x]; heapq.heappush(pq, (nd, *q))
grow = zone & np.isfinite(dist)
reg[grow] = own[grow]

# phase 2: province/province borders along the Ural wall (they hugged its straight foot): redraw them in a band by
# noisy geodesic distance that ignores the mountains, with a random head start per province
BX0, BX1, BY0, BY1 = 1002, 1046, 55, 330
T = lambda p: tuple(int(v) for v in reg[p])
SPECIAL = {SEA_R, PORT, SETTLE, WASTE}
regt = land & ~is_(reg, WASTE) & ~is_(reg, SETTLE) & ~is_(reg, PORT) & ~is_(reg, SEA_R)
elig = regt.copy(); elig[:, :BX0] = False; elig[:, BX1:] = False; elig[:BY0] = False; elig[BY1:] = False
for y, x in zip(*np.where(is_(reg, SETTLE))):
    elig[y - 1:y + 2, x - 1:x + 2] = False
for y, x in zip(*np.where(is_(reg, PORT))):
    elig[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = False
fixed = regt & ~elig
stp2 = np.exp(0.45 * nz(3.0) + 0.85 * nz(10.0))
head = {}
bd = np.full((TH, TW), np.inf); bo = {}
pq = []
for y, x in zip(*np.where(fixed & ndimage.binary_dilation(elig, structure=np.ones((3, 3))))):
    c = T((y, x))
    head.setdefault(c, float(rng.uniform(0, 8)))
    bd[y, x] = head[c]; bo[(y, x)] = c; heapq.heappush(pq, (head[c], int(y), int(x)))
while pq:
    d, y, x = heapq.heappop(pq)
    if d > bd[y, x]:
        continue
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = (y + a, x + b)
            if (a or b) and elig[q]:
                nd = d + (1.414 if a and b else 1.0) * stp2[q]
                if nd < bd[q]:
                    bd[q] = nd; bo[q] = bo[(y, x)]; heapq.heappush(pq, (nd, *q))
n2 = 0
for q, c in bo.items():
    if elig[q] and T(q) != c:
        reg[q] = c; n2 += 1
# pieces cut off from their settlement go to the neighbour they touch most
sett_of = {}
for y, x in zip(*np.where(is_(reg, SETTLE))):
    nb = [T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if T((y + a, x + b)) not in SPECIAL]
    if nb:
        sett_of[max(set(nb), key=nb.count)] = (int(y), int(x))
moved = 0
for _ in range(6):
    mv = 0
    for c in set(bo.values()):
        m = is_(reg, c); sy, sx = sett_of[c]; m[sy, sx] = True
        lb, k = ndimage.label(m, structure=np.ones((3, 3)))
        if k <= 1:
            continue
        ol, kk = ndimage.label(m & (lb != lb[sy, sx]), structure=np.ones((3, 3)))
        for j in range(1, kk + 1):
            pc = ol == j
            ring = ndimage.binary_dilation(pc, structure=np.ones((3, 3))) & ~pc
            nbc = [T(tuple(q)) for q in np.argwhere(ring)]
            nbc = [v for v in nbc if v not in SPECIAL and v != c]
            if nbc:
                reg[pc] = max(set(nbc), key=nbc.count); mv += int(pc.sum())
    moved += mv
    if not mv:
        break
print(f"phase 2: {n2} tiles changed owner in x {BX0}..{BX1 - 1}, rows {BY0}..{BY1 - 1}; re-homed {moved} cut-off tiles")
# straightness report: longest straight run of region/Wasteland boundary on the two lines, before vs after
def runs(r):
    # longest run of columns whose top province tile sits on the same row (north), rows with the same last column (east)
    w = is_(r, WASTE) | is_(r, SEA_R)
    top = np.array([np.argmax(~w[:130, x]) if (~w[:130, x]).any() else -1 for x in range(230, 1020)])
    right = np.array([1060 - np.argmax(~w[y, 990:1060][::-1]) if (~w[y, 990:1060]).any() else -1 for y in range(60, 330)])
    def longest(v):
        best = cur = 1
        for a, b in zip(v[:-1], v[1:]):
            cur = cur + 1 if a == b and a >= 0 else 1; best = max(best, cur)
        return best
    return longest(top), longest(right)


before = runs(tga_read(os.path.join(BASE, "map_regions.tga"))[0])
print(f"grown {int(grow.sum())} Wasteland tiles into {len({tuple(c) for c in own[grow]})} provinces; "
      f"longest straight run north/east: {before} -> {runs(reg)}")
if PREV:
    from PIL import Image
    v = reg.copy(); v[is_(v, WASTE)] = 0; v[is_(v, SEA_R)] = (20, 40, 90)
    v[grow] = (v[grow] * 0.6 + 100).astype(np.uint8)
    Image.fromarray(v[0:320, 150:1224]).save(PREV)
if not DRY:
    tga_write(os.path.join(BASE, "map_regions.tga"), reg, rh, rt)
    print("written")
