"""East / Arabia polish (2026-11-13), in place on the 1674x887 map.
usage: python polish_east.py <base_dir> [--dry]
1. the far-eastern desert: its border wanders (it bites up to ~26 tiles into the old strip, never near a settlement)
   and everything beyond it is hopeless desert - impassable dunes, gobi plateaus, rock ridges, dry salt pans; a
   frozen waste in the far north. Province tiles beyond the border become Wasteland.
2. India: the old map's bottom row (661) no longer shows as a straight line (terrain interlocks across it).
3. Arabia: the whole southern / eastern coast becomes a green, passable belt (Tihama, Yemen highlands, Hadramaut
   with its wadi, Mahra, Dhofar, the Omani coast); the Rub al Khali keeps its sand sea but gets ragged edges.
"""
import sys
import numpy as np
from scipy import ndimage
import worldlib as wl
from worldlib import *

BASE = sys.argv[1]; DRY = "--dry" in sys.argv
W = wl.World(BASE, seed=2026)
reg, hei, gro, cli = W.reg, W.hei, W.gro, W.cli
VH, VW, TH, TW = W.VH, W.VW, W.TH, W.TW
xt, rt = W.VX / 2.0, W.VY / 2.0
n = W.n01
sea = W.vsea(); land = ~sea

# ================================================================ 1. the far-eastern desert
rows = np.arange(TH)
d1 = ndimage.gaussian_filter1d(W.rng.standard_normal(TH), 22); d1 /= d1.std()
d2 = ndimage.gaussian_filter1d(W.rng.standard_normal(TH), 5); d2 /= d2.std()
D = np.clip(10 + 11 * d1 + 3 * d2, -12, 28)                     # negative: the old lands run out past the old edge                          # tiles the desert bites into the old strip
B = 1624 - D
for y, x in zip(*np.where(is_(reg, SETTLE))):                     # never within 8 tiles of a settlement
    if x > 1540:
        lo_, hi_ = max(0, y - 10), min(TH, y + 11)
        B[lo_:hi_] = np.maximum(B[lo_:hi_], x + 8)
for x, y in W.res:
    if x > 1540:
        B[max(0, y - 2):y + 3] = np.maximum(B[max(0, y - 2):y + 3], x + 3)
# where a settlement holds the border back, it still wanders (and may even run out past the old edge)
wob = ndimage.gaussian_filter1d(W.rng.standard_normal(TH), 4); wob = np.abs(wob / wob.std())
B = B + 3.5 * wob
B = ndimage.gaussian_filter1d(ndimage.maximum_filter1d(B, 9), 4)     # clamps ramp in and out (no steps)
B = np.minimum(B, 1638)
s1 = ndimage.gaussian_filter1d(W.rng.standard_normal(TW), 12); s1 /= s1.std()
S = 668 + 7 * s1                                                   # southern end (India's provinces reach the edge below)
Bv = np.interp(rt[:, 0], rows + 0.5, B)[:, None] + 1.6 * W.nz(4)
NORTH = 26 + 7 * W.nz(10)
DES = land & (xt >= Bv) & (rt < S[np.clip(xt.astype(int), 0, TW - 1)]) & (rt > NORTH)
# where the border runs east of the old edge (x 1624), the old lands continue: mirror their terrain outwards
ext = land & (xt >= 1624) & (xt < Bv) & (rt < 675) & (rt > NORTH)
mx = np.clip(np.round(2 * (2 * 1624 - xt) - 3 * np.abs(W.nz(3))), 0, VW - 1).astype(int)
for A_ in (gro, cli, hei):
    A_[ext] = A_[W.VY[ext], mx[ext]]
et = ext[1::2, 1::2][:TH, :TW] & is_(reg, WASTE)
ey, ex = np.where(et)
src_c = reg[ey, np.clip(2 * 1624 - ex - 1, 0, TW - 1)]
okc = ~((src_c == 0).all(-1) | (src_c == 255).all(-1) | (src_c == 1).all(-1) | ((src_c[:, 0] == 41) & (src_c[:, 1] == 140) & (src_c[:, 2] == 233)))
reg[ey[okc], ex[okc]] = src_c[okc]
W.report.append(f"  provinces run out past the old edge on {int(okc.sum())} tiles")
# hopeless desert: everything impassable, but varied
wav_dir = np.radians(28)
u_ = xt * np.cos(wav_dir) + rt * np.sin(wav_dir); v_ = -xt * np.sin(wav_dir) + rt * np.cos(wav_dir)
dune = np.sin(v_ * 2 * np.pi / 3.2 + 1.3 * W.nz(10) + 0.5 * W.nz(3)) * 0.5 + 0.5
star = np.clip(1 - np.abs(W.nz(2.5)), 0, 1)
gobi = n(16) > 0.6                                                # stony plateaus
rg_ = ndimage.gaussian_filter(W.rng.standard_normal((VH, VW)), (3.0, 9.0)); rg_ /= rg_.std()
rockr = (1 - np.abs(rg_)) > 0.93                                  # thin rock ridges
pan = n(9) > 0.8                                                  # dry salt pans
east = np.clip((xt - Bv) / 30.0, 0, 1)
base_h = 45 + 25 * east + 12 * W.nz(20)
h_ = base_h + np.where(gobi, 6 + 4 * W.nz(3), 10 * dune * (0.6 + 0.6 * star))
h_ = np.where(rockr & ~pan, h_ + 30 + 20 * n(2), h_)
h_ = np.where(pan & ~gobi, base_h - 14, h_)
# the edge: heights ease from the old land into the desert over ~6 tiles
dB = np.clip((xt - Bv) / 6.0, 0, 1)
h_ = hei[..., 0] * (1 - dB) + h_ * dB
cold = rt < 150 + 30 * W.nz(30) + 10 * W.nz(8)
gro[DES] = IMPASS
gro[DES & rockr & ~pan] = MNT_LO
gro[DES & rockr & ~pan & (n(3) > 0.75)] = MNT_HI
cli[DES] = SANDY
cli[DES & gobi] = ROCKY
cli[DES & pan] = SEMI
cli[DES & cold] = PERMA
cli[DES & cold & rockr] = SNOWMT
hh = np.clip(np.round(h_), 3, 230).astype(np.uint8)
hei[DES] = np.stack([hh] * 3, -1)[DES]
# just inside the border: a strip of passable sand / scrub so the step is not abrupt
pre = land & ~DES & (xt >= Bv - 8 - 3 * W.nz(6)) & (xt > 1560) & (rt < S[np.clip(xt.astype(int), 0, TW - 1)]) & (rt > NORTH)
soft = pre & ~is_(gro, MNT_HI) & ~is_(gro, MNT_LO) & ~cold & ~W.tiles_to_v(W.protect(sett_r=1, port_r=2, res_r=1))
cli[soft & (n(5) > 0.35)] = SANDY
gro[soft & is_(gro, DENSE)] = SPARSE
gro[soft & (n(4) > 0.8)] = IMPASS
# province tiles beyond the border -> Wasteland (settlement / port / resource tiles never)
dt = DES[1::2, 1::2][:TH, :TW]
pt = W.protect(sett_r=2, port_r=2, res_r=1)
w_ = dt & W.prov_tiles() & ~pt
reg[w_] = WASTE
W.report.append(f"east desert: {int(DES.sum())} vertices, {int(w_.sum())} province tiles -> Wasteland, border bites {D.min():.0f}..{D.max():.0f} tiles")
W.report.append(f"  orphans re-homed: {W.rehome_orphans(touched=ndimage.binary_dilation(w_ | et, iterations=3))}")

# ================================================================ 2. India: the old bottom row
ib = land & (np.abs(W.VY - 1323) < 16 + 4 * W.nz(8)) & (xt > 1500) & (xt < 1640)
wl.warp_seam(W, ib, amp=12, sigma=8, seed=661, heights=False)
hs_ = ndimage.gaussian_filter(hei[..., 0].astype(float), 4)
hb = ib & (np.abs(W.VY - 1323) < 8)
hei[hb] = np.stack([np.clip(hs_, 1, 250).astype(np.uint8)] * 3, -1)[hb]

# ================================================================ 3. Arabia: the green coast
AR = land & (xt > 1098) & (xt < 1432) & (rt > 588) & (rt < 715)
# the Arabian sea coast only (not the Persian Gulf side north of Oman): distance to sea from the south / east
dsea = ndimage.distance_transform_edt(land) / 2.0                 # tiles
belt_w = np.maximum(13 + 4 * W.nz(14) + 1.5 * W.nz(4), 9)
xw = xt + 10 * W.nz(16) + 3 * W.nz(5)                              # wandering zone limits
gulf = (rt + 6 * W.nz(12) < 640) & (xw > 1180) & (xw < 1345)        # the Gulf shore keeps its own look
BELT = AR & (dsea < belt_w) & ~gulf
inner = AR & (dsea >= belt_w) & (dsea < belt_w + 6 + 2 * W.nz(6)) & ~gulf
yemen = xw < 1180
hadr = (xw >= 1180) & (xw < 1290)
dhof = (xw >= 1290) & (xw < 1350)
oman = xw >= 1350
mount = is_(gro, MNT_HI) | is_(gro, MNT_LO)
hv = hei[..., 0].astype(float)
newh = hv.copy()
f = 0.6 * W.nz(18) + 0.3 * W.nz(6) + 0.15 * W.nz(2)
# --- coast plain, green everywhere
cp = BELT & (dsea < 5 + 2 * W.nz(8))
gro[cp] = LOWF; gro[cp & (n(4) > 0.5)] = MEDF; gro[cp & (f > 0.7)] = SPARSE      # palm groves
gro[cp & (n(6) > 0.82)] = HIGHF
cli[cp] = TROP; cli[cp & (n(9) < 0.38)] = SEMI
# --- behind the coast: by region
up = BELT & ~cp
# Yemen: terraced highlands, ridges with gaps
yh = up & yemen
newh = np.where(yh, np.maximum(newh, 40 + 60 * np.clip((dsea - 4) / 10, 0, 1) + 20 * W.nz(5)), newh)
gro[yh] = HILLS; gro[yh & (n(3) > 0.55)] = MEDF; gro[yh & (n(5) > 0.7)] = LOWF
rid = (1 - np.abs(W.nz(4))) > 0.9
gro[yh & rid & (dsea > 6)] = MNT_LO
cli[yh] = HIGHL; cli[yh & (n(6) > 0.6)] = TROP
# Hadramaut: the jol (stony plateau) with the long green wadi inside it
hd = up & hadr
gro[hd] = WILD; gro[hd & (n(3) > 0.6)] = HILLS
cli[hd] = ROCKY
newh = np.where(hd, newh + 18 + 8 * W.nz(4), newh)
wadi_d = np.abs(dsea - (9 + 1.5 * W.nz(16)))
wadi = hd & (wadi_d < 1.6 + 0.6 * W.nz(5))
gro[wadi] = HIGHF; gro[wadi & (n(2) > 0.55)] = SPARSE; cli[wadi] = TROP
newh = np.where(wadi, newh - 14, newh)
# Mahra / Dhofar: monsoon-green hills
dh = up & (dhof | (hadr & (xw > 1265)))
gro[dh] = MEDF; gro[dh & (f > 0.35)] = SPARSE; gro[dh & (n(4) > 0.7)] = HILLS
cli[dh] = TROP
newh = np.where(dh, newh + 20 * np.clip((dsea - 3) / 6, 0, 1), newh)
# Oman: the Batinah palms and wadis below the Hajar
om = up & oman & ~mount
gro[om] = LOWF; gro[om & (f > 0.5)] = SPARSE; gro[om & (n(5) > 0.65)] = HILLS
cli[om] = SEMI; cli[om & (f > 0.3)] = TROP
# --- the inner fringe: steppe / stony desert, passable
gro[inner & ~mount] = WILD; cli[inner & ~mount] = SEMI
cli[inner & ~mount & (n(7) > 0.55)] = ROCKY
gro[inner & ~mount & (n(4) > 0.78)] = HILLS
# --- the Rub al Khali: its impassable sand sea, with ragged edges instead of straight ones
rub0 = AR & is_(gro, IMPASS)
box = land & (xt > 1098) & (xt < 1432) & (rt > 540) & (rt < 715)
_imp = (is_(gro, IMPASS) & box).astype(float)
_wy, _wx = 16 * W.nz(24) + 4 * W.nz(8), 16 * W.nz(24) + 4 * W.nz(8)     # a large, smooth displacement of the outline
_imp = ndimage.map_coordinates(_imp, [np.clip(W.VY + _wy, 0, VH - 1), np.clip(W.VX + _wx, 0, VW - 1)], order=1)
rubf = ndimage.gaussian_filter(_imp, 3) + 0.12 * W.nz(5)
imp0 = is_(gro, IMPASS) & box
rub = box & (rubf > 0.5) & ~BELT & ~inner & ~mount
rub &= ndimage.binary_dilation(imp0, iterations=24)                 # ragged, but close to the old sand sea
rub |= ndimage.binary_erosion(imp0, iterations=24) & ~BELT & ~inner
# passable pockets enclosed by the sand sea are sand sea too (no tunnels to them)
lb, k = ndimage.label(box & ~rub & land)
szl = np.bincount(lb.ravel()); szl[0] = 10 ** 9
touch_edge = np.unique(np.concatenate([lb[ndimage.binary_dilation(~box) & box], lb[BELT | inner]]))
pocket = (szl[lb] < 2500) & ~np.isin(lb, touch_edge) & (lb > 0)
rub |= pocket
lost = box & is_(gro, IMPASS) & ~rub
gro[lost] = WILD; cli[lost] = SANDY; cli[lost & (n(6) > 0.6)] = ROCKY
gro[rub] = IMPASS; cli[rub] = SANDY
W.report.append(f"Arabia: green coast {int(cp.sum())} v, uplands {int(up.sum())} v (Yemen {int(yh.sum())}, Hadramaut {int(hd.sum())}, wadi {int(wadi.sum())}, "
                f"Dhofar {int(dh.sum())}, Oman {int(om.sum())}); Rub al Khali {int(rub0.sum())} -> {int(rub.sum())} v")
newh = np.clip(np.round(newh), 1, 230).astype(np.uint8)
chh = (BELT | inner) & land
hei[chh] = np.stack([newh] * 3, -1)[chh]
# keep the coast low (beach)
sea = W.vsea(); dsv = ndimage.distance_transform_edt(~sea)
near = AR & ~sea & (dsv <= 3)
hn = np.minimum(hei[..., 0], 1 + 2 * dsv).astype(np.uint8)
hei[near] = np.stack([hn] * 3, -1)[near]

W.repair_connectivity(box=(1090, 1674, 0, 887), label="east")
print("\n".join(W.report))
print("rivers 2x2 / wet:", W.check_rivers())
if not DRY:
    W.write(); print("written")
