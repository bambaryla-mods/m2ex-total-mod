"""Turn the Wasteland of the east strip into provinces (2026-11-13). MAP PART (text side: region_data.py).
usage: python east_regions.py <spec.json> <base_dir> [--dry] [--preview file.png]

1. seeds: the best valid tile within `rad` (default 5) of lon/lat (strip projection); `clear: true` clears a meadow
   in forest/mountains when no valid tile exists.
2. passes: least-cost path between two seeds through impassable ground (prefers low saddles), carved as a 2-tile
   floor (alpine meadow / hills in mountains, sparse forest in forest) with steep shoulders.
3. partition: every Wasteland land tile east of x 995 goes to the seed with the smallest weighted geodesic distance
   (impassable ground costs more, so borders follow ridges; smooth noise makes them wander), up to `reach`
   (default 60); farther tiles stay Wasteland. Regions are connected by construction.
4. ports (`port: true`) with the engine rules of carve_regions.place_port; resource tiles near each settlement.
Writes back into the spec: colour, seed, main_donor (template colour), port_tile, res_tiles, tiles.
"""
import sys, os, re, json, heapq
import numpy as np
from scipy import ndimage

SPEC, BASE = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None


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


names = ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga")
L = {f: tga_read(os.path.join(BASE, f)) for f in names}
reg, hei, gro, cli, fea = (L[f][0] for f in names)
TH, TW = reg.shape[:2]; VH, VW = hei.shape[:2]
SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
NONLAND = {SEA_R, PORT, SETTLE, WASTE}
WILD, SPARSE, DENSE, HILLS, MNT_HI, MNT_LO, IMPASS, SWAMP = (0, 0, 0), (0, 128, 128), (0, 64, 0), (128, 128, 64), (196, 128, 128), (98, 65, 65), (64, 64, 64), (0, 255, 128)
ALPINE = (57, 181, 74)
BADG = {DENSE, MNT_LO, IMPASS, MNT_HI, SWAMP}
IMPG = (DENSE, MNT_LO, IMPASS, MNT_HI)
spec = json.load(open(SPEC, encoding="utf-8"))
E = {e["sett"]: e for e in spec["new"]}
rng = np.random.default_rng(5150)
T = lambda p: tuple(int(v) for v in reg[p])
is_ = lambda a, c: (a == np.array(c, np.uint8)).all(-1)
vsea = (hei[..., 0] == 0) & (hei[..., 1] == 0)
riv = fea.any(-1)
report = []


def cg():
    return gro[1::2, 1::2][:TH, :TW]


def impassable():
    g = cg(); m = np.zeros((TH, TW), bool)
    for c in IMPG:
        m |= is_(g, c)
    return m


land_t = ~is_(reg, SEA_R) & ~vsea[1::2, 1::2][:TH, :TW]
exist = [(int(y), int(x)) for y, x in zip(*np.where(is_(reg, SETTLE)))]
# repartition mode: the provinces of an earlier spec are dissolved back into Wasteland (their settlement 3x3 and port
# 5x5 stay) and take part in the partition again, with their old seed and colour, next to the new seeds
OLD = []
if spec.get("repartition_from"):
    OLD = json.load(open(spec["repartition_from"], encoding="utf-8"))["new"]
    _keep = np.zeros((TH, TW), bool)
    for o in OLD:
        _x, _y = o["seed"]; _keep[_y - 1:_y + 2, _x - 1:_x + 2] = True
        if o.get("port_tile"):
            _px, _py = o["port_tile"]; _keep[_py - 2:_py + 3, _px - 2:_px + 3] = True
    for o in OLD:
        reg[is_(reg, o["colour"]) & ~_keep] = WASTE
    report.append(f"  repartition: dissolved {len(OLD)} provinces of {os.path.basename(spec['repartition_from'])}")
    for o in OLD:
        E.setdefault(o["sett"], o)                                 # passes may lead to an old settlement


# ---------------------------------------------------------------- 1. seeds
def valid(y, x, taken):
    if not all(T((a, b)) == WASTE for a in range(y - 1, y + 2) for b in range(x - 1, x + 2)):
        return False
    if vsea[2 * y - 2:2 * y + 5, 2 * x - 2:2 * x + 5].any() or riv[y - 1:y + 2, x - 1:x + 2].any():
        return False
    if tuple(int(v) for v in gro[2 * y + 1, 2 * x + 1]) in BADG:
        return False
    return all((y - sy) ** 2 + (x - sx) ** 2 >= 64 for sy, sx in taken)


def clear_meadow(y, x, r=5):
    """a clearing (vertex radius r) of grass / sparse trees around tile (x, y)"""
    vy, vx = np.ogrid[0:VH, 0:VW]
    d = np.sqrt((vy - (2 * y + 1)) ** 2 + (vx - (2 * x + 1)) ** 2)
    m = (d <= r + 1.5 * rng.random((VH, VW))) & ~vsea
    bad = np.zeros_like(m)
    for c in BADG:
        bad |= is_(gro, c)
    m &= bad
    core = m & (d <= 3.2)
    gro[m] = SPARSE; gro[core] = WILD
    return int(m.sum())


taken = list(exist)
for e in spec["new"]:
    if "centre" in e:                                              # tile coords given directly (any projection)
        cx, cy = e["centre"][0] + 0.5, e["centre"][1] + 0.5
    else:                                                           # east-strip projection (frame offset FDX)
        cx = 1019.5 + spec.get("frame_dx", 0) + (e["lon"] - 61) * 10; cy = 119 + (58 - e["lat"]) * 14.8
    rad = e.get("rad", 5)
    c = sorted(((x + .5 - cx) ** 2 + (y + .5 - cy) ** 2, y, x) for y in range(int(cy - rad), int(cy + rad) + 1)
               for x in range(int(cx - rad), int(cx + rad) + 1) if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= rad * rad)
    pick = next(((y, x) for _, y, x in c if valid(y, x, taken)), None)
    if pick is None and e.get("clear"):
        for _, y, x in c:
            if all(T((a, b)) == WASTE for a in range(y - 1, y + 2) for b in range(x - 1, x + 2)) and \
                    not vsea[2 * y - 2:2 * y + 5, 2 * x - 2:2 * x + 5].any() and not riv[y - 1:y + 2, x - 1:x + 2].any():
                n = clear_meadow(y, x)
                pick = (y, x); report.append(f"  {e['sett']}: cleared a meadow ({n} vertices)"); break
    if pick is None and e.get("optional"):
        report.append(f"  {e['sett']}: no valid tile - dropped (optional)"); e["_drop"] = True; continue
    assert pick is not None, f"no seed for {e['sett']}"
    e["seed"] = [pick[1], pick[0]]
    taken.append(pick)

spec["new"] = [e for e in spec["new"] if not e.get("_drop")]
E = {e["sett"]: e for e in spec["new"]}
for o in OLD:
    E.setdefault(o["sett"], o)
# ---------------------------------------------------------------- 2. passes
_n = ndimage.gaussian_filter(rng.standard_normal((TH, TW)), 4.0); _n /= _n.std()


def dijkstra_path(src, dst, cost):
    dist = {src: 0.0}; prev = {}; pq = [(0.0, src)]
    while pq:
        dd, p = heapq.heappop(pq)
        if p == dst:
            break
        if dd > dist[p]:
            continue
        y, x = p
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                q = (y + a, x + b)
                if (a or b) and 0 <= q[0] < TH and 0 <= q[1] < TW and np.isfinite(cost[q]):
                    nd = dd + (1.414 if a and b else 1.0) * cost[q]
                    if nd < dist.get(q, 1e18):
                        dist[q] = nd; prev[q] = p; heapq.heappush(pq, (nd, q))
    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    return path[::-1]


def carve_pass(a, b):
    imp = impassable()
    hc = hei[1::2, 1::2, 0][:TH, :TW].astype(float)
    cost = np.where(land_t, np.where(imp, 6.0 + hc / 12.0, 1.0), np.inf)
    sa, sb = E[a]["seed"], E[b]["seed"]
    path = dijkstra_path((sa[1], sa[0]), (sb[1], sb[0]), cost)
    # 4-connected (no diagonal squeezes between two impassable tiles)
    p4 = [path[0]]
    for q in path[1:]:
        y0, x0 = p4[-1]
        if q[0] != y0 and q[1] != x0:
            p4.append((y0, q[1]))
        p4.append(q)
    fl = np.zeros((TH, TW), bool)
    for q in p4:
        fl[q] = True
    fl = ndimage.binary_dilation(fl, structure=np.ones((2, 2), bool)) & land_t
    blocked = fl & imp                                            # only where the way is shut
    blocked = ndimage.binary_dilation(blocked, iterations=1) & fl
    if not blocked.any():
        report.append(f"  pass {a}-{b}: already open"); return
    fv = blocked.repeat(2, 0).repeat(2, 1)
    fv = np.pad(fv, ((0, VH - fv.shape[0]), (0, VW - fv.shape[1])))
    fv = ndimage.binary_dilation(fv, iterations=1) & ~vsea
    forest = is_(gro, DENSE)
    mnt = is_(gro, MNT_HI) | is_(gro, MNT_LO) | is_(gro, IMPASS)
    # heights: the floor follows a smoothed, capped profile; shoulders ramp up to the old heights
    h = hei[..., 0].astype(float)
    cap = ndimage.gaussian_filter(np.where(fv, np.minimum(h, 105.0), 0), 4) / np.maximum(ndimage.gaussian_filter(fv.astype(float), 4), 1e-6)
    hf = np.where(fv, np.minimum(h, cap + 4 * ndimage.gaussian_filter(rng.standard_normal((VH, VW)), 1.5)), h)
    dfl, (iy, ix) = ndimage.distance_transform_edt(~fv, return_indices=True)
    sh = ~fv & (dfl <= 7) & mnt
    s = np.clip(dfl / 7.0, 0, 1); s = s * s * (3 - 2 * s)
    hn = hf[iy, ix]
    hf[sh] = hn[sh] + (np.maximum(h[sh], hn[sh] + 50) - hn[sh]) * s[sh]
    hv = np.clip(np.round(hf), 1, 255).astype(np.uint8)
    for k in range(3):
        hei[..., k] = np.where(vsea, hei[..., k], np.where(fv | sh, hv, hei[..., k]))
    gro[sh & (dfl <= 3)] = MNT_LO
    flm = fv & mnt
    gro[flm] = np.where((ndimage.gaussian_filter(rng.standard_normal((VH, VW)), 1.2) > 0.3)[..., None], np.array(HILLS, np.uint8), np.array(WILD, np.uint8))[flm]
    cli[flm] = ALPINE
    gro[fv & forest] = SPARSE
    gro[fv & is_(gro, MNT_LO)] = HILLS
    report.append(f"  pass {a}-{b}: {len(p4)} tiles long, carved {int(blocked.sum())} shut tiles")


for a, b in spec.get("passes", []):
    carve_pass(a, b)

# ---------------------------------------------------------------- 3. partition
imp = impassable()
cand = is_(reg, WASTE) & land_t
if "cand_boxes" in spec:                                           # [x0, x1, r0, r1] boxes where Wasteland may become provinces
    _cb = np.zeros((TH, TW), bool)
    for x0_, x1_, r0_, r1_ in spec["cand_boxes"]:
        _cb[r0_:r1_, x0_:x1_] = True
    cand &= _cb
else:
    cand[:, :990] = False
lab, _ = ndimage.label(cand, structure=np.ones((3, 3)))
noise = np.exp(0.25 * _n)
step = np.where(imp, 2.2, 1.0) * noise + np.where(riv, 0.6, 0)


def fresh_colours(n):
    used = set(map(tuple, reg.reshape(-1, 3).tolist()))
    out = []; r_ = np.random.default_rng(777)
    while len(out) < n:
        c = tuple(int(v) for v in r_.integers(30, 226, 3))
        if c not in used and all(sum(abs(a - b) for a, b in zip(c, d)) > 30 for d in list(used) + out if d not in NONLAND):
            out.append(c)
    return out


ENT = OLD + spec["new"]
cols = [tuple(o["colour"]) for o in OLD] + fresh_colours(len(spec["new"]))
owner = -np.ones((TH, TW), int); dist = np.full((TH, TW), np.inf)
pq = []
for i, e in enumerate(ENT):
    x, y = e["seed"]
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            owner[y + a, x + b] = i; dist[y + a, x + b] = 0.0; heapq.heappush(pq, (0.0, y + a, x + b))
while pq:
    d, y, x = heapq.heappop(pq)
    if d > dist[y, x]:
        continue
    i = owner[y, x]
    if d > ENT[i].get("reach", spec.get("reach", 60)):
        owner[y, x] = -1; continue
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = (y + a, x + b)
            if (a or b) and 0 <= q[0] < TH and 0 <= q[1] < TW and cand[q]:
                nd = d + (1.414 if a and b else 1.0) * step[q]
                if nd < dist[q]:
                    dist[q] = nd; owner[q] = i; heapq.heappush(pq, (nd, *q))
# small detached crumbs of a region (reach cut-offs) go back to Wasteland
for i, e in enumerate(ENT):
    m = owner == i
    lb, k = ndimage.label(m, structure=np.ones((3, 3)))
    x, y = e["seed"]
    m2 = lb == lb[y, x]
    owner[m & ~m2] = -1
    reg[m2] = cols[i]
    reg[y, x] = SETTLE
    e["colour"] = list(cols[i])

# ---------------------------------------------------------------- 3b. the seam
# the old provinces ended on the old map's straight east edge: redraw every region border in a band around it by
# noisy geodesic distance from the parts of the regions outside the band (settlement 3x3 and port 5x5 stay put)
SEAMS = spec.get("seam_boxes", [[1006, 1038, 0, TH]])             # [x0, x1, r0, r1] bands whose borders are redrawn
regt = np.ones((TH, TW), bool)
for c in NONLAND:
    regt &= ~is_(reg, c)
inb = np.zeros((TH, TW), bool)
for x0_, x1_, r0_, r1_ in SEAMS:
    inb[r0_:r1_, x0_:x1_] = True
elig = regt & inb
fixed = regt & ~elig
for y, x in zip(*np.where(is_(reg, SETTLE))):
    if inb[max(0, y - 2):y + 3, max(0, x - 2):x + 3].any():
        nb = [T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if T((y + a, x + b)) not in NONLAND]
        c = max(set(nb), key=nb.count)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if T((y + a, x + b)) not in NONLAND:
                    reg[y + a, x + b] = c; elig[y + a, x + b] = False; fixed[y + a, x + b] = True
for y, x in zip(*np.where(is_(reg, PORT))):
    if inb[max(0, y - 3):y + 4, max(0, x - 3):x + 4].any():
        nb = {T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)} - NONLAND
        if len(nb) == 1:
            c = nb.pop()
            for a in range(-2, 3):
                for b in range(-2, 3):
                    if elig[y + a, x + b]:
                        reg[y + a, x + b] = c; elig[y + a, x + b] = False; fixed[y + a, x + b] = True
_n2 = ndimage.gaussian_filter(rng.standard_normal((TH, TW)), 3.0); _n2 /= _n2.std()
_n3 = ndimage.gaussian_filter(rng.standard_normal((TH, TW)), 11.0); _n3 /= _n3.std()
stp = np.where(impassable(), 2.2, 1.0) * np.exp(0.45 * _n2 + 0.75 * _n3)
head = {}                                                         # a random head start per province
bd = np.full((TH, TW), np.inf); bown = {}
pq = []
for y, x in zip(*np.where(fixed & ndimage.binary_dilation(elig, structure=np.ones((3, 3))))):
    c = T((y, x))
    if c not in head:
        head[c] = float(rng.uniform(0, 9))
    bd[y, x] = head[c]; bown[(y, x)] = c; heapq.heappush(pq, (head[c], int(y), int(x)))
while pq:
    d, y, x = heapq.heappop(pq)
    if d > bd[y, x]:
        continue
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = (y + a, x + b)
            if (a or b) and elig[q]:
                nd = d + (1.414 if a and b else 1.0) * stp[q]
                if nd < bd[q]:
                    bd[q] = nd; bown[q] = bown[(y, x)]; heapq.heappush(pq, (nd, *q))
nch = 0
for q, c in bown.items():
    if elig[q] and T(q) != c:
        reg[q] = c; nch += 1
report.append(f"  seam bands {SEAMS}: {nch} tiles changed owner")
# pieces cut off from their settlement go to the neighbour they touch most (repeat until stable)
sett_of = {}
for y, x in zip(*np.where(is_(reg, SETTLE))):
    nb = [T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if T((y + a, x + b)) not in NONLAND]
    if nb:
        sett_of[max(set(nb), key=nb.count)] = (int(y), int(x))
touched = {c for c in set(bown.values())}
for _ in range(6):
    moved = 0
    for c in touched:
        m = is_(reg, c)
        sy, sx = sett_of[c]
        m[sy, sx] = True
        lb, k = ndimage.label(m, structure=np.ones((3, 3)))
        if k <= 1:
            continue
        orphan = m & (lb != lb[sy, sx])
        ol, ok_ = ndimage.label(orphan, structure=np.ones((3, 3)))
        for j in range(1, ok_ + 1):
            pc = ol == j
            ring = ndimage.binary_dilation(pc, structure=np.ones((3, 3))) & ~pc
            nbc = [T(tuple(q)) for q in np.argwhere(ring)]
            nbc = [v for v in nbc if v not in NONLAND and v != c]
            if nbc:
                reg[pc] = max(set(nbc), key=nbc.count); moved += int(pc.sum())
    if not moved:
        break
    report.append(f"  seam: re-homed {moved} cut-off tiles")

# ---------------------------------------------------------------- 4. ports + resources
lab_s, _ = ndimage.label(vsea, structure=np.ones((3, 3)))
_sz = np.bincount(lab_s.ravel()); _sz[0] = 0
OPEN = set(np.where(_sz > 20000)[0].tolist())                # seas, not lakes
sea_count = lambda ty, tx: int(vsea[2 * ty:2 * ty + 3, 2 * tx:2 * tx + 3].sum())


def place_port(col, seed, name):
    sx, sy = seed
    best = None
    for ty, tx in [(a, b) for a in range(sy - 10, sy + 11) for b in range(sx - 10, sx + 11)]:
            own_land = T((ty, tx)) == col and not riv[ty, tx] and max(abs(ty - sy), abs(tx - sx)) > 1   # fallback: a coastal tile of ours
            if T((ty, tx)) != SEA_R and not own_land:
                continue
            ring = [T((a, b)) for a in range(ty - 1, ty + 2) for b in range(tx - 1, tx + 2) if (a, b) != (ty, tx)]
            if col not in ring or any(c not in (SEA_R, col) for c in ring):
                continue
            if {T((a, b)) for a in range(ty - 2, ty + 3) for b in range(tx - 2, tx + 3)} - NONLAND != {col}:
                continue
            ss = sea_count(ty, tx)
            if ss > 4 or vsea[2 * ty + 1, 2 * tx + 1]:          # engine: the port tile's centre vertex must be land
                continue
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                py, px = ty + dy, tx + dx
                if T((py, px)) != SEA_R or not np.isin(lab_s[2 * py - 1:2 * py + 4, 2 * px - 1:2 * px + 4], list(OPEN)).any():
                    continue
                carve_ = not (vsea[2 * py + 1, 2 * px + 1] and sea_count(py, px) >= 6)
                key = (own_land, carve_, (tx - sx) ** 2 + (ty - sy) ** 2, ss)
                if best is None or key < best[0]:
                    best = (key, ty, tx, py, px)
    if best is None:
        report.append(f"  !! {name}: no port position"); return None
    (own_land, carve_, d2, ss), ty, tx, py, px = best
    if carve_:
        for vy in range(2 * py, 2 * py + 3):
            for vx in range(2 * px, 2 * px + 3):
                if not (2 * ty <= vy <= 2 * ty + 2 and 2 * tx <= vx <= 2 * tx + 2) and not vsea[vy, vx]:
                    vsea[vy, vx] = True; hei[vy, vx] = (0, 0, 250); gro[vy, vx] = (196, 0, 0); cli[vy, vx] = (0, 0, 252)
    reg[ty, tx] = PORT
    report.append(f"  {name}: port ({tx},{TH - 1 - ty}) {ss}/9 sea, dock ({px},{TH - 1 - py}){' carved' if carve_ else ''}")
    return [tx, ty]


imp = impassable()
for e in spec["new"]:
    col = tuple(e["colour"])
    e["port_tile"] = place_port(col, e["seed"], e["sett"]) if e.get("port") else None
    x, y = e["seed"]
    mine = is_(reg, col) & ~imp & ~riv
    used = [(y, x)]
    e["res_tiles"] = []
    for r_ in e.get("res", []):
        ys, xs = np.where(mine)
        dd = np.sqrt((ys - y) ** 2 + (xs - x) ** 2)
        ok = (dd >= 3) & (dd <= 10) & np.array([all((yy - a) ** 2 + (xx - b) ** 2 >= 9 for a, b in used) for yy, xx in zip(ys, xs)])
        if not ok.any():
            report.append(f"  !! {e['sett']}: no tile for {r_}"); continue
        k = np.where(ok)[0][rng.integers(ok.sum())]
        used.append((ys[k], xs[k]))
        e["res_tiles"].append([r_, int(xs[k]), int(TH - 1 - ys[k])])
    e["tiles"] = int(is_(reg, col).sum())

# template colours (region_data copies the template's descr_regions entry)
tdr = open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1").read()
for e in spec["new"]:
    m = re.search(rf"(?ms)^{e['template']}_Province\s*\n(.*?)(?=^\S)", tdr)
    rgb = next(tuple(map(int, l.split())) for l in m.group(1).splitlines() if re.fullmatch(r"\s*\d+\s+\d+\s+\d+\s*", l))
    e["main_donor"] = list(rgb)

# checks
pas = land_t & ~impassable()
lb, _ = ndimage.label(pas, structure=np.ones((3, 3)))
_rx, _ry = spec.get("ref_tile", [992, 167])                   # a tile of the main landmass (x, row)
main = lb[_ry, _rx]
for e in spec["new"]:
    x, y = e["seed"]
    report.append(f"{e['sett']:10s} ({x},{TH - 1 - y}) {e['tiles']:5d} tiles  reachable={lb[y, x] == main}  res={e['res_tiles']}")
left = int((is_(reg, WASTE) & land_t & cand).sum()) if "cand_boxes" in spec else int((is_(reg, WASTE) & land_t)[:, 1000:].sum())
report.append(f"Wasteland left in the strip: {left} tiles")
print("\n".join(report))
if PREV:
    from PIL import Image
    _px0, _px1, _pr0, _pr1 = spec.get("preview_box", [900, 1224, 100, 662])
    v = reg[_pr0:_pr1, _px0:_px1].copy()
    Image.fromarray(v).resize((v.shape[1] * 3, v.shape[0] * 3), Image.NEAREST).save(PREV)
if not DRY:
    for f, a in zip(names[:4], (reg, hei, gro, cli)):
        tga_write(os.path.join(BASE, f), a, L[f][1], L[f][2])
    json.dump(spec, open(SPEC, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("written")
