"""Regions in one 4-connected piece (2026-11-15): every 4-connected piece of a region that does not hold its settlement
(settlement pixel counts as the region's) goes to the land region it borders most (4-neighbours); pieces with no land
neighbour (islands) stay. Only regions whose colour is listed in the spec (colour / main_donor) or all with --all.
usage: python fix_pieces4.py <base_dir> <spec.json> [--dry]"""
import sys, os, json
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worldlib import tga_read, tga_write
BASE, SPEC = sys.argv[1], sys.argv[2]
reg, rh, rt = tga_read(os.path.join(BASE, "map_regions.tga"))
TH, TW = reg.shape[:2]
NONLAND = {(41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)}
spec = json.load(open(SPEC, encoding="utf-8"))
k = (reg[..., 0].astype(np.int64) << 16) | (reg[..., 1].astype(np.int64) << 8) | reg[..., 2]
cols = {tuple(e["colour"]) for e in spec["new"]} | {tuple(e["main_donor"]) for e in spec["new"]}
# all regions that changed vs the backup
bak = tga_read(os.path.join(BASE, "_backup_americas_dense_2026-11-15", "map_regions.tga"))[0]
ch = (reg != bak).any(-1)
for c in set(map(tuple, reg[ch].tolist())) | set(map(tuple, bak[ch].tolist())):
    cols.add(c)
cols -= NONLAND
S = {}
for y, x in zip(*np.where((reg == 0).all(-1))):
    nb = [tuple(int(v) for v in reg[a, b]) for a in range(y - 1, y + 2) for b in range(x - 1, x + 2)]
    nb = [c for c in nb if c not in NONLAND]
    if nb:
        S[max(set(nb), key=nb.count)] = (int(y), int(x))
moved = 0
for _ in range(3):
    for c in cols:
        ci = (c[0] << 16) | (c[1] << 8) | c[2]
        m = k == ci
        if c in S:
            m[S[c]] = True
        lb, n = ndimage.label(m)
        if n <= 1:
            continue
        main = lb[S[c]] if c in S else np.bincount(lb.ravel())[1:].argmax() + 1
        for j in range(1, n + 1):
            if j == main:
                continue
            pc = lb == j
            ring = ndimage.binary_dilation(pc) & ~pc
            nb = k[ring]
            nb = [v for v in nb.tolist() if v != ci and (v >> 16, (v >> 8) & 255, v & 255) not in NONLAND]
            if not nb:
                continue   # island
            new = max(set(nb), key=nb.count)
            sel = pc & (k == ci)
            k[sel] = new; moved += int(sel.sum())
reg2 = np.stack([(k >> 16) & 255, (k >> 8) & 255, k & 255], -1).astype(np.uint8)
print("tiles moved:", moved, "changed:", int((reg2 != reg).any(-1).sum()))
if "--dry" not in sys.argv:
    tga_write(os.path.join(BASE, "map_regions.tga"), reg2, rh, rt); print("written")
