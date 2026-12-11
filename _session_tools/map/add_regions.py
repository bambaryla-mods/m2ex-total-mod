"""Add new regions carved out of existing ones (SS6.3, map-scale agnostic). MAP PART ONLY.
usage: python add_regions.py <base_dir> [--dry]

For every entry in NEW: its tiles come from its donor region by a geodesic (8-connected BFS) split inside the donor
between the donor's settlement and the new seed. The settlement pixel goes on the seed; a port is placed if the coast
allows one (engine rules: port block <= 4/9 sea, an ORTHOGONAL region-sea dock whose centre vertex is sea, dock water
connected to the open sea, the port tile touching only its own region's land). Prints a report; --dry writes nothing.
"""
import sys, os
from collections import deque
import numpy as np

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
# ---- TGA io (same as rescale2x.py)
def tga_read(path):
    raw = open(path, "rb").read()
    idlen, cmtype, itype = raw[0], raw[1], raw[2]
    assert cmtype == 0 and itype == 2 and raw[16] == 24, path
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20)
    off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    if not top:
        a = a[::-1]
    return a.copy(), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header)
    h, w = a.shape[:2]
    hdr[12], hdr[13], hdr[14], hdr[15] = w & 255, w >> 8, h & 255, h >> 8
    top = bool(hdr[17] & 0x20)
    b = a if top else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


SEA_R, PORT, SETTLE = (41, 140, 233), (255, 255, 255), (0, 0, 0)
NEW = [
    # name, colour, donor colour, seed tile (x, row), want port
    ("Sligo_Province", (150, 60, 110), (139, 74, 103), (42, 101), True),
    ("Carrickfergus_Province", (40, 200, 90), (10, 232, 10), (70, 94), True),
]

reg, rh, rt = tga_read(os.path.join(BASE, "map_regions.tga"))
hei, hh, ht = tga_read(os.path.join(BASE, "map_heights.tga"))
gro, gh, gt = tga_read(os.path.join(BASE, "map_ground_types.tga"))
cli, ch, ct = tga_read(os.path.join(BASE, "map_climates.tga"))
H, W = reg.shape[:2]
used = set(map(tuple, reg.reshape(-1, 3)))
hi = hei.astype(int)
nsea = (hi[..., 0] == 0) & (hi[..., 1] == 0) & (hi[..., 2] > 0)


def tiles_of(c):
    return set(zip(*np.where((reg == c).all(-1))))


def settlement_of(c):
    for y, x in zip(*np.where((reg == SETTLE).all(-1))):
        nb = [tuple(reg[yy, xx]) for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2)]
        if nb.count(c) >= 5:
            return (int(y), int(x))
    raise SystemExit(f"no settlement for {c}")


def sea_count(ty, tx):
    return int(nsea[2 * ty:2 * ty + 3, 2 * tx:2 * tx + 3].sum())


def main_sea_label():
    from scipy import ndimage
    lab, n = ndimage.label(nsea, structure=np.ones((3, 3)))
    sizes = np.bincount(lab.ravel()); sizes[0] = 0
    return lab, int(sizes.argmax())


# ---- balanced geodesic split of the donors' union among old + new settlements (Dijkstra, 8-conn, diag = 1.414)
import heapq
donors = []
for _, _, d, _, _ in NEW:
    if d not in donors:
        donors.append(d)
U = set().union(*(tiles_of(d) for d in donors))
seeds = [(d, settlement_of(d)) for d in donors] + [(c, (sy, sx)) for _, c, d, (sx, sy), _ in NEW]
for _, c, d, (sx, sy), _ in NEW:
    assert c not in used, ("colour already used", c)
    assert (sy, sx) in U, ("seed not in donors", c)


# step cost per tile: smooth noise (wandering borders) + rivers are expensive to cross (borders follow them)
from scipy import ndimage
_rng = np.random.default_rng(1100)
_noise = ndimage.gaussian_filter(_rng.random((H, W)), 3.0)
_noise = (_noise - _noise.min()) / (np.ptp(_noise) + 1e-9)
_fea = tga_read(os.path.join(BASE, "map_features.tga"))[0]
COST = 1.0 + 5.0 * _noise + 30.0 * _fea.any(-1)


def geo(src):
    dist = {src: 0.0}; pq = [(0.0, src)]
    while pq:
        dd, (y, x) = heapq.heappop(pq)
        if dd > dist[(y, x)]:
            continue
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                p = (y + dy, x + dx)
                if (dy or dx) and (p in U or tuple(reg[p]) == SETTLE and p in [s for _, s in seeds]):
                    nd = dd + (1.414 if dy and dx else 1.0) * COST[p]
                    if nd < dist.get(p, 1e9):
                        dist[p] = nd; heapq.heappush(pq, (nd, p))
    return dist


D = [geo(s) for _, s in seeds]
tiles = sorted(U)
target = len(tiles) / len(seeds)
off = [0.0] * len(seeds)
for it in range(400):
    assign = {}
    sizes = [0] * len(seeds)
    for p in tiles:
        k = min(range(len(seeds)), key=lambda i: D[i].get(p, 1e9) + off[i])
        assign[p] = k; sizes[k] += 1
    if max(abs(s - target) for s in sizes) < 0.06 * target:
        break
    for i in range(len(seeds)):
        off[i] += 0.5 * (sizes[i] - target) / target * 3
# keep each piece connected to its seed; strays go to the neighbour they touch most
for _ in range(5):
    for i, (c, s) in enumerate(seeds):
        mine = {p for p, k in assign.items() if k == i}
        seen = {(s[0] + dy, s[1] + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)} & mine
        seen |= {s} & mine
        q = deque(seen)
        while q:
            y, x = q.popleft()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    pp = (y + dy, x + dx)
                    if pp in mine and pp not in seen:
                        seen.add(pp); q.append(pp)
        for pp in mine - seen:
            nb = [assign[(pp[0] + dy, pp[1] + dx)] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                  if (pp[0] + dy, pp[1] + dx) in assign and assign[(pp[0] + dy, pp[1] + dx)] != i]
            if nb:
                assign[pp] = max(set(nb), key=nb.count)
for p, k in assign.items():
    reg[p] = seeds[k][0]
report = []
sizes = [sum(1 for k in assign.values() if k == i) for i in range(len(seeds))]
report.append("split: " + ", ".join(f"{c}={n}" for (c, _), n in zip(seeds, sizes)) + f" (iterations {it + 1})")
for name, col, donor, (sx, sy), want_port in NEW:
    reg[sy, sx] = SETTLE
    used.add(col)
    report.append(f"{name}: settlement at game ({sx},{H-1-sy})")

    # donor's own port must still touch donor land only
    for y, x in zip(*np.where((reg == PORT).all(-1))):
        nb = {tuple(reg[yy, xx]) for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2)}
        if donor in nb and col in nb:
            report.append(f"  !! donor port at ({x},{H-1-y}) now also touches {name}")

    if not want_port:
        continue
    lab, main = main_sea_label()
    best = None
    for ty in range(sy - 7, sy + 8):
        for tx in range(sx - 7, sx + 8):
            if tuple(reg[ty, tx]) != SEA_R:
                continue
            ring = [tuple(reg[yy, xx]) for yy in range(ty - 1, ty + 2) for xx in range(tx - 1, tx + 2) if (yy, xx) != (ty, tx)]
            if col not in ring or any(c not in (SEA_R, col) for c in ring):
                continue
            self_sea = sea_count(ty, tx)
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                py, px = ty + dy, tx + dx
                if tuple(reg[py, px]) != SEA_R:
                    continue
                cy, cx = 2 * py + 1, 2 * px + 1
                carve = not (nsea[cy, cx] and sea_count(py, px) >= 6)
                # dock water must reach the open sea: its block (after any carve) touches the main sea body
                blk = lab[2 * py - 1:2 * py + 4, 2 * px - 1:2 * px + 4]
                if not (blk == main).any():
                    continue
                d = (tx - sx) ** 2 + (ty - sy) ** 2
                key = (self_sea > 4, carve, d, self_sea)
                if best is None or key < best[0]:
                    best = (key, ty, tx, py, px)
    if best is None:
        report.append(f"  {name}: no valid port position - landlocked"); continue
    (bad_self, carve, d, self_sea), ty, tx, py, px = best
    if bad_self:
        report.append(f"  {name}: best port has {self_sea}/9 sea - skipped"); continue
    if carve:
        donor_sea = None
        for vy in range(2 * py, 2 * py + 3):
            for vx in range(2 * px, 2 * px + 3):
                if 2 * ty <= vy <= 2 * ty + 2 and 2 * tx <= vx <= 2 * tx + 2:
                    continue
                if not nsea[vy, vx]:
                    nsea[vy, vx] = True
                    hei[vy, vx] = (0, 0, 250)
                    gro[vy, vx] = (196, 0, 0)
                    cli[vy, vx] = (0, 0, 252)
    reg[ty, tx] = PORT
    report.append(f"  {name}: port at game ({tx},{H-1-ty}), {self_sea}/9 sea, dock ({px},{H-1-py}){' carved' if carve else ''}, dist {d ** 0.5:.1f}")

# every port must touch exactly one land region
for y, x in zip(*np.where((reg == PORT).all(-1))):
    nb = {tuple(reg[yy, xx]) for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2)} - {SEA_R, PORT, SETTLE}
    if len(nb) != 1:
        report.append(f"  !! port at game ({x},{H-1-y}) touches {len(nb)} land regions: {nb}")
print("\n".join(report))
if os.environ.get("ADDREG_PREVIEW"):
    np.save(os.path.join(os.environ["ADDREG_PREVIEW"], "add_regions_preview.npy"), reg)
if not DRY:
    tga_write(os.path.join(BASE, "map_regions.tga"), reg, rh, rt)
    tga_write(os.path.join(BASE, "map_heights.tga"), hei, hh, ht)
    tga_write(os.path.join(BASE, "map_ground_types.tga"), gro, gh, gt)
    tga_write(os.path.join(BASE, "map_climates.tga"), cli, ch, ct)
    print("written")
