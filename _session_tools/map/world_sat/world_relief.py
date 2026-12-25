"""Relief of the satellite world map (user 2026-12-18: "the map is scattered with such visage (hills) ... the heights are too
normalized - e.g. carpathian mountains are just hills").
  heights   mountains rise, with real summits (ETOPO1) sharpened by ridges; nothing is lowered. Valleys, passes,
            rivers, towns, ports, castle sites and shores stay where they were.
  ground    the HILLS paint stays only on rugged land, in broken patches; the rest gets its satellite land cover.
  seam      Dor-en-Ernil's flattened ridges and the river of Andrast (relief_seam.py)
  lowland   rolling plains, and woods and wild land instead of today's fields (relief_lowland.py)
  gates     the two ways through the Ural wall as real valleys (relief_gates.py)
  passes    every town can be reached, the Andes can be crossed (relief_passes.py)
  forests   dense forest where the satellite shows it, with roads left open (relief_forests.py)
The first two parts change no tile's passability; regions, rivers and towns are not touched. The Middle-earth block and
the ice frame stay as they are, the Ural wall too.
Runs on ws_stage/base after world_ural.py (run_all.sh); needs ws_stage/source.npz (world_build.py). Safe to re-run: it
keeps its input in ws_stage/pre_relief and starts from there while base still holds its own output.
    python world_relief.py [--preview dir]"""
import hashlib, os, re, shutil, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import worldlib as wl
from worldlib import *
import proj as P
ST = os.path.join(HERE, "ws_stage"); B = os.path.join(ST, "base"); PRE = os.path.join(ST, "pre_relief"); MARK = os.path.join(PRE, "output.md5")
EDIT = ("map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga", "map_regions.tga")
md5 = lambda: " ".join(hashlib.md5(open(os.path.join(B, f), "rb").read()).hexdigest() for f in EDIT)
if not (os.path.exists(MARK) and open(MARK).read() == md5()):
    os.makedirs(PRE, exist_ok=True)
    for f in EDIT:
        shutil.copy2(os.path.join(B, f), PRE)
L = {f: wl.tga_read(os.path.join(PRE if f in EDIT else B, f)) for f in FILES}
reg, hei, gro, cli, fea = (L[f][0] for f in FILES); h0, g0 = hei[..., 0].astype(np.float32), gro.copy()
S = np.load(os.path.join(ST, "source.npz")); elev, rug, lcv, kgv, latv = (S[k].astype(np.float32) for k in ("elev", "rug", "lcv", "kgv", "latv")); meV, ice = S["meV"], S["ice"]
VH, VW = h0.shape; rng = np.random.default_rng(1218)
import relief_seam
relief_seam.peaks(hei, gro, cli, meV, os.path.join(ST, "old_base")); relief_seam.river(hei, gro, cli, reg, fea); h0, g0 = hei[..., 0].astype(np.float32), gro.copy()
sea = (hei[..., 0] == 0) & (hei[..., 1] == 0); land = ~sea
fixed = meV | ice | sea
edt = ndimage.distance_transform_edt; up = lambda t: np.pad(t.repeat(2, 0).repeat(2, 1), ((0, 1), (0, 1)), mode="edge")


def nz(s, rng=rng):
    f = max(1, int(s // 3)); a = ndimage.gaussian_filter(rng.standard_normal((VH // f + 4, VW // f + 4)).astype(np.float32), s / f)
    a = ndimage.zoom(a, f, order=1)[:VH, :VW] if f > 1 else a[:VH, :VW]
    return a / a.std()


# the edges of Middle-earth that build_middle_earth.py painted with three mixed-up colour names (DaC's own heart is right)
tx = np.arange(VW)[None, :] / 2; ty = np.arange(VH)[:, None] / 2; m3 = {c: is_(gro, c) & meV for c in (LOWF, SPARSE, HIGHF)}
gro[m3[LOWF]] = SPARSE; gro[m3[SPARSE] & (tx > 1558)] = HIGHF; gro[m3[HIGHF] & ((tx > 1508) | ((ty > 1037) & (tx > 1420)))] = LOWF
# Dagorlad: the Dead Marshes lose their ring of impassable land and get a dry way from the battle plain to Ithilien (user 2026-12-18)
marsh = (tx > 1349.5) & (tx < 1380) & (ty > 886.5) & (ty < 919); ring = is_(gro, IMPASS) & marsh & ~sea; good = marsh & ~sea & np.any([is_(gro, c) for c in (SWAMP, WILD, MEDF, HIGHF)], 0)
_, (iy, ix) = edt(~good, return_indices=True); gro[ring] = gro[iy[ring], ix[ring]]
way = np.interp(ty[:, 0], [884, 892, 900, 908, 916, 922], [1369, 1372.5, 1368.5, 1372, 1373, 1375])[:, None]; dry = marsh & (abs(tx - way - .5) < 1.8) & is_(gro, SWAMP); gro[dry] = WILD
assert ring.any() and dry.any(); g0 = gro.copy()

# ------------------------------------------------------------------ heights
mhi, mlo, hil, imp = (is_(g0, c) for c in (MNT_HI, MNT_LO, HILLS, IMPASS))
mnt = (mhi | mlo) & ~fixed
lo, hi = ndimage.minimum_filter(elev, 15), ndimage.maximum_filter(elev, 15)
lo, hi = ndimage.gaussian_filter(lo, 4), ndimage.gaussian_filter(hi, 4)
summit = np.clip((elev - lo) / np.maximum(hi - lo, 60), 0, 1)                         # 0 valley floor .. 1 local top
ridge = 1 - np.clip(np.abs(nz(2.2)) / 1.5, 0, 1); ridge = .65 * ridge + .35 * (1 - np.clip(np.abs(nz(5)) / 1.5, 0, 1))
# how tall a range stands: its ruggedness and its height above the sea, softened over the range
big = ndimage.gaussian_filter(np.maximum(rug, 0), 3)
amp = np.interp(big, [40, 90, 160, 260, 400, 700], [0, 22, 62, 98, 118, 134]) * np.interp(elev, [0, 400, 1500, 3000], [.7, .9, 1.05, 1.1])
body = np.clip(ndimage.gaussian_filter(mnt.astype(np.float32), 1.6) * 1.5 - .15, 0, 1)      # rises from the mountain paint,
body = np.maximum(body, np.where(hil, .16, 0))                                            # hills only swell a little
body = ndimage.gaussian_filter(body, .8)
boost = amp * body * (.12 + .88 * (.55 * summit + .45 * ridge) ** 1.25 * 1.25)
keep = is_(reg, SETTLE) | is_(reg, PORT)
calm = np.clip((edt(~up(keep)) - 4) / 9, 0, 1) * np.clip((edt(~up(fea.any(-1))) - 2) / 7, 0, 1)
sites = np.zeros(reg.shape[:2], bool)                                                  # the castles' building ground (castle_data.nut)
CD = os.path.join(HERE, "..", "..", "..", "script", "ss63", "castle_data.nut")
for x, y in re.findall(r"site = \[(\d+), (\d+)\]", open(CD, encoding="utf-8").read()) if os.path.exists(CD) else ():
    if int(x) < sites.shape[1] and int(y) < sites.shape[0]:
        sites[sites.shape[0] - 1 - int(y), int(x)] = True
calm *= np.clip((edt(~up(sites)) - 3) / 7, 0, 1)
dsea = edt(land); calm *= np.clip(dsea / 10, 0, 1) * np.clip(edt(~meV) / 14, 0, 1) * np.clip(edt(~ice) / 10, 0, 1)
boost = np.where(fixed, 0, boost * calm)
h1 = h0 + boost; h1 = np.where(h1 > 215, 215 + (h1 - 215) * .45, h1); h1 = np.maximum(np.minimum(h1, 252), h0)      # summits do not clip flat
h1 = np.where(fixed, h0, h1); hb = np.round(h1).astype(np.uint8)
hei[land] = hb[land][:, None]

# ------------------------------------------------------------------ hills only where the land is rugged
mov = hil & ~fixed
f1, f2, f3 = nz(6), nz(14), nz(3)
steep = ndimage.gaussian_filter(rug, 1.0)
near = np.clip(1 - edt(~mnt) / 9, 0, 1)                                                 # foothills under the ranges
score = steep / 100 + .55 * near + .30 * f3 + .28 * f1
stay = ndimage.median_filter((score > 1.42).astype(np.uint8), 3).astype(bool)
g = np.zeros_like(gro); G = lambda m, c: g.__setitem__(m, c)                             # world_build's land cover, no dense woods
forest = np.isin(lcv, (1, 2, 3, 4, 5)); arid = np.isin(kgv, (4, 5, 6, 7)); north = latv > 60; inn = lambda *v: np.isin(lcv, v)
G(np.ones_like(land), WILD); G(inn(6, 7) & (f1 > .4), LOWF)
G(lcv == 10, LOWF); G((lcv == 10) & (f1 > .2), WILD); G((lcv == 10) & ~arid & (f2 > 0), MEDF)
G(lcv == 9, MEDF); G((lcv == 9) & (f1 > .5), SPARSE); G((lcv == 9) & (f1 < -.7), LOWF)
G(lcv == 8, SPARSE); G((lcv == 8) & (f1 < -.2), MEDF); G((lcv == 8) & north, WILD); G((lcv == 8) & north & (f1 > .6), SPARSE)
G(inn(12, 13), HIGHF); G((lcv == 12) & (f1 < -.6), MEDF); G(inn(14), MEDF)
G(forest, SPARSE); G(forest & (f1 * .7 + f2 * .7 < np.where((lcv == 2) | np.isin(kgv, (1, 2, 3)), -1.7, -.8)), MEDF)
m = mov & ~stay; gro[m] = g[m]

# ------------------------------------------------------------------ checks
t = lambda a: a[1::2, 1::2]
blocked = lambda a: np.any([is_(a, c) for c in IMPG], 0)
assert (blocked(gro) == blocked(g0)).all(), "passability changed"
assert (hei[fixed] == L["map_heights.tga"][0][fixed]).all() and (hb >= h0)[land].all()
kt = keep; assert (np.abs(t(h1) - t(h0))[kt] < 1).all(), "a town or port was lifted"
kinds = lambda a: set(np.unique((a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]).tolist()); assert kinds(gro) <= kinds(g0)
hl, o = t(is_(gro, HILLS)), t(hil); LT = t(land & ~meV & ~ice)
for nm, q in (("before", o), ("after", hl)):
    lab, k = ndimage.label(q, structure=np.ones((3, 3))); z = np.sort(np.bincount(lab.ravel())[1:])[::-1]
    print(f"hills {nm}: {q.sum()} tiles, {100 * (q & LT).sum() / LT.sum():.1f}% of the real-world land, largest patches {z[:4]}, deep inside hills {100 * (ndimage.uniform_filter(q.astype(float), 15)[q] > .8).mean():.0f}%")
RANGES = {"Carpathians": (18.5, 44.9, 26.5, 49.6), "Alps": (6, 44.3, 14.5, 47.6), "Caucasus": (39.5, 41.5, 48, 43.8), "Pyrenees": (-1.5, 42.2, 2.5, 43.1),
          "Scandes": (6, 59.5, 15, 66), "Pontic": (33, 39.8, 42, 41.2), "Zagros": (45.5, 30, 53, 36.5), "Andes": (-76, -20, -66, -10), "Rockies": (-117, 38, -105, 50), "Canada": (-112, 48, -78, 61), "Scandinavia": (8, 56, 31, 69), "Siberia": (62, 55, 90, 66), "Ufa-Embi": (52, 47, 66, 56.5)}
box = {}
for n, (a, b, c, d) in RANGES.items():
    p = np.array([P.fwd(x, y) for x in (a, c) for y in (b, d)]); x0, y0, x1, y1 = [int(v) for v in (*p.min(0), *p.max(0))]; box[n] = (x0, y0, x1, y1)
    sl = (slice(y0, y1), slice(x0, x1)); l = t(land)[sl]
    print(f"{n:12s}" + " -> ".join("p50 %3d p90 %3d p99 %3d max %3d" % (*np.percentile(t(h)[sl][l], [50, 90, 99]), t(h)[sl].max()) for h in (h0, h1)))
import json
import relief_forests, relief_gates, relief_lowland, relief_passes
passable = lambda: land[1::2, 1::2] & ~t(blocked(gro)) & ~is_(reg, (41, 140, 233))
S8 = np.ones((3, 3))


def sides(p):
    """do the provinces west and east of the Urals meet on p (inside their own land)?"""
    src = open(os.path.join(HERE, "world_ural.py"), encoding="utf-8").read(); pl = json.load(open(os.path.join(ST, "places.json"))); pv = np.load(os.path.join(ST, "prov.npy"))
    q = np.array([P.fwd(*map(float, m)) for m in re.findall(r"\((\d+\.\d), (\d+\.\d)\)", src[src.index("CREST = "):src.index("GATES = ")])]); w = np.zeros(pv.shape, int)
    for i, n in enumerate(pl["names"]):
        e = pl["towns"][n]; cx = np.interp(e["y"], q[:, 1], q[:, 0])
        if q[0, 1] - 60 <= e["y"] <= q[-1, 1] + 40 and abs(e["x"] - cx) < 160:
            w[pv == i] = 1 if e["x"] > cx else -1
    lab, _ = ndimage.label(p & (w != 0), structure=S8); z = np.bincount(lab.ravel()); a, b = (set(np.unique(lab[(w == v) & (lab > 0)])) for v in (-1, 1))
    return sum(z[k] >= 40 for k in a & b)


own = np.random.default_rng(63); nz2 = lambda s: nz(s, own)                            # its own dice, so that the passes and woods below stay where they are
relief_lowland.relief(hei, gro, reg, fea, elev, fixed, meV, ice, sites, nz2); grove = relief_lowland.cover(gro, cli, reg, fea, lcv, fixed, nz2)
gates = relief_gates.carve(hei, gro, cli, json.load(open(os.path.join(ST, "places.json")))["towns"], nz)
assert sides(passable()) and not sides(passable() & ~ndimage.binary_dilation(gates, iterations=3)), "the Ural wall leaks or is shut"
ways, ends = relief_passes.carve(hei, gro, cli, reg, fea, meV | ice, gates, np.clip((edt(~up(keep)) - 2) / 4, 0, 1) * np.clip((edt(~up(sites)) - 2) / 4, 0, 1), nz)
assert sides(passable()) and not sides(passable() & ~ndimage.binary_dilation(gates, iterations=3)), "the Ural wall leaks"
relief_forests.plant(hei, gro, cli, reg, fea, lcv, kgv, meV | ice, gates, ways, ends, grove, nz, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
assert sides(passable()) and not sides(passable() & ~ndimage.binary_dilation(gates, iterations=3)), "the gates are shut"
for f, a in zip(EDIT, (hei, gro, cli, fea, reg)):
    wl.tga_write(os.path.join(B, f), a, *L[f][1:])
open(MARK, "w").write(md5())
if "--preview" in sys.argv:
    from PIL import Image
    out = sys.argv[sys.argv.index("--preview") + 1]; os.makedirs(out, exist_ok=True)
    COL = {WILD: (150, 140, 95), SPARSE: (70, 105, 50), DENSE: (35, 70, 30), HILLS: (150, 105, 75), LOWF: (150, 150, 80), MEDF: (115, 150, 75), HIGHF: (200, 200, 90),
           SWAMP: (70, 110, 90), IMPASS: (120, 120, 120), MNT_HI: (235, 235, 240), MNT_LO: (120, 95, 85)}
    for n, (x0, y0, x1, y1) in box.items():
        sl = (slice(2 * y0 - 40, 2 * y1 + 40), slice(2 * x0 - 40, 2 * x1 + 40)); ims = []
        for h, gg in ((h0, g0), (hei[..., 0].astype(np.float32), gro)):
            hs, gs = h[sl], gg[sl]; im = np.full((*hs.shape, 3), (60, 110, 160), np.float32)
            for c, v in COL.items():
                im[is_(gs, c)] = v
            dy, dx = np.gradient(ndimage.zoom(hs, 1, order=0)); sh = np.clip(.95 + (-dx - dy) * -.045, .35, 1.6); im = (im * sh[..., None]).clip(0, 255)
            im[sea[sl]] = (60, 110, 160); ims.append(im.astype(np.uint8))
        Image.fromarray(np.concatenate([ims[0], np.zeros((ims[0].shape[0], 10, 3), np.uint8), ims[1]], 1)).resize(((2 * ims[0].shape[1] + 10) * 2, ims[0].shape[0] * 2), Image.LANCZOS).save(os.path.join(out, n + ".png"))
