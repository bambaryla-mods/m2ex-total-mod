"""Extend the map west (North America), south (South America merged into Africa + India's peninsula) and east
(an impassable desert fringe) - VERSION 2 (2026-11-13, after the user's review). Input: the pre-extension base
(1224x662, e.g. base/_backup_preshift_2026-11-13). Coordinates of campaign files are shifted by shift_coords.py.
usage: python extend_americas.py <old_base_dir> <out_dir> <dem_dir> [--preview file.png]

New frame: x_new = x_old + WW, row_new = row_old (game y grows by HS). 1224x662 -> 1674x887 tiles.
v2 changes:
- the old Sahara (the Wasteland block west of the Nile) is REPLACED: South America starts at the Sahara's northern
  frontier (lat 12.5N at row 520), so the greens of North Africa run into it; more of South America fits (to ~10S)
- Mexico is pushed east into the old western Sahara and meets Morocco at Marrakesh; North American land may now
  cover old-frame Sahara and the Atlantic gap off Morocco (no straight seam at x = 400)
- Florida's tip grows organically into Ireland's west coast (morphological closing), no square bridge
- the continuous desert at the bottom stays; Arabia keeps its desert (ragged spill below its old bottom)
"""
import sys, os
import numpy as np
from scipy import ndimage
from scipy.special import erf
from PIL import Image, ImageDraw

BASE, OUT, DEMD = sys.argv[1], sys.argv[2], sys.argv[3]
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
WW, HS, WE = 400, 225, 50
X_SAHARA_END = 980          # new-frame x: Sahara Wasteland west of this is replaced (the Nile runs at ~1000-1030)
SA_ROW0 = 520               # row of latitude 12.5N for South America
rng = np.random.default_rng(1492)


def tga_read(path):
    raw = open(path, "rb").read()
    idlen = raw[0]
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20); off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    return (a.copy() if top else a[::-1].copy()), bytearray(raw[:off]), raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header); h, w = a.shape[:2]
    hdr[12], hdr[13], hdr[14], hdr[15] = w & 255, w >> 8, h & 255, h >> 8
    b = a if hdr[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


FILES = ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga",
         "map_fog.tga", "map_roughness.tga", "map_trade_routes.tga")
L = {f: tga_read(os.path.join(BASE, f)) for f in FILES}
reg, hei, gro, cli = (L[f][0] for f in FILES[:4])
TH, TW = reg.shape[:2]; VH, VW = hei.shape[:2]
assert (TW, TH) == (1224, 662), "input must be the pre-extension base"
NTH, NTW = TH + HS, TW + WW + WE
NVH, NVW = 2 * NTH + 1, 2 * NTW + 1
SEA_R, WASTE = (41, 140, 233), (1, 1, 1)
WILD, SPARSE, DENSE, HILLS, LOWF, MEDF, HIGHF = (0, 0, 0), (0, 128, 128), (0, 64, 0), (128, 128, 64), (101, 124, 0), (96, 160, 64), (0, 128, 0)
SWAMP, IMPASS, MNT_HI, MNT_LO = (0, 255, 128), (64, 64, 64), (196, 128, 128), (98, 65, 65)
SEA_SH, SEA_DEEP, SEA_CLI = (196, 0, 0), (64, 0, 0), (0, 0, 249)
CONIF, DECID, STEPPE, SANDY, ROCKY, SEMI, TROP, MEDIT, HIGHL, ALPINE, SNOWMT, PERMA = (
    (247, 148, 29), (242, 101, 34), (237, 28, 36), (102, 45, 145), (146, 39, 143), (0, 114, 188), (0, 166, 81),
    (236, 0, 140), (141, 198, 63), (57, 181, 74), (237, 20, 91), (255, 242, 0))
CAL_E = [0, 100, 350, 750, 1250, 2000, 3000, 5000, 7200]
CAL_G = [6, 10, 28, 43, 65, 80, 120, 200, 250]
is_ = lambda a, c: (a == np.array(c, np.uint8)).all(-1)

vy, vx = np.mgrid[0:NVH, 0:NVW]
xt, rt = vx / 2.0, vy / 2.0                                           # continuous tile coords (new frame)
xo = xt - WW                                                         # old-frame x
OLD = (xo >= 0) & (xo <= TW) & (vy < VH)
old_v = lambda a: a[np.clip(vy, 0, VH - 1), np.clip(vx - 2 * WW, 0, VW - 1)]   # old layer sampled at new vertices


def nz(sigma, shape=(NVH, NVW)):
    a = ndimage.gaussian_filter(rng.standard_normal(shape), sigma)
    return a / a.std()


N1, N2, N3 = nz(2.5), nz(1.2), nz(14)

# ---------------------------------------------------------------- the Sahara to replace (old-frame Wasteland west of the Nile)
waste_t = is_(reg, WASTE)
front = np.full(TW, 662.0)
for x in range(0, 1060 - WW):
    col = np.where(waste_t[470:, x])[0]
    if len(col):
        front[x] = 470 + col[0]
front[1060 - WW:] = 662.0
front = ndimage.gaussian_filter1d(front, 3)
rows_t = np.arange(TH)[:, None]
# per row the cut follows the Nile: the Wasteland run that starts west of the Nile valley ends a ragged 3..10 tiles short of it
_mr = ndimage.gaussian_filter1d(rng.standard_normal(TH), 4); _mr = 3 + 7 * (_mr - _mr.min()) / max(np.ptp(_mr), 1e-6)
cut_x = np.full(TH, X_SAHARA_END - WW, float)
for r_ in range(470, TH):
    xs_ = np.where(~waste_t[r_, 900 - WW:1060 - WW])[0]
    if len(xs_):
        cut_x[r_] = 900 - WW + xs_[0] - _mr[r_]
REPL_t = waste_t & (rows_t >= np.floor(front[None, :]) - 0) & (np.arange(TW)[None, :] < cut_x[:, None]) & (rows_t >= 470)
REPL = np.zeros((NVH, NVW), bool)
_r = REPL_t.repeat(2, 0).repeat(2, 1)
REPL[:2 * TH, 2 * WW:2 * WW + 2 * TW] = _r
REPL[2 * TH, 2 * WW:2 * WW + 2 * TW] = _r[-1]                       # the last old vertex row too
REPL = ndimage.binary_erosion(REPL | ~OLD, iterations=1) & OLD        # keep the provinces' border vertices (not the map edges)
# morph start row per column (vertex columns); constant west of the old map, ramps to the old bottom east of the Nile
start_x = np.interp(xt[0], np.arange(WW, WW + TW) + 0.5, front, left=front[0], right=662.0)
start_x = np.where(xt[0] > 1060, 662.0, start_x)
start_x = ndimage.gaussian_filter1d(start_x, 20)
START = start_x[None, :] * np.ones((NVH, 1)) + 14.0 * nz(16)     # ragged morph start (no straight coasts)

# zones
SAZ = REPL | ((vy >= VH) & (xt >= WW - 70) & (xo < 1019.5))
NA_BOX = (xt < WW) | (REPL & (xt < WW + 140)) | (OLD & (xt >= WW) & (xt < WW + 70) & (rt >= 440) & (rt < 600) & (old_v(hei)[..., 0] == 0) & (old_v(hei)[..., 1] == 0))
IN = (xo >= 1019.5) & ((vy >= VH) | (xo > TW))
EF = xo > TW


def dem(name):
    d = np.load(os.path.join(DEMD, f"etopo_{name}.npz"))
    return d["lats"], d["lons"], d["grid"]


def sample(D, la_, lo_):
    dl, dn, dg = D
    inside = (la_ >= dl[0]) & (la_ <= dl[-1]) & (lo_ >= dn[0]) & (lo_ <= dn[-1])
    fi = np.clip((la_ - dl[0]) / (dl[1] - dl[0]), 0, len(dl) - 1.001); fj = np.clip((lo_ - dn[0]) / (dn[1] - dn[0]), 0, len(dn) - 1.001)
    i0, j0 = fi.astype(int), fj.astype(int); ti, tj = fi - i0, fj - j0
    e = (dg[i0, j0] * (1 - ti) * (1 - tj) + dg[i0 + 1, j0] * ti * (1 - tj) + dg[i0, j0 + 1] * (1 - ti) * tj + dg[i0 + 1, j0 + 1] * ti * tj)
    return np.where(inside, e, -4000.0)


# ---------------------------------------------------------------- North America (inverse of the warped rotation)
A_, C_, W_ = 2.43, 780.0, 900.0
u = np.linspace(-6000, 6000, 24001)
Gu = (u + A_ * W_ * np.sqrt(np.pi) / 2 * (erf((u - C_) / W_) + erf(C_ / W_))) / 15.0
m = NA_BOX
dxb = 54.0 * np.exp(-((rt[m] - 222.0) / 80.0) ** 2) + 45.0 * np.exp(-((rt[m] - 565.0) / 60.0) ** 2)   # Florida bump + Mexico east
na_lat = np.zeros((NVH, NVW)); na_lon = np.zeros((NVH, NVW)); na_e = np.full((NVH, NVW), -4000.0)
la = 19.0 + (396.0 + dxb - xt[m]) / 7.4
ukm = np.interp(530.0 - rt[m], Gu, u)
lo = -96.1 + ukm / (111.2 * np.cos(np.radians(np.clip(la, -80, 85))))
na_lat[m], na_lon[m] = la, lo
e = sample(dem("na"), la, lo)
cut = ((la < 18.2) & (lo > -95.0)) | (la > 68.5)                   # Central America / Caribbean; arctic archipelago
na_e[m] = np.where(cut, -800.0, e)
LAKES = [[(-92.1, 46.7), (-89.5, 47.9), (-86.5, 48.8), (-84.9, 47.0), (-84.6, 46.5), (-86.5, 46.4), (-90.5, 46.6)],
         [(-87.9, 41.7), (-86.8, 41.8), (-86.3, 43.5), (-85.6, 45.3), (-84.9, 45.8), (-87.0, 45.9), (-87.6, 44.6), (-87.9, 43.0)],
         [(-84.6, 46.0), (-83.5, 46.2), (-81.3, 45.9), (-80.0, 45.0), (-81.7, 43.2), (-82.4, 43.0), (-82.8, 44.0), (-83.9, 44.0), (-84.4, 45.0)],
         [(-83.4, 41.7), (-82.5, 41.4), (-80.5, 42.1), (-78.9, 42.8), (-80.6, 42.6), (-82.5, 42.2)],
         [(-79.8, 43.3), (-78.0, 43.4), (-76.2, 43.5), (-76.1, 44.1), (-77.5, 44.0), (-79.4, 43.7)],
         [(-99.0, 50.4), (-96.8, 50.3), (-96.4, 52.0), (-97.5, 53.9), (-98.9, 53.8), (-99.2, 52.1)]]
RES = 0.05
im = Image.new("L", (int(60 / RES), int(30 / RES)), 0)
dr = ImageDraw.Draw(im)
for poly in LAKES:
    dr.polygon([((x + 110) / RES, (65 - y) / RES) for x, y in poly], fill=1)
lk = np.array(im).astype(bool)
ii = np.clip(((65 - la) / RES).astype(int), 0, lk.shape[0] - 1); jj = np.clip(((lo + 110) / RES).astype(int), 0, lk.shape[1] - 1)
na_lake = np.zeros((NVH, NVW), bool); na_lake[m] = (la > 35) & (la < 65) & (lo > -110) & (lo < -50) & lk[ii, jj]
NA_LAND = NA_BOX & (na_e > 0) & ~na_lake
# small fragments of North America that would float in the old frame (Caribbean remnants) are dropped
lab_, k_ = ndimage.label(NA_LAND, structure=np.ones((3, 3)))
szs = np.bincount(lab_.ravel()); szs[0] = 0
NA_LAND &= szs[lab_] > 6000
NA_LAND &= ~((xt >= 378) & (xt < WW + 2) & (rt >= 300) & (rt < 470))   # a Caribbean sliver in the Gulf
na_e = np.where((na_e > 0) & ~na_lake & ~NA_LAND, -60.0, na_e)        # dropped fragments become sea

# ---------------------------------------------------------------- South America (Europe scale) + morph from the Sahara frontier
X0, LON_W = 420.0, -79.5
m = SAZ
sa_lat = np.zeros((NVH, NVW)); sa_lon = np.zeros((NVH, NVW))
la = 12.5 - (rt[m] - SA_ROW0) / 14.8
lo = LON_W + (xt[m] - X0) / (14.8 * np.cos(np.radians(la)))
sa_lat[m], sa_lon[m] = la, lo
esa = np.full((NVH, NVW), -4000.0); esa[m] = sample(dem("sa"), la, lo)
# "Africa" outline: the old land (frontier and above) extended down the columns east of the Sahara
hb = hei[VH - 1].astype(int)
afr_col = ~((hb[:, 0] == 0) & (hb[:, 1] == 0))
A_land = np.zeros((NVH, NVW), bool)
A_land[OLD] = ~((old_v(hei)[..., 0] == 0) & (old_v(hei)[..., 1] == 0))[OLD]
below = (vy >= VH) & (xo >= 0) & (xo < 1019.5)
A_land[below] = afr_col[np.clip(vx[below] - 2 * WW, 0, VW - 1)] & (xt[below] >= X_SAHARA_END - 40)
A_land |= REPL
S_land = SAZ & (esa > 0)
BOXR = (slice(2 * 440, NVH), slice(2 * (WW - 70), 2 * WW + int(2 * 1019.5)))
def sdf(mask):
    sub = mask[BOXR]
    return ndimage.distance_transform_edt(sub) - ndimage.distance_transform_edt(~sub)
sdA, sdS = sdf(A_land), sdf(S_land)
t = np.clip((rt[BOXR] - START[BOXR]) / 75.0, 0, 1); t = t * t * (3 - 2 * t)
blend = (1 - t) * sdA + t * sdS + 2.2 * N1[BOXR] + 1.0 * N2[BOXR] + 9.0 * N3[BOXR]
SA_LAND = np.zeros((NVH, NVW), bool); SA_LAND[BOXR] = blend > 0
SA_LAND &= SAZ
TT = np.zeros((NVH, NVW)); TT[BOXR] = t
e_m = np.where(esa > 0, esa * np.maximum(TT, 0.3), 150.0 + 60 * N3)
sa_e = np.where(SA_LAND, np.maximum(e_m, 5), np.minimum(esa, -30))

# ---------------------------------------------------------------- India + the east fringe (strip projection)
m = IN
in_lat = np.zeros((NVH, NVW)); in_lon = np.zeros((NVH, NVW)); in_e = np.full((NVH, NVW), -4000.0)
la = 58 - (rt[m] - 119) / 14.8; lo = 61 + (xo[m] - 1019.5) / 10.0
in_lat[m], in_lon[m] = la, lo
ein = sample(dem("ind"), la, lo)
hl = ndimage.gaussian_filter1d(hei[:, VW - 1].astype(float), 3, axis=0).astype(int)
nf = m & (vy < VH)
rows_ = np.clip(vy[nf], 0, VH - 1)
old_sea = (hl[rows_, 0] == 0) & (hl[rows_, 1] == 0)
dd = np.clip((xo[nf] - TW) / WE, 0, 1)
e_ext = np.where(old_sea, -200.0, np.interp(hl[rows_, 0], CAL_G, CAL_E) * (1 - dd) * (0.75 + 0.5 * np.clip(N1[nf] * 0.3 + 0.5, 0, 1)) + (420 + 160 * N1[nf] + 60 * N2[nf]) * dd)
tmp = np.full((NVH, NVW), np.nan); tmp[m] = ein; tmp[nf] = e_ext
in_e[m] = tmp[m]

# ---------------------------------------------------------------- compose: which source owns each vertex
src = np.zeros((NVH, NVW), np.uint8)            # 0 old, 1 NA, 2 SA, 3 India/fringe
src[NA_BOX & ~OLD] = 1
src[SAZ & ~OLD] = 2
src[REPL] = 2
src[IN & ~OLD] = 3
src[NA_LAND & ((src == 1) | (src == 2) | NA_BOX)] = 1                # North American land wins over South America / gaps
src[OLD & ~REPL & ~(NA_LAND & NA_BOX)] = 0
elev = np.full((NVH, NVW), -4000.0); lat = np.zeros((NVH, NVW)); lon = np.zeros((NVH, NVW)); lake = np.zeros((NVH, NVW), bool)
for k, (ee, la_, lo_) in {1: (na_e, na_lat, na_lon), 2: (sa_e, sa_lat, sa_lon), 3: (in_e, in_lat, in_lon)}.items():
    mm = src == k
    elev[mm], lat[mm], lon[mm] = ee[mm], la_[mm], lo_[mm]
lake = (src == 1) & na_lake
NEW = src > 0
# a ragged land margin around kept old land: no new coast may follow an old province's straight edge
kept_land = OLD & ~NEW & ~((old_v(hei)[..., 0] == 0) & (old_v(hei)[..., 1] == 0))
dk_ = ndimage.distance_transform_edt(~kept_land)
marg = (src == 2) & (dk_ < 12 + 8 * nz(8)) & (elev <= 0)
elev[marg] = 60.0
land_new = NEW & (elev > 0) & ~lake

# ---------------------------------------------------------------- heights
g = np.interp(np.maximum(elev, 0), CAL_E, CAL_G) * (0.85 + 0.15 * (N1 * 0.35 + 0.5)) + 1.5 * N2
old_land_v = OLD & ~NEW & ~((old_v(hei)[..., 0] == 0) & (old_v(hei)[..., 1] == 0))
dsea = ndimage.distance_transform_edt(land_new | old_land_v)
g = np.where(dsea <= 3, np.minimum(g, 1 + dsea * 2), g)
g = np.clip(np.round(g), 1, 255).astype(np.uint8)
NH = np.zeros((NVH, NVW, 3), np.uint8); NH[...] = np.stack([g, g, g], -1)
depth = np.clip(-elev, 0, None)
blue = np.clip(255 - depth / 25.0, 175, 255).astype(np.uint8)
sea_new = NEW & ~land_new
NH[sea_new] = np.stack([np.zeros_like(blue), np.zeros_like(blue), blue], -1)[sea_new]
NH[lake] = (0, 0, 250)

# ---------------------------------------------------------------- ground + climate
G = np.zeros((NVH, NVW, 3), np.uint8); C = np.zeros((NVH, NVW, 3), np.uint8)
G[...] = WILD; C[...] = STEPPE
latn = lat + 1.3 * nz(20) + 0.4 * N1
lonn = lon + 1.8 * nz(20) + 0.5 * N1
n01 = np.clip(N1 * 0.3 + 0.5, 0, 1); m01 = np.clip(N2 * 0.3 + 0.5, 0, 1)


def put(mask, ground=None, clim=None):
    if ground is not None: G[mask] = ground
    if clim is not None: C[mask] = clim


na = (src == 1) & land_new
put(na & (lonn > -97), HIGHF, DECID); put(na & (lonn > -97) & (n01 > 0.6), SPARSE); put(na & (lonn > -97) & (n01 > 0.78), DENSE)
put(na & (lonn > -97) & (m01 < 0.3), MEDF)
put(na & (lonn <= -97) & (lonn > -106), LOWF, STEPPE); put(na & (lonn <= -97) & (lonn > -106) & (m01 < 0.35), WILD)
put(na & (latn < 31) & (lonn > -98), MEDF, MEDIT); put(na & (latn < 29) & (lonn > -84), HIGHF, TROP); put(na & (latn < 28.5) & (lonn > -82.5) & (n01 > 0.55), SWAMP)
put(na & (lonn <= -106) & (latn < 38), WILD, SANDY); put(na & (lonn <= -106) & (latn < 38) & (n01 > 0.72), IMPASS)
put(na & (lonn <= -110) & (latn >= 38) & (latn < 44), WILD, ROCKY)
put(na & (lonn <= -117) & (latn >= 32) & (latn < 41), LOWF, MEDIT)
put(na & (lonn < -118) & (latn >= 41) & (latn < 58), SPARSE, CONIF); put(na & (lonn < -118) & (latn >= 41) & (latn < 58) & (n01 > 0.55), DENSE)
put(na & (latn < 26) & (lonn <= -97), LOWF, SEMI); put(na & (latn < 26) & (lonn <= -97) & (m01 > 0.6), WILD)
taiga = na & (latn >= 50) & (latn < 61)
put(taiga, SPARSE, CONIF); put(taiga & (n01 > 0.5), DENSE); put(taiga & (m01 > 0.78), SWAMP)
tundra = na & ((latn >= 61) | ((latn >= 57) & (lonn > -96)))
put(tundra, WILD, PERMA); put(tundra & (n01 > 0.7), SPARSE)
put(na & (elev >= 1600) & (elev < 2600), HILLS, HIGHL)
put(na & (elev >= 2600) & (elev < 3300), MNT_LO, ALPINE)
put(na & (elev >= 3300), MNT_HI, SNOWMT)
put(na & (latn >= 58) & (elev >= 1300), MNT_LO, ALPINE)

sa = (src == 2) & land_new
tt = TT
put(sa, LOWF, SEMI); put(sa & (m01 > 0.62), WILD)                     # savanna right at the frontier...
lush = sa & (tt > 0.08)                                              # ...turning into lush meadows within a few rows
put(lush, HIGHF, TROP); put(lush & (m01 > 0.55), MEDF); put(lush & (n01 > 0.72), SPARSE)
amaz = sa & (tt > 0.8) & (latn < 5.5) & (lonn > -76) & (elev < 400)
put(amaz, SPARSE, TROP); put(amaz & (n01 > 0.62), DENSE); put(amaz & (m01 > 0.8) & (elev < 60), SWAMP); put(amaz & (n01 < 0.25), HIGHF)
llanos = sa & (tt > 0.5) & (latn >= 4) & (latn < 10) & (lonn > -74) & (lonn < -61) & (elev < 400)
put(llanos, LOWF, SEMI); put(llanos & (m01 > 0.6), WILD)
caat = sa & (tt > 0.8) & (latn < -3) & (lonn > -45) & (elev < 900)  # the dry north-east of Brazil
put(caat, WILD, SEMI); put(caat & (m01 > 0.6), SPARSE); put(caat & (n01 > 0.75), HILLS)
put(sa & (elev >= 1300) & (elev < 2600), HILLS, HIGHL)
put(sa & (elev >= 2600) & (elev < 3800), MNT_LO, ALPINE)
put(sa & (elev >= 3800), MNT_HI, SNOWMT)
put(sa & (lonn > -66) & (lonn < -55) & (latn < 7) & (latn > 1) & (elev >= 500) & (elev < 1300), HILLS, TROP)
edge = 2 * (NTH - 29) + 6 * nz(12)
desert = (vy >= edge) & (src == 2) & land_new
put(desert, IMPASS, SANDY); put(desert & (vy < edge + 6) & (m01 > 0.5), WILD)

ind = (src == 3) & land_new
put(ind, MEDF, TROP); put(ind & (m01 > 0.6), HIGHF); put(ind & (n01 > 0.75), SPARSE)
put(ind & (latn >= 19.5) & (lonn < 74.5), LOWF, SEMI)
deccan = ind & (elev >= 300) & (elev < 900) & (lonn > 73.5)
put(deccan, WILD, SEMI); put(deccan & (m01 > 0.6), LOWF); put(deccan & (n01 > 0.72), HILLS)
put(ind & (elev >= 900) & (elev < 1800), HILLS, TROP)
put(ind & (elev >= 1800), MNT_LO, ALPINE)
fr = EF & land_new
d = np.clip((xo - TW) / WE, 0, 1)
put(fr & (d * 1.6 + 0.6 * nz(8) > 0.2), WILD, SANDY)
put(fr & (d * 1.7 + 0.5 * nz(6) > 0.95), IMPASS, SANDY)
put(sea_new, SEA_SH, SEA_CLI); put(sea_new & (depth > 60), SEA_DEEP)
put(lake, SEA_SH, (0, 0, 252))

# ---------------------------------------------------------------- assemble (old map kept where src == 0)
keep = (src == 0) & OLD
H2, G2, C2 = NH.copy(), G.copy(), C.copy()
for A, O in ((H2, hei), (G2, gro), (C2, cli)):
    A[keep] = old_v(O)[keep]
# seams: dither old ground/climate into the first new vertices next to kept land (no hard lines)
dkeep = ndimage.distance_transform_edt(~(keep & ~((old_v(hei)[..., 0] == 0) & (old_v(hei)[..., 1] == 0))), return_indices=True)
dist_k, (ky, kx) = dkeep
# heights blend across the frontier (no ridge where the old plateau meets the new lowlands)
hb_ = (src == 2) & land_new & (dist_k < 24)
w_ = np.clip(dist_k / 24.0, 0, 1)
oh = old_v(hei)[ky, kx, 0].astype(float)
hv = np.round(oh * (1 - w_) + H2[..., 0] * w_).clip(1, 255).astype(np.uint8)
for k_ in range(3):
    H2[..., k_] = np.where(hb_, hv, H2[..., k_])
# Arabia keeps its desert: a ragged spill of its old bottom row east of the Sahara cut
dep = 2 * np.clip(12 + 9 * nz(12) + 3 * N2, 1, 30)
spill = (vy >= VH) & (vy - VH < dep) & (xt >= X_SAHARA_END + 30) & (xo < 1019.5) & land_new
srow = np.clip(vx - 2 * WW, 0, VW - 1)
H2[spill] = hei[VH - 1][srow[spill]]; G2[spill] = gro[VH - 1][srow[spill]]; C2[spill] = cli[VH - 1][srow[spill]]
# the desert creeps in from the east (sandy climate, passable) ~30 columns inside the old strip
NF = nz(9)
dd2 = np.clip((xo - (TW - 34)) / 34.0, 0, 1)
vl0 = (H2[..., 0] > 0) | (H2[..., 1] > 0)
creep = (xo >= TW - 34) & (xo <= TW) & vl0 & (dd2 * 1.3 + 0.55 * NF > 0.85) & keep
soft = creep & ~is_(G2, MNT_HI) & ~is_(G2, MNT_LO)
C2[soft] = SANDY; G2[soft & is_(G2, DENSE)] = SPARSE
# North Africa's own southern desert greens up toward the new south (the greens of the north meet the south)
fr_v = START[0]
dR = ndimage.distance_transform_edt(~(src == 2))                     # vertex distance to the replaced Sahara / new south
above = keep & (xt >= WW) & (xt < 1070) & (dR > 0) & (dR <= 150)
gw = np.clip(1 - dR / 150.0, 0, 1)
gr = above & (gw * 1.4 + 0.35 * nz(6) > 0.55) & ((H2[..., 0] > 0) | (H2[..., 1] > 0))
dry = is_(C2, SANDY) | is_(C2, ROCKY)
C2[gr & dry] = SEMI
G2[gr & is_(G2, IMPASS)] = WILD
G2[gr & dry & (gw * 1.2 + 0.4 * N2 > 0.9) & is_(G2, WILD)] = LOWF
# Florida grows into Ireland: morphological closing of the land in a box around the strait (ports kept clear)
BOX = (vy >= 2 * 178) & (vy <= 2 * 252) & (vx >= 2 * 352) & (vx <= 2 * 452)
vl = (H2[..., 0] > 0) | (H2[..., 1] > 0)
Rr = 15 + 4 * nz(10)
dil = ndimage.distance_transform_edt(~vl) <= Rr
closed = ndimage.distance_transform_edt(dil) > Rr * 0.85
for px, pr in ((414, 201), (390, 246), (438, 184), (466, 198), (470, 177)):   # Galway, Mound Key, Sligo, Dublin-side harbours
    closed &= ((vx - (2 * px + 1)) ** 2 + (vy - (2 * pr + 1)) ** 2) > 14 ** 2
fill = BOX & closed & ~vl
_, (ly, lx) = ndimage.distance_transform_edt(~vl, return_indices=True)
H2[fill] = np.stack([np.clip(6 + 3 * N1, 3, 12).astype(np.uint8)] * 3, -1)[fill]
G2[fill] = G2[ly[fill], lx[fill]]; C2[fill] = C2[ly[fill], lx[fill]]
vl = (H2[..., 0] > 0) | (H2[..., 1] > 0)

# ---------------------------------------------------------------- tiles: regions / features / aux layers
tl = vl[1::2, 1::2][:NTH, :NTW]
R = np.zeros((NTH, NTW, 3), np.uint8); R[...] = SEA_R; R[tl] = WASTE
oldR = R[:TH, WW:WW + TW]
oldR[:] = reg
src_t = src[1::2, 1::2][:NTH, :NTW][:TH, WW:WW + TW]
newt = src_t > 0                                                     # replaced Sahara / North American intrusion
oldR[newt & tl[:TH, WW:WW + TW]] = WASTE
oldR[newt & ~tl[:TH, WW:WW + TW]] = SEA_R
# filled strait tiles in the old frame join the nearest Irish province
filt = fill[1::2, 1::2][:NTH, :NTW]
prov_t = ~(is_(R, SEA_R) | is_(R, WASTE) | is_(R, (0, 0, 0)) | is_(R, (255, 255, 255)))
_, (py_, px_) = ndimage.distance_transform_edt(~prov_t, return_indices=True)
ft = filt & tl & (np.arange(NTW)[None, :] >= WW)
R[ft] = R[py_[ft], px_[ft]]
R[filt & tl & (np.arange(NTW)[None, :] < WW)] = WASTE
F = np.zeros((NTH, NTW, 3), np.uint8); F[:TH, WW:WW + TW] = L["map_features.tga"][0]
F[:TH, WW:WW + TW][newt] = 0                                         # no rivers through the replaced Sahara
fog = L["map_fog.tga"][0]; rou = L["map_roughness.tga"][0]; trr = L["map_trade_routes.tga"][0]
FOG = np.zeros((NVH, NVW, 3), np.uint8); FOG[...] = fog[fog.shape[0] // 2, fog.shape[1] // 2]; FOG[:VH, 2 * WW:2 * WW + VW] = fog
RH, RW = rou.shape[:2]
ROU = np.zeros((2 * NTH, 2 * NTW, 3), np.uint8); ROU[...] = rou[RH // 2, RW // 2]; ROU[:RH, 2 * WW:2 * WW + RW] = rou
TR = np.zeros((NTH, NTW, 3), np.uint8); TR[:TH, WW:WW + TW] = trr
os.makedirs(OUT, exist_ok=True)
out = {"map_regions.tga": R, "map_heights.tga": H2, "map_ground_types.tga": G2, "map_climates.tga": C2,
       "map_features.tga": F, "map_fog.tga": FOG, "map_roughness.tga": ROU, "map_trade_routes.tga": TR}
for f, a in out.items():
    tga_write(os.path.join(OUT, f), a, L[f][1], L[f][2])
t = open(os.path.join(BASE, "descr_terrain.txt"), "rb").read()
t = t.replace(b"width  %d" % TW, b"width  %d" % NTW, 1).replace(b"height  %d" % TH, b"height  %d" % NTH, 1)
t = t.replace(b"min  22.000", b"min  -12.000", 1).replace(b"max  61.000", b"max  66.000", 1)
open(os.path.join(OUT, "descr_terrain.txt"), "wb").write(t)

# ---------------------------------------------------------------- report
cg = G2[1::2, 1::2][:NTH, :NTW]
imp = is_(cg, MNT_HI) | is_(cg, MNT_LO) | is_(cg, DENSE) | is_(cg, IMPASS)
pas = tl & ~imp
lab, _ = ndimage.label(pas, structure=np.ones((3, 3)))
szc = np.bincount(lab.ravel()); szc[0] = 0
print(f"size {NTW}x{NTH}; replaced Sahara tiles {int(REPL_t.sum())}; old-frame tiles now North American land {int((newt & (src_t == 1)).sum())}")
print(f"main passable component {szc.max()} tiles; strait fill {int(ft.sum())} tiles")
if PREV:
    v = np.zeros((NTH, NTW, 3), np.uint8)
    v[tl] = (150, 140, 110); v[tl & imp] = (90, 80, 70); v[~tl] = (40, 70, 120)
    v[is_(R, (0, 0, 0))] = (255, 0, 0)
    Image.fromarray(v).save(PREV)
