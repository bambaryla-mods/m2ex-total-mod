"""Smooth the straight height ledge where the north strip meets the old map (vertex rows 169/170) (2026-11-13).
usage: python smooth_north_seam.py <base_dir> [--dry]
Land vertices in a ragged band around the seam are blended with a vertically smoothed copy of the heights.
Water, its 3-vertex shore ring and high mountains are left alone.
"""
import sys, os
import numpy as np
from scipy import ndimage

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
SEAM = 169.5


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


hp = os.path.join(BASE, "map_heights.tga")
hei, hh, ht = tga_read(hp)
gro = tga_read(os.path.join(BASE, "map_ground_types.tga"))[0]
VH, VW = hei.shape[:2]
water = (hei[..., 0] == 0) & (hei[..., 1] == 0)
h = hei[..., 0].astype(float)
# smoothed copy computed from land only (water does not pull heights down)
lw = (~water).astype(float)
hs = ndimage.gaussian_filter1d(np.where(water, 0, h), 7, axis=0) / np.maximum(ndimage.gaussian_filter1d(lw, 7, axis=0), 1e-6)
rng = np.random.default_rng(1701)
half = 14 + 7 * ndimage.gaussian_filter1d(rng.standard_normal(VW), 25) / 0.08          # ragged band half-height
half = np.clip(half, 6, 30)
r = np.arange(VH)[:, None]
w = np.clip(1 - np.abs(r - SEAM) / half[None, :], 0, 1)
w = w * w * (3 - 2 * w)
ok = ~ndimage.binary_dilation(water, iterations=3) & ~(gro == np.array((196, 128, 128), np.uint8)).all(-1)
new = np.where(ok, h * (1 - w) + hs * w, h)
step_before = np.abs(h[170, :] - h[169, :])[ok[170] & ok[169]].mean()
step_after = np.abs(new[170, :] - new[169, :])[ok[170] & ok[169]].mean()
nv = np.clip(np.round(new), 1, 255).astype(np.uint8)
changed = ok & (nv != hei[..., 0])
for k in range(3):
    hei[..., k] = np.where(changed, nv, hei[..., k])
print(f"seam step {step_before:.2f} -> {step_after:.2f}, vertices changed {int(changed.sum())}")
if not DRY:
    tga_write(hp, hei, hh, ht)
    print("written")
