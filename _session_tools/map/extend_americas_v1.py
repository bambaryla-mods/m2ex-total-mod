"""Extend the map west (North America), south (South America merged under Africa + India's peninsula) and east
(an impassable desert fringe) (2026-11-13). MAP PART; coordinates of descr_strat etc. are shifted by shift_coords.py.
usage: python extend_americas.py <base_dir> <out_dir> <dem_dir> [--preview file.png]

New frame: x_new = x_old + WW, row_new = row_old (game y grows by HS). Old 1224x662 -> 1674x887 tiles.
- North America (x < WW): rotated counter-clockwise (north -> west, east -> north), half scale (15 km/tile), with a
  smooth longitude stretch through the middle so Florida's tip reaches Ireland and the Mexican Gulf coast reaches the
  Sahara; Florida is pushed east by a bump around its rows. Central America and Cuba fall beyond the seam (clipped).
- South America (rows >= 662 under Africa): Europe scale (14.8 tiles/deg); a signed-distance morph turns Africa's
  bottom edge into South America's outline over ~75 rows (Sahel savanna -> lush tropics); ends in a continuous
  impassable desert band (rows >= ~858).
- India (rows >= 662 in the strip): the east-strip projection continued to the tip (DEM).
- East fringe (x_old >= 1224): fades into impassable dune desert; sea stays sea.
All new land is Wasteland; provinces come later (east_regions.py-style partition).
"""
import sys, os
import numpy as np
from scipy import ndimage
from scipy.special import erf

BASE, OUT, DEMD = sys.argv[1], sys.argv[2], sys.argv[3]
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
WW, HS, WE = 400, 225, 50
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

vy, vx = np.mgrid[0:NVH, 0:NVW]
xt, rt = vx / 2.0, vy / 2.0                                           # continuous tile coords (new frame)
xo = xt - WW                                                         # old-frame x
OLD = (xo >= 0) & (xo <= TW) & (vy < VH)
SA = (vy >= VH) & (xt >= WW - 70) & (xo < 1019.5)                 # South America may reach into the empty Pacific
NA = (xt < WW) & ~SA
IN = (~NA) & (xo >= 1019.5) & ((vy >= VH) | (xo > TW))
EF = (~NA) & (xo > TW)


def nz(sigma, shape=(NVH, NVW)):
    a = ndimage.gaussian_filter(rng.standard_normal(shape), sigma)
    return a / a.std()


N1, N2, N3 = nz(2.5), nz(1.2), nz(14)


def dem(name):
    d = np.load(os.path.join(DEMD, f"etopo_{name}.npz"))
    return d["lats"], d["lons"], d["grid"]


def sample(D, lat, lon):
    dl, dn, dg = D
    inside = (lat >= dl[0]) & (lat <= dl[-1]) & (lon >= dn[0]) & (lon <= dn[-1])
    fi = np.clip((lat - dl[0]) / (dl[1] - dl[0]), 0, len(dl) - 1.001); fj = np.clip((lon - dn[0]) / (dn[1] - dn[0]), 0, len(dn) - 1.001)
    i0, j0 = fi.astype(int), fj.astype(int); ti, tj = fi - i0, fj - j0
    e = (dg[i0, j0] * (1 - ti) * (1 - tj) + dg[i0 + 1, j0] * ti * (1 - tj) + dg[i0, j0 + 1] * (1 - ti) * tj + dg[i0 + 1, j0 + 1] * ti * tj)
    return np.where(inside, e, -4000.0)


elev = np.full((NVH, NVW), -4000.0); lat = np.zeros((NVH, NVW)); lon = np.zeros((NVH, NVW))
lake = np.zeros((NVH, NVW), bool)

# ---------------------------------------------------------------- North America: inverse of the warped rotation
A_, C_, W_ = 2.43, 780.0, 900.0                                      # stretch bump (km domain)
u = np.linspace(-6000, 6000, 24001)
Gu = (u + A_ * W_ * np.sqrt(np.pi) / 2 * (erf((u - C_) / W_) + erf(C_ / W_))) / 15.0   # rows from Veracruz
m = NA
dxb = 54.0 * np.exp(-((rt[m] - 222.0) / 80.0) ** 2)                 # Florida bump (tiles east)
la = 19.0 + (396.0 + dxb - xt[m]) / 7.4
ukm = np.interp(530.0 - rt[m], Gu, u)
lo = -96.1 + ukm / (111.2 * np.cos(np.radians(np.clip(la, -80, 85))))
lat[m], lon[m] = la, lo
DNA = dem("na")
elev[m] = sample(DNA, la, lo)
# Central America / Caribbean beyond Tehuantepec are dropped (they would poke into the Gulf); Cuba falls past the seam
cut = ((la < 18.2) & (lo > -95.0)) | (la > 68.5)          # also: the Arctic archipelago streaks
elev[m] = np.where(cut, -800.0, elev[m])
# Great Lakes and Lake Winnipeg (lake floors are partly above sea level in ETOPO)
from PIL import Image, ImageDraw
LAKES = [[(-92.1, 46.7), (-89.5, 47.9), (-86.5, 48.8), (-84.9, 47.0), (-84.6, 46.5), (-86.5, 46.4), (-90.5, 46.6)],
         [(-87.9, 41.7), (-86.8, 41.8), (-86.3, 43.5), (-85.6, 45.3), (-84.9, 45.8), (-87.0, 45.9), (-87.6, 44.6), (-87.9, 43.0)],
         [(-84.6, 46.0), (-83.5, 46.2), (-81.3, 45.9), (-80.0, 45.0), (-81.7, 43.2), (-82.4, 43.0), (-82.8, 44.0), (-83.9, 44.0), (-84.4, 45.0)],
         [(-83.4, 41.7), (-82.5, 41.4), (-80.5, 42.1), (-78.9, 42.8), (-80.6, 42.6), (-82.5, 42.2)],
         [(-79.8, 43.3), (-78.0, 43.4), (-76.2, 43.5), (-76.1, 44.1), (-77.5, 44.0), (-79.4, 43.7)],
         [(-99.0, 50.4), (-96.8, 50.3), (-96.4, 52.0), (-97.5, 53.9), (-98.9, 53.8), (-99.2, 52.1)]]
RES = 0.05
im = Image.new("L", (int(60 / RES), int(30 / RES)), 0)                # lon -110..-50, lat 35..65
dr = ImageDraw.Draw(im)
for poly in LAKES:
    dr.polygon([((x + 110) / RES, (65 - y) / RES) for x, y in poly], fill=1)
lk = np.array(im).astype(bool)
ii = np.clip(((65 - la) / RES).astype(int), 0, lk.shape[0] - 1); jj = np.clip(((lo + 110) / RES).astype(int), 0, lk.shape[1] - 1)
inl = (la > 35) & (la < 65) & (lo > -110) & (lo < -50)
lake[m] = inl & lk[ii, jj]

# ---------------------------------------------------------------- South America: projection + morph from Africa
LAT_TOP, X0, LON_W = 12.5, 420.0, -79.5
m = SA
la = LAT_TOP - (rt[m] - TH) / 14.8
lo = LON_W + (xt[m] - X0) / (14.8 * np.cos(np.radians(la)))
lat[m], lon[m] = la, lo
DSA = dem("sa")
esa = sample(DSA, la, lo)
# Africa extended: each column's state at the old bottom vertex row continues downward
hb = hei[VH - 1].astype(int)
afr_land_col = ~((hb[:, 0] == 0) & (hb[:, 1] == 0))
cols = (vx[m] - 2 * WW).clip(0, VW - 1)
afr_land = afr_land_col[cols] & (vx[m] >= 2 * WW)
afr_g = hb[cols, 0].astype(float)
# signed distances (vertex units) of both outlines inside the zone box
SX0 = 2 * (WW - 70)
A_land = np.zeros((NVH, NVW), bool); A_land[m] = afr_land
S_land = np.zeros((NVH, NVW), bool); S_land[m] = esa > 0
def sdf(mask):
    sub = mask[VH:, SX0:2 * WW + int(2 * 1019.5)]
    return ndimage.distance_transform_edt(sub) - ndimage.distance_transform_edt(~sub)
sdA, sdS = sdf(A_land), sdf(S_land)
t = np.clip((rt[VH:, SX0:2 * WW + int(2 * 1019.5)] - TH) / 75.0, 0, 1); t = t * t * (3 - 2 * t)
Z = (slice(VH, None), slice(SX0, 2 * WW + int(2 * 1019.5)))
blend = (1 - t) * sdA + t * sdS + 2.2 * N1[Z] + 1.0 * N2[Z] + 6.0 * N3[Z]
sa_land = np.zeros((NVH, NVW), bool); sa_land[Z] = blend > 0
TT = np.zeros((NVH, NVW)); TT[Z] = t
e_af = np.interp(afr_g, CAL_G, CAL_E)                                # Africa's bottom heights back to metres
e_m = np.where(esa > 0, (1 - TT[m]) * e_af + TT[m] * esa, e_af * (1 - TT[m]) + 120 * TT[m])
elev[m] = np.where(sa_land[m], np.maximum(e_m, 5), -np.maximum(-esa, 30))

# ---------------------------------------------------------------- India and the east fringe (strip projection)
m = IN
la = 58 - (rt[m] - 119) / 14.8
lo = 61 + (xo[m] - 1019.5) / 10.0
lat[m], lon[m] = la, lo
DIN = dem("ind")
ein = sample(DIN, la, lo)
# east fringe north of the old bottom: continue the old last column (land/sea + heights)
hl = ndimage.gaussian_filter1d(hei[:, VW - 1].astype(float), 3, axis=0).astype(int)
nf = m & (vy < VH)
rows_ = np.clip(vy[nf], 0, VH - 1)
old_sea = (hl[rows_, 0] == 0) & (hl[rows_, 1] == 0)
dd = np.clip((xo[nf] - TW) / WE, 0, 1)
e_ext = np.where(old_sea, -200.0, np.interp(hl[rows_, 0], CAL_G, CAL_E) * (1 - dd) * (0.75 + 0.5 * np.clip(N1[nf] * 0.3 + 0.5, 0, 1)) + (420 + 160 * N1[nf] + 60 * N2[nf]) * dd)
tmp = np.full((NVH, NVW), np.nan); tmp[m] = ein; tmp[nf] = e_ext
elev[m] = tmp[m]

# ---------------------------------------------------------------- heights
land_new = (elev > 0) & ~lake & ~OLD
g = np.interp(np.maximum(elev, 0), CAL_E, CAL_G) * (0.85 + 0.15 * (N1 * 0.35 + 0.5)) + 1.5 * N2
dsea = ndimage.distance_transform_edt(land_new | OLD)
g = np.where(dsea <= 3, np.minimum(g, 1 + dsea * 2), g)
g = np.clip(np.round(g), 1, 255).astype(np.uint8)
NH = np.zeros((NVH, NVW, 3), np.uint8)
NH[...] = np.stack([g, g, g], -1)
depth = np.clip(-elev, 0, None)
blue = np.clip(255 - depth / 25.0, 175, 255).astype(np.uint8)
sea_new = ~land_new & ~OLD
NH[sea_new] = np.stack([np.zeros_like(blue), np.zeros_like(blue), blue], -1)[sea_new]
NH[lake & ~OLD] = (0, 0, 250)

# ---------------------------------------------------------------- ground + climate
G = np.zeros((NVH, NVW, 3), np.uint8); C = np.zeros((NVH, NVW, 3), np.uint8)
G[...] = WILD; C[...] = STEPPE
latn = lat + 1.3 * nz(20) + 0.4 * N1
lonn = lon + 1.8 * nz(20) + 0.5 * N1
n01 = np.clip(N1 * 0.3 + 0.5, 0, 1); m01 = np.clip(N2 * 0.3 + 0.5, 0, 1)


def put(mask, ground=None, clim=None):
    if ground is not None: G[mask] = ground
    if clim is not None: C[mask] = clim


# North America
na = NA & land_new
put(na & (lonn > -97), HIGHF, DECID); put(na & (lonn > -97) & (n01 > 0.6), SPARSE); put(na & (lonn > -97) & (n01 > 0.78), DENSE)
put(na & (lonn > -97) & (m01 < 0.3), MEDF)
put(na & (lonn <= -97) & (lonn > -106), LOWF, STEPPE); put(na & (lonn <= -97) & (lonn > -106) & (m01 < 0.35), WILD)
put(na & (latn < 31) & (lonn > -98), MEDF, MEDIT); put(na & (latn < 29) & (lonn > -84), HIGHF, TROP); put(na & (latn < 28.5) & (lonn > -82.5) & (n01 > 0.55), SWAMP)
put(na & (lonn <= -106) & (latn < 38), WILD, SANDY); put(na & (lonn <= -106) & (latn < 38) & (n01 > 0.72), IMPASS)
put(na & (lonn <= -110) & (latn >= 38) & (latn < 44), WILD, ROCKY)
put(na & (lonn <= -117) & (latn >= 32) & (latn < 41), LOWF, MEDIT)
put(na & (lonn < -118) & (latn >= 41) & (latn < 58), SPARSE, CONIF); put(na & (lonn < -118) & (latn >= 41) & (latn < 58) & (n01 > 0.55), DENSE)
put(na & (latn < 26) & (lonn <= -97), WILD, SEMI)
taiga = na & (latn >= 50) & (latn < 61)
put(taiga, SPARSE, CONIF); put(taiga & (n01 > 0.5), DENSE); put(taiga & (m01 > 0.78), SWAMP)
tundra = na & ((latn >= 61) | ((latn >= 57) & (lonn > -96)))
put(tundra, WILD, PERMA); put(tundra & (n01 > 0.7), SPARSE)
put(na & (elev >= 1600) & (elev < 2600), HILLS, HIGHL)
put(na & (elev >= 2600) & (elev < 3300), MNT_LO, ALPINE)
put(na & (elev >= 3300), MNT_HI, SNOWMT)
put(na & (latn >= 58) & (elev >= 1300), MNT_LO, ALPINE)               # Alaska / Yukon ranges

# South America + the Sahel morph
sa = SA & land_new
tt = TT
put(sa, WILD, SEMI); put(sa & (m01 > 0.65), SPARSE)                  # Sahel savanna first
lush = sa & (tt > 0.12)
put(lush, HIGHF, TROP); put(lush & (m01 > 0.55), MEDF); put(lush & (n01 > 0.72), SPARSE)
amaz = sa & (tt > 0.8) & (latn < 5.5) & (lonn > -76) & (elev < 400)
put(amaz, SPARSE, TROP); put(amaz & (n01 > 0.62), DENSE); put(amaz & (m01 > 0.8) & (elev < 60), SWAMP); put(amaz & (n01 < 0.25), HIGHF)
llanos = sa & (tt > 0.5) & (latn >= 4) & (latn < 10) & (lonn > -74) & (lonn < -61) & (elev < 400)
put(llanos, LOWF, SEMI); put(llanos & (m01 > 0.6), WILD)
put(sa & (tt > 0.5) & (latn >= 9.5), LOWF, SEMI)                      # Caribbean coast
put(sa & (elev >= 1300) & (elev < 2600), HILLS, HIGHL)
put(sa & (elev >= 2600) & (elev < 3800), MNT_LO, ALPINE)
put(sa & (elev >= 3800), MNT_HI, SNOWMT)
put(sa & (lonn > -66) & (lonn < -55) & (latn < 7) & (elev >= 500) & (elev < 1300), HILLS, TROP)   # Guiana highlands
# the continuous desert at the bottom (ragged top edge)
edge = 2 * (NTH - 29) + 6 * nz(12)
desert = (vy >= edge) & ~NA & (xo < 1019.5) & land_new
put(desert, IMPASS, SANDY); put(desert & (vy < edge + 6) & (m01 > 0.5), WILD)

# India + east fringe
ind = IN & land_new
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
# sea and lakes
put(sea_new, SEA_SH, SEA_CLI); put(sea_new & (depth > 60), SEA_DEEP)
put(lake & ~OLD, SEA_SH, (0, 0, 252))

# ---------------------------------------------------------------- assemble vertex layers (old map placed at its offset)
def place(new, old):
    out = new.copy()
    out[:VH, 2 * WW:2 * WW + VW] = old
    return out


H2, G2, C2 = place(NH, hei), place(G, gro), place(C, cli)
# seam at the old bottom edge: dither ground/climate of the last old row into the first new rows
dith = (rng.random((NVH, NVW)) < np.clip(1 - (vy - VH) / 14.0, 0, 1)) & (vy >= VH) & ~NA & land_new
srcrow = np.clip(vx - 2 * WW, 0, VW - 1)
G2[dith] = gro[VH - 1][srcrow[dith]]; C2[dith] = cli[VH - 1][srcrow[dith]]
# the Florida - Ireland land bridge (old-frame sea between Florida's tip and Ireland's west coast)
br = (vy >= 2 * 214) & (vy <= 2 * 229) & (vx >= 2 * (WW - 3)) & (vx <= 2 * (WW + 10))
hw = ndimage.distance_transform_edt(~((H2[..., 0] > 0) | (H2[..., 1] > 0)))
brm = br & (H2[..., 0] == 0) & (H2[..., 1] == 0)
H2[brm] = (7, 7, 7); G2[brm] = LOWF; C2[brm] = DECID

# the desert creeps in from the east: sandy climate (passable) starts ~30 columns inside the old strip, raggedly
NF = nz(9)
dd2 = np.clip((xo - (TW - 34)) / 34.0, 0, 1)
creep = (xo >= TW - 34) & (xo <= TW) & ((H2[..., 0] > 0) | (H2[..., 1] > 0)) & (dd2 * 1.3 + 0.55 * NF > 0.85)
soft = creep & ~np.any([(G2 == np.array(c, np.uint8)).all(-1) for c in (MNT_HI, MNT_LO)], axis=0)
C2[soft] = SANDY; G2[soft & (G2 == np.array(DENSE, np.uint8)).all(-1)] = SPARSE
# ragged Sahara: the old bottom row spills 2..30 rows into the new south (no straight line under Africa)
dep = 2 * np.clip(12 + 9 * nz(12) + 3 * N2, 1, 30)
spill = (vy >= VH) & (vy - VH < dep) & ~NA & (xo < 1019.5)
srcrow2 = np.clip(vx - 2 * WW, 0, VW - 1)
sv = spill & ~((hei[VH - 1][srcrow2][..., 0] == 0) & (hei[VH - 1][srcrow2][..., 1] == 0))
H2[sv] = hei[VH - 1][srcrow2[sv]]; G2[sv] = gro[VH - 1][srcrow2[sv]]; C2[sv] = cli[VH - 1][srcrow2[sv]]
# ragged Saharan west coast: where the old west column is land, land grows 0..25 tiles west (merging with Mexico)
col0 = hei[:, 0]
c0land = ~((col0[:, 0] == 0) & (col0[:, 1] == 0))
depw = 2 * np.clip(10 + 8 * nz(10) + 3 * N1, 0, 25)
rows_v = np.clip(vy, 0, VH - 1)
west = NA & (vy < VH) & c0land[rows_v] & ((2 * WW - vx) < depw) & (H2[..., 0] == 0) & (H2[..., 1] == 0)
H2[west] = col0[rows_v[west]]; G2[west] = gro[rows_v[west], 0]; C2[west] = cli[rows_v[west], 0]
# small North American fragments near the seam (Caribbean remnants) -> sea, except the Florida bridge rows
vlnd = (H2[..., 0] > 0) | (H2[..., 1] > 0)
lab_, k_ = ndimage.label(vlnd & NA, structure=np.ones((3, 3)))
szs = np.bincount(lab_.ravel()); szs[0] = 0
near_seam = np.zeros(k_ + 1, bool); near_seam[np.unique(lab_[:, 2 * WW - 40:2 * WW])] = True
drop = near_seam & (szs < 8000); drop[0] = False
dm = drop[lab_] & ~((vy >= 2 * 205) & (vy <= 2 * 240))
H2[dm] = (0, 0, 245); G2[dm] = SEA_SH; C2[dm] = SEA_CLI
# caravan coast: a passable strip down the Saharan Atlantic coast, Morocco -> Mexico -> the new south
cw = (vx >= 2 * (WW - 6) + 3 * N1) & (vx <= 2 * (WW + 11) + 4 * N2) & (vy >= 2 * 470) & (vy <= 2 * 720)
blocked = np.zeros((NVH, NVW), bool)
for c in (IMPASS, MNT_HI, MNT_LO, DENSE):
    blocked |= (G2 == np.array(c, np.uint8)).all(-1)
cm = cw & blocked & ((H2[..., 0] > 0) | (H2[..., 1] > 0))
G2[cm] = WILD; C2[cm] = SANDY

# ---------------------------------------------------------------- tiles: regions / features / aux layers
vl = (H2[..., 0] > 0) | (H2[..., 1] > 0)
tl = vl[1::2, 1::2][:NTH, :NTW]
R = np.zeros((NTH, NTW, 3), np.uint8); R[...] = SEA_R; R[tl] = WASTE
R[:TH, WW:WW + TW] = reg
# bridge tiles that became land in the old frame: Wasteland
oldsea_now_land = (R[:TH, WW:WW + TW] == np.array(SEA_R, np.uint8)).all(-1) & tl[:TH, WW:WW + TW]
_bb = np.zeros_like(oldsea_now_land); _bb[214:230, 0:11] = True          # only the Florida bridge box
oldsea_now_land &= _bb
R[:TH, WW:WW + TW][oldsea_now_land] = WASTE
F = np.zeros((NTH, NTW, 3), np.uint8); F[:TH, WW:WW + TW] = L["map_features.tga"][0]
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
t = t.replace(b"min  22.000", b"min  6.000", 1).replace(b"max  61.000", b"max  66.000", 1)
open(os.path.join(OUT, "descr_terrain.txt"), "wb").write(t)

# ---------------------------------------------------------------- checks: passability links
cg = G2[1::2, 1::2][:NTH, :NTW]
imp = np.zeros((NTH, NTW), bool)
for c in (MNT_HI, MNT_LO, DENSE, IMPASS):
    imp |= (cg == np.array(c, np.uint8)).all(-1)
pas = tl & ~imp
lab, _ = ndimage.label(pas, structure=np.ones((3, 3)))
def comp_at(x, r):
    w = lab[r - 6:r + 7, x - 6:x + 7]; v = w[w > 0]
    return np.bincount(v).argmax() if len(v) else 0
ire = comp_at(WW + 30, 215); sah = comp_at(WW + 60, 560); flo = comp_at(385, 222); mex = comp_at(380, 545)
sa_c = comp_at(WW + 200, 800); ind_c = comp_at(WW + 1100, 700)
print(f"size {NTW}x{NTH} tiles, vertices {NVW}x{NVH}")
print(f"Florida-Ireland linked: {flo == ire and flo > 0}; Mexico-Sahara linked: {mex == sah and mex > 0}; "
      f"South America-Sahara linked: {sa_c == sah and sa_c > 0}; India-old map linked: {ind_c == ire}")
print(f"new land tiles: NA {int((tl & (np.arange(NTW)[None, :] < WW)).sum())}, south band {int(tl[TH:, WW:].sum())}")
if PREV:
    v = np.zeros((NTH, NTW, 3), np.uint8)
    v[tl] = (150, 140, 110); v[tl & imp] = (90, 80, 70); v[~tl] = (40, 70, 120)
    v[(R == 0).all(-1)] = (255, 0, 0)
    Image.fromarray(v).save(PREV)
