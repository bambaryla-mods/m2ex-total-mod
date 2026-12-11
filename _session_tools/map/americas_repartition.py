"""Denser Americas, map part (2026-11-15): new settlements are seeded and ALL Americas provinces are redrawn at once.
usage: python americas_repartition.py <spec.json> <base_dir> [--dry] [--preview dir]
(text side afterwards: region_data.py <spec.json>)

Groups: North America = the NA provinces of americas_spec.py; South America = its SA + Caribbean (Taino) provinces.
Old-world and south-India provinces are never touched; the group outlines stay as they are.
1. seeds: for each spec entry the valid tile nearest its `centre` within `rad` (3x3 of one Americas province, no sea
   in the hi-res block, no river, passable ground, no character/resource on it, >= 7 tiles from any settlement).
2. partition: every tile of the group goes to the settlement with the smallest weighted geodesic distance + offset
   (step cost = smooth noise, x30 on rivers, x8 on impassable ground: borders wander and follow rivers and ridges;
   offsets are tuned so each province is near 0.35 x group mean + 0.65 x its natural size). Each settlement's 3x3
   and the 5x5 apron of every existing port stay with their owner; a harbour cut off from its owner is joined back.
3. ports for entries with `port: true`: the engine rules of carve_regions.place_port (+ centre vertex on land),
   searched along the province's own coast up to 14 tiles from the settlement.
Writes back into the spec: colour, seed, main_donor (the province the seed sat in = descr_regions template),
port_tile, tiles.
"""
import sys, os, re, json
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse import csgraph

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from worldlib import tga_read, tga_write

SPEC, BASE = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
NONLAND = {SEA_R, PORT, SETTLE, WASTE}
IMPG = {(0, 64, 0), (98, 65, 65), (64, 64, 64), (196, 128, 128)}
BADG = IMPG | {(0, 255, 128)}

FILES = ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga")
L = {f: tga_read(os.path.join(BASE, f)) for f in FILES}
reg, hei, gro, cli, fea = (L[f][0] for f in FILES)
TH, TW = reg.shape[:2]
T = lambda y, x: (int(reg[y, x, 0]), int(reg[y, x, 1]), int(reg[y, x, 2]))
nsea = (hei[..., 0] == 0) & (hei[..., 1] == 0)
riv = fea.any(-1)
cgro = gro[1::2, 1::2][:TH, :TW]
imp_t = np.zeros((TH, TW), bool)
for c in IMPG:
    imp_t |= (cgro == np.array(c, np.uint8)).all(-1)
report = []

# ---- province colours per group
MOD = os.path.dirname(os.path.dirname(HERE))
rt = open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1").read()
pcol, psett = {}, {}
for m in re.finditer(r"(?ms)^(\S+)\s*\n(.*?)(?=^\S|\Z)", rt):
    ls = [l.strip() for l in m.group(2).splitlines() if l.strip()]
    if ls and ls[0].startswith("legion"):
        ls = ls[1:]
    if len(ls) > 3 and re.fullmatch(r"\d+ \d+ \d+", ls[3]):
        pcol[m.group(1)] = tuple(map(int, ls[3].split())); psett[m.group(1)] = ls[0]
src = open(os.path.join(HERE, "americas_spec.py"), encoding="utf-8").read()
ns = {}
exec(src.split("POP = ")[0], ns)
key = lambda n: n.replace(" ", "_").replace("-", "_") + "_Province"
GROUPS = {"NA": [key(e[0]) for e in ns["NA"]], "SA": [key(e[0]) for e in ns["SA"]] + [key(e[0]) for e in ns["CARIB"]]}
GROUPS = {g: [pcol[p] for p in v if p in pcol] for g, v in GROUPS.items()}
spec = json.load(open(SPEC, encoding="utf-8"))
for e in spec["new"]:
    e["group"] = "NA" if e.get("part") == "NA" else "SA"

# ---- characters and resources (no seed on them)
strat = open(os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1").read()
busy = set()
for x, y in re.findall(r"(?m)^\s*(?:character|resource)\b[^\n]*?(\d+),\s*y?\s*(\d+)\s*$", strat):
    busy.add((TH - 1 - int(y), int(x)))
for x, y in re.findall(r"(?m)^character[^\n]*\bx\s+(\d+),\s*y\s+(\d+)", strat):
    busy.add((TH - 1 - int(y), int(x)))


def settlements():
    out = {}
    for y, x in zip(*np.where((reg == 0).all(-1))):
        nb = [T(a, b) for a in range(y - 1, y + 2) for b in range(x - 1, x + 2)]
        nb = [c for c in nb if c not in NONLAND]
        if nb:
            out[max(set(nb), key=nb.count)] = (int(y), int(x))
    return out


def valid_seed(y, x, cols, S):
    c = T(y, x)
    if c not in cols or any(T(a, b) != c for a in range(y - 1, y + 2) for b in range(x - 1, x + 2)):
        return False
    if nsea[2 * y:2 * y + 3, 2 * x:2 * x + 3].any() or riv[y - 1:y + 2, x - 1:x + 2].any():
        return False
    if tuple(int(v) for v in gro[2 * y + 1, 2 * x + 1]) in BADG or (y, x) in busy:
        return False
    return all((y - sy) ** 2 + (x - sx) ** 2 >= 49 for sy, sx in S)


def fresh_colour(i, used):
    rng = np.random.default_rng(7770 + i)
    while True:
        c = tuple(int(v) for v in rng.integers(30, 226, 3))
        if c not in used and all(sum(abs(a - b) for a, b in zip(c, d)) > 30 for d in used if d not in NONLAND):
            return c


# ---- 1. seeds
used = set(map(tuple, reg.reshape(-1, 3).tolist())) | set(pcol.values())
S_all = list(settlements().values())
for i, e in enumerate(spec["new"]):
    cols = set(GROUPS[e["group"]])
    cx, cy = e["centre"]; rad = e.get("rad", 5)
    pick = None
    for r_ in (rad, 10):   # widen once when the spot itself is blocked (coast, forest, a river)
        cands = sorted(((x - cx) ** 2 + (y - cy) ** 2, y, x) for y in range(int(cy - r_), int(cy + r_) + 1)
                       for x in range(int(cx - r_), int(cx + r_) + 1) if (x - cx) ** 2 + (y - cy) ** 2 <= r_ * r_)
        pick = next(((y, x) for _, y, x in cands if 0 < y < TH - 1 and 0 < x < TW - 1 and valid_seed(y, x, cols, S_all)), None)
        if pick:
            break
    if pick is None:
        report.append(f"  !! {e['sett']}: no valid seed within {rad} of {e['centre']}"); e["skip"] = True; continue
    y, x = pick
    e["main_donor"] = list(T(y, x))
    e["colour"] = list(fresh_colour(i, used)); used.add(tuple(e["colour"]))
    e["seed"] = [x, y]
    S_all.append((y, x))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            reg[y + a, x + b] = e["colour"]
    reg[y, x] = SETTLE
spec["new"] = [e for e in spec["new"] if not e.get("skip")]

# ---- 2. partition per group
_n = ndimage.gaussian_filter(np.random.default_rng(1515).random((TH, TW)), 3.0)
COST = 1.0 + 5.0 * (_n - _n.min()) / np.ptp(_n) + 30.0 * riv + 8.0 * imp_t
S = settlements()
for g, gcols in GROUPS.items():
    cols = list(gcols) + [tuple(e["colour"]) for e in spec["new"] if e["group"] == g]
    cidx = {c: i for i, c in enumerate(cols)}
    lab = np.full((TH, TW), -1, np.int32)
    for c, i in cidx.items():
        lab[(reg == np.array(c, np.uint8)).all(-1)] = i
    U = lab >= 0
    # settlement + port pixels of the group are part of the graph too (as sources)
    sett_xy = {c: S[c] for c in cols if c in S}
    for c, (y, x) in sett_xy.items():
        U[y, x] = True
    ports = [(int(y), int(x)) for y, x in zip(*np.where((reg == 255).all(-1)))]
    port_owner = {}
    for y, x in ports:
        own = {T(y + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & set(cols)
        if len(own) == 1:
            port_owner[(y, x)] = own.pop()
    ids = -np.ones((TH, TW), np.int64)
    yy, xx = np.where(U); N = len(yy); ids[yy, xx] = np.arange(N)
    rows, colsj, w = [], [], []
    for dy, dx, st in ((0, 1, 1.0), (1, 0, 1.0), (1, 1, 1.414), (1, -1, 1.414)):
        y2, x2 = yy + dy, xx + dx
        ok = (y2 < TH) & (x2 >= 0) & (x2 < TW)
        ok[ok] &= U[y2[ok], x2[ok]]
        a, b = ids[yy[ok], xx[ok]], ids[y2[ok], x2[ok]]
        ww = st * 0.5 * (COST[yy[ok], xx[ok]] + COST[y2[ok], x2[ok]])
        rows += [a, b]; colsj += [b, a]; w += [ww, ww]
    # one virtual node per province: joined (cost ~0) to its settlement and to its ports' aprons
    K = len(cols)
    fixed = {}
    for c, (y, x) in sett_xy.items():
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if U[y + a, x + b]:
                    fixed[(y + a, x + b)] = cidx[c]
    for (py, px), c in port_owner.items():
        for a in range(-2, 3):
            for b in range(-2, 3):
                if 0 <= py + a < TH and 0 <= px + b < TW and U[py + a, px + b] and (py + a, px + b) not in fixed:
                    fixed[(py + a, px + b)] = cidx[c]
    vr, vc = [], []
    for (y, x), i in fixed.items():
        vr.append(N + i); vc.append(ids[y, x])
    rows.append(np.array(vr)); colsj.append(np.array(vc)); w.append(np.full(len(vr), 1e-6))
    G = sparse.csr_matrix((np.concatenate(w), (np.concatenate(rows), np.concatenate(colsj))), shape=(N + K, N + K))
    D = csgraph.dijkstra(G, directed=True, indices=np.arange(N, N + K), limit=2500.0)[:, :N].astype(np.float32)
    natural = np.bincount(D.argmin(0), minlength=K).astype(float)
    target = 0.35 * natural.mean() + 0.65 * natural
    off = np.zeros(K, np.float32)
    for it in range(80):
        a = (D + off[:, None]).argmin(0)
        size = np.bincount(a, minlength=K)
        err = np.abs(size - target) / target
        if err.max() < 0.08:
            break
        off += (np.clip((size - target) / target, -1, 1) * 6.0).astype(np.float32)
    reach = np.isfinite((D + off[:, None]).min(0))
    newlab = lab.copy()
    newlab[yy[reach], xx[reach]] = a[reach]
    for (y, x), i in fixed.items():
        newlab[y, x] = i
    # connectivity: a piece cut off from its settlement goes to the neighbour it touches most; a cut-off harbour apron
    # is joined back along the cheapest path through the province's own natural cell
    for c, i in cidx.items():
        if c not in sett_xy:
            continue
        m = newlab == i
        lb, k = ndimage.label(m, structure=np.ones((3, 3)))
        if k <= 1:
            continue
        sy, sx = sett_xy[c]
        main = lb[sy, sx] if lb[sy, sx] else lb[sy + 1, sx]
        for j in range(1, k + 1):
            if j == main:
                continue
            pc = lb == j
            if any(pc[py, px] or pc[max(0, py - 1):py + 2, max(0, px - 1):px + 2].any() for (py, px), cc in port_owner.items() if cc == c):
                # harbour piece: straight walk towards the settlement, painting own colour
                py, px = np.argwhere(pc)[0]
                while not (lb[py, px] == main):
                    py += int(np.sign(sy - py)); px += int(np.sign(sx - px))
                    if U[py, px] and (py, px) not in fixed:
                        newlab[py, px] = i
                    if (py, px) == (sy, sx):
                        break
                continue
            ring = ndimage.binary_dilation(pc, structure=np.ones((3, 3))) & ~pc & (newlab >= 0) & (newlab != i)
            nb = newlab[ring]
            if len(nb):
                newlab[pc] = np.bincount(nb).argmax()
    sizes = np.bincount(newlab[newlab >= 0], minlength=K)
    for c, i in cidx.items():
        m = (newlab == i) & ~(reg == 0).all(-1) & ~(reg == 255).all(-1)
        reg[m] = c
    report.append(f"{g}: {K} provinces over {N} tiles, offsets {it + 1} iterations, sizes {sizes.min()}..{sizes.max()} (median {int(np.median(sizes))})")


# ---- 3. ports
lab_sea, _ = ndimage.label(nsea, structure=np.ones((3, 3)))
szs = np.bincount(lab_sea.ravel()); szs[0] = 0; OPEN = set(np.where(szs > 20000)[0].tolist())   # open seas, not lakes


def sea_count(ty, tx):
    return int(nsea[2 * ty:2 * ty + 3, 2 * tx:2 * tx + 3].sum())


def place_port(col, seed, name, R=14):
    sx, sy = seed
    allports = [(int(y), int(x)) for y, x in zip(*np.where((reg == 255).all(-1)))]
    best = None
    for ty in range(max(2, sy - R), min(TH - 2, sy + R + 1)):
        for tx in range(max(2, sx - R), min(TW - 2, sx + R + 1)):
            # a sea tile, or else (east_regions fallback) a coastal land tile of our own with a dock carved beside it
            own_land = T(ty, tx) == col and not riv[ty, tx] and max(abs(ty - sy), abs(tx - sx)) > 1
            if T(ty, tx) != SEA_R and not own_land:
                continue
            ring = [T(a, b) for a in range(ty - 1, ty + 2) for b in range(tx - 1, tx + 2) if (a, b) != (ty, tx)]
            if col not in ring or any(c not in (SEA_R, col) for c in ring):
                continue
            if {T(a, b) for a in range(ty - 2, ty + 3) for b in range(tx - 2, tx + 3)} - NONLAND != {col}:
                continue
            if any(abs(py - ty) <= 2 and abs(px - tx) <= 2 for py, px in allports):
                continue
            ss = sea_count(ty, tx)
            if ss > 4 or nsea[2 * ty + 1, 2 * tx + 1]:
                continue
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                py, px = ty + dy, tx + dx
                if T(py, px) != SEA_R:
                    continue
                if not np.isin(lab_sea[2 * py - 1:2 * py + 4, 2 * px - 1:2 * px + 4], list(OPEN)).any():
                    continue
                carve_ = not (nsea[2 * py + 1, 2 * px + 1] and sea_count(py, px) >= 6)
                k = (own_land, carve_, (tx - sx) ** 2 + (ty - sy) ** 2, ss)
                if best is None or k < best[0]:
                    best = (k, ty, tx, py, px)
    if best is None:
        report.append(f"  {name}: no port (no usable coast of its own within {R} tiles)"); return None
    (own_land, carve_, d2, ss), ty, tx, py, px = best
    if carve_:
        for vy in range(2 * py, 2 * py + 3):
            for vx in range(2 * px, 2 * px + 3):
                if not (2 * ty <= vy <= 2 * ty + 2 and 2 * tx <= vx <= 2 * tx + 2) and not nsea[vy, vx]:
                    nsea[vy, vx] = True; hei[vy, vx] = (0, 0, 250); gro[vy, vx] = (196, 0, 0); cli[vy, vx] = (0, 0, 252)
    reg[ty, tx] = PORT
    report.append(f"  {name}: port game ({tx},{TH - 1 - ty}) {ss}/9 sea, dist {d2 ** .5:.1f}{' (dock carved)' if carve_ else ''}")
    return [tx, ty]


for e in spec["new"]:
    e["port_tile"] = place_port(tuple(e["colour"]), e["seed"], e["sett"]) if e.get("port") else None
    e["tiles"] = int((reg == np.array(e["colour"], np.uint8)).all(-1).sum())

# ---- checks: ports touch one land region; provinces in one piece (group provinces only)
allcols = set(GROUPS["NA"]) | set(GROUPS["SA"]) | {tuple(e["colour"]) for e in spec["new"]}
for y, x in zip(*np.where((reg == 255).all(-1))):
    nb = {T(a, b) for a in range(y - 2, y + 3) for b in range(x - 2, x + 3)} - NONLAND
    if nb & allcols and len(nb) != 1:
        report.append(f"  !! port game ({x},{TH - 1 - y}) has {len(nb)} regions within 2 tiles")
S = settlements()
for c in allcols:
    m = (reg == np.array(c, np.uint8)).all(-1)
    if c in S:
        sy, sx = S[c]; m[sy, sx] = True
    k = ndimage.label(m, structure=np.ones((3, 3)))[1]
    if k > 1:
        report.append(f"  note: {psett.get(next((p for p, cc in pcol.items() if cc == c), ''), c)} in {k} pieces")
print("\n".join(report))
if PREV:
    np.save(os.path.join(PREV, "repartition_preview.npy"), reg)
if not DRY:
    for f, a in zip(FILES[:4], (reg, hei, gro, cli)):
        tga_write(os.path.join(BASE, f), a, L[f][1], L[f][2])
    json.dump(spec, open(SPEC, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("written")
