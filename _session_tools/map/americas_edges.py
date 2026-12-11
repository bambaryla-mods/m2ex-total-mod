"""Give the Sahara and the southern desert their land back after the Americas partition (2026-11-13).
usage: python americas_edges.py <base_dir> [--dry]
a) under the old Sahara (old bottom row is Wasteland): a ragged 3..20-row band of province tiles -> Wasteland
b) west of the Sahara (old west column is Wasteland): a ragged 2..18-column band of province tiles -> Wasteland
c) the continuous desert at the bottom (impassable sand, rows >= 845) -> Wasteland
Settlement 3x3 and port 5x5 aprons are kept; pieces cut off from their settlement go to the neighbour they touch most.
"""
import sys, os
import numpy as np
from scipy import ndimage

BASE = sys.argv[1]; DRY = "--dry" in sys.argv
WW, OLD_BOTTOM = 400, 661


def tga_read(path):
    raw = open(path, "rb").read(); idlen = raw[0]
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8; top = bool(raw[17] & 0x20); off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    return (a.copy() if top else a[::-1].copy()), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    b = a if header[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(header) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


reg, rh, rt = tga_read(os.path.join(BASE, "map_regions.tga"))
gro = tga_read(os.path.join(BASE, "map_ground_types.tga"))[0]
cli = tga_read(os.path.join(BASE, "map_climates.tga"))[0]
TH, TW = reg.shape[:2]
is_ = lambda a, c: (a == np.array(c, np.uint8)).all(-1)
SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
rng = np.random.default_rng(662)
prov = ~(is_(reg, SEA_R) | is_(reg, PORT) | is_(reg, SETTLE) | is_(reg, WASTE))
keep = np.zeros((TH, TW), bool)
for y, x in zip(*np.where(is_(reg, SETTLE))):
    keep[y - 1:y + 2, x - 1:x + 2] = True
for y, x in zip(*np.where(is_(reg, PORT))):
    keep[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = True


def smooth(n, sigma, lo, hi):
    a = ndimage.gaussian_filter1d(rng.standard_normal(n), sigma); a = (a - a.mean()) / a.std()
    return np.clip((lo + hi) / 2 + a * (hi - lo) / 3, lo, hi)


rows, cols = np.mgrid[0:TH, 0:TW]
waste_above = np.zeros(TW, bool); waste_above[:] = is_(reg[OLD_BOTTOM], WASTE)
dep_s = smooth(TW, 10, 3, 20)
a = prov & (rows > OLD_BOTTOM) & ((rows - OLD_BOTTOM) <= dep_s[None, :]) & waste_above[None, :]
waste_left = is_(reg[:, WW], WASTE)
dep_w = smooth(TH, 9, 2, 18)
b = prov & (cols < WW) & ((WW - cols) <= dep_w[:, None]) & waste_left[:, None] & (rows >= 470) & (rows <= 720)
cg = gro[1::2, 1::2][:TH, :TW]; cc = cli[1::2, 1::2][:TH, :TW]
c = prov & (rows >= 845) & is_(cg, (64, 64, 64)) & is_(cc, (102, 45, 145))
m = (a | b | c) & ~keep
reg[m] = WASTE
# connectivity
T = lambda p: tuple(int(v) for v in reg[p])
sett_of = {}
for y, x in zip(*np.where(is_(reg, SETTLE))):
    nb = [T((y + i, x + j)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    nb = [v for v in nb if v not in (SEA_R, PORT, SETTLE, WASTE)]
    if nb:
        sett_of[max(set(nb), key=nb.count)] = (y, x)
touched = {T((y, x)) for y, x in zip(*np.where(ndimage.binary_dilation(m, iterations=1) & prov & ~m))}
moved = 0
for col in touched:
    if col not in sett_of:
        continue
    mm = is_(reg, col); sy, sx = sett_of[col]; mm[sy, sx] = True
    lb, k = ndimage.label(mm, structure=np.ones((3, 3)))
    if k <= 1:
        continue
    orphan = mm & (lb != lb[sy, sx])
    reg[orphan] = WASTE; moved += int(orphan.sum())
print(f"to Wasteland: under the Sahara {int((a & ~keep).sum())}, west of it {int((b & ~keep).sum())}, southern desert {int((c & ~keep).sum())}; orphans {moved}")
if not DRY:
    tga_write(os.path.join(BASE, "map_regions.tga"), reg, rh, rt)
    print("written")
