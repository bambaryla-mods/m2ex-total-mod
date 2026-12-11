"""Extend the SS6.3 campaign map EAST by A tile columns (2026-11-13). Game x counts from the WEST edge, so no
coordinate in descr_strat / campaign_script / descr_events changes; the map images only grow on the right.
usage: python extend_east.py <base_dir> <out_dir> <dem.npz> <descr_strat> [--cols 204]

The new strip is built from real elevation (ETOPO1, 0.1 deg) in the map's own projection near its east edge:
  lon = 61 + (x - 1019.5) / 10      lat = 58 - (row - 119) / 14.8      (fitted on the eastern settlements)
Terrain classes follow real geography (taiga / forest-steppe / steppe / deserts / oases / highlands / Indus plain,
mountains by height). The Urals become one tall, wide impassable wall from the top edge to ~48N, continuing the
ridge of the north extension and overlapping the old map's eastern columns (keep-out around settlements etc.).
Existing regions reach 3-8 tiles into the strip; the rest is Wasteland (1,1,1).
"""
import sys, os, re
import numpy as np
from scipy import ndimage

BASE, OUT, DEMF, STRAT = sys.argv[1:5]
A = int(sys.argv[sys.argv.index("--cols") + 1]) if "--cols" in sys.argv else 204
AV = 2 * A
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(6101)


def tga_read(path):
    raw = open(path, "rb").read()
    idlen = raw[0]
    assert raw[1] == 0 and raw[2] == 2 and raw[16] == 24, path
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20); off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    return (a.copy() if top else a[::-1].copy()), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header); h, w = a.shape[:2]
    hdr[12], hdr[13], hdr[14], hdr[15] = w & 255, w >> 8, h & 255, h >> 8
    b = a if hdr[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


def n2(shape, sigma):
    a = ndimage.gaussian_filter(rng.random(shape), sigma)
    return (a - a.min()) / np.ptp(a)


FILES = ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga",
         "map_fog.tga", "map_roughness.tga", "map_trade_routes.tga")
L = {f: tga_read(os.path.join(BASE, f)) for f in FILES}
reg = L["map_regions.tga"][0]; hei = L["map_heights.tga"][0]; gro = L["map_ground_types.tga"][0]
cli = L["map_climates.tga"][0]; fea = L["map_features.tga"][0]
TH, TW = reg.shape[:2]; VH, VW = hei.shape[:2]
SEA_R, WASTE, PORT, SETTLE = (41, 140, 233), (1, 1, 1), (255, 255, 255), (0, 0, 0)
SEA_SH, SEA_DEEP, SEA_CLI = (196, 0, 0), (64, 0, 0), (0, 0, 249)
WILD, SPARSE, DENSE, HILLS, LOWF, MEDF, HIGHF = (0, 0, 0), (0, 128, 128), (0, 64, 0), (128, 128, 64), (101, 124, 0), (96, 160, 64), (0, 128, 0)
SWAMP, IMPASS, MNT_HI, MNT_LO = (0, 255, 128), (64, 64, 64), (196, 128, 128), (98, 65, 65)
CONIF, DECID, STEPPE, SANDY, ROCKY, SEMI, TROP, MEDIT, HIGHL, ALPINE, SNOWMT = (
    (247, 148, 29), (242, 101, 34), (237, 28, 36), (102, 45, 145), (146, 39, 143), (0, 114, 188), (0, 166, 81),
    (236, 0, 140), (141, 198, 63), (57, 181, 74), (237, 20, 91))

# ---------------------------------------------------------------- geography of the strip (vertex grid VH x AV)
vy, j = np.mgrid[0:VH, 0:AV]
gvx = VW + j                                            # global vertex column
x_t, row_t = gvx / 2.0, vy / 2.0
lon = 61 + (x_t - 1019.5) / 10.0
lat = 58 - (row_t - 119) / 14.8
D = np.load(DEMF); dl, dn, dg = D["lats"], D["lons"], D["grid"]
fi = np.clip((lat - dl[0]) / (dl[1] - dl[0]), 0, len(dl) - 1.001); fj = np.clip((lon - dn[0]) / (dn[1] - dn[0]), 0, len(dn) - 1.001)
i0, j0 = fi.astype(int), fj.astype(int); ti, tj = fi - i0, fj - j0
elev = (dg[i0, j0] * (1 - ti) * (1 - tj) + dg[i0 + 1, j0] * ti * (1 - tj) + dg[i0, j0 + 1] * (1 - ti) * tj + dg[i0 + 1, j0 + 1] * ti * tj)
# seam data (the old map's last vertex column)
old_e_h = hei[:, VW - 1].astype(int); old_e_sea = (old_e_h[:, 0] == 0) & (old_e_h[:, 1] == 0)


def poly_mask(pts):
    from PIL import Image, ImageDraw
    im = Image.new("L", (AV, VH), 0)
    ImageDraw.Draw(im).polygon([(2 * (1019.5 + (lo - 61) * 10) - VW, 2 * (119 + (58 - la) * 14.8)) for lo, la in pts], fill=1)
    return np.array(im).astype(bool)


sea = elev < 0
# Aral: the old map's Aral water at the seam continues ~6 tiles east with a rounded shore
aral = np.zeros_like(sea)
rows_w = np.where(old_e_sea & (np.arange(VH) > 2 * 280) & (np.arange(VH) < 2 * 360))[0]
if len(rows_w):
    c_, half = (rows_w.min() + rows_w.max()) / 2, (rows_w.max() - rows_w.min()) / 2 + 2
    reach = 14 * np.sqrt(np.clip(1 - ((np.arange(VH) - c_) / half) ** 2, 0, 1))
    aral = (j <= reach[:, None]) & (np.abs(np.arange(VH) - c_) <= half)[:, None]
balkhash = poly_mask([(73.4, 46.55), (74.2, 46.3), (75.4, 46.45), (76.6, 46.25), (77.8, 46.05), (79.2, 46.5), (79.25, 46.85),
                      (78.0, 46.4), (76.6, 46.6), (75.3, 46.85), (74.0, 46.8)])
issyk = poly_mask([(76.2, 42.45), (77.0, 42.25), (78.2, 42.35), (78.4, 42.55), (77.6, 42.8), (76.6, 42.7)])
lake = aral | balkhash | issyk
sea = sea | lake
sea[:, :8] = old_e_sea[:, None]                          # continuity with the old coast at the seam
land = ~sea

# ---------------------------------------------------------------- heights
CAL_E = [0, 100, 350, 750, 1250, 2000, 3000, 5000, 7200]
CAL_G = [6, 10, 28, 43, 65, 80, 120, 200, 250]
g = np.interp(np.maximum(elev, 0), CAL_E, CAL_G)
g = g * (0.85 + 0.3 * n2((VH, AV), 2)) + 4 * (n2((VH, AV), 1) - 0.5)
# the Urals: one tall, wide wall (crest from real geography, continuing the north-extension ridge)
crest_tab = [(66.6, 60.6), (64.0, 59.6), (62.0, 59.3), (60.0, 59.3), (58.0, 59.7), (56.0, 59.6), (54.0, 58.9), (52.0, 58.6),
             (50.0, 58.4), (48.0, 58.6), (47.0, 58.7)]
lat_rows = 58 - (np.arange(VH) / 2.0 - 119) / 14.8
crest_lon = np.interp(-lat_rows, [-a for a, b in crest_tab], [b for a, b in crest_tab])
crest_vx = 2 * (1019.5 + (crest_lon - 61) * 10 + 5)
# rows of the north strip (0..171 vertices) keep the north-extension ridge centre: find it from the map
old_mt = ((gro == np.array(MNT_HI)).all(-1) | (gro == np.array(MNT_LO)).all(-1))
for y in range(0, 172):
    cols = np.where(old_mt[y, 2 * 975:])[0]
    if len(cols):
        crest_vx[y] = 2 * 975 + np.median(cols)
crest_vx = ndimage.gaussian_filter1d(crest_vx, 6)
half_w = 2 * np.interp(lat_rows, [46.8, 48.5, 51.0, 66.6], [0, 7, 12, 12])
# keep-out: settlements, ports, strat objects, rivers in the old map
keep = np.zeros((TH, TW), bool)
for y, x in zip(*np.where((reg == SETTLE).all(-1) | (reg == PORT).all(-1))):
    keep[max(0, y - 5):y + 6, max(0, x - 5):x + 6] = True
st = open(STRAT, encoding="latin-1").read()
for xs, ys in re.findall(r"\bx\s+(\d+)\s*,\s*y\s+(\d+)", st) + re.findall(r"(?m)^\s*resource\s+\w+,\s*(\d+),\s*(\d+)", st):
    x, y = int(xs), TH - 1 - int(ys)
    keep[max(0, y - 5):y + 6, max(0, x - 5):x + 6] = True
keep |= ndimage.binary_dilation(fea.any(-1), iterations=1)


def ridge_field(vx_cols, vrows):
    """0..1 ridge strength for global vertex columns / rows"""
    d = np.abs(vx_cols - crest_vx[vrows]) / np.maximum(half_w[vrows], 1e-6)
    s = np.clip(1 - d ** 2, 0, 1) ** 0.6
    s[half_w[vrows] <= 0] = 0
    return s


R_new = ridge_field(gvx, vy)
rn = 1 - np.abs(n2((VH, AV), 2.5) * 2 - 1)
RH = 150 + 95 * rn
g = np.where(R_new > 0, np.maximum(g, g * (1 - R_new) + RH * R_new), g)
dsea = ndimage.distance_transform_edt(~sea)
g = np.where(dsea <= 3, np.minimum(g, 1 + dsea * 2), g)
t = np.clip(j / 16.0, 0, 1)
g = old_e_h[:, 0][:, None] * (1 - t) + g * t
g = np.clip(np.round(g), 1, 255).astype(np.uint8)
new_h = np.stack([g, g, g], -1)
depth = np.clip(-elev, 0, None)
blue = np.clip(255 - depth / 25.0, 175, 255).astype(np.uint8)
new_h[sea] = np.stack([np.zeros_like(blue), np.zeros_like(blue), blue], -1)[sea]
new_h[lake] = (0, 0, 250)
new_h[:, :8][old_e_sea] = hei[:, VW - 1][old_e_sea][:, None, :].repeat(8, 1).reshape(-1, 3) if False else new_h[:, :8][old_e_sea]

# ---------------------------------------------------------------- ground + climate (rules from real geography)
nz, nz2 = n2((VH, AV), 2.5), n2((VH, AV), 1.2)
G = np.zeros((VH, AV, 3), np.uint8); C = np.zeros((VH, AV, 3), np.uint8)
G[...] = WILD; C[...] = STEPPE


def put(mask, ground=None, clim=None):
    if ground is not None: G[mask] = ground
    if clim is not None: C[mask] = clim


# rivers are drawn later; their oases use this distance
# zone borders wander (no straight lines): +-1.5 deg of smooth noise on latitude and longitude
_zr = np.random.default_rng(6102)
def _zn(sig):
    a_ = ndimage.gaussian_filter(_zr.random((VH, AV)), sig); return (a_ - a_.min()) / np.ptp(a_)
latn = lat + (_zn(22) - 0.5) * 3.0 + (_zn(6) - 0.5) * 0.8
lonn = lon + (_zn(22) - 0.5) * 3.0 + (_zn(6) - 0.5) * 0.8
taiga = land & (latn >= 57.0)
put(taiga, DENSE, CONIF); put(taiga & (nz > 0.72), SWAMP); put(taiga & (nz2 > 0.82), SPARSE)
fsteppe = land & (latn >= 52.5) & (latn < 57.0)
put(fsteppe, LOWF, STEPPE); put(fsteppe & (nz > 0.6), SPARSE, CONIF); put(fsteppe & (nz > 0.78), DENSE, CONIF); put(fsteppe & (nz2 < 0.2), WILD)
steppe = land & (latn >= 45.0) & (latn < 52.5)
put(steppe, WILD, STEPPE); put(steppe & (nz > 0.55), LOWF); put(steppe & (latn < 47.5) & (nz2 < 0.3), WILD, SANDY)
desert = land & (latn >= 37.0) & (latn < 45.0) & (elev < 450)
put(desert, WILD, SANDY); put(desert & (nz > 0.66), IMPASS)
afghan = land & (latn >= 29.0) & (latn < 37.5) & (lonn < 71.0) & (elev >= 450)
put(afghan, WILD, HIGHL); put(afghan & (elev < 1300) & (latn < 32), WILD, ROCKY)
registan = land & (latn >= 29.5) & (latn < 32.0) & (lonn >= 62.0) & (lonn < 67.0) & (elev < 1300)
put(registan, WILD, SANDY); put(registan & (nz > 0.6), IMPASS)
baluch = land & (latn < 29.5) & (lonn < 67.2)
put(baluch, WILD, ROCKY); put(baluch & (nz2 > 0.7), HILLS)
indus_pl = land & (latn < 33.5) & (lonn >= 67.2) & (elev < 450)
put(indus_pl, LOWF, SEMI)
thar = indus_pl & (latn < 29.3) & (lonn >= 69.6) & (lonn < 75.8)
put(thar, WILD, SANDY); put(thar & (nz > 0.62), IMPASS)
punjab = land & (latn >= 29.0) & (latn < 33.0) & (lonn >= 71.0) & (elev < 450)
put(punjab, MEDF, SEMI); put(punjab & (nz2 > 0.6), HIGHF)
ganges = land & (latn < 30.5) & (lonn >= 76.3) & (elev < 400)
put(ganges, HIGHF, TROP); put(ganges & (nz2 > 0.65), SPARSE)
ferghana = land & (latn >= 39.8) & (latn < 42.0) & (lonn >= 68.8) & (lonn < 73.3) & (elev >= 250) & (elev < 1300)
put(ferghana, MEDF, SEMI)
# heights decide the mountains everywhere
put(land & (elev >= 1300) & (elev < 2200), HILLS, HIGHL)
put(land & (elev >= 2200) & (elev < 3500), MNT_LO, ALPINE)
put(land & (elev >= 3500), MNT_HI, SNOWMT)
# the Urals wall
put(land & (R_new > 0.12), MNT_LO, ALPINE)
put(land & (R_new > 0.35), MNT_HI, SNOWMT)
put(sea, SEA_SH, SEA_CLI); put(sea & (dsea > 0) & (depth > 60), SEA_DEEP)
lake_g, lake_c = gro[2 * 320, VW - 1], cli[2 * 320, VW - 1]
G[lake] = lake_g if not (lake_g == 0).all() else SEA_SH; C[lake] = lake_c if lake_c[2] > 0 else SEA_CLI

# ---------------------------------------------------------------- rivers (tile grid), drawn 4-connected without 2x2 blocks
NT = np.zeros((TH, A), bool)
fe_old = fea.copy()


def tile_of(lo, la):
    return int(round(119 + (58 - la) * 14.8 - 0.5)), int(round(1019.5 + (lo - 61) * 10 - 0.5)) - TW


def river(waypoints_lonlat, start_cell=None):
    """4-connected river path along its main axis (x for east-west rivers, rows for north-south ones); the minor
    coordinate drifts towards the polyline but never reverses right after a sideways step -> no 2x2 blocks"""
    tg = [tile_of(lo, la) for lo, la in waypoints_lonlat]
    if start_cell is not None:
        tg[0] = start_cell
    ys, xs = np.array([p[0] for p in tg], float), np.array([p[1] for p in tg], float)
    xmajor = np.ptp(xs) >= np.ptp(ys)
    maj, mnr = (xs, ys) if xmajor else (ys, xs)
    order = np.argsort(maj) if maj[-1] >= maj[0] else np.argsort(-maj)
    step = 1 if maj[-1] >= maj[0] else -1
    m0, m1 = int(round(maj[0])), int(round(maj[-1]))
    cur = int(round(mnr[0]))
    cells, last, since = [], 0, 2
    for m in range(m0, m1 + step, step):
        target = int(round(np.interp(m * step, maj[order] * step, mnr[order])))
        cells.append((cur, m) if xmajor else (m, cur))
        d = (target > cur) - (target < cur)
        if d and (d == last or since >= 2):
            while cur != target:
                cur += d
                cells.append((cur, m) if xmajor else (m, cur))
            last, since = d, 0
        else:
            since += 1
    return cells


rv_report = []
RIV, SRC = (0, 0, 255), (255, 255, 255)
# 1. rivers cut by the old east edge: continue them to a source
cont = {373: [(63.6, 39.1), (65.2, 37.8), (67.3, 37.25), (69.3, 37.15), (70.6, 37.3)]}       # Amu Darya -> Panj
for erow, wps in cont.items():
    hit = [(y, x) for y in range(erow - 3, erow + 4) for x in range(TW - 3, TW) if (fe_old[y, x] == SRC).all()]
    if not hit:
        rv_report.append(f"edge river near row {erow}: no source near the edge - left as is"); continue
    y0, xs0 = hit[0]
    fe_old[y0, xs0] = RIV                                   # its old source becomes river
    for x in range(xs0 + 1, TW):
        fe_old[y0, x] = RIV                                 # bridge to the old edge
    cells = river([(0, 0)] + wps, (y0, 0))
    for c in cells:
        if 0 <= c[1] < A:
            NT[c] = True
    rv_report.append((f"Amu Darya (from edge row {y0})", cells))
# 2. Syr Darya: Aral NE shore -> Ferghana;  3. Indus: Arabian Sea -> Attock
new_rivers = {"Syr Darya": [(61.15, 44.6), (63.5, 45.3), (65.5, 44.8), (66.6, 44.1), (68.3, 42.5), (69.2, 41.4), (70.6, 40.4), (71.8, 40.9), (72.8, 40.8)],
              "Indus": [(67.1, 23.9), (68.3, 25.4), (68.9, 27.6), (70.3, 28.9), (70.9, 31.8), (71.5, 33.0), (72.3, 33.9)]}
for nm, wps in new_rivers.items():
    cells = river(wps)
    # trim the mouth end: start at the first land tile next to water
    k0 = 0
    for k, (y, x) in enumerate(cells):
        if 0 <= x < A and land[2 * y + 1, 2 * x + 1]:
            k0 = k; break
    cells = cells[k0:]
    for c in cells:
        if 0 <= c[1] < A:
            NT[c] = True
    rv_report.append((nm, cells))
new_f = np.zeros((TH, A, 3), np.uint8)
new_f[NT] = RIV
for item in rv_report:
    if isinstance(item, tuple):
        nm, cells = item
        y, x = cells[-1]
        if 0 <= x < A:
            new_f[y, x] = SRC
FULL = np.concatenate([fe_old, new_f], 1).any(-1)
assert not (FULL[:-1, :-1] & FULL[1:, :-1] & FULL[:-1, 1:] & FULL[1:, 1:])[:, TW - 2:].any(), "2x2 river block"
_nb = sum(np.roll(np.roll(FULL, a, 0), b, 1) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
assert not (FULL & (_nb > 2))[:, TW:].any(), "river branches in the new strip"
# rivers: land + passable valley floor along their course, oases around them
rv_v = np.zeros((VH, AV), bool)
for y, x in zip(*np.where(NT)):
    rv_v[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
for y, x in zip(*np.where(NT)):
    if sea[2 * y + 1, 2 * x + 1]:
        sea[2 * y:2 * y + 3, 2 * x:2 * x + 3] = False
drv = ndimage.distance_transform_edt(~rv_v)
oasis = land & (drv <= 7 + 5 * nz) & (lat < 46) & (elev < 1500) & (lat > 24.4)
put(oasis & ~(G == np.array(MNT_HI)).all(-1), MEDF, SEMI)
put(oasis & (drv <= 3) & ~(G == np.array(MNT_HI)).all(-1), HIGHF)
put(rv_v & ~sea, WILD)
new_h[rv_v & ~sea] = np.minimum(new_h[rv_v & ~sea], 40)

# seam: dither old -> new over 14 vertex columns, so no straight line shows
dith = rng.random((VH, AV)) < np.clip(1 - j / 14.0, 0, 1)
G[dith & land] = gro[:, VW - 1][:, None, :].repeat(AV, 1)[dith & land]
C[dith & land] = cli[:, VW - 1][:, None, :].repeat(AV, 1)[dith & land]

# ---------------------------------------------------------------- the Urals over the OLD map's eastern columns
oy, ox = np.mgrid[0:VH, 2 * 960:VW]
R_old = ridge_field(ox, oy)
kv = np.zeros((VH, VW), bool)
for y, x in zip(*np.where(keep)):
    kv[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
kv = ndimage.binary_dilation(kv, iterations=2)
fade = np.clip(ndimage.distance_transform_edt(~kv) / 10.0, 0, 1)[:, 2 * 960:]
R_old = R_old * fade
osea = (hei[:, 2 * 960:, 0] == 0) & (hei[:, 2 * 960:, 1] == 0)
R_old[osea] = 0
rn_o = 1 - np.abs(n2(R_old.shape, 2.5) * 2 - 1)
oh = hei[:, 2 * 960:, 0].astype(float)
oh2 = np.maximum(oh, oh * (1 - R_old) + (150 + 95 * rn_o) * R_old)
sub_h = hei[:, 2 * 960:]; sub_g = gro[:, 2 * 960:]; sub_c = cli[:, 2 * 960:]
mk = R_old > 0.02
sub_h[mk] = np.stack([oh2, oh2, oh2], -1).astype(np.uint8)[mk]
sub_g[(R_old > 0.12)] = MNT_LO; sub_c[(R_old > 0.12)] = ALPINE
sub_g[(R_old > 0.35)] = MNT_HI; sub_c[(R_old > 0.35)] = SNOWMT

# ---------------------------------------------------------------- tiles: regions
tl = land[2 * np.arange(TH) + 1][:, 1::2][:, :A]
k = 3 + 5 * ndimage.gaussian_filter1d(rng.random(TH), 6) / max(1e-6, 1)
k = 3 + 5 * (k - k.min()) / max(1e-6, np.ptp(k))
new_r = np.zeros((TH, A, 3), np.uint8); new_r[...] = WASTE
special = lambda c: tuple(int(v) for v in c) in (SEA_R, SETTLE, PORT, WASTE)
for y in range(TH):
    src = None
    for dx in range(0, 4):
        c = reg[y, TW - 1 - dx]
        if not special(c):
            src = c; break
    if src is not None:
        new_r[y, :int(k[y])] = src
new_r[~tl] = SEA_R
new_r[NT & ~tl] = new_r[NT & ~tl]       # river tiles are land (forced above)

# ---------------------------------------------------------------- assemble + write
cat = lambda a, b: np.concatenate([a, b], 1)
fog, _, _ = L["map_fog.tga"]; rou, _, _ = L["map_roughness.tga"]; tr, _, _ = L["map_trade_routes.tga"]
out = {
    "map_regions.tga": cat(reg, new_r), "map_heights.tga": cat(hei, new_h), "map_ground_types.tga": cat(gro, G),
    "map_climates.tga": cat(cli, C), "map_features.tga": cat(fe_old, new_f),
    "map_fog.tga": cat(fog, np.repeat(fog[:, -1:], AV, 1)), "map_roughness.tga": cat(rou, np.repeat(rou[:, -1:], AV, 1)),
    "map_trade_routes.tga": cat(tr, np.zeros((TH, A, 3), np.uint8)),
}
for f, a in out.items():
    tga_write(os.path.join(OUT, f), a, L[f][1], L[f][2])
t = open(os.path.join(BASE, "descr_terrain.txt"), "rb").read()
t = t.replace(b"width  %d" % TW, b"width  %d" % (TW + A), 1)
open(os.path.join(OUT, "descr_terrain.txt"), "wb").write(t)
print(f"regions {TW}x{TH} -> {TW + A}x{TH}; vertices {VW}x{VH} -> {VW + AV}x{VH}")
print(f"strip: land {int(land.sum())} px, sea {int(sea.sum())}, lakes {int(lake.sum())}, Urals wall new {int((R_new > 0.35).sum())} px / old map {int((R_old > 0.35).sum())} px")
for item in rv_report:
    print(item if isinstance(item, str) else f"river {item[0]}: {len(item[1])} tiles, source at strip tile {item[1][-1]}")
