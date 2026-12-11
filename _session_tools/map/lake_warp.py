"""Warp the shorelines of the inland lakes in the east strip (2026-11-13): Balkhash, Issyk-Kul, the Kazakh salt lakes.
usage: python lake_warp.py <base_dir> [--dry]
Per lake: signed distance to the shore + smooth noise (about +-2 tiles) gives the new water outline at vertex level.
Only wasteland / water tiles may change; river tiles stay land and every river mouth keeps its water neighbour.
New water copies the lake's own look; new land copies the nearest existing land pixel (ground, climate, height).
"""
import sys, os
import numpy as np
from scipy import ndimage

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
rng = np.random.default_rng(7707)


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
SEA_R, WASTE = np.array((41, 140, 233), np.uint8), np.array((1, 1, 1), np.uint8)


def nz(sigma):
    a = ndimage.gaussian_filter(rng.standard_normal((VH, VW)), sigma)
    return a / a.std()


water = (hei[..., 0] == 0) & (hei[..., 1] == 0)
lab, n = ndimage.label(water, structure=np.ones((3, 3)))
sizes = np.bincount(lab.ravel())
lakes = []
for i in range(1, n + 1):
    ys, xs = np.where(lab == i)
    if xs.min() >= 2 * 1020 + 20 and sizes[i] < 30000 and ys.mean() / 2 < 119 + (58 - 30) * 14.8:   # inland lakes only (no cut-off sea at the south edge)
        lakes.append(i)
tile_ok = (reg == WASTE).all(-1) | (reg == SEA_R).all(-1)              # tiles allowed to change
vok = np.zeros((VH, VW), bool)
vok[:2 * TH, :2 * TW] = ndimage.binary_erosion(tile_ok, iterations=1).repeat(2, 0).repeat(2, 1)
riv_t = fea.any(-1)
riv_v = np.zeros((VH, VW), bool)
for y, x in zip(*np.where(riv_t)):
    riv_v[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
# river mouths: river end tiles with a water tile next to them -> that water tile stays water
must_water = np.zeros((VH, VW), bool)
nb = sum(np.roll(np.roll(riv_t, a, 0), b, 1) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
twater = (reg == SEA_R).all(-1)
for y, x in zip(*np.where(riv_t & (nb == 1))):
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        yy, xx = y + a, x + b
        if 0 <= yy < TH and 0 <= xx < TW and twater[yy, xx] and xx >= 1020:
            must_water[2 * yy:2 * yy + 3, 2 * xx:2 * xx + 3] = True
noise = 1.5 * nz(3.0) + 0.7 * nz(1.2)
new_water = water.copy()
zone = np.zeros((VH, VW), bool)
report = []
for i in lakes:
    m = lab == i
    box = ndimage.binary_dilation(m, iterations=8)
    zone |= box
    d = ndimage.distance_transform_edt(m) - ndimage.distance_transform_edt(~m)
    nm = (d + noise > 0) & box & vok & ~riv_v
    nm |= must_water & box
    nm = ndimage.binary_closing(ndimage.binary_opening(nm, iterations=1), iterations=1) & vok & ~riv_v | (nm & must_water)
    nm = ndimage.binary_fill_holes(nm)
    lb, k = ndimage.label(nm, structure=np.ones((3, 3)))
    if k > 1:                                                          # keep the main body (and any river-mouth water)
        big = np.bincount(lb.ravel())[1:].argmax() + 1
        nm = (lb == big) | (must_water & box & nm)
    new_water[box] = (new_water[box] & ~m[box]) | nm[box]
    report.append(f"lake #{i}: {int(m.sum())} -> {int(nm.sum())} water px")
gain = new_water & ~water
lose = water & ~new_water
# new water: the lake's own look (nearest existing water pixel)
_, (wy, wx) = ndimage.distance_transform_edt(~water, return_indices=True)
hei[gain] = hei[wy[gain], wx[gain]]; gro[gain] = gro[wy[gain], wx[gain]]; cli[gain] = cli[wy[gain], wx[gain]]
# new land: the nearest existing land pixel
_, (ly, lx) = ndimage.distance_transform_edt(water, return_indices=True)
hei[lose] = hei[ly[lose], lx[lose]]; gro[lose] = gro[ly[lose], lx[lose]]; cli[lose] = cli[ly[lose], lx[lose]]
# tiles follow their centre vertex
cv = new_water[2 * np.arange(TH) + 1][:, 1::2][:, :TW]
zt = zone[2 * np.arange(TH) + 1][:, 1::2][:, :TW]
ch_t = tile_ok & zt & (cv != twater)                    # only tiles around the warped lakes
reg[ch_t & cv] = SEA_R
reg[ch_t & ~cv] = WASTE
report.append(f"water gained {int(gain.sum())} px, lost {int(lose.sum())} px, tiles changed {int(ch_t.sum())}")
print("\n".join(report))
if not DRY:
    for f, a in zip(names[:4], (reg, hei, gro, cli)):
        tga_write(os.path.join(BASE, f), a, L[f][1], L[f][2])
    print("written")
