"""Static checks of a base folder against the engine rules learned so far (2026-11-13).
usage: python validate_world.py <base_dir> [<reference_base_dir>]
ports: centre vertex land, <= 4/9 sea, an orthogonal sea dock, only its own province in the ring
settlements: centre vertex land, passable ground; resources: on a province tile, land, passable
rivers: no 2x2 blocks; provinces: passable pieces compared with the reference (more pieces = a split)
"""
import sys
import numpy as np
import worldlib as wl
from worldlib import *

W = wl.World(sys.argv[1])
R = wl.World(sys.argv[2]) if len(sys.argv) > 2 else None
reg = W.reg; vsea = W.vsea(); TH, TW = W.TH, W.TW
imp = W.imp_tiles()
bad = []
ports = list(zip(*np.where(is_(reg, PORT))))
for y, x in ports:
    blk = vsea[2 * y:2 * y + 3, 2 * x:2 * x + 3]
    dock = any(W.T((y + a, x + b)) == SEA_R for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    ring = {W.T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)} - NONLAND
    if vsea[2 * y + 1, 2 * x + 1] or blk.sum() > 4 or not dock or len(ring) != 1:
        bad.append(f"port ({x},{TH - 1 - y}) centre_sea={bool(vsea[2 * y + 1, 2 * x + 1])} sea={int(blk.sum())}/9 dock={dock} ring={len(ring)}")
setts = list(zip(*np.where(is_(reg, SETTLE))))
for y, x in setts:
    if vsea[2 * y + 1, 2 * x + 1] or imp[y, x]:
        bad.append(f"settlement ({x},{TH - 1 - y}) sea={bool(vsea[2 * y + 1, 2 * x + 1])} impassable={bool(imp[y, x])}")
for x, y in W.res:
    c = W.T((y, x))
    if c in (WASTE, SEA_R) or vsea[2 * y + 1, 2 * x + 1] or imp[y, x]:
        bad.append(f"resource ({x},{TH - 1 - y}) region={c} sea={bool(vsea[2 * y + 1, 2 * x + 1])} impassable={bool(imp[y, x])}")
b2, wet = W.check_rivers()
print(f"ports {len(ports)}, settlements {len(setts)}, resources {len(W.res)}, river 2x2 {b2}, river tiles on water {wet}")
if R is not None:
    now, ref = W.base_pieces, R.base_pieces
    split = [(c, ref.get(c), now[c]) for c in now if c in ref and now[c] > ref[c]]
    print(f"provinces split more than in the reference: {len(split)}")
    so = W.sett_of()
    for c, a, b in split[:40]:
        y, x = so.get(c, (0, 0))
        print(f"  {c} settlement ({x},{TH - 1 - y}): {a} -> {b} pieces")
print("\n".join(bad) if bad else "no rule violations")
