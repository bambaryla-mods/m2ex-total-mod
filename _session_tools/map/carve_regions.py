"""Carve new regions into the map, leaving every other border alone (SS6.3, map-scale agnostic). MAP PART.
usage: python carve_regions.py <spec.json> <base_dir> [--dry] [--preview <dir>]

spec.json: {"new": [ {sett, prov, centre: [x, row], rad, kind, port: bool}, ... ],
            "move": [ {sett: existing settlement, centre, rad, port, replace: {sett, prov, kind}} ] }
- new: the seed is the best valid tile within `rad` of `centre`; the region grows over the regions found inside the
  circle (donors), tile by tile, where its geodesic distance (+ an offset) beats the donor settlement's own, until it
  reaches ~85% of the donors' mean size. Donor leftovers cut off from their settlement go to a neighbour.
- move: the existing region's old tiles become the `replace` region (same settlement pixel), and the existing
  colour is carved anew at `centre` like a new region.
Writes back into spec.json the chosen colours, seeds, ports, main donor (template) and sizes.
"""
import sys, os, json, heapq
from collections import deque
import numpy as np
from scipy import ndimage

SPEC, BASE = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None


def tga_read(path):
    raw = open(path, "rb").read()
    idlen = raw[0]
    assert raw[1] == 0 and raw[2] == 2 and raw[16] == 24, path
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20); off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    return (a.copy() if top else a[::-1].copy()), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header); h, w = a.shape[:2]
    hdr[12], hdr[13], hdr[14], hdr[15] = w & 255, w >> 8, h & 255, h >> 8
    b = a if hdr[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
BADG = {(0, 64, 0), (98, 65, 65), (64, 64, 64), (196, 128, 128), (0, 255, 128)}
spec = json.load(open(SPEC, encoding="utf-8"))
reg, rh, rt = tga_read(os.path.join(BASE, "map_regions.tga"))
hei, hh, ht = tga_read(os.path.join(BASE, "map_heights.tga"))
gro, gh, gt = tga_read(os.path.join(BASE, "map_ground_types.tga"))
cli, ch, ct = tga_read(os.path.join(BASE, "map_climates.tga"))
fea = tga_read(os.path.join(BASE, "map_features.tga"))[0]
H, W = reg.shape[:2]
hi = hei.astype(int)
nsea = (hi[..., 0] == 0) & (hi[..., 1] == 0) & (hi[..., 2] > 0)
_n = ndimage.gaussian_filter(np.random.default_rng(1100).random((H, W)), 3.0)
COST = 1.0 + 5.0 * (_n - _n.min()) / np.ptp(_n) + 30.0 * fea.any(-1)
NONLAND = {SEA_R, PORT, SETTLE, WASTE}
T = lambda p: tuple(int(v) for v in reg[p])


def used_colours():
    return set(map(tuple, reg.reshape(-1, 3).tolist()))


def fresh_colour(i):
    rng = np.random.default_rng(4242 + i)
    u = used_colours()
    while True:
        c = tuple(int(v) for v in rng.integers(30, 226, 3))
        if c not in u and all(sum(abs(a - b) for a, b in zip(c, d)) > 30 for d in u if d not in NONLAND):
            return c


def settlements():
    out = {}
    for y, x in zip(*np.where((reg == SETTLE).all(-1))):
        nb = [T((a, b)) for a in range(y - 1, y + 2) for b in range(x - 1, x + 2) if T((a, b)) not in NONLAND]
        if nb:
            out[max(set(nb), key=nb.count)] = (int(y), int(x))
    return out


def sea_count(ty, tx):
    return int(nsea[2 * ty:2 * ty + 3, 2 * tx:2 * tx + 3].sum())


def valid_seed(y, x, S):
    c = T((y, x))
    if c in NONLAND:
        return False
    if any(T((a, b)) != c for a in range(y - 1, y + 2) for b in range(x - 1, x + 2)):
        return False
    if nsea[2 * y:2 * y + 3, 2 * x:2 * x + 3].any() or fea[y - 1:y + 2, x - 1:x + 2].any():
        return False
    if tuple(int(v) for v in gro[2 * y + 1, 2 * x + 1]) in BADG:
        return False
    return all((y - sy) ** 2 + (x - sx) ** 2 >= 49 for sy, sx in S.values())


def dijkstra(src, allowed):
    dist = {src: 0.0}; pq = [(0.0, src)]
    while pq:
        dd, (y, x) = heapq.heappop(pq)
        if dd > dist[(y, x)]:
            continue
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                p = (y + dy, x + dx)
                if (dy or dx) and p in allowed:
                    nd = dd + (1.414 if dy and dx else 1.0) * COST[p]
                    if nd < dist.get(p, 1e18):
                        dist[p] = nd; heapq.heappush(pq, (nd, p))
    return dist


def tiles_of(c):
    return set(map(tuple, np.argwhere((reg == c).all(-1)).tolist()))


def component(tiles, start_set):
    seen = set(start_set) & tiles; q = deque(seen)
    while q:
        y, x = q.popleft()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                p = (y + dy, x + dx)
                if p in tiles and p not in seen:
                    seen.add(p); q.append(p)
    return seen


def pick_seed(centre, rad, extra=()):
    S = settlements()
    for k, s in enumerate(extra):
        S[("pending", k)] = s
    cx, cy = centre
    cands = sorted(((x + .5 - cx) ** 2 + (y + .5 - cy) ** 2, y, x)
                   for y in range(int(cy - rad), int(cy + rad) + 1) for x in range(int(cx - rad), int(cx + rad) + 1)
                   if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= rad * rad and valid_seed(y, x, S))
    return (cands[0][1], cands[0][2]) if cands else None


def protected_corridors(donors, dt, S):
    """Tiles a donor must keep so its settlement still reaches its port: the 3-wide shortest land path from the
    settlement to the land next to the port, plus every land tile touching the port."""
    keep = set()
    for d in donors:
        ports = [(int(y), int(x)) for y, x in zip(*np.where((reg == PORT).all(-1)))
                 if any(T((y + a, x + b)) == d for a in (-1, 0, 1) for b in (-1, 0, 1))]
        if not ports:
            continue
        own = dt[d] | {S[d]}
        for py, px in ports:
            # the engine looks 2 tiles around a port to find its region, so keep a 5x5 apron with the donor
            shore = {(py + a, px + b) for a in range(-2, 3) for b in range(-2, 3)} & dt[d]
            keep |= shore
            dist = dijkstra(S[d], own)
            prev = {}
            # walk back greedily from the nearest shore tile along decreasing distance
            cur = min(shore, key=lambda q: dist.get(q, 1e18), default=None)
            while cur is not None and cur != S[d]:
                keep |= {(cur[0] + a, cur[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & dt[d]
                nbs = [(cur[0] + a, cur[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b)]
                nxt = min((q for q in nbs if q in dist), key=lambda q: dist[q], default=None)
                if nxt is None or dist[nxt] >= dist.get(cur, 1e18):
                    break
                cur = nxt
    return keep


def carve(col, centre, rad, report, name, seed=None, rivals=(), protect=True, share=1.0, allow=()):
    S = settlements()
    cx, cy = centre
    if seed is None:
        seed = pick_seed(centre, rad)
    if seed is None:
        report.append(f"  !! {name}: no valid seed tile in the circle"); return None
    sy, sx = seed
    donors = {T((y, x)) for y in range(int(cy - rad), int(cy + rad) + 1) for x in range(int(cx - rad), int(cx + rad) + 1)
              if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= rad * rad and T((y, x)) not in NONLAND}
    donors.add(T((sy, sx)))
    donors = {d for d in donors if d in S and (d not in FRESH or d in allow)}   # allow: a short move may take back its own old tiles
    if not donors:
        report.append(f"  !! {name}: no donor region (seed tile colour {T((sy, sx))})"); return None
    dt = {d: tiles_of(d) for d in donors}
    near = lambda d: {(S[d][0] + a, S[d][1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)}
    main_piece = {d: component(dt[d], near(d)) for d in donors}   # islands etc. that were apart before stay apart
    U = set().union(*dt.values())
    d2 = lambda p, s: (p[0] - s[0]) ** 2 + (p[1] - s[1]) ** 2
    U = {p for p in U if all(d2(p, (sy, sx)) <= d2(p, r_) for r_ in rivals)}   # stay on this side of other new seeds
    dnew = dijkstra((sy, sx), U)
    down = {}
    for d in donors:
        dy_, dx_ = S[d]
        own = dt[d] | {(dy_, dx_)}
        dd = dijkstra((dy_, dx_), own)
        for p in dt[d]:
            down[p] = dd.get(p, 1e9)
    sizes0 = [len(v) for v in dt.values()]
    target = share * min(0.85 * np.mean(sizes0), sum(sizes0) / (len(sizes0) + 1))   # a fair share, never most of one donor
    lo, hi_ = -500.0, 500.0
    for _ in range(60):
        off = (lo + hi_) / 2
        n = sum(1 for p in U if dnew.get(p, 1e18) + off < down[p])
        if n > target:
            lo = off
        else:
            hi_ = off
    take = {p for p in U if dnew.get(p, 1e18) + off < down[p]}
    if protect:
        take -= protected_corridors(donors, dt, S)   # a donor keeps its way to its own port
        for py, px in zip(*np.where((reg == PORT).all(-1))):   # and no existing port may end up within 2 tiles of us
            take -= {(int(py) + a, int(px) + b) for a in range(-2, 3) for b in range(-2, 3)}
    take = component(take, {(sy, sx)} | {(sy + a, sx + b) for a in (-1, 0, 1) for b in (-1, 0, 1)})
    take.add((sy, sx))
    for p in take:
        reg[p] = col
    # donor leftovers cut off from their settlement: give each piece to the neighbour it touches most
    for d in donors:
        rest = tiles_of(d)
        keep = component(rest, near(d))
        orphans = (main_piece[d] & rest) - keep   # cut off by this carve: it borders the new region
        apron = set()
        for py, px in zip(*np.where((reg == PORT).all(-1))):
            if any(T((int(py) + a, int(px) + b)) == d for a in (-1, 0, 1) for b in (-1, 0, 1)):
                apron |= {(int(py) + a, int(px) + b) for a in range(-2, 3) for b in range(-2, 3)}
        while orphans:
            piece = component(orphans, {next(iter(orphans))})
            orphans -= piece
            if piece & apron:
                # it holds the donor's own harbour: it stays the donor's, joined back by the shortest path through us
                mine = tiles_of(col)
                main_ = component(tiles_of(d), near(d))
                dist = {q: 0 for q in piece}; prev = {}; pq = deque(piece); hit = None
                while pq and hit is None:
                    y, x = pq.popleft()
                    for a in (-1, 0, 1):
                        for b in (-1, 0, 1):
                            q = (y + a, x + b)
                            if q in dist or q == (sy, sx):
                                continue
                            if q in main_:
                                hit = (y, x); break
                            if q in mine:
                                dist[q] = dist[(y, x)] + 1; prev[q] = (y, x); pq.append(q)
                        if hit:
                            break
                while hit is not None and hit not in piece:
                    reg[hit] = d; hit = prev.get(hit)
                rest_new = tiles_of(col)
                main_new = component(rest_new, {(sy + a, sx + b) for a in (-1, 0, 1) for b in (-1, 0, 1)})
                for q in rest_new - main_new:
                    reg[q] = d
                continue
            for p in piece:
                reg[p] = col
    reg[sy, sx] = SETTLE
    sizes = {d: len(tiles_of(d)) for d in donors}
    main = max(donors, key=lambda d: len(dt[d] & take))
    report.append(f"{name}: seed game ({sx},{H-1-sy}) {len(tiles_of(col))} tiles, donors " +
                  ", ".join(f"{d}:{len(dt[d])}->{sizes[d]}" for d in donors))
    return dict(seed=[sx, sy], main_donor=list(main), tiles=len(tiles_of(col)))


def place_port(col, seed, report, name):
    sx, sy = seed
    # ports it took over from a donor (take_ports): keep the nearest, drop the rest, place no new one
    own = [(int(y), int(x)) for y, x in zip(*np.where((reg == PORT).all(-1)))
           if {T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)} - NONLAND == {col}]
    if own:
        own.sort(key=lambda p: (p[0] - sy) ** 2 + (p[1] - sx) ** 2)
        for y, x in own[1:]:
            reg[y, x] = SEA_R
        report.append(f"  {name}: adopted the old port at game ({own[0][1]},{H-1-own[0][0]})" + (f", dropped {len(own) - 1} more" if len(own) > 1 else ""))
        return [own[0][1], own[0][0]]
    lab, n = ndimage.label(nsea, structure=np.ones((3, 3)))
    sizes = np.bincount(lab.ravel()); sizes[0] = 0; main = int(sizes.argmax())
    best = None
    for ty in range(sy - 8, sy + 9):
        for tx in range(sx - 8, sx + 9):
            if T((ty, tx)) != SEA_R:
                continue
            ring = [T((a, b)) for a in range(ty - 1, ty + 2) for b in range(tx - 1, tx + 2) if (a, b) != (ty, tx)]
            if col not in ring or any(c not in (SEA_R, col) for c in ring):
                continue
            apron = {T((a, b)) for a in range(ty - 2, ty + 3) for b in range(tx - 2, tx + 3)} - NONLAND
            if apron != {col}:
                continue
            self_sea = sea_count(ty, tx)
            if self_sea > 4:
                continue
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                py, px = ty + dy, tx + dx
                if T((py, px)) != SEA_R:
                    continue
                blk = lab[2 * py - 1:2 * py + 4, 2 * px - 1:2 * px + 4]
                if not (blk == main).any():
                    continue
                carve_ = not (nsea[2 * py + 1, 2 * px + 1] and sea_count(py, px) >= 6)
                key = (carve_, (tx - sx) ** 2 + (ty - sy) ** 2, self_sea)
                if best is None or key < best[0]:
                    best = (key, ty, tx, py, px)
    if best is None:
        report.append(f"  {name}: no port (no usable coast within 8 tiles)"); return None
    (carve_, d2, ss), ty, tx, py, px = best
    if carve_:
        for vy in range(2 * py, 2 * py + 3):
            for vx in range(2 * px, 2 * px + 3):
                if not (2 * ty <= vy <= 2 * ty + 2 and 2 * tx <= vx <= 2 * tx + 2) and not nsea[vy, vx]:
                    nsea[vy, vx] = True; hei[vy, vx] = (0, 0, 250); gro[vy, vx] = (196, 0, 0); cli[vy, vx] = (0, 0, 252)
    reg[ty, tx] = PORT
    report.append(f"  {name}: port game ({tx},{H-1-ty}) {ss}/9 sea, dock ({px},{H-1-py}){' carved' if carve_ else ''}, dist {d2 ** .5:.1f}")
    return [tx, ty]


# checks (only problems this run created): every port touches exactly one land region; regions stay one piece
def problems():
    out = set()
    for y, x in zip(*np.where((reg == PORT).all(-1))):
        nb = {T((a, b)) for a in range(y - 1, y + 2) for b in range(x - 1, x + 2)} - NONLAND
        if len(nb) != 1:
            out.add(f"  !! port game ({x},{H-1-y}) touches {len(nb)} land regions")
    for c, (y, x) in settlements().items():
        t = tiles_of(c)
        if t and len(component(t, {(y + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1)})) != len(t):
            out.add(f"  !! region {c} is in more than one piece")
    return out


BEFORE = problems()
report = []
FRESH = set()
i = 0
for m in spec.get("move", []):
    S = settlements()
    old_col = next(c for c, (y, x) in S.items() if c == tuple(m["colour"])) if "colour" in m else None
    assert old_col is not None, "move entries need the existing region colour"
    oy, ox = S[old_col]
    rep = m["replace"]
    rep["colour"] = list(fresh_colour(i)); i += 1; FRESH.add(tuple(rep["colour"]))
    for p in tiles_of(old_col):
        reg[p] = rep["colour"]
    rep["seed"] = [ox, oy]; rep["main_donor"] = list(old_col); rep["tiles"] = len(tiles_of(tuple(rep["colour"])))
    report.append(f"{rep['sett']}: takes over the old {m['sett']} region ({rep['tiles']} tiles), settlement game ({ox},{H-1-oy})")
    res = carve(old_col, m["centre"], m["rad"], report, m["sett"] + " (moved)", allow={tuple(rep["colour"])})
    m.update(res or {}); m["old_seed"] = [ox, oy]
    if res and m.get("port"):
        m["port_tile"] = place_port(old_col, res["seed"], report, m["sett"])
    if rep.get("port"):
        rep["port_tile"] = place_port(tuple(rep["colour"]), rep["seed"], report, rep["sett"])
seeds = []
for e in spec.get("new", []):
    s = pick_seed(e["centre"], e["rad"], seeds)
    e["_seed"] = s
    if s:
        seeds.append(s)
for e in spec.get("new", []):
    e["colour"] = list(fresh_colour(i)); i += 1; FRESH.add(tuple(e["colour"]))
    if e["_seed"] is None:
        report.append(f"  !! {e['sett']}: no valid seed tile in the circle"); continue
    rivals = [s for s in seeds if s != e["_seed"]]
    res = carve(tuple(e["colour"]), e["centre"], e["rad"], report, e["sett"], e["_seed"], rivals, not e.get("take_ports"), e.get("share", 1.0))
    e.update(res or {})
    if res and e.get("port"):
        e["port_tile"] = place_port(tuple(e["colour"]), res["seed"], report, e["sett"])

report += sorted(problems() - BEFORE)
print("\n".join(report))
if PREV:
    np.save(os.path.join(PREV, "carve_preview.npy"), reg)
if not DRY:
    for f, a, h_, t_ in (("map_regions.tga", reg, rh, rt), ("map_heights.tga", hei, hh, ht),
                         ("map_ground_types.tga", gro, gh, gt), ("map_climates.tga", cli, ch, ct)):
        tga_write(os.path.join(BASE, f), a, h_, t_)
    json.dump(spec, open(SPEC, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("written")
