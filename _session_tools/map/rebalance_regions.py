"""Redraw the borders inside a group of neighbouring provinces so each becomes compact (2026-11-13).
usage: python rebalance_regions.py <base_dir> "<Sett1,Sett2,...>" ["<group 2>" ...] [--dry] [--preview <dir>]

Inside the union of the group's tiles every tile goes to the settlement with the smallest weighted geodesic
distance (8-connected Dijkstra; step cost = smooth noise + rivers, so borders wander and follow rivers). Offsets are
tuned until each province is near its target size: 0.6 x the group mean + 0.4 x its current size.
Fixed: each settlement tile + its 8 neighbours, and the 5x5 apron of every port (engine rule) stay with their owner.
Tiles the Dijkstra cannot reach (islands) keep their owner; pieces cut off from their settlement go to the group
neighbour they touch most. Only region tiles change; terrain is untouched.
"""
import sys, os, re, heapq
from collections import deque
import numpy as np
from scipy import ndimage

BASE = sys.argv[1]
groups = [a.split(",") for a in sys.argv[2:] if not a.startswith("--") and "," in a]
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
    hdr = bytearray(header); h, w = a.shape[:2]
    b = a if hdr[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
NONLAND = {SEA_R, PORT, SETTLE, WASTE}
reg, rh, rt = tga_read(os.path.join(BASE, "map_regions.tga"))
fea = tga_read(os.path.join(BASE, "map_features.tga"))[0]
H, W = reg.shape[:2]
T = lambda p: tuple(int(v) for v in reg[p])
# settlement label -> region colour
ents, cur = [], None
for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1"):
    s = l.rstrip("\r\n")
    if not s.strip() or s.lstrip().startswith(";"):
        continue
    if not s[0].isspace():
        cur = [s.strip()]; ents.append(cur)
    elif cur is not None:
        cur.append(s.strip())
lab2col = {}
for e in ents:
    body = [x for x in e[1:] if not x.startswith("legion")]
    rgb = next((tuple(map(int, x.split())) for x in body if re.fullmatch(r"\d+\s+\d+\s+\d+", x)), None)
    if rgb and len(body) > 1:
        lab2col[body[0]] = rgb
col2sett = {}
for y, x in zip(*np.where((reg == SETTLE).all(-1))):
    nb = [T((a, b)) for a in range(y - 1, y + 2) for b in range(x - 1, x + 2) if T((a, b)) not in NONLAND]
    col2sett[max(set(nb), key=nb.count)] = (int(y), int(x))
_n = ndimage.gaussian_filter(np.random.default_rng(1300).random((H, W)), 3.0)
COST = 1.0 + 5.0 * (_n - _n.min()) / np.ptp(_n) + 30.0 * fea.any(-1)


def component(tiles, start):
    seen = set(start) & tiles; q = deque(seen)
    while q:
        y, x = q.popleft()
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                p = (y + a, x + b)
                if p in tiles and p not in seen:
                    seen.add(p); q.append(p)
    return seen


report = []
for grp in groups:
    cols = [lab2col[s] for s in grp]
    tiles = {c: set(map(tuple, np.argwhere((reg == c).all(-1)).tolist())) for c in cols}
    U = set().union(*tiles.values())
    seeds = {c: col2sett[c] for c in cols}
    fixed = {}
    for c, (y, x) in seeds.items():
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if (y + a, x + b) in U:
                    fixed[(y + a, x + b)] = c
    apron = {c: set() for c in cols}
    for py, px in zip(*np.where((reg == PORT).all(-1))):
        own = {T((py + a, px + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)} & set(cols)
        if len(own) == 1:
            c = own.pop()
            for a in range(-2, 3):
                for b in range(-2, 3):
                    if (py + a, px + b) in U:
                        fixed[(int(py) + a, int(px) + b)] = c
                        apron[c].add((int(py) + a, int(px) + b))
    # geodesic distances from each settlement over U
    D = {}
    for c, s in seeds.items():
        dist = {s: 0.0}; pq = [(0.0, s)]
        for q in apron[c]:
            dist[q] = 0.0; pq.append((0.0, q))
        heapq.heapify(pq)
        while pq:
            dd, (y, x) = heapq.heappop(pq)
            if dd > dist[(y, x)]:
                continue
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    p = (y + a, x + b)
                    if (a or b) and p in U:
                        nd = dd + (1.414 if a and b else 1.0) * COST[p]
                        if nd < dist.get(p, 1e18):
                            dist[p] = nd; heapq.heappush(pq, (nd, p))
        D[c] = dist
    mean = len(U) / len(cols)
    target = {c: 0.6 * mean + 0.4 * len(tiles[c]) for c in cols}
    off = {c: 0.0 for c in cols}
    free = [p for p in U if p not in fixed]
    for it in range(300):
        assign = {}
        for p in free:
            best, bc = 1e18, None
            for c in cols:
                v = D[c].get(p, 1e18) + off[c]
                if v < best:
                    best, bc = v, c
            assign[p] = bc if best < 1e17 else None
        size = {c: sum(1 for p, a_ in assign.items() if a_ == c) + sum(1 for p, a_ in fixed.items() if a_ == c) for c in cols}
        err = max(abs(size[c] - target[c]) / target[c] for c in cols)
        if err < 0.06:
            break
        for c in cols:
            off[c] += 0.6 * (size[c] - target[c]) / target[c] * 4
    old = {p: T(p) for p in U}
    for p, c in assign.items():
        reg[p] = c if c is not None else old[p]       # unreachable (islands): unchanged
    for p, c in fixed.items():
        reg[p] = c
    # connectivity: pieces cut off from their settlement go to the group neighbour they touch most
    for _ in range(4):
        for c in cols:
            mine = set(map(tuple, np.argwhere((reg == c).all(-1)).tolist()))
            sy, sx = seeds[c]
            keep = component(mine, {(sy + a, sx + b) for a in (-1, 0, 1) for b in (-1, 0, 1)})
            hp = component(mine, apron[c] & mine) - keep if apron[c] else set()
            if hp:                                         # harbour cut off: join it back by the shortest path
                prev, q, hit = {p: None for p in hp}, deque(hp), None
                while q and hit is None:
                    y, x = q.popleft()
                    for a in (-1, 0, 1):
                        for b in (-1, 0, 1):
                            p = (y + a, x + b)
                            if p in prev or p not in U:
                                continue
                            prev[p] = (y, x)
                            if p in keep:
                                hit = (y, x); break
                            q.append(p)
                        if hit:
                            break
                while hit is not None and hit not in hp:
                    reg[hit] = c; mine.add(hit); hit = prev[hit]
                keep = component(mine, {(sy + a, sx + b) for a in (-1, 0, 1) for b in (-1, 0, 1)})
            keep |= {p for p in mine if p not in D[c]}  # its islands
            for p in mine - keep:
                nb = [T((p[0] + a, p[1] + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
                nb = [x for x in nb if x in cols and x != c]
                if nb:
                    reg[p] = max(set(nb), key=nb.count)
    after = {c: int((reg == c).all(-1).sum()) for c in cols}
    report.append(" | ".join(f"{s}: {len(tiles[c])}->{after[c]}" for s, c in zip(grp, cols)) + f"  (iterations {it + 1})")
# checks: ports touch one land region in 5x5 of those changed, settlements intact
for py, px in zip(*np.where((reg == PORT).all(-1))):
    nb = {T((py + a, px + b)) for a in range(-2, 3) for b in range(-2, 3)} - NONLAND
    if len(nb) > 1:
        changed = any(T((py + a, px + b)) in sum(([lab2col[s] for s in g] for g in groups), []) for a in range(-2, 3) for b in range(-2, 3))
        if changed:
            report.append(f"  !! port game ({px},{H-1-py}) has {len(nb)} regions within 2 tiles")
print("\n".join(report))
if PREV:
    np.save(os.path.join(PREV, "rebalance_preview.npy"), reg)
if not DRY:
    tga_write(os.path.join(BASE, "map_regions.tga"), reg, rh, rt)
    print("written")
