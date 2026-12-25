"""Terrain layers of the satellite world map -> ws_stage/base (2026-12-17). usage: python world_build.py
Sources: Natural Earth 10m land/lakes (coast), ETOPO1 (heights), MODIS IGBP land cover (ground), Koeppen-Geiger
(climate); the Middle-earth block is copied vertex for vertex from the live map (SRC). No settlements here."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]; os.chdir(MOD)
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.io import netcdf_file
import worldlib as wl
from worldlib import *
import proj as P
Image.MAX_IMAGE_PIXELS = None
SRC = os.path.join(HERE, "ws_stage", "old_base")                 # frozen copy of the map we start from
OUT = os.environ.get("WS_OUT") or os.path.join(HERE, "ws_stage", "base"); DATA = os.path.join(HERE, "data")
W, H = P.W, P.H; VW, VH = 2 * W + 1, 2 * H + 1
rng = np.random.default_rng(20261217)
SRCW, SRCE, SRCS, SRCN, PX = -170, 100, -60, 75, 40


def nz(s, shape=(VH, VW)):
    """unit-std smooth noise (large sigmas on a coarse grid: fast, same look)"""
    f = max(1, int(s // 3))
    sh = (shape[0] // f + 4, shape[1] // f + 4)
    a = ndimage.gaussian_filter(rng.standard_normal(sh).astype(np.float32), s / f)
    if f > 1:
        a = ndimage.zoom(a, f, order=1)
    a = a[:shape[0], :shape[1]]; return a / a.std()


def polys(f, keep=lambda p: True):
    im = Image.new("L", ((SRCE - SRCW) * PX, (SRCN - SRCS) * PX)); d = ImageDraw.Draw(im)
    for ft in json.load(open(os.path.join(DATA, f), encoding="utf-8"))["features"]:
        if not keep(ft["properties"]):
            continue
        g = ft["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            for i, ring in enumerate(poly):
                pts = [((q[0] - SRCW) * PX, (SRCN - q[1]) * PX) for q in ring]
                if max(p[0] for p in pts) < 0 or min(p[0] for p in pts) > im.size[0]:
                    continue
                d.polygon(pts, fill=0 if i else 1)
    return np.array(im).astype(bool)


def sample(a, lon, lat, order=1):
    """a on the source grid (PX px/deg, cell centres) at lon (1-D or 2-D) x lat (1-D)"""
    ppd = a.shape[1] / (SRCE - SRCW)
    if lon.ndim == 1:
        lon = np.broadcast_to(lon[None, :], (len(lat), len(lon)))
    la = np.broadcast_to(lat[:, None], lon.shape)
    c = [np.clip((SRCN - la) * ppd - .5, 0, a.shape[0] - 1), np.clip((lon - SRCW) * ppd - .5, 0, a.shape[1] - 1)]
    if order == 0:
        return a[np.round(c[0]).astype(int), np.round(c[1]).astype(int)]
    return ndimage.map_coordinates(a, c, order=1, output=np.float32)


print("map", W, "x", H)
# ------------------------------------------------------------------ sources
land_s = polys("ne_10m_land.geojson")
BIGLAKE = {"Lake Superior", "Lake Michigan", "Lake Huron", "Lake Erie", "Lake Ontario", "Lake Winnipeg", "Great Bear Lake",
           "Great Slave Lake", "Lake Ladoga", "Lake Onega", "Vaenern", "Vänern", "Lake Baikal", "Aral Sea", "Lake Balkhash",
           "Ysyk-Köl", "Issyk-Kul", "Lake Titicaca", "Lago Titicaca", "Lake Athabasca", "Reindeer Lake", "Lake Van", "Lake Urmia", "Daryacheh-ye Orumiyeh", "Van Gölü",
           "Great Salt Lake", "Lago de Nicaragua", "Lake Nicaragua", "Lake Manitoba", "Lake Winnipegosis", "Lake Nipigon", "Peipus", "Lake Peipus", "Vättern", "Vattern"}
lakes_seen = []


def lake(p):
    ok = (p.get("name") in BIGLAKE) or (p.get("scalerank") is not None and p["scalerank"] <= 1)
    if ok:
        lakes_seen.append(p.get("name"))
    return ok


land_s &= ~polys("ne_10m_lakes.geojson", lake)
print("lakes:", sorted(set(map(str, lakes_seen))))
SD = (ndimage.distance_transform_edt(land_s) - ndimage.distance_transform_edt(~land_s)).clip(-40, 40).astype(np.float32)
nc = netcdf_file(os.path.join(DATA, "etopo.nc"), "r", mmap=False)
elev_s = nc.variables["altitude"][:][::-1].astype(np.float32)[:2700, :5400]     # 20 px/deg, north up
rug_s = np.sqrt(np.maximum(ndimage.gaussian_filter(elev_s ** 2, 2.2) - ndimage.gaussian_filter(elev_s, 2.2) ** 2, 0))
IG = {(33, 138, 33): 1, (49, 204, 49): 2, (152, 204, 49): 3, (150, 250, 150): 4, (141, 186, 141): 5, (186, 141, 141): 6,
      (245, 222, 179): 7, (218, 235, 157): 8, (255, 213, 0): 9, (240, 185, 103): 10, (71, 131, 181): 11, (250, 239, 115): 12,
      (255, 0, 0): 13, (153, 147, 86): 14, (255, 255, 255): 15, (191, 191, 189): 16, (134, 202, 227): 17}
lc = np.array(Image.open(os.path.join(DATA, "landcover.png")).convert("RGB")); lk = (lc[..., 0].astype(np.int32) << 16) | (lc[..., 1].astype(np.int32) << 8) | lc[..., 2]
lc_s = np.zeros(lk.shape, np.uint8)
for c, v in IG.items():
    lc_s[lk == (c[0] << 16 | c[1] << 8 | c[2])] = v
lc_s[(lc_s == 0)] = 17
# water pixels inside land take the nearest land class
bad = (lc_s == 17); _, (iy, ix) = ndimage.distance_transform_edt(bad, return_indices=True); lc_s = lc_s[iy, ix]
kg = np.array(Image.open(os.path.join(DATA, "koppen.tif")))      # 120 px/deg, global
kg_s = kg[int((90 - SRCN) * 120) + 1:int((90 - SRCS) * 120):3, int((SRCW + 180) * 120) + 1:int((SRCE + 180) * 120):3].copy()
bad = kg_s == 0; _, (iy, ix) = ndimage.distance_transform_edt(bad, return_indices=True); kg_s = kg_s[iy, ix]
del kg, lk, lc

# ------------------------------------------------------------------ zones
vx = np.arange(VW) / 2.0; vy = np.arange(VH) / 2.0
lonE, latE = P.grid_eur(vx, vy); lonA, latA = P.grid_ame(vx, vy)
LOE = np.broadcast_to(lonE[None, :], (VH, VW)); LAE = np.broadcast_to(latE[:, None], (VH, VW))
LAA = np.broadcast_to(latA[:, None], (VH, VW))
wob = 1.2 * nz(1.5) + 0.8 * nz(5)                                  # coast irregularity below the data's scale (source px)
sdE = sample(SD, lonE, latE); sdA = sample(SD, lonA, latA)
landE = (sdE + 0.35 * wob > 0) & (LOE > -10.9) & (LAE < P.TOP + .3)
redsea = np.interp(latE, [12.4, 14, 16, 18, 20, 22, 24, 26, 28, 29.9, 30.6, 37.6], [43.35, 42.3, 40, 38.2, 37.6, 37.2, 36, 34.8, 33.9, 32.6, 32.4, 34])[:, None]
africa = (LAE < 37.6) & (LOE < redsea) & (LAE < 37.6) & ~((LOE > 11.9) & (LAE > 35.6)) & ~((LAE > 35.99) & (LOE < -3))
landE &= ~(africa & (LAE < 21.6 + 0.9 * nz(14) + 0.35 * nz(5)))
landE &= ~((LAE > 70.3) & (LOE > 50) & (LOE < 60.5)) & ~((LAE < 14) & (LOE > 42.5) & (LOE < 55) & (LAE < 12.6)) & ~((LAE < 13.5) & (LOE > 51.5) & (LOE < 56) & (LAE < 12.9))
landA = (sdA + 0.35 * wob > 0) & (lonA < -33.9) & (lonA > -168.6) & (LAA < P.TOP + .3)
landA &= ~((LAA > 59) & (lonA > np.interp(LAA, [59, 66, 70, 72, 75], [-56, -58, -62, -68, -74])))        # Greenland

# ------------------------------------------------------------------ Middle-earth block
O = {f: wl.tga_read(os.path.join(SRC, f)) for f in FILES}
oreg, ohei, ogro, ocli, ofea = (O[f][0] for f in FILES)
me = np.load(os.path.join(HERE, "ws_stage", "me_mask.npy"))        # tile mask on the OLD map (world_regions.me_mask)
OH, OW = me.shape
meT = np.zeros((H, W), bool); ty, tx = np.where(me); meT[ty + P.MDY, tx + P.MDX] = True
me_v = np.zeros((2 * OH + 1, 2 * OW + 1), bool)
for a in (0, 1, 2):
    for b in (0, 1, 2):
        me_v[2 * ty + a, 2 * tx + b] = True
osea = (ohei[..., 0] == 0) & (ohei[..., 1] == 0)
oy, ox = np.where(me_v); meV = np.zeros((VH, VW), bool); meV[oy + 2 * P.MDY, ox + 2 * P.MDX] = True
me_land = np.zeros((VH, VW), bool); me_land[oy + 2 * P.MDY, ox + 2 * P.MDX] = ~osea[oy, ox]

# ------------------------------------------------------------------ land bridges and closed straits (tile coordinates)
E, A = P.eur, P.ame


def stroke(pts, wid, rag=1.5):
    im = Image.new("L", (VW, VH)); ImageDraw.Draw(im).line([(2 * x, 2 * y) for x, y in pts], fill=1, width=1)
    ys, xs = np.where(np.array(im)); y0, y1, x0, x1 = max(0, ys.min() - 60), ys.max() + 60, max(0, xs.min() - 60), xs.max() + 60
    d = ndimage.distance_transform_edt(np.array(im)[y0:y1, x0:x1] == 0)
    o = np.zeros((VH, VW), bool); n = RAG[y0:y1, x0:x1][:d.shape[0], :d.shape[1]]
    o[y0:y1, x0:x1][:d.shape[0], :d.shape[1]] = d < 2 * (wid + rag * n); return o


RAG = nz(5) * .7 + nz(2) * .3
nf, ie = A(-53.4, 47.6), E(-9.6, 52.2)
mid = ((nf[0] + ie[0]) / 2, (nf[1] + ie[1]) / 2 + 9)
BRIDGES = {"newfoundland-ireland": ([nf, mid, ie], 7, 2), "belle isle": ([A(-56.9, 51.2), A(-56.6, 51.9)], 3.5, 1),
           "london-bruges": ([E(1.0, 51.2), E(2.5, 50.95)], 2.6, .5), "dublin-argyll": ([E(-6.1, 55.0), E(-5.0, 55.2)], 2.4, .5), "mann": ([E(-5.45, 54.75), E(-4.75, 54.3)], 5.5, .9), "mann-galloway": ([E(-4.75, 54.3), E(-4.5, 54.85)], 3.6, .8),
           "messina": ([E(15.4, 38.2), E(16.1, 38.25)], 2.2, .3), "dardanelles": ([E(26.2, 40.1), E(26.9, 40.35)], 2.4, .3),
           "aland": ([E(17.9, 60.2), E(19.9, 60.3), E(22.4, 60.5)], 6, 1.5),
           "magellan": ([A(-71.5, -52.3), A(-69.0, -53.9), A(-67.5, -54.5)], 5, 1), "chiloe": ([A(-73.2, -41.5), A(-73.8, -42.6)], 3, .8),
           "vancouver": ([A(-123.1, 49.2), A(-125.2, 49.6)], 4, 1)}
ISLES = [E(28.0, 35.85)]                                             # small islands with a town stay (Rhodes)
for q in ISLES:
    BRIDGES[f'isle {q}'] = ([(q[0] - 1.5, q[1] + 1), (q[0] + 1.5, q[1] - 1)], 2.4, .3)
BRIDGES['me south-east'] = ([(1496, 1044), (1520, 1047), (1548, 1045), (1580, 1048)], 4, 2.4)      # a ruler-straight old coast
force = np.zeros((VH, VW), bool)
for n, (pts, wid, rag) in BRIDGES.items():
    force |= stroke(pts, wid, rag)
BOSPHORUS = stroke([E(29.2, 41.35), E(29.0, 40.9)], 1.2, 0)
BOSPHORUS |= stroke([E(12.45, 56.25), E(12.75, 55.8), E(12.75, 55.2)], 1.5, 0) | stroke([E(36.55, 45.75), E(36.55, 45.2), E(36.45, 44.8)], 1.4, 0)   # Oresund, Kerch

land = landE | landA | force
land &= ~BOSPHORUS
land = np.where(meV, me_land, land)
both = landE | landA
# seam: no sea slits between the Middle-earth block and the real land around it
near_me = ndimage.distance_transform_edt(~meV) < 22
cl = ndimage.binary_closing(land, structure=ndimage.generate_binary_structure(2, 1), iterations=9) & near_me & ~meV
real_near = ndimage.distance_transform_edt(~(landE | landA)) < 12
land |= cl & real_near
# crumbs: small land bodies go, except real Old World islands of some size; the Americas are one mainland
lab, k = ndimage.label(land); size = np.bincount(lab.ravel())
objs = ndimage.find_objects(lab); main = np.argmax(size[1:]) + 1
XA = P.XI - 40
keep = np.zeros(k + 1, bool); keep[main] = True
for q in ISLES:
    keep[lab[int(2 * q[1]), int(2 * q[0])]] = True
for i in range(1, k + 1):
    cx = (objs[i - 1][1].start + objs[i - 1][1].stop) / 4; cy = (objs[i - 1][0].start + objs[i - 1][0].stop) / 4
    if cx > XA and size[i] >= 4 * 40 and E(0, 60)[1] < cy < E(0, 6)[1] and not (E(50, 0)[0] < cx < E(60, 0)[0] and cy > E(0, 15)[1]):
        keep[i] = True
land = keep[lab]
for i in np.where(keep)[0]:
    if i != main:
        print("  body", size[i] // 4, "tiles at", (objs[i - 1][1].start // 2, objs[i - 1][0].start // 2), (objs[i - 1][1].stop // 2, objs[i - 1][0].stop // 2))
print("land bodies kept", int(keep.sum()), "of", k, "largest", np.sort(size[1:])[::-1][:12] // 4)
lab, k = ndimage.label(~land); size = np.bincount(lab.ravel()); size[0] = 0
pond = (size[lab] < 4 * 14) & (lab > 0) & ~meV
land |= pond

# ------------------------------------------------------------------ ice frame
tyx = np.minimum.reduce([np.broadcast_to(vx[None, :], (VH, VW)), np.broadcast_to((W - vx)[None, :], (VH, VW)),
                         np.broadcast_to(vy[:, None], (VH, VW)), np.broadcast_to((H - vy)[:, None], (VH, VW))])
fr = 8.5 + 2.0 * nz(16) + 1.0 * nz(5)
ice = tyx < fr
land |= ice

# ------------------------------------------------------------------ per-vertex source values
amer = (np.broadcast_to(vx[None, :], (VH, VW)) < (nf[0] + ie[0]) / 2) & (np.broadcast_to(vy[:, None], (VH, VW)) < 660)
amer |= landA & ~landE
d1 = ndimage.distance_transform_edt(~landA); d2 = ndimage.distance_transform_edt(~landE); amer |= (d1 < d2); amer &= ~(d2 < d1)
pick = lambda a, o: np.where(amer, sample(a, lonA, latA, o), sample(a, lonE, latE, o))
elev = pick(elev_s, 1); rug = pick(rug_s, 1); lcv = pick(lc_s, 0); kgv = pick(kg_s, 0)
latv = np.where(amer, LAA, LAE)
# majority-smooth the land cover and the climate so single pixels do not speckle


def majority(a, n, s):
    best = np.full(a.shape, -1, np.float32); out = a.copy()
    for v in range(1, n + 1):
        m = a == v
        if m.any():
            f = ndimage.gaussian_filter(m.astype(np.float32), s); w_ = f > best; best[w_] = f[w_]; out[w_] = v
    return out


lcv = majority(lcv, 16, 1.3); kgv = majority(kgv, 30, 2.5)

# ------------------------------------------------------------------ heights
g_of = lambda e: np.interp(e, [-50, 0, 100, 350, 750, 1250, 2000, 3000, 5000, 7200], [5, 6, 10, 24, 42, 64, 88, 125, 200, 250])
hv = g_of(elev) + np.clip(rug / 90, 0, 6) * nz(1.6)
dl = ndimage.distance_transform_edt(land)
hv = np.minimum(np.maximum(hv, 5), 1 + 2.2 * dl)                   # shores climb gently
hv = np.where(land, np.clip(hv, 1, 252), 0)

# ------------------------------------------------------------------ ground
f1, f2, f3 = nz(6), nz(14), nz(3)
asia_plateau = ~amer & (elev > 4300)
mhi = ((elev > 2300) & (rug > 250)) | (rug > 430) | asia_plateau
mlo = ~mhi & (((elev > 1000) & (rug > 150)) | (rug > 215))
hil = ~mhi & ~mlo & ((rug > 72) | ((elev > 600) & (rug > 48)))
gro = np.zeros((VH, VW, 3), np.uint8); G = lambda m, c: gro.__setitem__(m, c)
forest = np.isin(lcv, (1, 2, 3, 4, 5)); arid = np.isin(kgv, (4, 5, 6, 7)); north = latv > 60
G(lcv == 16, WILD); G((lcv == 7) | (lcv == 6), WILD)
G(np.isin(lcv, (6, 7)) & (f1 > .4), LOWF)
G(lcv == 10, LOWF); G((lcv == 10) & (f1 > .2), WILD); G((lcv == 10) & ~arid & (f2 > 0), MEDF)
G(lcv == 9, MEDF); G((lcv == 9) & (f1 > .5), SPARSE); G((lcv == 9) & (f1 < -.7), LOWF)
G(lcv == 8, SPARSE); G((lcv == 8) & (f1 < -.2), MEDF); G((lcv == 8) & north, WILD); G((lcv == 8) & north & (f1 > .6), SPARSE)
G(np.isin(lcv, (12, 13)), HIGHF); G((lcv == 12) & (f1 < -.6), MEDF); G(lcv == 14, MEDF)
G(lcv == 11, SWAMP); G((lcv == 11) & (f3 < .1), WILD)
G(forest, SPARSE); G(forest & (f1 * .7 + f2 * .7 > .55), DENSE); G(forest & (f1 * .7 + f2 * .7 < np.where((lcv == 2) | np.isin(kgv, (1, 2, 3)), -1.7, -.8)), MEDF)
G(hil, HILLS); G(hil & forest & (f1 > .3), SPARSE)
G(mlo, MNT_LO); G(mhi, MNT_HI)
G(lcv == 15, MNT_HI)

# ------------------------------------------------------------------ climates
cli = np.zeros((VH, VW, 3), np.uint8); C = lambda m, c: cli.__setitem__(m, c)
K = lambda *v: np.isin(kgv, v)
C(land, DECID)
C(K(1, 2), TROP); C(K(3), TROP); C(K(3) & np.isin(lcv, (9, 10, 12, 7)) & (f2 > .2), SEMI)
C(K(4), ROCKY); C(K(4) & (lcv == 16) & (rug < 45), SANDY); C(K(5), ROCKY); C(K(5) & (lcv == 16) & (rug < 45), SANDY)
C(K(6), SEMI); C(K(7), STEPPE); C(K(8, 9), MEDIT); C(K(10), HIGHL)
C(K(11), SEMI); C(K(12, 13), HIGHL); C(K(14, 15), DECID); C(K(16), CONIF)
C(K(17, 18), HIGHL); C(K(17, 18) & np.isin(lcv, (10, 7, 12)), STEPPE); C(K(19, 20, 23, 24, 27, 28), CONIF)
C(K(21, 22, 25, 26), DECID); C(K(22, 26) & np.isin(lcv, (1, 3, 5)), CONIF); C(K(21, 25, 26) & (lcv == 10), STEPPE)
C(K(29, 30) & (np.abs(latv) > 57), PERMA); C(K(29, 30) & (np.abs(latv) <= 57), ALPINE)
C(mlo & ~arid, ALPINE); C(mhi, SNOWMT); C(mhi & (elev < 1800) & (np.abs(latv) < 45), HIGHL)
C(lcv == 15, SNOWMT)

# ------------------------------------------------------------------ sea
ds = ndimage.distance_transform_edt(~land)
blue = np.clip(np.maximum(253 - 4 * ds, 255 + np.minimum(elev, 0) / 25), 170, 253)
sea = ~land
gro[sea] = SEA_DEEP; gro[sea & ((ds < 20 + 6 * f2) | (elev > -220))] = SEA_SH
# the Newfoundland-Ireland-Brazil ocean and the Norwegian Sea stay sailable in wide coastal lanes only (as today)
cli[sea] = SEA_CLI

# ------------------------------------------------------------------ bridges and seam land need real ground
new = land & ~landE & ~landA & ~meV & ~ice
G(new, MEDF); G(new & (f1 > .5), SPARSE); C(new, DECID); hv[new] = np.minimum(hv[new], 14); hv[new] = np.maximum(hv[new], np.minimum(1 + 2 * dl[new], 9))
saha = new & (np.broadcast_to(vy[:, None], (VH, VW)) > E(0, 33)[1]) & (np.broadcast_to(vx[None, :], (VH, VW)) > E(-12, 0)[0]) & (np.broadcast_to(vy[:, None], (VH, VW)) < E(0, 18)[1])
G(saha, WILD); C(saha, SEMI)
# one-vertex beach on warm, flat coasts
beach = land & (dl <= 1.0) & (np.abs(latv) < 45) & ~mhi & ~mlo & ~hil & ~ice
G(beach & (f3 > .6), (255, 255, 255))

hei = np.zeros((VH, VW, 3), np.uint8); hb = np.round(hv).astype(np.uint8)
hei[land] = np.stack([hb] * 3, -1)[land]; hei[sea, 2] = np.round(blue[sea]).astype(np.uint8)

# ------------------------------------------------------------------ paste Middle-earth, blend its inland rim
sy, sx = oy, ox; dy, dx = oy + 2 * P.MDY, ox + 2 * P.MDX
hei[dy, dx] = ohei[sy, sx]; gro[dy, dx] = ogro[sy, sx]; cli[dy, dx] = ocli[sy, sx]
lnd = ~((hei[..., 0] == 0) & (hei[..., 1] == 0))
# the old map's ice frame touched Middle-earth's south coast: those leftovers become the land next to them
south = np.broadcast_to(vy[:, None], (VH, VW)) > P.MDY + 760
import relief_seam
chip = relief_seam.ice_chip(meV, lnd, south, cli, gro)[0];          # only patches with permafrost: real ridges stay
ok = meV & lnd & ~ndimage.binary_dilation(chip, iterations=2)
_, (iy, ix) = ndimage.distance_transform_edt(~ok, return_indices=True); chip = ndimage.binary_dilation(chip, iterations=2) & meV & lnd
gro[chip] = gro[iy[chip], ix[chip]]; cli[chip] = cli[iy[chip], ix[chip]]; flat_ = np.minimum(hei[..., 0], 1 + 1.6 * ndimage.distance_transform_edt(lnd)).clip(1, 26).astype(np.uint8)
hei[chip] = np.stack([flat_] * 3, -1)[chip]; print("old ice in the south replaced:", int(chip.sum()), "vertices")
din = ndimage.distance_transform_edt(meV); dout = ndimage.distance_transform_edt(~meV)
wl_ = ndimage.gaussian_filter(lnd.astype(np.float32), 4); sm = ndimage.gaussian_filter(np.where(lnd, hei[..., 0], 0).astype(np.float32), 4) / np.maximum(wl_, 1e-3)
rim = lnd & (dout <= 14) & ~meV; t = np.clip(dout / 14, 0, 1)
val = hei[..., 0] * t + sm * (1 - t); val = np.minimum(np.maximum(val, 1), 1 + 2.2 * ndimage.distance_transform_edt(lnd))
hei[rim] = np.stack([np.round(val).astype(np.uint8)] * 3, -1)[rim]
# the Sahara fades into Middle-earth through semi-arid scrub
fade = lnd & ~meV & ~amer & (dout < 26 + 9 * f2) & (latv < 34)
cli[fade & ~mhi] = SEMI; gro[fade & is_(gro, WILD) & (f1 > .1)] = LOWF

# ------------------------------------------------------------------ frame on top
plate = np.clip(225 * np.clip((fr - tyx) / 2.5, 0, 1) + 12 * nz(3), 2, 250)
hi = np.round(plate).astype(np.uint8)
hei[ice] = np.stack([hi] * 3, -1)[ice]; gro[ice] = IMPASS; cli[ice] = PERMA

# ------------------------------------------------------------------ features: only Middle-earth's own for now
fea = np.zeros((H, W, 3), np.uint8)
fea[ty + P.MDY, tx + P.MDX] = ofea[ty, tx]
os.makedirs(OUT, exist_ok=True)


def put(f, a, src=None):
    hd, tail = wl.tga_read(os.path.join(SRC, f))[1:]
    hd = bytearray(hd); h, w = a.shape[:2]; hd[12], hd[13], hd[14], hd[15] = w & 255, w >> 8, h & 255, h >> 8
    wl.tga_write(os.path.join(OUT, f), a, bytes(hd), tail)


put("map_heights.tga", hei); put("map_ground_types.tga", gro); put("map_climates.tga", cli); put("map_features.tga", fea)
put("map_fog.tga", np.full((VH, VW, 3), 255, np.uint8)); put("map_roughness.tga", np.zeros((2 * H, 2 * W, 3), np.uint8)); put("map_trade_routes.tga", np.zeros((H, W, 3), np.uint8))
np.savez_compressed(os.path.join(HERE, "ws_stage", "masks.npz"), me=meT, ice=ice[1::2, 1::2], landA=(landA & ~landE)[1::2, 1::2], amer=amer[1::2, 1::2], new=new[1::2, 1::2])
np.savez_compressed(os.path.join(HERE, "ws_stage", "source.npz"), elev=elev.astype(np.float16), rug=rug.astype(np.float16), lcv=lcv.astype(np.uint8), kgv=kgv.astype(np.uint8), latv=latv.astype(np.float16), amer=amer, meV=meV, ice=ice)   # for world_relief.py
t_ = open(os.path.join(SRC, "descr_terrain.txt"), newline="").read()
t_ = t_.replace(f"width  {OW}", f"width  {W}").replace(f"height  {OH}", f"height  {H}"); assert str(W) in t_ and str(H) in t_
open(os.path.join(OUT, "descr_terrain.txt"), "w", newline="").write(t_)
L = lnd | ice
for nm, a, names in (("ground", gro, "WILD SPARSE DENSE HILLS LOWF MEDF HIGHF SWAMP IMPASS MNT_HI MNT_LO"), ("climate", cli, "CONIF DECID STEPPE SANDY ROCKY SEMI TROP MEDIT HIGHL ALPINE SNOWMT PERMA")):
    print(nm, {n: round(float((is_(a, getattr(wl, n)) & L).sum() / L.sum()), 3) for n in names.split()})
