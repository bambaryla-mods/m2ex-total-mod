"""Rivers across the fake land bridges (2026-12-04), so the seas on either side look joined.

Each river starts ON a sea tile on one side of a bridge (like a lake outflow; the original map has 10 such
sources) and ends ON a sea tile on the other side (the delta: 65 of the original map's 74 river ends sit one tile
into the sea). It follows the bridge's province border where it can. Fords go only where the river runs straight
with passable land on both banks, at most every FORD_EVERY tiles, and a check refuses any river that cuts off land.
Only map_features.tga changes. The tiles it wrote are kept in bridge_rivers_tiles.json next to this file;
a re-run clears exactly those tiles first, so it is idempotent (tweak FORD_EVERY or BRIDGES and run again).
Delete map.rwm afterwards. Backup of the pre-river features: base/_backup_bridgerivers_2026-12-04/.

usage: bridge_rivers.py <base> [--apply] [--preview dir]
"""
import os, re, sys, json, heapq
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worldlib import tga_read, tga_write, is_, RIVER, FORD, SOURCE, SEA_R, SETTLE, PORT, IMPG

OWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bridge_rivers_tiles.json")
FORD_EVERY = 2         # river, ford, river, ford ...: every blocking tile has a crossing next to it

# name: box (x0, x1, row0, row1) inclusive, sea seed on the SOURCE side, sea seed on the MOUTH side
BRIDGES = {
    "ireland_britain": ((472, 494, 166, 190), (485, 172), (486, 184)),
    "britain_calais":  ((564, 590, 220, 244), (576, 227), (575, 239)),
    "florida_ireland": ((392, 422, 203, 240), (406, 211), (410, 233)),
    "mexico_me_north": ((376, 398, 556, 580), (389, 562), (382, 573)),
    "mexico_me_south": ((370, 394, 578, 602), (386, 584), (380, 596)),
}


def main():
    base = sys.argv[1]
    apply = "--apply" in sys.argv
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    reg = tga_read(os.path.join(base, "map_regions.tga"))[0]
    hei = tga_read(os.path.join(base, "map_heights.tga"))[0]
    fea, fh, ft = tga_read(os.path.join(base, "map_features.tga"))
    TH, TW = reg.shape[:2]
    if os.path.exists(OWN):                     # this tool's rivers from an earlier run
        for x, y in json.load(open(OWN)):
            fea[y, x] = 0
    sea = ((hei[1::2, 1::2, 0] == 0) & (hei[1::2, 1::2, 1] == 0))[:TH, :TW]
    land = ~sea

    strat = open(os.path.join(base, "..", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1").read()
    block = np.zeros((TH, TW), bool)
    for x, y in re.findall(r"(?m)^resource\s+\w+,\s*(\d+),\s*(\d+)", strat):
        block[TH - 1 - int(y), int(x)] = True
    for x, y in re.findall(r"(?m)\bx\s*(\d+),\s*y\s*(\d+)", strat):
        block[TH - 1 - int(y), int(x)] = True
    for x, y in re.findall(r"(?m)^watchtower\s+(\d+)\s+(\d+)", strat):
        block[TH - 1 - int(y), int(x)] = True
    for y, x in zip(*np.where(is_(reg, SETTLE))):
        block[y - 1:y + 2, x - 1:x + 2] = True
    for y, x in zip(*np.where(is_(reg, PORT))):
        block[y - 2:y + 3, x - 2:x + 3] = True
    old_riv = fea.any(-1)
    block |= ndimage.binary_dilation(old_riv, structure=np.ones((3, 3)))

    # province border: a tile with a 4-neighbour of another province colour
    k = (reg[..., 0].astype(np.int64) << 16) | (reg[..., 1].astype(np.int64) << 8) | reg[..., 2]
    nonland = np.zeros((TH, TW), bool)
    for c in (SEA_R, SETTLE, PORT, (1, 1, 1)):
        nonland |= is_(reg, c)
    border = np.zeros((TH, TW), bool)
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        kk = np.roll(k, (a, b), (0, 1)); nl = np.roll(nonland, (a, b), (0, 1))
        border |= (kk != k) & ~nl & ~nonland
    sea_adj4 = np.zeros((TH, TW), bool)
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sea_adj4 |= np.roll(sea, (a, b), (0, 1))
    rng = np.random.default_rng(4)
    noise = np.clip(ndimage.gaussian_filter(rng.standard_normal((TH, TW)), 1.5) * 3, -1, 1)
    cost = 1.0 + 0.4 * noise + np.where(border, 0.0, 0.8) + np.where(sea_adj4, 3.0, 0.0)

    gro = tga_read(os.path.join(base, "map_ground_types.tga"))[0]
    cg = gro[1::2, 1::2][:TH, :TW]
    imp = np.zeros((TH, TW), bool)
    for c in IMPG:
        imp |= is_(cg, c)
    N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    C4 = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]

    new = fea.copy()
    report = []; own = []; ends = []
    for name, ((x0, x1, r0, r1), sa, sb) in BRIDGES.items():
        win = np.zeros((TH, TW), bool); win[r0:r1 + 1, x0:x1 + 1] = True
        lab, _ = ndimage.label(sea & win, C4)
        A, B = lab[sa[1], sa[0]], lab[sb[1], sb[0]]
        assert A and B and A != B, f"{name}: seeds {sa} {sb} not on two separate seas in the box ({A}, {B})"
        seaA, seaB = (lab == A) & ~block, (lab == B) & ~block
        nextA, nextB = ndimage.binary_dilation(lab == A, C4), ndimage.binary_dilation(lab == B, C4)
        ok = land & win & ~block
        # the river starts ON a sea tile of A (like a lake outflow) and ends ON a sea tile of B (the delta)
        dist = {}; pv = {}; pq = []
        for y, x in np.argwhere(seaA):
            if any(ok[y + a, x + b] for a, b in N4):
                dist[(y, x)] = 0.0; heapq.heappush(pq, (0.0, int(y), int(x)))
        hit = None
        while pq:
            d, y, x = heapq.heappop(pq)
            if d > dist[(y, x)]:
                continue
            if seaB[y, x]:
                hit = (y, x); break
            for a, b in N4:
                q = (y + a, x + b)
                if seaA[y, x]:
                    step = ok[q]                               # sea A -> first land tile
                else:
                    step = (ok[q] and not nextA[q]) or seaB[q]  # land -> land (off A's coast) or into sea B
                if not step:
                    continue
                nd = d + (0.0 if seaB[q] else cost[q])
                if nd < dist.get(q, np.inf):
                    dist[q] = nd; pv[q] = (y, x); heapq.heappush(pq, (nd, *q))
        assert hit, f"{name}: no land path between the two seas"
        path = [hit]
        while path[-1] in pv:
            path.append(pv[path[-1]])
        path = path[::-1]                       # sea A tile, land..., sea B tile
        assert len(path) >= 3 and not land[path[0]] and not land[path[-1]] and all(land[p] for p in path[1:-1])
        # a mid-river land tile must not touch either sea (it would read as hugging the coast)
        for y, x in path[2:-2]:
            assert not (nextA[y, x] or nextB[y, x]), f"{name}: tile {(x, y)} touches the sea mid-river"
        for y, x in path:
            own.append([int(x), int(y)]); new[y, x] = RIVER
        new[path[0]] = SOURCE
        ends += [path[0], path[-1]]
        # fords: only where the river runs straight and both banks are passable land, so armies can step across
        rb = is_(new, RIVER) | is_(new, SOURCE)
        bank = land & ~imp & ~rb
        last = -9
        for j in range(1, len(path) - 1):
            (py, px), (y, x), (ny, nx) = path[j - 1], path[j], path[j + 1]
            if not (py == ny or px == nx):
                continue
            perp = ((y, x - 1), (y, x + 1)) if px == nx else ((y - 1, x), (y + 1, x))
            if all(bank[q] for q in perp) and j - last >= FORD_EVERY:
                new[y, x] = FORD; last = j
        nf = sum(is_(new[p][None], FORD)[0] for p in path)
        assert nf, f"{name}: no tile can take a ford"
        # nothing that was connected inside the box may be cut off by this river
        before = land & ~imp & ~(is_(fea, RIVER) | is_(fea, SOURCE)) & win
        after = land & ~imp & ~(is_(new, RIVER) | is_(new, SOURCE)) & win
        lb, kb = ndimage.label(before, C4); la, _ = ndimage.label(after, C4)
        for c in range(1, kb + 1):
            ids = set(np.unique(la[(lb == c) & after]).tolist())
            if len(ids) > 1:                    # a sliver of <= 2 tiles between the river and the sea is let go
                big = {i for i in ids if ((la == i) & (lb == c)).sum() > 2}
                for i in ids - big:
                    report.append(f"  {name}: sliver cut off at {tuple(int(v) for v in np.argwhere((lb == c) & (la == i))[0][::-1])}")
                ids = big
            assert len(ids) <= 1, (f"{name}: the river splits a passable area ({len(ids)} pieces): "
                                   + " ".join(f"{x},{y}{'F' if is_(new[y, x][None], FORD)[0] else ''}" for y, x in path)
                                   + " | pieces at " + str([tuple(np.argwhere((lb == c) & (la == i))[0][::-1]) for i in ids]))
        report.append(f"{name}: {len(path)} tiles, {nf} fords, source {path[0][::-1]} -> mouth {path[-1][::-1]}: "
                      + " ".join(f"{x},{y}{'F' if is_(new[y, x][None], FORD)[0] else ''}" for y, x in path))

    # checks: no 2x2 river block; the only new river tiles on water are the sources and mouths
    rv = new.any(-1)
    b2 = int((rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:]).sum()) - int(
        (old_riv[:-1, :-1] & old_riv[1:, :-1] & old_riv[:-1, 1:] & old_riv[1:, 1:]).sum())
    wet = int((rv & sea).sum()) - int((old_riv & sea).sum())
    print(chr(10).join(report))
    print(f"new 2x2 blocks {b2}, new wet river tiles {wet} (expected {len(ends)}), changed tiles {int((new != fea).any(-1).sum())}")
    assert b2 == 0 and wet == len(ends)

    if prev:
        from PIL import Image
        for name, ((x0, x1, r0, r1), _, _) in BRIDGES.items():
            a = reg[r0:r1 + 1, x0:x1 + 1].copy()
            a[sea[r0:r1 + 1, x0:x1 + 1]] = (20, 40, 90)
            f = new[r0:r1 + 1, x0:x1 + 1]
            a[is_(f, RIVER)] = (0, 0, 255); a[is_(f, FORD)] = (0, 255, 255); a[is_(f, SOURCE)] = (255, 255, 255)
            Image.fromarray(a).resize(((x1 - x0 + 1) * 16, (r1 - r0 + 1) * 16), Image.NEAREST).save(os.path.join(prev, name + ".png"))
    if apply:
        tga_write(os.path.join(base, "map_features.tga"), new, fh, ft)
        json.dump(own, open(OWN, "w"))
        print("written map_features.tga")


if __name__ == "__main__":
    main()
