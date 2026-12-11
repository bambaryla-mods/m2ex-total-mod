"""South America polish (2026-11-13), in place on the 1674x887 map.
usage: python polish_sa.py <base_dir> [--dry]
- the Africa -> South America transition: no straight line; savanna tongues and forest fingers interlock along a
  wandering front, and the old provinces' straight southern borders are redrawn
- the south (Amazonia and around) gets real variety: rainforest massifs with clearings, llanos, tepui mesas,
  cerrado plateaus (chapadas), caatinga inselbergs, Atlantic forest, Andean cloud forest, gentle relief
- rivers: the Amazon with Ucayali, Japura, Negro, Madeira, Tapajos, Xingu; Tocantins and Parnaiba to the sea;
  fords on every river (each province crossed by a river gets one, and no stretch longer than ~20 tiles)
SA projection (extend_americas.py v2): lat = 12.5 - (row - 520)/14.8, lon = -79.5 + (x - 420)/(14.8 cos lat).
"""
import sys
import numpy as np
from scipy import ndimage
import worldlib as wl
from worldlib import *

BASE = sys.argv[1]; DRY = "--dry" in sys.argv
W = wl.World(BASE, seed=1500)
reg, hei, gro, cli, fea = W.reg, W.hei, W.gro, W.cli, W.fea
VH, VW, TH, TW = W.VH, W.VW, W.TH, W.TW
xt, rt = W.VX / 2.0, W.VY / 2.0
la = 12.5 - (rt - 520) / 14.8
lo = -79.5 + (xt - 420) / (14.8 * np.cos(np.radians(np.clip(la, -60, 60))))
law = la + 1.3 * W.nz(34) + 0.45 * W.nz(10) + 0.12 * W.nz(3)   # warped coordinates: no geometric zone edges
low = lo + 1.8 * W.nz(34) + 0.6 * W.nz(10) + 0.15 * W.nz(3)


def sa_tile(lon, lat):
    return int(round(420 + (lon + 79.5) * 14.8 * np.cos(np.radians(lat)) - 0.5)), int(round(520 + (12.5 - lat) * 14.8 - 0.5))


sea = W.vsea(); land = ~sea
hv = hei[..., 0].astype(float)
mount = is_(gro, MNT_HI) | is_(gro, MNT_LO)
desert = is_(gro, IMPASS) & is_(cli, SANDY) & (rt > 820)
_e1, _e2 = 10 * W.nz(14) + 3 * W.nz(4), 10 * W.nz(14) + 3 * W.nz(4)
SAZ = land & (rt >= 535) & (xt >= 372) & (xt < 1100) & ~((xt + _e1 > 975) & (rt + _e2 < 668)) & ~((xt + _e2 < 480) & (rt + _e1 < 612)) & ~desert
prot = W.protect(sett_r=1, port_r=2, res_r=1)
prot_v = W.tiles_to_v(prot)
n = lambda s: W.n01(s)

# ================================================================ 1. the front: savanna -> forest
cols = np.arange(VW)
tb1 = ndimage.gaussian_filter1d(W.rng.standard_normal(VW), 50); tb1 /= tb1.std()
tb2 = ndimage.gaussian_filter1d(W.rng.standard_normal(VW), 12); tb2 /= tb2.std()
TB = 602 + 24 * tb1 + 8 * tb2                                  # tile row of the front, per vertex column
Z = (rt - TB[None, :]) / 26.0 + 0.6 * W.nz(12) + 0.25 * W.nz(3)
paint = SAZ & (Z > -1.35 + 0.45 * W.nz(6)) & ~mount
sav = paint & (Z < 0)
for_ = paint & (Z >= 0)

# savanna (Sahel-like grass turning green toward the forest)
cli[sav] = np.where(((Z + 0.45 * W.nz(8)) < -0.45)[..., None], np.array(SEMI, np.uint8), np.array(TROP, np.uint8))[sav]
g_ = np.full((VH, VW, 3), LOWF, np.uint8)
g_[n(5) > 0.56] = MEDF
g_[(n(7) < 0.33) & (Z < -0.55)] = WILD
g_[n(6) > 0.74] = SPARSE                                        # tree clumps
keep_g = is_(gro, HILLS) | is_(gro, SWAMP)
gro[sav & ~keep_g] = g_[sav & ~keep_g]

# ================================================================ 2. forest lands: regional variety
big, mid, sml = W.nz(30), W.nz(10), W.nz(3)
f = 0.42 * big + 0.45 * mid + 0.2 * sml                      # mid-scale patches: woods and clearings, not walls
amaz = for_ & (law < 3) & (law > -10.5) & (low > -75) & (low < -48.5)
llan = for_ & (law >= 3.5) & (low > -73) & (low < -62)
guia = for_ & (law >= 1.5) & (low >= -64) & (low < -51)
cerr = for_ & (law < -5.5) & (low > -57) & (low < -44)
caat = for_ & (law < -2.5) & (low >= -44)
yung = for_ & (low <= -73.5)
rest = for_ & ~(amaz | llan | guia | cerr | caat | yung)


def paint_forest(m, dense_t, sparse_t, clim, open_g=HIGHF, alt_g=MEDF):
    sel = m & ~keep_g
    cli[m] = clim
    gro[sel] = open_g
    gro[sel & (n(5) > 0.6)] = alt_g
    gro[sel & (f > sparse_t)] = SPARSE
    gro[sel & (f > dense_t)] = DENSE


paint_forest(amaz | rest, 0.78, -0.45, TROP)                      # rainforest massifs, clearings between
paint_forest(guia, 1.0, 0.1, TROP)
paint_forest(yung, 0.7, -0.35, HIGHL)                            # cloud forest on the Andes' flank
# llanos: open grass, gallery woods later
sel = llan & ~keep_g
cli[llan] = SEMI; gro[sel] = LOWF; gro[sel & (n(6) > 0.6)] = WILD; gro[sel & (f > 0.75)] = SPARSE
cli[llan & (n(9) > 0.62)] = TROP
# cerrado: scrub savanna with twisted trees, chapada plateaus
sel = cerr & ~keep_g
cli[cerr] = SEMI; gro[sel] = WILD; gro[sel & (n(4) > 0.5)] = LOWF; gro[sel & (f > 0.25)] = SPARSE
cli[cerr & (n(10) > 0.66)] = TROP
# caatinga: dry thorn scrub
sel = caat & ~keep_g
cli[caat] = SEMI; gro[sel] = WILD; gro[sel & (f > 0.45)] = SPARSE; gro[sel & (n(5) < 0.3)] = LOWF
# Atlantic forest strip along the eastern coast
dco = ndimage.distance_transform_edt(land)
atl = for_ & (low > -42) & (law < -3) & (dco < 14 + 6 * W.nz(8)) & ~keep_g
cli[atl] = TROP; gro[atl] = SPARSE; gro[atl & (f > 0.8)] = DENSE; gro[atl & (n(4) > 0.7)] = HIGHF
W.report.append(f"zones (vertices): savanna {int(sav.sum())}, amazon {int(amaz.sum())}, guiana {int(guia.sum())}, llanos {int(llan.sum())}, "
                f"cerrado {int(cerr.sum())}, caatinga {int(caat.sum())}, yungas {int(yung.sum())}, atlantic {int(atl.sum())}")

# ================================================================ 3. relief and landforms
newh = hv.copy()
flat = (sav | for_) & (hv < 90)
roll = 9 * W.nz(14) + 4 * W.nz(5) + 1.5 * W.nz(1.5)
newh = np.where(flat, np.maximum(3, newh + roll), newh)


def blobs(mask_area, count, r0, r1, seed):
    rg = np.random.default_rng(seed); out = np.zeros((VH, VW))
    ys, xs = np.where(mask_area)
    if len(ys) == 0:
        return out
    for _ in range(count):
        k = rg.integers(len(ys)); cy, cx = ys[k], xs[k]; r = rg.uniform(r0, r1)
        y0, y1, x0, x1 = max(0, int(cy - 3 * r)), min(VH, int(cy + 3 * r)), max(0, int(cx - 3 * r)), min(VW, int(cx + 3 * r))
        gy, gx = np.mgrid[y0:y1, x0:x1]
        e = rg.uniform(0.6, 1.0)
        d = np.sqrt(((gy - cy) / (r * e)) ** 2 + ((gx - cx) / r) ** 2) + 0.35 * W.nz(2, gy.shape)
        out[y0:y1, x0:x1] = np.maximum(out[y0:y1, x0:x1], np.clip(1.6 - d, 0, 1))
    return out


# tepuis: flat-topped table mountains with sheer walls (Guiana highlands)
tep = blobs(guia & ~prot_v & (law > 3) & (low > -65) & (low < -59), 9, 4, 9, 11) * (guia & ~prot_v)
newh = np.where(tep > 0.05, np.maximum(newh, newh + 70 * np.clip(tep * 3, 0, 1) + 12 * tep), newh)
gro[tep > 0.35] = MNT_LO; cli[tep > 0.35] = HIGHL
gro[(tep > 0.05) & (tep <= 0.35)] = HILLS
# chapadas: low plateaus with escarpments (cerrado)
cha = blobs(cerr & ~prot_v, 14, 6, 14, 12) * (cerr & ~prot_v)
newh = np.where(cha > 0.05, newh + 26 * np.clip(cha * 2.5, 0, 1), newh)
gro[(cha > 0.05) & (cha < 0.4)] = HILLS
# caatinga inselbergs: lone granite domes
ins = blobs(caat & ~prot_v, 26, 1.5, 3.5, 13) * (caat & ~prot_v)
newh = np.where(ins > 0.05, newh + 45 * ins, newh)
gro[ins > 0.55] = MNT_LO; gro[(ins > 0.1) & (ins <= 0.55)] = HILLS; cli[ins > 0.1] = ROCKY
# hill country on the Brazilian shield north of the Amazon
hc = guia & (n(8) > 0.68) & (tep < 0.05) & ~prot_v
gro[hc & ~is_(gro, DENSE)] = HILLS; newh = np.where(hc, newh + 18 * n(3), newh)
W.report.append(f"tepuis {int((tep > 0.35).sum())} v, chapadas {int((cha > 0.05).sum())} v, inselbergs {int((ins > 0.1).sum())} v")

# ================================================================ 4. rivers
RIVERS = [
    ("Amazon", [(-76.6, -4.9), (-75.3, -4.6), (-73.5, -4.3), (-71.5, -4.2), (-69.8, -3.9), (-67.8, -3.3), (-65.8, -3.2),
                (-64.0, -3.7), (-62.0, -3.5), (-60.0, -3.2), (-58.4, -3.1), (-56.5, -2.3), (-54.7, -2.4), (-53.0, -1.8),
                (-51.6, -1.1), (-50.4, -0.4)], None),
    ("Ucayali", [(-74.4, -9.6), (-74.2, -8.0), (-73.9, -6.6), (-73.6, -5.3), (-73.5, -4.5)], "Amazon"),
    ("Japura", [(-72.8, 0.2), (-71.0, -0.8), (-69.3, -1.5), (-67.4, -2.3), (-65.5, -2.9)], "Amazon"),
    ("Negro", [(-67.6, 1.9), (-67.1, 0.4), (-65.6, -0.4), (-63.4, -0.9), (-61.6, -2.2), (-60.3, -3.0)], "Amazon"),
    ("Madeira", [(-65.3, -9.6), (-64.0, -8.8), (-62.6, -7.6), (-61.2, -6.0), (-60.0, -4.6), (-59.0, -3.5)], "Amazon"),
    ("Tapajos", [(-57.6, -9.5), (-56.8, -7.6), (-56.1, -5.8), (-55.4, -3.8), (-54.9, -2.6)], "Amazon"),
    ("Xingu", [(-53.1, -9.6), (-52.9, -7.4), (-52.6, -5.2), (-52.2, -3.2), (-51.9, -1.7)], "Amazon"),
    ("Tocantins", [(-48.0, -9.6), (-48.3, -7.4), (-48.9, -5.3), (-49.4, -3.3), (-49.0, -1.6), (-48.4, -0.9)], None),
    ("Parnaiba", [(-45.6, -9.6), (-44.6, -7.6), (-43.3, -5.6), (-42.4, -3.9), (-41.8, -2.6)], None),
]
sea_t = W.vsea()[1::2, 1::2][:TH, :TW] | is_(reg, SEA_R)
riv_t = W.river_block() | is_(fea, FORD)
forbid = prot | (riv_t & False)
imp_cost = np.where(W.imp_tiles(), 2.0, 0.0) + np.where(is_(W.cg(), HILLS), 1.0, 0.0)
lab_s, _ = ndimage.label(W.vsea()); szs = np.bincount(lab_s.ravel()); szs[0] = 0
openv = szs[lab_s] > 20000
paths = {}
for name, wps, into in RIVERS:
    pts = []
    for lon_, lat_ in wps:
        x_, y_ = sa_tile(lon_, lat_)
        pts.append((x_, y_))
    # waypoints must be valid land tiles: move each to the nearest free land tile
    riv_t = W.river_block() | is_(fea, FORD)
    ok = ~sea_t & ~prot & ~ndimage.binary_dilation(riv_t)
    _, (iy, ix) = ndimage.distance_transform_edt(~ok, return_indices=True)
    pts = [(int(ix[y_, x_]), int(iy[y_, x_])) for x_, y_ in pts]
    stop = None
    if into:
        rv_now = W.river_block() | is_(fea, FORD)
        stop = ndimage.binary_dilation(rv_now, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & ~rv_now
    else:
        # the mouth: the nearest open-sea tile to the last waypoint, river ends on the land tile next to it
        ex, ey = pts[-1]
        st = sea_t & openv[1::2, 1::2][:TH, :TW]
        _, (sy, sx) = ndimage.distance_transform_edt(~st, return_indices=True)
        pts.append((int(sx[ey, ex]), int(sy[ey, ex])))
    fb = forbid | (W.river_block() | is_(fea, FORD))
    big_r = name in ("Amazon",)
    mc = wl.meander_cost(W, pts if into else pts[:-1], amp=2.6 if big_r else 1.8, wave=13 if big_r else 9, seed=sum(map(ord, name)))
    path = W.river_path([pts[0], pts[-1]], fb, cost_extra=mc + 0.5 * imp_cost, stop_at=stop)
    if not into:
        path = [p for p in path if not sea_t[p]]
        while path and not any(sea_t[path[-1][0] + a, path[-1][1] + b] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            path.pop()
    for y_, x_ in path:
        fea[y_, x_] = RIVER
    fea[path[0]] = SOURCE
    paths[name] = path
    W.report.append(f"river {name}: {len(path)} tiles, source {path[0][::-1]}, end {path[-1][::-1]}{' -> ' + into if into else ' (sea)'}")

# fords: one in every province stretch of >= 3 tiles, and no run longer than ~20 tiles without one
nf = 0
for name, path in paths.items():
    run, last_ford = [], -99
    owners = [W.T(p) for p in path]
    i = 0
    while i < len(path):
        j = i
        while j + 1 < len(path) and owners[j + 1] == owners[i]:
            j += 1
        if j - i + 1 >= 3 and owners[i] not in NONLAND:
            k = (i + j) // 2
            if 0 < k < len(path) - 1:
                fea[path[k]] = FORD; nf += 1
        i = j + 1
    cnt = 0
    for k in range(1, len(path) - 1):
        cnt = 0 if is_(fea[path[k]][None], FORD)[0] else cnt + 1
        if cnt >= 20:
            fea[path[k]] = FORD; nf += 1; cnt = 0
W.report.append(f"fords: {nf}")

# river banks: gallery forest in the savanna, varzea (flooded forest, swamp) in the lowlands, a shallow valley
rvt = np.zeros((TH, TW), bool)
for p in paths.values():
    for y_, x_ in p:
        rvt[y_, x_] = True
rvv = W.tiles_to_v(rvt)
drv = ndimage.distance_transform_edt(~rvv)
bank = (drv < 5 + 3 * n(5)) & (sav | for_) & ~mount & ~prot_v & (tep < 0.05) & (ins < 0.1)
gro[bank & (sav | llan | cerr | caat)] = SPARSE; cli[bank & (sav | llan | cerr | caat)] = TROP
gro[bank & (sav | llan | cerr | caat) & (n(3) > 0.62)] = HIGHF
var = bank & (amaz | rest) & (newh < 40)
gro[var] = HIGHF; gro[var & (n(3) > 0.55)] = SPARSE; gro[var & (n(4) > 0.72) & (drv > 2)] = SWAMP
valley = (drv < 7) & (sav | for_) & ~mount
sm = ndimage.gaussian_filter(newh, 6)
newh = np.where(valley, np.minimum(newh, np.maximum(2, sm - 6 + drv)), newh)
gro[rvv & ~mount & is_(gro, DENSE)] = SPARSE

# ================================================================ 5. write heights, keep settlements open
newh = np.clip(np.round(newh), 1, 250).astype(np.uint8)
ch = (sav | for_ | (tep > 0.05)) & land
hei[ch] = np.stack([newh] * 3, -1)[ch]
pv1 = W.tiles_to_v(W.protect(sett_r=1, port_r=1, res_r=0))
for c, to in ((DENSE, SPARSE), (MNT_LO, HILLS), (MNT_HI, HILLS), (IMPASS, WILD)):
    m = pv1 & is_(gro, c) & SAZ
    gro[m] = to

# ================================================================ 5b. the old frame's corner south of Egypt (row 661 / x 975)
sb = np.zeros((VH, VW), bool)
sb[2 * 555:2 * 690, 2 * 955:2 * 1110] = True
sb &= (W.VX / 2.0 + 0.9 * (W.VY / 2.0 - 555)) < 1095 + 6 * W.nz(10)        # west of the Red Sea
nile = np.zeros((TH, TW), bool); nile[540:700, 960:1060] = W.river_block()[540:700, 960:1060] | is_(fea, FORD)[540:700, 960:1060]
dn = ndimage.distance_transform_edt(~W.tiles_to_v(nile))
wl.warp_seam(W, sb & land & (dn > 12 + 4 * W.nz(6)), amp=13, sigma=9, seed=77, heights=False)
# heights only blend across the old row-661 line (no ridge or step)
hb = sb & land & (np.abs(W.VY - 1323) < 14)
hs_ = ndimage.gaussian_filter(hei[..., 0].astype(float), 5)
hei[hb] = np.stack([np.clip(hs_, 1, 250).astype(np.uint8)] * 3, -1)[hb]

# the old frame's straight southern coast there
cb = np.zeros((VH, VW), bool); cb[2 * 650:2 * 680, 2 * 960:2 * 1110] = True
wl.ragged_coast(W, cb, amp=5, sigma=11, seed=41)

# ================================================================ 6. regions: redraw the straight old borders, then repair
band = np.zeros((TH, TW), bool); band[488:612, 395:990] = True
wl.redraw_borders(W, band, seed=31)
W.repair_connectivity(box=(370, 1100, 470, 887), label="SA")
print("\n".join(W.report))
rv = fea.any(-1); b2 = rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:]
print("rivers 2x2 / wet:", W.check_rivers(), [(int(x), int(y)) for y, x in zip(*np.where(b2))])
if not DRY:
    W.write(); print("written")
