"""Hand land that a region's settlement cannot reach (walled off by impassable ground) to the neighbouring
region on that side (2026-12-10).
usage: python fix_mountain_splits.py <base_dir> [--dry] [--preview <png>] [--low] [--forest] [--strict Prov1,Prov2]

Passable tile = land region tile whose centre vertex ground is not impassable (64,64,64) or high mountain
(196,128,128). Low mountains are walkable in game (user 2026-12-10: Inverness/Sinop/Heraclea, walled in by low
mountains under the old rule, are fine in play); --low / --forest add low mountain / dense forest as walls anyway.
--strict: provinces whose own reach also stops at passes between walls (Ufa: it reached across the Urals through the
low-mountain gorge of ural_gates.py; user 2026-12-10 wants that far side gone).
1. Per region: passable tiles reachable from its settlement through its own passable tiles. Passable tiles of the
   region that are in the settlement's land body (connected through region tiles) but not reachable = orphans.
2. Orphan pieces (4-connected) of >= MIN tiles go to the neighbouring region whose REACHABLE land they touch most.
   Repeated until nothing moves (a piece can touch only another orphan piece at first).
3. Impassable tiles left as detached bits of their region (after 2) go to the region around them.
Fixed: each settlement tile + 8 neighbours, the 5x5 apron of every port (engine assigns ports by it), sea, ports.
Only map_regions.tga changes.
"""
import sys, os
from collections import deque, Counter
import numpy as np
from PIL import Image

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
MIN = 4
SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
BARRIER = [(64, 64, 64), (196, 128, 128)] + ([(98, 65, 65)] if "--low" in sys.argv else []) + ([(0, 64, 0)] if "--forest" in sys.argv else [])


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
g = np.array(Image.open(os.path.join(BASE, "map_ground_types.tga")).convert("RGB")).astype(int)
H, W = reg.shape[:2]
gc = g[1::2, 1::2][:H, :W]
barrier = np.zeros((H, W), bool)
for c in BARRIER:
    barrier |= (gc == c).all(-1)

K = lambda c: c[0] * 65536 + c[1] * 256 + c[2]
key = reg[..., 0].astype(int) * 65536 + reg[..., 1].astype(int) * 256 + reg[..., 2]
key0 = key.copy()
SPECIAL = {K(SEA_R), K(PORT), K(SETTLE), K(WASTE)}
land = ~np.isin(key, list(SPECIAL))

# names
names, ls = {}, [l.rstrip("\r\n") for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1")
                 if l.strip() and not l.lstrip().startswith(";")]
for i, l in enumerate(ls):
    if not l[0].isspace():
        for j in range(i + 1, min(i + 7, len(ls))):
            p = ls[j].split()
            if len(p) == 3 and all(v.isdigit() for v in p):
                names[K(tuple(map(int, p)))] = l.strip(); break

NB4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
NB8 = NB4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))

settle = {}
for y, x in zip(*np.where(key == K(SETTLE))):
    nb = [key[y + dy, x + dx] for dy, dx in NB8 if 0 <= y + dy < H and 0 <= x + dx < W and land[y + dy, x + dx]]
    if nb:
        settle[Counter(nb).most_common(1)[0][0]] = (y, x)

fixed = np.zeros((H, W), bool)
for (y, x) in settle.values():
    fixed[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = True
for y, x in zip(*np.where(key == K(PORT))):
    fixed[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = True


def flood(mask, starts, nb=NB4):
    seen = np.zeros((H, W), bool); q = deque()
    for s in starts:
        if not seen[s]:
            seen[s] = True; q.append(s)
    while q:
        y, x = q.popleft()
        for dy, dx in nb:
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not seen[yy, xx]:
                seen[yy, xx] = True; q.append((yy, xx))
    return seen


def pieces(mask, nb=NB4):
    left, out = mask.copy(), []
    while left.any():
        s = flood(left, [tuple(np.argwhere(left)[0])], nb); out.append(s); left &= ~s
    return out


STRICT = sys.argv[sys.argv.index("--strict") + 1].split(",") if "--strict" in sys.argv else []
# for --strict provinces: passes count as walls too. A pass tile has a wall within PASS tiles on both sides
# (north and south, or west and east): a gorge or saddle through a range, not open hill country.
PASS = 5
def _dist(m, axis, rev):
    d = np.full(m.shape, 99, np.int32); a = m if not rev else np.flip(m, axis)
    run = np.full(a.shape[1 - axis] if a.ndim == 2 else 1, 99, np.int32)
    out = np.empty_like(d)
    for i in range(a.shape[axis]):
        row = a[i] if axis == 0 else a[:, i]
        run = np.where(row, 0, run + 1)
        if axis == 0: out[i] = run
        else: out[:, i] = run
    return out if not rev else np.flip(out, axis)
up, down = _dist(barrier, 0, False), _dist(barrier, 0, True)
left, right = _dist(barrier, 1, False), _dist(barrier, 1, True)
low_wall = ((up <= PASS) & (down <= PASS)) | ((left <= PASS) & (right <= PASS))


def analyse(k, strict=True):
    """reach (passable, from settlement), orphans (passable, same land body, unreachable)"""
    sy, sx = settle[k]
    own = key == k; own[sy, sx] = True
    body = flood(own, [(sy, sx)])
    wall = barrier | low_wall if strict and names.get(k) in STRICT else barrier
    ok = own & ~wall; ok[sy, sx] = True
    reach = flood(ok, [(sy, sx)])
    return reach, body & ~wall & ~reach


moves, unresolved = [], []
for rnd in range(10):
    reach_all = np.zeros((H, W), bool); orphans = {}
    for k in settle:
        reach, orph = analyse(k)
        reach_all |= reach
        if orph.any():
            orphans[k] = orph
    moved = 0; unresolved = []
    for k, orph in orphans.items():
        for p in pieces(orph):
            n = int(p.sum())
            if n < MIN:
                continue
            p_move = p & ~fixed
            if not p_move.any():
                unresolved.append((names.get(k, k), n, "fixed (settlement/port apron)", tuple(np.argwhere(p).mean(0).astype(int)), p))
                continue
            # neighbours' reachable land touching the piece
            touch = Counter()
            for y, x in zip(*np.where(p)):
                for dy, dx in NB4:
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and reach_all[yy, xx] and key[yy, xx] != k and land[yy, xx]:
                        touch[key[yy, xx]] += 1
            if not touch:
                unresolved.append((names.get(k, k), n, "touches no reachable neighbour", tuple(np.argwhere(p).mean(0).astype(int)), p))
                continue
            to = touch.most_common(1)[0][0]
            key[p_move] = to; moved += 1
            moves.append((names.get(k, k), names.get(to, to), int(p_move.sum()), tuple(np.argwhere(p).mean(0).astype(int))))
    print(f"round {rnd + 1}: moved {moved} pieces, {len(unresolved)} left")
    if not moved:
        break

# 2b. mountains split down the middle: a region's tiles that its settlement cannot walk to (the wall tiles themselves
#     and closed valleys) go to the region whose walkable land is nearest (4-connected steps over any land).
reach_all = np.zeros((H, W), bool); body_all = np.zeros((H, W), bool); src = np.zeros((H, W), np.int64)
for k, (sy, sx) in settle.items():
    reach, _ = analyse(k, strict=False)
    src[reach] = k; reach_all |= reach
    own = key == k; own[sy, sx] = True
    body_all |= flood(own, [(sy, sx)]) & ~reach
near = src.copy(); q = deque(zip(*np.where(reach_all)))
walk = land | (key == K(SETTLE))
while q:
    y, x = q.popleft()
    for dy, dx in NB4:
        yy, xx = y + dy, x + dx
        if 0 <= yy < H and 0 <= xx < W and walk[yy, xx] and not near[yy, xx]:
            near[yy, xx] = near[y, x]; q.append((yy, xx))
mid = body_all & ~fixed & (near > 0) & (near != key) & land
mid_n = Counter()
for y, x in zip(*np.where(mid)):
    mid_n[(key[y, x], near[y, x])] += 1
key[mid] = near[mid]
for (a, b), n in mid_n.items():
    if n >= MIN:
        moves.append((names.get(a, a) + " (mtn)", names.get(b, b), n, (0, 0)))
print(f"midline: {int(mid.sum())} wall/valley tiles change owner")

# 3. bits (any terrain) that the moves cut off from the settlement's body: hand to the region they touch most.
#    4-connected, as check_map.py counts pieces. Old exclaves (islands) are left alone.
detached = []
for rnd in range(10):
    fixedbits = 0
    for k, (sy, sx) in settle.items():
        own = key == k; own[sy, sx] = True
        old = key0 == k; old[sy, sx] = True
        old_main = flood(old, [(sy, sx)])
        main = flood(own, [(sy, sx)])
        for p in pieces(own & ~main):
            if (p & old & ~old_main).any():    # (part of) an old exclave
                continue
            if (p & fixed).any():
                detached.append((names.get(k, k), int(p.sum()), tuple(np.argwhere(p).mean(0).astype(int))))
                continue
            touch = Counter()
            for y, x in zip(*np.where(p)):
                for dy, dx in NB4:
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and land[yy, xx] and key[yy, xx] != k:
                        touch[key[yy, xx]] += 1
            if touch:
                to = touch.most_common(1)[0][0]
                key[p] = to; fixedbits += 1
                moves.append((names.get(k, k), names.get(to, to), int(p.sum()), tuple(np.argwhere(p).mean(0).astype(int))))
    if not fixedbits:
        break

detached = sorted(set(detached))
changed = key != key0
print(f"\n{changed.sum()} tiles change owner in {len(moves)} moves")
for a, b, n, (cy, cx) in sorted(moves, key=lambda m: -m[2]):
    print(f"  {a:28} -> {b:28} {n:5} tiles  around ({cx},{cy})")
if unresolved:
    # can any settlement walk there at all (through anyone's land)?
    walk = flood(land & ~barrier | (key == K(SETTLE)), list(settle.values()))
    print("\nNOT moved (valley = no settlement can walk in; coast = only by landing from the sea):")
    for nm, n, why, (cy, cx), p in sorted(unresolved, key=lambda u: -u[1]):
        kind = "WALKABLE" if (p & walk).any() else "valley"
        print(f"  {nm:28} {n:5} tiles  {kind:8} {why}  around ({cx},{cy})")

if detached:
    print("\ndetached bits left in place (hold a settlement or port apron tile):")
    for nm, n, (cy, cx) in detached:
        print(f"  {nm:28} {n:5} tiles  around ({cx},{cy})")

new = np.stack([(key >> 16) & 255, (key >> 8) & 255, key & 255], -1).astype(np.uint8)
if PREV:
    hts = np.array(Image.open(os.path.join(BASE, "map_heights.tga")).convert("RGB").resize((W, H), Image.BOX)).astype(float)
    pic = 0.5 * hts + 0.5 * new
    pic[barrier & land] *= 0.45
    edge = np.zeros((H, W), bool)
    edge[1:-1, 1:-1] = changed[1:-1, 1:-1] & ~(changed[:-2, 1:-1] & changed[2:, 1:-1] & changed[1:-1, :-2] & changed[1:-1, 2:])
    pic[edge] = (255, 255, 0)
    pic[key == K(SETTLE)] = (255, 255, 255)
    Image.fromarray(pic.clip(0, 255).astype(np.uint8)).save(PREV)
if not DRY:
    tga_write(os.path.join(BASE, "map_regions.tga"), new, rh, rt)
    print("written map_regions.tga")
