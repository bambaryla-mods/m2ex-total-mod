"""River deltas (2026-12-04): every river that stops on the last land tile next to the sea gets one more river
pixel ON the sea tile, as the original map does (65 of its 74 river ends sit one tile into the sea; ending on land
shows as a river that stops short of the coast).

The new pixel goes on a sea tile (centre vertex sea) 4-adjacent to the end, preferring the tile straight ahead of
the flow and a tile coloured sea in map_regions. Refused: port tiles and their docks (a sea tile next to a port),
tiles with a character/fleet, tiles touching another feature pixel, tiles that would make a 2x2 block of feature pixels.
Only map_features.tga changes. Idempotent: the tiles it added are in river_deltas_tiles.json and a re-run clears
them first. Delete map.rwm afterwards.

usage: river_deltas.py <base> [--apply]
"""
import os, re, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worldlib import tga_read, tga_write, is_, RIVER, FORD, SOURCE, SEA_R, PORT

OWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "river_deltas_tiles.json")
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def main():
    base = sys.argv[1]
    reg = tga_read(os.path.join(base, "map_regions.tga"))[0]
    hei = tga_read(os.path.join(base, "map_heights.tga"))[0]
    fea, fh, ft = tga_read(os.path.join(base, "map_features.tga"))
    TH, TW = reg.shape[:2]
    if os.path.exists(OWN):
        for x, y in json.load(open(OWN)):
            fea[y, x] = 0
    sea = ((hei[1::2, 1::2, 0] == 0) & (hei[1::2, 1::2, 1] == 0))[:TH, :TW]
    rsea = is_(reg, SEA_R)
    port = is_(reg, PORT)
    block = port.copy()
    for y, x in zip(*np.where(port)):
        for a, b in N4:
            block[y + a, x + b] = True                  # the dock
    strat = open(os.path.join(base, "..", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1").read()
    for x, y in re.findall(r"(?m)\bx\s*(\d+),\s*y\s*(\d+)", strat):
        block[TH - 1 - int(y), int(x)] = True

    new = fea.copy()
    riv = lambda f: is_(f, RIVER) | is_(f, FORD) | is_(f, SOURCE)
    r0 = riv(fea)
    nb = sum(np.roll(r0, (a, b), (0, 1)).astype(int) for a, b in N4)
    ends = r0 & ~is_(fea, SOURCE) & (nb == 1) & ~sea
    added, skipped = [], []
    for y, x in zip(*np.where(ends)):
        y, x = int(y), int(x)
        if not any(sea[y + a, x + b] for a, b in N4):
            continue                                     # an inland end (joins nothing): left alone
        py, px = next((y + a, x + b) for a, b in N4 if r0[y + a, x + b])
        fy, fx = y - py, x - px                          # flow direction
        cands = []
        for a, b in N4:
            q = (y + a, x + b)
            if not sea[q] or block[q]:
                continue
            rv = new.any(-1)                             # any feature pixel (rivers, cliffs, other marks)
            if any(rv[q[0] + c, q[1] + d] for c, d in N4 if (q[0] + c, q[1] + d) != (y, x)):
                continue                                 # would touch another river or feature
            t = rv.copy(); t[q] = True
            s = (slice(q[0] - 1, q[0] + 2), slice(q[1] - 1, q[1] + 2))
            w = t[s]
            if (w[:-1, :-1] & w[1:, :-1] & w[:-1, 1:] & w[1:, 1:]).any():
                continue
            cands.append(((a, b) != (fy, fx), not rsea[q], q))
        if not cands:
            skipped.append((x, y)); continue
        q = min(cands)[2]
        new[q] = RIVER
        added.append([q[1], q[0]])

    rv = new.any(-1)
    b2 = int((rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:]).sum())
    print(f"deltas added {len(added)}, river ends that could not take one {len(skipped)}: {skipped}")
    print(f"2x2 river blocks {b2}")
    assert b2 == 0
    if "--apply" in sys.argv:
        tga_write(os.path.join(base, "map_features.tga"), new, fh, ft)
        json.dump(added, open(OWN, "w"))
        print("written map_features.tga")


if __name__ == "__main__":
    main()
