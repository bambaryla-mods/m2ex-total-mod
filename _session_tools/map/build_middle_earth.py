"""Middle-earth map build (design doc 2026-11-24 Part F) - STAGING ONLY (2026-11-24).
usage: python build_middle_earth.py [--out <dir>] [--no-radar]
   default out = _session_tools/map/me_stage   (never writes into data/)

Reads the live base layers (must be 1674 x 887) and DaC's map, writes a complete staged world laid out like the mod:
  <out>/data/world/maps/base/                      map_*.tga, descr_regions, descr_terrain, descr_sounds_music_types
  <out>/data/world/maps/campaign/imperial_campaign/ descr_strat (y shifted +100, removed provinces gone, new rebels),
                                                   lookup, mercenaries, radar_map1/2, disasters.tga
  <out>/data/text/imperial_campaign_regions_and_settlement_names.txt
  <out>/me_provinces.json   every new province (group, names, colour, tile, template)
  <out>/me_removed.json     the 112 removed provinces (remove_regions.py spec format) + characters dropped with them
  <out>/previews/*.png

Frame: 1674 x 887 -> 1728 x 987 tiles. x unchanged; image rows unchanged at the top, game y += 100.
DaC (510 x 487) pasted at tile (380, 500): its game y equals the new game y, its x + 380.
Layer sources per vertex: old map / removed (sea) / Middle-earth / Brazil underlay / east strip (ETOPO1) / bridges.
Rules: kept provinces always win over pasted land (only the 112 removed provinces' tiles are replaced); the 3x3 of
every kept settlement and the 5x5 apron of every kept port stay untouched.
"""
import os, re, sys, json, heapq
import numpy as np
from scipy import ndimage
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(os.path.dirname(HERE))
MODS = os.path.dirname(MOD)
sys.path.insert(0, HERE)
from worldlib import tga_read

OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(HERE, "me_stage")
NO_RADAR = "--no-radar" in sys.argv
LB = os.path.join(MOD, "data", "world", "maps", "base")
LC = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign")
DB = os.path.join(MODS, "Divide_and_Conquer_EUR", "data", "world", "maps", "base")
DC = os.path.join(MODS, "Divide_and_Conquer_EUR", "data", "world", "maps", "campaign", "imperial_campaign")
DEM = os.path.join(HERE, "me_mock", "dem")
OB = os.path.join(OUT, "data", "world", "maps", "base")
OC = os.path.join(OUT, "data", "world", "maps", "campaign", "imperial_campaign")
OT = os.path.join(OUT, "data", "text")
PV = os.path.join(OUT, "previews")
for d in (OB, OC, OT, PV):
    os.makedirs(d, exist_ok=True)
assert os.path.abspath(OUT).startswith(os.path.abspath(HERE)), "staging only"

DX, DY, GROW, XE = 380, 500, 100, 1728
SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
NONLAND = {SEA_R, PORT, SETTLE, WASTE}
WILD, SPARSE, DENSE, HILLS, LOWF, MEDF, HIGHF = (0, 0, 0), (0, 128, 128), (0, 64, 0), (128, 128, 64), (101, 124, 0), (96, 160, 64), (0, 128, 0)
SWAMP, IMPASS, MNT_HI, MNT_LO, BEACH = (0, 255, 128), (64, 64, 64), (196, 128, 128), (98, 65, 65), (255, 255, 255)
SEA_SH, SEA_DEEP, SEA_CLI, LAKE_CLI = (196, 0, 0), (64, 0, 0), (0, 0, 249), (0, 0, 252)
CONIF, DECID, STEPPE, SANDY, ROCKY, SEMI, TROP, MEDIT, HIGHL, ALPINE, SNOWMT, PERMA = (
    (247, 148, 29), (242, 101, 34), (237, 28, 36), (102, 45, 145), (146, 39, 143), (0, 114, 188), (0, 166, 81),
    (236, 0, 140), (141, 198, 63), (57, 181, 74), (237, 20, 91), (255, 242, 0))
IMPG = (DENSE, MNT_LO, IMPASS, MNT_HI)
CAL_E = [0, 100, 350, 750, 1250, 2000, 3000, 5000, 7200]
CAL_G = [6, 10, 28, 43, 65, 80, 120, 200, 250]
is_ = lambda a, c: (a == np.array(c, np.uint8)).all(-1)
key3 = lambda a: (a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2]
rng = np.random.default_rng(3019)
log = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s); log.append(s)


def nz(sigma, shape):
    a = ndimage.gaussian_filter(rng.standard_normal(shape), sigma)
    return a / (a.std() + 1e-9)


def tiles_to_v(t, VH, VW):
    """tile mask -> vertex mask of the full 3x3 blocks"""
    v = np.zeros((VH, VW), bool); TH, TW = t.shape
    tv = t.repeat(2, 0).repeat(2, 1)
    for a in (0, 1):
        for b in (0, 1):
            v[a:2 * TH + a, b:2 * TW + b] |= tv
    return v


def kron2(t):
    return t.repeat(2, 0).repeat(2, 1)


# ====================================================================== load
def load_tga(path):
    a, h, t = tga_read(path)
    return a, h, t


FILES = ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga",
         "map_fog.tga", "map_roughness.tga", "map_trade_routes.tga")
L = {f: load_tga(os.path.join(LB, f)) for f in FILES}
reg0, hei0, gro0, cli0, fea0 = (L[f][0] for f in FILES[:5])
TH0, TW0 = reg0.shape[:2]; VH0, VW0 = hei0.shape[:2]
if (TW0, TH0) != (1674, 887):
    raise SystemExit(f"STOP: live map is {TW0} x {TH0}, not 1674 x 887 - not guessing")
TH, TW = TH0 + GROW, XE
VH, VW = 2 * TH + 1, 2 * TW + 1
say(f"live map {TW0} x {TH0} -> staged {TW} x {TH} (vertex {VW} x {VH})")

PIL = lambda p: np.array(Image.open(p).convert("RGB"))
dreg, dhei, dgro, dcli, dfea = (PIL(os.path.join(DB, f)) for f in FILES[:5])
dfog, drou = PIL(os.path.join(DB, "map_fog.tga")), PIL(os.path.join(DB, "map_roughness.tga"))
DTH, DTW = dreg.shape[:2]; DVH, DVW = dhei.shape[:2]
assert (DTW, DTH) == (510, 487) and DY + DTH == TH


def region_entries(path):
    """[(province, body lines)] of a descr_regions file"""
    t = open(path, encoding="latin-1").read()
    out = []
    for m in re.finditer(r"(?ms)^ *([A-Za-z]\S*)[ \t]*\r?\n(.*?)(?=^ *[A-Za-z;]|\Z)", t):   # DaC writes " Erebor_Province"
        out.append((m.group(1), [l.rstrip("\r") for l in m.group(2).split("\n") if l.strip()]))
    return out


def entry_colour(body):
    b = [l.strip() for l in body]
    if b and b[0].startswith("legion"):
        b = b[1:]
    if len(b) > 3 and re.fullmatch(r"\d+\s+\d+\s+\d+", b[3]):
        return tuple(map(int, b[3].split())), b[0]
    return None, None


OENT = region_entries(os.path.join(LB, "descr_regions.txt"))
ocol = {}; osett = {}
for n, b in OENT:
    c, s = entry_colour(b)
    if c:
        ocol[c] = n; osett[n] = s
DENT = region_entries(os.path.join(DB, "descr_regions.txt"))
dcol = {}; dsett = {}; dbody = {}
for n, b in DENT:
    c, s = entry_colour(b)
    if c:
        dcol[c] = n; dsett[n] = s; dbody[n] = b


def sett_positions(reg, cols):
    pos = {}
    TH_, TW_ = reg.shape[:2]
    for y, x in zip(*np.nonzero(is_(reg, SETTLE))):
        nb = [tuple(int(v) for v in reg[min(TH_ - 1, max(0, y + a)), min(TW_ - 1, max(0, x + b))]) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        nb = [c for c in nb if c in cols]
        if nb:
            pos[cols[max(set(nb), key=nb.count)]] = (int(x), int(y))
    return pos


opos = sett_positions(reg0, ocol)
dpos = sett_positions(dreg, dcol)
STRAT = open(os.path.join(LC, "descr_strat.txt"), "rb").read().decode("latin-1")
owner0, f_ = {}, None
for l in STRAT.splitlines():
    m = re.match(r"^faction\s+(\w+)", l)
    if m: f_ = m.group(1)
    m = re.match(r"^\s*region\s+(\S+)", l)
    if m and f_ and m.group(1) not in owner0: owner0[m.group(1)] = f_

# ====================================================================== the removed provinces (= the locked mock)
okey = key3(reg0)
ISLANDS = r"(Camaguey|Cubanacan|Nassau|Santiago_de_Cuba|Havana|Cap_Haitien|Port_au_Prince|San_Juan|Xaragua|Maguana)_Province"
sa_names = {n for n, (x, y) in opos.items() if y >= 540 and 381 <= x <= 1100 and not re.match(ISLANDS, n)
            and owner0.get(n) != "harad" and not (owner0.get(n) == "undead" and x >= 900)}
keep_names = {n for n in opos if re.match(ISLANDS, n) or owner0.get(n) in ("harad", "imperium")
              or (owner0.get(n) == "undead" and (opos[n][0] >= 900 or opos[n][1] < 540))}
forod_c = [c for c, n in dcol.items() if n == "Forodwaith_Province"][0]
forod = is_(dreg, forod_c)
dsea = is_(dreg, SEA_R)
lab_, _ = ndimage.label(dsea)
edge_l = set(np.unique(np.concatenate([lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]]))) - {0}
open_sea = np.isin(lab_, list(edge_l))
dlake_t = dsea & ~open_sea
covered = set()
for n, (x, y) in opos.items():
    ty, tx = y - DY, x - DX
    if 0 <= ty < DTH and 0 <= tx < DTW and not forod[ty, tx] and not open_sea[ty, tx]:
        covered.add(n)
REMOVED = sorted(sa_names | covered)
rm_cols = [c for c, n in ocol.items() if n in REMOVED]
rm_t = np.isin(okey, [c[0] << 16 | c[1] << 8 | c[2] for c in rm_cols])
# settlement / port pixels inside removed provinces
for n in REMOVED:
    x, y = opos[n]; rm_t[y, x] = True
pt = is_(reg0, PORT)
for y, x in zip(*np.nonzero(pt)):
    ring = {tuple(int(v) for v in reg0[y + a, x + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)} - NONLAND
    if ring and all(ocol.get(c) in REMOVED for c in ring):
        rm_t[y, x] = True
keep_px = np.isin(okey, [c[0] << 16 | c[1] << 8 | c[2] for c, n in ocol.items() if n in keep_names])
zone_t = np.zeros((TH0, TW0), bool); zone_t[540:, 381:1101] = True
zone_t &= ~keep_px
from collections import Counter
say(f"removed provinces: {len(REMOVED)}", dict(Counter(owner0.get(n, '?') for n in REMOVED)))
say("  covered non-South-America:", sorted(n for n in covered if n not in sa_names))

# ====================================================================== canvases
H = np.zeros((VH, VW, 3), np.uint8); H[...] = (0, 0, 235)
G = np.zeros((VH, VW, 3), np.uint8); G[...] = SEA_DEEP
C = np.zeros((VH, VW, 3), np.uint8); C[...] = SEA_CLI
H[:VH0, :VW0] = hei0; G[:VH0, :VW0] = gro0; C[:VH0, :VW0] = cli0
R = np.zeros((TH, TW, 3), np.uint8); R[...] = SEA_R; R[:TH0, :TW0] = reg0
F = np.zeros((TH, TW, 3), np.uint8); F[:TH0, :TW0] = fea0
SRC = np.zeros((VH, VW), np.uint8)            # 0 old, 1 removed->sea, 2 ME, 3 Brazil, 4 east strip, 5 bridge, 6 frame
SRC[VH0:, :] = 1; SRC[:, VW0:] = 1
VY, VX = np.mgrid[0:VH, 0:VW]
vsea = lambda: (H[..., 0] == 0) & (H[..., 1] == 0)

# protected old tiles: kept settlements 3x3, kept ports 5x5, resources, characters (shifted later, so old coords)
res_old = [(int(x), TH0 - 1 - int(y)) for x, y in re.findall(r"(?m)^resource\s+\w+,\s*(\d+),\s*(\d+)", STRAT)]
chr_old = [(int(x), TH0 - 1 - int(y)) for x, y in re.findall(r"(?m)^character\b[^\n]*?x (\d+), y (\d+)", STRAT)]
PROT_T = np.zeros((TH, TW), bool)
for y, x in zip(*np.nonzero(is_(reg0, SETTLE) & ~rm_t)):
    PROT_T[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = True
for y, x in zip(*np.nonzero(is_(reg0, PORT) & ~rm_t)):
    PROT_T[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = True
for x, y in res_old + chr_old:
    if 0 <= y < TH0 and not rm_t[y, x]:
        PROT_T[y, x] = True
kept_prov_t = np.zeros((TH, TW), bool)
kept_prov_t[:TH0, :TW0] = ~rm_t & ~np.isin(okey, [c[0] << 16 | c[1] << 8 | c[2] for c in NONLAND]) & ~is_(reg0, WASTE)
kept_prov_t[:TH0, :TW0] |= (is_(reg0, SETTLE) | is_(reg0, PORT)) & ~rm_t
KEEP_V = tiles_to_v(kept_prov_t | PROT_T, VH, VW)        # these vertices are never repainted

# ---------------------------------------------------------------------- 1. bottom frame -> new bottom edge
nz1 = ndimage.gaussian_filter1d(rng.standard_normal(TW), 6); nz1 /= nz1.std()
frame_t = is_(reg0, WASTE) & ~((hei0[1::2, 1::2][:TH0, :TW0, 0] == 0) & (hei0[1::2, 1::2][:TH0, :TW0, 1] == 0))
moved = 0
for x in range(TW0):
    in_band = (x < 362 + 6 * nz1[x]) or (x > 1118 + 6 * nz1[x])
    r = TH0 - 1
    cap = 820 if x < 40 else 846          # only the west edge has a vertical frame; elsewhere the band is <= 40 rows
    while r >= cap and frame_t[r, x]:
        r -= 1
    run = TH0 - 1 - r
    if run == 0:
        continue
    v0, v1 = 2 * x, 2 * x + 2
    if r < cap and x < 40:          # a vertical frame column (west edge): continue it downward
        H[VH0:, v0:v1 + 1] = hei0[VH0 - 200:VH0, v0:v1 + 1]
        G[VH0:, v0:v1 + 1] = gro0[VH0 - 200:VH0, v0:v1 + 1]
        C[VH0:, v0:v1 + 1] = cli0[VH0 - 200:VH0, v0:v1 + 1]
        R[TH0:, x] = reg0[TH0 - GROW:TH0, x]
        SRC[VH0:, v0:v1 + 1] = 6
        continue
    r0 = r + 1                       # first frame tile row
    if r0 == cap:                    # a wasteland column that runs far up (the old east fringe): move a typical band
        r0 = int(round(875 + 3 * nz1[x]))
    if not in_band:                  # the frame's ragged ends next to the Middle-earth / Brazil zone: dropped
        a0 = 2 * r0 + (0 if is_(reg0[r0 - 1:r0, x], SEA_R)[0] else 1)
        cl_ = np.zeros((VH, VW), bool); cl_[a0:VH0, v0:v1 + 1] = True; cl_ &= ~KEEP_V
        H[cl_] = (0, 0, 235); G[cl_] = SEA_DEEP; C[cl_] = SEA_CLI
        SRC[cl_] = 6; R[r0:TH0, x] = SEA_R; F[r0:TH0, x] = 0
        continue
    a0 = 2 * r0 + (0 if is_(reg0[r0 - 1:r0, x], SEA_R)[0] else 1)   # the shared vertex row goes too if sea is above
    blk_h, blk_g, blk_c = hei0[2 * r0:VH0, v0:v1 + 1].copy(), gro0[2 * r0:VH0, v0:v1 + 1].copy(), cli0[2 * r0:VH0, v0:v1 + 1].copy()
    H[a0:, v0:v1 + 1] = (0, 0, 235); G[a0:, v0:v1 + 1] = SEA_DEEP; C[a0:, v0:v1 + 1] = SEA_CLI
    SRC[a0:, v0:v1 + 1] = 6
    nr = blk_h.shape[0]
    H[VH - nr:, v0:v1 + 1] = blk_h; G[VH - nr:, v0:v1 + 1] = blk_g; C[VH - nr:, v0:v1 + 1] = blk_c
    R[r0:TH0, x] = SEA_R
    R[r0 + GROW:, x] = reg0[r0:, x]
    F[r0:TH0, x] = 0
    moved += 1
say(f"bottom frame moved down {GROW} rows in {moved} columns (vertical west-edge frame continued)")

# ---------------------------------------------------------------------- 2. remove South America
rm_v = np.zeros((VH, VW), bool)
rm_v |= tiles_to_v(np.pad(rm_t, ((0, GROW), (0, TW - TW0))), VH, VW)
zv = np.zeros((VH, VW), bool)
zv[:VH0, :VW0] = tiles_to_v(zone_t, VH0, VW0)
rm_v |= zv
rm_v[VH0:, 2 * 381:2 * 1101] = True                    # the new rows under the removal zone
rm_v &= ~KEEP_V
H[rm_v] = (0, 0, 235); G[rm_v] = SEA_DEEP; C[rm_v] = SEA_CLI; SRC[rm_v] = 1
rt_ = rm_t.copy()
zt_full = np.zeros((TH, TW), bool); zt_full[:TH0, :TW0] = zone_t | rm_t; zt_full[TH0:, 381:1101] = True
zt_full &= ~(kept_prov_t | PROT_T)
R[zt_full] = SEA_R; F[zt_full] = 0
say(f"removed: {int(zt_full.sum())} tiles cleared, {int(rm_v.sum())} vertices to sea")
OLD_LAND_V = (SRC == 0) & ~vsea()                         # kept original land (incl. the west frame)
OLD_LAND_V |= (SRC == 6) & ~vsea()

# ====================================================================== 3. east strip (ETOPO1, ~81.6E..92E) + ice wall
d = np.load(os.path.join(DEM, "etopo_66_150.npz")); elats, elons, EZ = d["lats"], d["lons"], d["Z"].astype(float)


def bilinear(lats, lons, Z, la, lo, out=-4000.0):
    inside = (la >= lats[0]) & (la <= lats[-1]) & (lo >= lons[0]) & (lo <= lons[-1])
    fi = np.clip((la - lats[0]) / (lats[1] - lats[0]), 0, len(lats) - 1.001)
    fj = np.clip((lo - lons[0]) / (lons[1] - lons[0]), 0, len(lons) - 1.001)
    i0, j0 = fi.astype(int), fj.astype(int); ti, tj = fi - i0, fj - j0
    e = Z[i0, j0] * (1 - ti) * (1 - tj) + Z[i0 + 1, j0] * ti * (1 - tj) + Z[i0, j0 + 1] * (1 - ti) * tj + Z[i0 + 1, j0 + 1] * ti * tj
    return np.where(inside, e, out)


# fringe = Wasteland east of x 1560 connected to the old east edge (the impassable desert fringe of 2026-11-13)
fr_t = is_(reg0, WASTE) & (np.arange(TW0)[None, :] >= 1560)
lb_, _ = ndimage.label(fr_t, structure=np.ones((3, 3)))
fr_t &= np.isin(lb_, list(set(np.unique(lb_[:, TW0 - 1])) - {0}))
EZT = np.zeros((TH, TW), bool); EZT[:TH0, :TW0] = fr_t; EZT[:TH0, TW0:] = True
EZT &= ~(kept_prov_t | PROT_T)
ez_v = tiles_to_v(EZT, VH, VW) & ~KEEP_V & (VY < VH0)
xt, rt = VX / 2.0, VY / 2.0
m = ez_v
la = 65.705 - 0.067 * rt[m]; lo = 0.1013 * xt[m] - 82.954
E = bilinear(elats, elons, EZ, la, lo)
E = np.where((E <= 0) & (la > 23.0), 8.0, E)               # inland depressions (Turfan) are not sea
NE1 = nz(2.5, (VH, VW)); NE2 = nz(1.2, (VH, VW)); NE3 = nz(14, (VH, VW)); NE8 = nz(8, (VH, VW))
EF = np.full((VH, VW), -9999.0); EF[m] = E
LAT = np.zeros((VH, VW)); LON = np.zeros((VH, VW)); LAT[m] = la; LON[m] = lo
land_e = m & (EF > 0)
sea_e = m & (EF <= 0)
latn = LAT + 0.9 * NE3 + 0.3 * NE1
n01 = np.clip(NE1 * 0.3 + 0.5, 0, 1); m01 = np.clip(NE2 * 0.3 + 0.5, 0, 1)
GE = np.zeros((VH, VW, 3), np.uint8); CE = np.zeros((VH, VW, 3), np.uint8)


def put(mask, g=None, c=None, A=None, B=None):
    if g is not None: (A if A is not None else GE)[mask] = g
    if c is not None: (B if B is not None else CE)[mask] = c


L_ = land_e
put(L_, MEDF, STEPPE)
taiga = L_ & (latn >= 57.5)
put(taiga, DENSE, CONIF); put(taiga & (n01 < 0.3), SPARSE); put(taiga & (m01 > 0.78), SWAMP)
put(L_ & (latn >= 62.5), SPARSE, PERMA); put(L_ & (latn >= 62.5) & (n01 > 0.55), WILD)
fs = L_ & (latn >= 52) & (latn < 57.5)
put(fs, SPARSE, CONIF); put(fs & (n01 > 0.6), DENSE); put(fs & (m01 < 0.35), HIGHF, DECID); put(fs & (m01 > 0.8), SWAMP)
st = L_ & (latn >= 44.5) & (latn < 52)
put(st, LOWF, STEPPE); put(st & (m01 > 0.62), WILD); put(st & (n01 > 0.8) & (latn > 49), SPARSE)
basin = L_ & (latn >= 36) & (latn < 44.5) & (EF < 1600)
put(basin, WILD, SANDY); put(basin & (n01 > 0.72), IMPASS); put(basin & (EF > 1100) & (m01 > 0.55), LOWF, SEMI)
dz = L_ & (latn >= 44.5) & (latn < 47.5) & (LON > 82.5) & (LON < 90.5) & (EF < 700)
put(dz, WILD, SANDY); put(dz & (m01 > 0.65), LOWF, STEPPE)
tib = L_ & (latn >= 28.3) & (latn < 37.5) & (EF >= 3000)
put(tib, HILLS, ALPINE); put(tib & (m01 > 0.6), WILD, HIGHL)
put(tib & (EF >= 4150), MNT_LO, ALPINE); put(tib & (EF >= 5000), MNT_HI, SNOWMT)
south = L_ & (latn < 30)
plain = south & (EF < 300)
put(plain, HIGHF, TROP); put(plain & (m01 > 0.55), MEDF); put(plain & (n01 > 0.75), SPARSE)
terai = south & (latn > 26.3) & (EF < 600)
put(terai, SPARSE, TROP); put(terai & (n01 > 0.6), DENSE); put(terai & (m01 > 0.8), SWAMP)
sund = plain & (LAT < 22.7) & (LON > 88.3) & (EF < 15)
put(sund, SWAMP, TROP); put(sund & (n01 > 0.55), DENSE)
chota = south & (EF >= 300) & (EF < 1300) & (LON < 88.5)
put(chota, WILD, SEMI); put(chota & (m01 > 0.55), SPARSE, TROP); put(chota & (n01 > 0.75), HILLS)
eh = south & (EF >= 150) & (LON >= 89.5) & (LAT < 26.8)
put(eh, SPARSE, TROP); put(eh & (EF > 500), HILLS); put(eh & (n01 > 0.62), DENSE)
gen = L_ & ~tib                                                   # mountains by height everywhere else
put(gen & (EF >= 1300) & (EF < 2200), HILLS, HIGHL)
put(gen & (EF >= 2200) & (EF < 3500), MNT_LO, ALPINE)
put(gen & (EF >= 3500), MNT_HI, SNOWMT)
# heights
ge = np.interp(np.maximum(EF, 0), CAL_E, CAL_G) * (0.85 + 0.15 * (NE1 * 0.35 + 0.5)) + 1.5 * NE2
# top frame continues across the strip (impassable permafrost, like the old map's frame)
fr_depth = 2 * (7 + 2.5 * nz(5, (1, VW))[0])
top = m & (VY < fr_depth[None, :].repeat(VH, 0))
put(top & ~sea_e, IMPASS, PERMA)
# the ice-mountain wall along the east edge (land only): impassable core + high-mountain fringe, snow
wn = ndimage.gaussian_filter1d(rng.standard_normal(VH), 14); wn /= wn.std()
wn2 = ndimage.gaussian_filter1d(rng.standard_normal(VH), 4); wn2 /= wn2.std()
lat_row = 65.705 - 0.067 * (np.arange(VH) / 2.0)
w_core = 2 * np.maximum(4.0, 5.5 + 1.6 * wn + 0.6 * wn2 + 3.0 * np.clip((lat_row - 32) / 20, 0, 1))      # wider in the north
w_fr = w_core + 2 * (4.5 + 1.2 * wn2)
dE = (VW - 1) - VX
wall_fr = m & L_ & (dE < w_fr[:, None])
wall_c = m & L_ & (dE < w_core[:, None])
put(wall_fr, MNT_HI, SNOWMT); put(wall_c, IMPASS, SNOWMT)
ge = np.where(wall_fr, np.maximum(ge, 150 + 25 * NE1 + 40 * (1 - np.clip(dE / np.maximum(w_fr[:, None], 1), 0, 1))), ge)
put(sea_e, SEA_SH, SEA_CLI)
depth = np.clip(-EF, 0, None)
G[m] = GE[m]; C[m] = CE[m]
gg = np.clip(np.round(ge), 1, 255).astype(np.uint8)
H[m & L_] = np.stack([gg] * 3, -1)[m & L_]
blue = np.clip(255 - depth / 25.0, 175, 255).astype(np.uint8)
H[sea_e] = np.stack([np.zeros_like(blue), np.zeros_like(blue), blue], -1)[sea_e]
G[sea_e & (depth > 60)] = SEA_DEEP
SRC[m] = 4
R[EZT] = WASTE
R[EZT & ~(~vsea()[1::2, 1::2][:TH, :TW])] = SEA_R
F[:TH0, :TW0][fr_t] = 0
# the moved bottom frame continues under the new columns (copied from 54 columns west)
cpy = (VY >= 2 * 940) & (VX >= 2 * TW0)
sy_, sx_ = VY[cpy], VX[cpy] - 2 * (TW - TW0)
fm = (SRC[sy_, sx_] == 6) & ~((H[sy_, sx_, 0] == 0) & (H[sy_, sx_, 1] == 0))
H[sy_[fm], VX[cpy][fm]] = H[sy_[fm], sx_[fm]]; G[sy_[fm], VX[cpy][fm]] = G[sy_[fm], sx_[fm]]; C[sy_[fm], VX[cpy][fm]] = C[sy_[fm], sx_[fm]]
SRC[sy_[fm], VX[cpy][fm]] = 6
for x in range(TW0, TW):
    col = R[940:, x - (TW - TW0)]
    R[940:, x] = np.where((col == np.array(WASTE, np.uint8)).all(-1)[:, None], col, R[940:, x])
say(f"east strip: {int(m.sum())} vertices from ETOPO1, wall core {w_core.min() / 2:.1f}..{w_core.max() / 2:.1f} tiles")

# ====================================================================== 4. Brazil underlay (fills sea only, kept land buffer)
BR = np.load(os.path.join(DEM, "etopo_brazil.npz")); blats, blons, BZ = BR["lats"], BR["lons"], BR["Z"].astype(float)
NATAL_X, LAT3_ROW, TPD = 1020, 585, 14.8
BLAT = -3 - (rt - LAT3_ROW) / TPD; BLON = -35.2 + (xt - NATAL_X) / TPD
bbox = (VY >= 2 * 560) & (VX >= 2 * 450) & (VX < 2 * 1150)
BE = np.full((VH, VW), -4000.0)
BE[bbox] = bilinear(blats, blons, BZ, BLAT[bbox], BLON[bbox])
BE_RIM = np.minimum(BE, 700.0)                         # the southern rim never grows the Andes
dK = ndimage.distance_transform_edt(~OLD_LAND_V)
buf = 2 * (7 + 2.5 * nz(10, (VH, VW)))
br_ok = bbox & vsea() & (SRC == 1) & (dK > buf)
# a ragged buffer edge where Brazil would have touched kept land: those vertices become sea by elevation drop
BRL = br_ok & (BE > 0)
# no stray specks: islands smaller than 40 vertices dropped
lb_, k_ = ndimage.label(BRL); sz = np.bincount(lb_.ravel()); sz[0] = 0
BRL &= sz[lb_] >= 40
say(f"Brazil underlay candidate land: {int(BRL.sum())} vertices")

# ====================================================================== 5. Middle-earth paste
DV = np.zeros((VH, VW), bool); DV[2 * DY:2 * DY + DVH, 2 * DX:2 * DX + DVW] = True
dvy = np.clip(VY - 2 * DY, 0, DVH - 1); dvx = np.clip(VX - 2 * DX, 0, DVW - 1)
dty = np.clip(dvy // 2, 0, DTH - 1); dtx = np.clip(dvx // 2, 0, DTW - 1)
foro_v = DV & forod[dty, dtx]
osea_v = DV & open_sea[dty, dtx]
dland_v = DV & ~((dhei[dvy, dvx, 0] == 0) & (dhei[dvy, dvx, 1] == 0))
# southern rim (mock): Brazil shows under the south-east Forodwaith and the open sea near it, tilted down to sea southwards
d_me = ndimage.distance_transform_edt(~(DV & ~foro_v & ~osea_v & dland_v)) / 2.0
near_rim = osea_v & (ndimage.distance_transform_edt(~forod)[dty, dtx] <= 14) & (dty >= 420)
cand = (foro_v | near_rim) & (dty >= 330)
nzr = nz(9, (VH, VW))
ramp = 45.0 * (d_me - 12) + 220.0 * nzr + 90.0 * np.clip(dty - 455, 0, None)
rim_land = cand & (BE_RIM - ramp > 0) & bbox
rim_sea = cand & ~rim_land
paste = DV & ~foro_v & ~rim_land
paste &= ~(osea_v & OLD_LAND_V)                      # Middle-earth's open sea never drowns kept land
paste &= ~KEEP_V                                     # kept provinces / protected tiles always win
paste &= ~(DV & dland_v & OLD_LAND_V)                # kept land wins over Middle-earth land too
# Brazil land: east of Middle-earth (sea after removal) and under the south-east frame (rim_land)
br_show = (BRL & ~DV) | (rim_land & br_ok & (BE > 0))
# --- Middle-earth layers
GMAP = {(128, 0, 0): SEA_SH, (64, 0, 0): SEA_DEEP}
dg = dgro.copy()
for a, b in GMAP.items():
    dg[is_(dgro, a)] = b
CMAP = {(236, 0, 140): MEDIT, (242, 101, 34): DECID, (247, 148, 29): CONIF, (141, 198, 63): HIGHL,
        (57, 181, 74): ALPINE, (237, 20, 91): MEDIT, (102, 45, 145): ROCKY, (146, 39, 143): ROCKY,
        (237, 28, 36): SEMI, (255, 242, 0): DECID, (0, 114, 188): STEPPE, (0, 166, 81): CONIF}
dc = np.zeros_like(dcli); dck = key3(dcli)
known = np.array([k[0] << 16 | k[1] << 8 | k[2] for k in CMAP])
stray = ~np.isin(dck, known)
if stray.any():                                       # single stray pixels: nearest known colour
    _, (iy, ix) = ndimage.distance_transform_edt(stray, return_indices=True)
    dcli = dcli[iy, ix]
for a, b in CMAP.items():
    dc[is_(dcli, a)] = b
dmnt = is_(dg, MNT_HI) | is_(dg, MNT_LO)
dc[dmnt & (is_(dcli, (57, 181, 74)) | is_(dcli, (237, 20, 91)))] = SNOWMT     # snowy peaks -> our snow climate
dc[dmnt & is_(dcli, (57, 181, 74)) & (dhei[..., 0] < 90)] = ALPINE
dsea_v = (dhei[..., 0] == 0) & (dhei[..., 1] == 0)
_ko = np.zeros((DVH, DVW), bool); _kk = kron2(open_sea); _ko[:min(DVH, _kk.shape[0]), :min(DVW, _kk.shape[1])] = _kk[:DVH, :DVW]
_ko[-1, :] |= _ko[-2, :]; _ko[:, -1] |= _ko[:, -2]
dlake_v = dsea_v & ~_ko
dc[dsea_v] = SEA_CLI; dc[dlake_v] = LAKE_CLI
dist_l = ndimage.distance_transform_edt(dsea_v)
dh = dhei.copy()
bl = np.clip(250 - dist_l * 2.2, 180, 250).astype(np.uint8)
dh[dsea_v] = np.stack([np.zeros_like(bl), np.zeros_like(bl), bl], -1)[dsea_v]
dg[dsea_v & (dist_l > 14) & ~dlake_v] = SEA_DEEP
dg[dsea_v & ((dist_l <= 14) | dlake_v)] = SEA_SH
sel = paste
H[sel] = dh[dvy[sel], dvx[sel]]; G[sel] = dg[dvy[sel], dvx[sel]]; C[sel] = dc[dvy[sel], dvx[sel]]
SRC[sel] = 2
rs = rim_sea & ~KEEP_V & ~OLD_LAND_V
H[rs] = (0, 0, 220); G[rs] = SEA_DEEP; C[rs] = SEA_CLI; SRC[rs] = 1
# --- Brazil layers
bs = br_show & ~KEEP_V
Bn1 = NE1; Bn2 = NE2
bla = BLAT + 0.6 * NE3; blo = BLON + 0.8 * NE3
b01 = np.clip(Bn1 * 0.3 + 0.5, 0, 1); c01 = np.clip(Bn2 * 0.3 + 0.5, 0, 1)
GB = np.zeros((VH, VW, 3), np.uint8); CB = np.zeros((VH, VW, 3), np.uint8)
put(bs, MEDF, TROP, GB, CB); put(bs & (c01 > 0.6), HIGHF, None, GB, CB); put(bs & (b01 > 0.72), SPARSE, None, GB, CB)
atl = bs & ((blo > -41.5) & (bla < -10.5) | (blo > -36.5))
put(atl, SPARSE, TROP, GB, CB); put(atl & (b01 > 0.62), DENSE, None, GB, CB); put(atl & (c01 < 0.3), HIGHF, None, GB, CB)
caat = bs & (bla > -11.5) & (bla < -2.5) & (blo > -43.5) & (blo < -36.0)
put(caat, WILD, SEMI, GB, CB); put(caat & (c01 > 0.6), SPARSE, None, GB, CB); put(caat & (b01 > 0.75), HILLS, None, GB, CB)
cerr = bs & (blo <= -43.5) & (bla < -6)
put(cerr, LOWF, SEMI, GB, CB); put(cerr & (c01 > 0.62), WILD, None, GB, CB); put(cerr & (b01 > 0.78), SPARSE, None, GB, CB)
# the Variags' steppe: Brazil land near Rhun / Khand's east side (Middle-earth x >= 820) turns into steppe
dME = ndimage.distance_transform_edt(~(paste & ~vsea())) / 2.0
stp = bs & (dME < 34 + 10 * NE3) & (VY < 2 * 880) & (VX > 2 * 820)
put(stp, LOWF, STEPPE, GB, CB); put(stp & (c01 > 0.6), WILD, None, GB, CB); put(stp & (b01 > 0.8), HILLS, None, GB, CB)
BE = np.where(DV, np.minimum(BE, 700.0), BE)
put(bs & (BE >= 900) & (BE < 1600), HILLS, HIGHL, GB, CB)
put(bs & (BE >= 1600) & (BE < 2300), MNT_LO, ALPINE, GB, CB)
put(bs & (BE >= 2300), MNT_HI, SNOWMT, GB, CB)
G[bs] = GB[bs]; C[bs] = CB[bs]
BE = np.where(DV, np.minimum(BE, 700.0), BE)
gb = np.interp(np.maximum(BE, 0), CAL_E, CAL_G) * (0.85 + 0.15 * (NE1 * 0.35 + 0.5)) + 1.5 * NE2
gb = np.clip(np.round(gb), 2, 255).astype(np.uint8)
H[bs] = np.stack([gb] * 3, -1)[bs]
SRC[bs] = 3
# sea that is neither old, nor pasted, nor Brazil (removed zone): depth by distance to land
say(f"Middle-earth pasted {int(sel.sum())} vertices; Brazil land {int(bs.sum())} vertices; rim sea {int(rs.sum())}")
np.save(os.path.join(OUT, "_src.npy"), SRC)
STAGE1 = dict(H=H, G=G, C=C, R=R, F=F, SRC=SRC)


# ====================================================================== previews
def preview_terrain(H, G, C, R, path, crop=None, scale=1, marks=None):
    sea = (H[..., 0] == 0) & (H[..., 1] == 0)
    img = np.zeros(H.shape, np.uint8)
    cpal = {CONIF: (40, 90, 50), DECID: (70, 120, 50), STEPPE: (170, 160, 90), SANDY: (220, 200, 140), ROCKY: (180, 140, 100),
            SEMI: (160, 150, 90), TROP: (60, 150, 70), MEDIT: (130, 160, 80), HIGHL: (120, 140, 100), ALPINE: (150, 160, 150),
            SNOWMT: (235, 235, 240), PERMA: (200, 210, 215)}
    for c, v in cpal.items():
        img[is_(C, c)] = v
    hv = H[..., 0].astype(float)
    img = (img * np.clip(0.75 + hv / 300.0, 0.6, 1.3)[..., None]).clip(0, 255).astype(np.uint8)
    for g, v in ((DENSE, (20, 60, 25)), (IMPASS, (90, 90, 90)), (MNT_HI, (200, 200, 205)), (MNT_LO, (120, 100, 90)), (SWAMP, (60, 110, 100))):
        mm = is_(G, g) & ~sea
        img[mm] = (img[mm] * 0.4 + np.array(v) * 0.6).astype(np.uint8)
    img[sea] = (25, 55, 110)
    img[sea & is_(C, LAKE_CLI)] = (40, 90, 150)
    # region borders + settlements from tiles
    k = key3(R)
    b = (k != np.roll(k, 1, 0)) | (k != np.roll(k, 1, 1))
    bv = np.zeros(H.shape[:2], bool); bv[1::2, 1::2][:R.shape[0], :R.shape[1]] = b & ~is_(R, SEA_R)
    img[bv & ~sea] = (30, 30, 30)
    for y, x in zip(*np.nonzero(is_(R, SETTLE))):
        img[max(0, 2 * y - 1):2 * y + 4, max(0, 2 * x - 1):2 * x + 4] = (255, 30, 30)
    for y, x in zip(*np.nonzero(is_(R, PORT))):
        img[max(0, 2 * y):2 * y + 3, max(0, 2 * x):2 * x + 3] = (255, 255, 255)
    im = Image.fromarray(img)
    if crop:
        im = im.crop(crop)
    if marks:
        dr = ImageDraw.Draw(im)
        for (mx, my, txt) in marks:
            dr.text((mx, my), txt, fill=(255, 255, 0))
    if scale != 1:
        im = im.resize((int(im.size[0] * scale), int(im.size[1] * scale)), Image.LANCZOS)
    im.save(path)


if "--stage1" in sys.argv or "--stage2" in sys.argv:
    pass
if "--stage1" in sys.argv:
    preview_terrain(H, G, C, R, os.path.join(PV, "_s1_whole.png"), scale=0.33)
    preview_terrain(H, G, C, R, os.path.join(PV, "_s1_me.png"), crop=(500, 900, 2500, 1975), scale=0.5)
    preview_terrain(H, G, C, R, os.path.join(PV, "_s1_east.png"), crop=(3000, 0, 3457, 1975), scale=0.5)
    preview_terrain(H, G, C, R, os.path.join(PV, "_s1_lindon.png"), crop=(600, 1040, 920, 1440), scale=2)
    raise SystemExit

# ====================================================================== 6. region tiles of the new parts
cen = lambda a: a[1::2, 1::2][:TH, :TW]
SRC_T = cen(SRC)
DT = np.zeros((TH, TW), bool); DT[DY:DY + DTH, DX:DX + DTW] = True
TY, TX = np.mgrid[0:TH, 0:TW]
used = set(ocol) | NONLAND
crng = np.random.default_rng(77)


def new_colour():
    while True:
        c = tuple(int(v) for v in crng.integers(20, 236, 3))
        if c not in used:
            used.add(c); return c


cmap = {}
for c, n in sorted(dcol.items(), key=lambda kv: kv[1]):
    if n == "Forodwaith_Province":
        continue
    nc = c if c not in used else new_colour()
    used.add(nc); cmap[c] = nc
say(f"DaC provinces: {len(cmap)} ({sum(1 for c, v in cmap.items() if c != v)} recoloured to avoid clashes)")
sub = dreg[np.clip(TY - DY, 0, DTH - 1), np.clip(TX - DX, 0, DTW - 1)]
me_t = (SRC_T == 2) & DT
skey = key3(sub)
outR = np.zeros_like(R)
for c, nc in cmap.items():
    mm = me_t & (skey == (c[0] << 16 | c[1] << 8 | c[2]))
    R[mm] = nc
for c in (SEA_R, PORT, SETTLE):
    R[me_t & is_(sub, c)] = c
# DaC ports / settlements whose tile centre lies in kept land are dropped (counted)
dropped_ports = int((DT & ~me_t & is_(sub, PORT)).sum()); dropped_setts = int((DT & ~me_t & is_(sub, SETTLE)).sum())
say(f"DaC ports dropped under kept land: {dropped_ports}; settlements dropped: {dropped_setts}")
# features: DaC rivers / fords / sources / cliffs / volcanoes / land bridges; junk (1,1,1) dropped
dfe = dfea[np.clip(TY - DY, 0, DTH - 1), np.clip(TX - DX, 0, DTW - 1)]
okf = me_t & ~is_(dfe, (1, 1, 1))
F[me_t] = 0; F[okf] = dfe[okf]
# Brazil / removed / rim tiles
R[(SRC_T == 3)] = WASTE
R[(SRC_T == 1)] = SEA_R
F[(SRC_T == 3) | (SRC_T == 1)] = 0


def reconcile(label):
    """tile classes follow the centre vertex: land tiles need a region (nearest province / Wasteland), sea tiles none.
    Only tiles of the new parts (old tiles keep exactly what the live map has)"""
    tsea = cen(vsea()) | (cen(SRC) == 0)
    tland = ~cen(vsea()) | (cen(SRC) == 0)
    nonland = np.zeros((TH, TW), bool)
    for c in NONLAND - {WASTE}:
        nonland |= is_(R, c)
    a = ~tsea & is_(R, SEA_R)
    a = tland & ~cen(vsea()) & is_(R, SEA_R) & (cen(SRC) != 0)
    if a.any():
        _, (py, px) = ndimage.distance_transform_edt(nonland, return_indices=True)
        R[a] = R[py[a], px[a]]
    b = cen(vsea()) & ~nonland & (cen(SRC) != 0)
    R[b] = SEA_R
    bad_s = int((cen(vsea()) & is_(R, SETTLE) & (cen(SRC) != 0)).sum())
    say(f"reconcile {label}: {int(a.sum())} land tiles got a region, {int(b.sum())} tiles to sea; settlements on sea: {bad_s}")


reconcile("after paste")


# ====================================================================== 7. land bridges Central America -> Lindon
def sea_components():
    s = is_(R, SEA_R) | is_(R, PORT)
    lab, k = ndimage.label(s, structure=np.ones((3, 3)))
    sz = np.bincount(lab.ravel()); sz[0] = 0
    return lab, sz


def port_access():
    lab, sz = sea_components()
    return {(int(x), int(y)): int(sz[lab[y, x]]) for y, x in zip(*np.nonzero(is_(R, PORT)))}


def catmull(P, n=24):
    P = np.array(P, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for s in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p1 + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3))
    out.append(P[-2]); return np.array(out)


prov_name = {**{c: n for c, n in ocol.items()}, **{nc: dcol[c] for c, nc in cmap.items()}}
col_of = {n: c for c, n in prov_name.items()}


def coast_tile(want, prov_ok, near):
    """the land tile of an allowed province, next to sea, nearest to `near` (x, row)"""
    land = ~cen(vsea())
    sea_nb = ndimage.binary_dilation(cen(vsea()), structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
    ok = land & sea_nb & prov_ok
    ys, xs = np.nonzero(ok)
    i = int(np.argmin((xs - near[0]) ** 2 + (ys - near[1]) ** 2))
    return int(xs[i]), int(ys[i])


BRIDGES = [  # (name, CA point, Lindon province, Lindon point, bend)
    ("north", (368, 562), "Forlindon_Province", (402, 570), 3.0),
    ("south", (366, 596), "Forlindon_Province", (402, 596), -3.0),
]
before = port_access()
ca_ok = np.zeros((TH, TW), bool); ca_ok[:TH0, :381] = kept_prov_t[:TH0, :381]
bridge_t = np.zeros((TH, TW), bool)
for name, pa, lprov, pb, bend in BRIDGES:
    a = coast_tile("ca", ca_ok, pa)
    b = coast_tile("li", is_(R, col_of[lprov]), pb)
    mid = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0 + bend)
    q1 = (a[0] + (b[0] - a[0]) * 0.3, a[1] + (b[1] - a[1]) * 0.3 - bend * 0.6)
    pts = catmull([a, q1, mid, b], n=40)
    line = np.zeros((VH, VW), bool)
    for x_, y_ in pts:
        line[int(round(2 * y_ + 1)), int(round(2 * x_ + 1))] = True
    dl = ndimage.distance_transform_edt(~line)
    hw = 5.2 + 1.6 * nz(5, (VH, VW))
    band = (dl <= hw) & vsea() & ~KEEP_V
    # no land inside any port's 5x5 apron (the engine reassigns ports by a 2-tile look-around)
    apr = np.zeros((TH, TW), bool)
    for py_, px_ in zip(*np.nonzero(is_(R, PORT))):
        apr[max(0, py_ - 3):py_ + 4, max(0, px_ - 3):px_ + 4] = True
    band &= ~tiles_to_v(apr, VH, VW)
    _, (ly, lx) = ndimage.distance_transform_edt(vsea(), return_indices=True)
    gsrc = G[ly[band], lx[band]].copy(); csrc = C[ly[band], lx[band]].copy()
    for c0, c1 in ((MNT_HI, HILLS), (MNT_LO, HILLS), (DENSE, SPARSE), (IMPASS, WILD), (BEACH, WILD), (SWAMP, LOWF)):
        gsrc[is_(gsrc, c0)] = c1
    for c0, c1 in ((SNOWMT, ALPINE),):
        csrc[is_(csrc, c0)] = c1
    G[band] = gsrc; C[band] = csrc
    hv = np.clip(5 + 2.2 * nz(3, (VH, VW)), 3, 11).astype(np.uint8)
    H[band] = np.stack([hv] * 3, -1)[band]
    SRC[band] = 5
    tl = ~cen(vsea()) & is_(R, SEA_R) & (cen(SRC) == 5)
    # split ownership: tiles nearer the CA end -> the CA province at the start, nearer Lindon -> the Lindon province
    ca_c = tuple(int(v) for v in R[a[1], a[0]]); li_c = col_of[lprov]
    da = (TX - a[0]) ** 2 + (TY - a[1]) ** 2; db = (TX - b[0]) ** 2 + (TY - b[1]) ** 2
    R[tl & (da <= db)] = ca_c; R[tl & (da > db)] = li_c
    bridge_t |= tl
    say(f"bridge {name}: {prov_name.get(ca_c)} {a} -> {lprov} {b}: {int(tl.sum())} tiles")
after = port_access()
_s = is_(reg0, SEA_R) | is_(reg0, PORT)
_lab, _ = ndimage.label(_s, structure=np.ones((3, 3))); _sz = np.bincount(_lab.ravel()); _sz[0] = 0
live = {(int(x), int(y)): int(_sz[_lab[y, x]]) for y, x in zip(*np.nonzero(is_(reg0, PORT)))}
cut = {p: (live[p], after.get(p)) for p in live if p in after and after[p] < 0.8 * live[p]}
small = {p: v for p, v in after.items() if p not in live and v < 3000}
say(f"kept ports with less sea than in the live map: {len(cut)} {cut}")
say(f"new ports on a sea smaller than 3000 tiles: {len(small)} {small}")


# ====================================================================== 8. provinces: DaC settlements, Hell tip, Brazil / Variags, Bengal-Tibet
IMPS = IMPG + (SWAMP,)
SOURCE_F = (255, 255, 255)


def tile_imp():
    g = cen(G); m = np.zeros((TH, TW), bool)
    for c in IMPS:
        m |= is_(g, c)
    return m


def valid_seed_mask(prov_mask, min_dist=7):
    """tiles where a settlement may sit: 3x3 hi-res all land, passable centre, no river, all 8 neighbours in the mask"""
    vs = vsea()
    blk_sea = np.zeros((TH, TW), bool)
    for a in (0, 1, 2):
        for b in (0, 1, 2):
            blk_sea |= vs[a:a + 2 * TH:2, b:b + 2 * TW:2][:TH, :TW]
    ok = prov_mask & ~blk_sea & ~tile_imp() & ~F.any(-1)
    ok &= ndimage.binary_erosion(prov_mask, structure=np.ones((3, 3)))
    st = is_(R, SETTLE)
    if st.any():
        ok &= ndimage.distance_transform_edt(~st) >= min_dist
    ok &= ~PROT_T
    return ok


def geo_partition(elig, seeds, seed_ids, fixed=None, imp_cost=7.0, river_cost=4.0, reach=None, noise_seed=5):
    """every eligible tile -> the seed with the smallest noisy geodesic distance (8-connected).
    fixed: dict id -> tile mask that is forced to that id (settlement 3x3 / port aprons)"""
    rr = np.random.default_rng(noise_seed)
    n2 = ndimage.gaussian_filter(rr.standard_normal((TH, TW)), 3.0); n2 /= n2.std()
    n3 = ndimage.gaussian_filter(rr.standard_normal((TH, TW)), 10.0); n3 /= n3.std()
    cost = np.exp(0.35 * n2 + 0.5 * n3) * np.where(tile_imp(), imp_cost, 1.0) * np.where(F.any(-1), river_cost, 1.0)
    idx = -np.ones((TH, TW), np.int64); ys, xs = np.nonzero(elig); idx[ys, xs] = np.arange(len(ys))
    rows, cols, w = [], [], []
    for a, b in ((0, 1), (1, 0), (1, 1), (1, -1)):
        y2, x2 = ys + a, xs + b
        okk = (y2 >= 0) & (y2 < TH) & (x2 >= 0) & (x2 < TW)
        okk[okk] &= elig[y2[okk], x2[okk]]
        i1 = idx[ys[okk], xs[okk]]; i2 = idx[y2[okk], x2[okk]]
        ww = 0.5 * (cost[ys[okk], xs[okk]] + cost[y2[okk], x2[okk]]) * (1.414 if a and b else 1.0)
        rows += [i1, i2]; cols += [i2, i1]; w += [ww, ww]
    g = csr_matrix((np.concatenate(w), (np.concatenate(rows), np.concatenate(cols))), shape=(len(ys), len(ys)))
    sidx = [int(idx[y, x]) for y, x in seeds]
    dist, _, src = dijkstra(g, directed=False, indices=sidx, min_only=True, return_predecessors=True)
    lab = -np.ones((TH, TW), np.int64)
    srcmap = {s: i for s, i in zip(sidx, seed_ids)}
    okd = np.isfinite(dist) & (src >= 0)
    if reach is not None:
        okd &= dist <= reach
    lab[ys[okd], xs[okd]] = [srcmap[int(s)] for s in src[okd]]
    if fixed:
        for i, mm in fixed.items():
            lab[mm & elig] = i
    return lab


def pick_seeds(cand, spacing, avoid=(), max_n=99, order=None, rs=11):
    """farthest-point style: candidates ranked (order = score, high first), each >= spacing from the chosen + avoid"""
    ys, xs = np.nonzero(cand)
    if not len(ys):
        return []
    sc = order[ys, xs] if order is not None else np.random.default_rng(rs).random(len(ys))
    o = np.argsort(-sc)
    chosen = []
    av = list(avoid)
    for i in o:
        y, x = int(ys[i]), int(xs[i])
        if all((y - a) ** 2 + (x - b) ** 2 >= spacing ** 2 for a, b in chosen + av):
            chosen.append((y, x))
            if len(chosen) >= max_n:
                break
    return chosen


def place_settlement(c, near=None):
    """put a settlement pixel into province colour c (nearest valid tile to `near`, else its most central valid tile)"""
    pm = is_(R, c)
    ok = valid_seed_mask(pm, min_dist=5)
    if not ok.any():
        ok = pm & ~tile_imp() & ~cen(vsea()) & ndimage.binary_erosion(pm, structure=np.ones((3, 3)))
    ys, xs = np.nonzero(ok)
    if not len(ys):
        return None
    if near is None:
        dc = ndimage.distance_transform_edt(pm)
        i = int(np.argmax(dc[ys, xs]))
    else:
        i = int(np.argmin((xs - near[0]) ** 2 + (ys - near[1]) ** 2))
    R[ys[i], xs[i]] = SETTLE
    return int(xs[i]), int(ys[i])


NEW = []          # every new province: dict(prov, sett, disp, sett_disp, colour, tile, group, kind, level, pop, ...)
setts_now = sett_positions(R, {c: n for c, n in prov_name.items()})
# --- DaC provinces whose settlement fell under kept land get a new settlement in their surviving part
for c, nc in cmap.items():
    n = dcol[c]
    if n not in setts_now:
        if not is_(R, nc).any():
            say(f"  !! {n}: no tile left"); continue
        dx_, dy_ = dpos[n]
        p_ = place_settlement(nc, near=(dx_ + DX, dy_ + DY))
        say(f"  {n}: settlement re-placed at {p_} (DaC spot {(dx_ + DX, dy_ + DY)} lies under kept land)")
setts_now = sett_positions(R, {c: n for c, n in prov_name.items()})

# --- Hell's southern tip: 3 provinces carved from the south of Far Harad, Haradwaith, Far Desert, South Umbar
DONORS = ["Far_Harad_Province", "Haradwaith_Province", "Far_Desert_Province", "South_Umbar_Province"]
U = np.zeros((TH, TW), bool)
for n in DONORS:
    U |= is_(R, col_of[n])
U |= is_(R, SETTLE) & ndimage.binary_dilation(U, structure=np.ones((3, 3)))
# the rim land south of them (Wasteland of the Brazil underlay) joins the carve
rimw = is_(R, WASTE) & DT & (TY >= 880) & ~cen(vsea())
lbw, _ = ndimage.label(rimw | U, structure=np.ones((3, 3)))
U2 = (U | rimw) & np.isin(lbw, list(set(np.unique(lbw[U])) - {0}))
donor_seeds = [(setts_now[n][1], setts_now[n][0]) for n in DONORS]
cand = valid_seed_mask(U2, min_dist=12)
hell_seeds = pick_seeds(cand & (TY >= 905), 20, avoid=donor_seeds, max_n=3, order=TY.astype(float) + 0.3 * TX / 10.0)
say(f"Hell tip seeds: {[(x, y) for y, x in hell_seeds]}")
fixed = {}
for i, n in enumerate(DONORS):
    y, x = donor_seeds[i]
    mm = np.zeros((TH, TW), bool); mm[y - 1:y + 2, x - 1:x + 2] = True
    for py_, px_ in zip(*np.nonzero(is_(R, PORT))):
        ring = {tuple(int(v) for v in R[py_ + a, px_ + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)} - NONLAND
        if ring == {col_of[n]}:
            mm[max(0, py_ - 2):py_ + 3, max(0, px_ - 2):px_ + 3] = True
    fixed[i] = mm & U2
ids = list(range(len(DONORS))) + [100 + k for k in range(len(hell_seeds))]
lab = geo_partition(U2, donor_seeds + hell_seeds, ids, fixed=fixed)
lab[is_(R, SETTLE) | is_(R, PORT)] = -1
hell_cols = []
for k, (y, x) in enumerate(hell_seeds):
    mm = lab == 100 + k
    # name after the donor it takes most from
    don = Counter(prov_name.get(tuple(int(v) for v in R[q]), "rim") for q in zip(*np.nonzero(mm)))
    order_ = sorted((d for d in don if d in DONORS), key=lambda d: -don[d]) + DONORS
    main = next(d for d in order_ if "Deep_" + d.replace("_Province", "") not in {e_["sett"] for e_ in NEW})
    nc = new_colour(); hell_cols.append(nc)
    R[mm] = nc; R[y, x] = SETTLE
    base = main.replace("_Province", "")
    nm = "Deep_" + base
    NEW.append(dict(prov=nm + "_Province", sett=nm, disp="Deep " + base.replace("_", " "), sett_disp="Deep " + base.replace("_", " "),
                    colour=nc, tile=(x, y), group="hell_tip", kind="town", level="village", pop=700, donor=main))
for i, n in enumerate(DONORS):
    R[(lab == i) & is_(R, WASTE)] = col_of[n]
say(f"Hell tip: {len(hell_seeds)} provinces carved from {DONORS} (+ the rim Wasteland south of them)")

# --- gazetteers (lat, lon) for naming the new rebel provinces of the Brazil strip and the Bengal-Tibet strip
GAZ_BR = dict(Sao_Luis=(-2.53, -44.3), Teresina=(-5.09, -42.8), Fortaleza=(-3.73, -38.5), Sobral=(-3.69, -40.35), Natal=(-5.79, -35.2),
              Joao_Pessoa=(-7.12, -34.86), Caruaru=(-8.28, -35.97), Maceio=(-9.67, -35.74), Aracaju=(-10.91, -37.07), Salvador=(-12.97, -38.5),
              Feira_de_Santana=(-12.27, -38.97), Ilheus=(-14.79, -39.05), Porto_Seguro=(-16.45, -39.06), Vitoria_da_Conquista=(-14.86, -40.84),
              Juazeiro=(-9.41, -40.5), Crato=(-7.23, -39.41), Picos=(-7.08, -41.47), Caxias=(-4.86, -43.36), Floriano=(-6.77, -43.02),
              Barreiras=(-12.15, -45.0), Bom_Jesus_da_Lapa=(-13.25, -43.42), Montes_Claros=(-16.73, -43.86), Teofilo_Otoni=(-17.86, -41.5),
              Governador_Valadares=(-18.85, -41.95), Belo_Horizonte=(-19.92, -43.94), Vitoria=(-20.32, -40.34), Diamantina=(-18.24, -43.6),
              Ouro_Preto=(-20.38, -43.5), Palmas=(-10.18, -48.33), Imperatriz=(-5.52, -47.47), Araguaina=(-7.19, -48.2), Balsas=(-7.53, -46.04),
              Goiania=(-16.68, -49.25), Brasilia=(-15.79, -47.88), Cuiaba=(-15.6, -56.1), Campo_Grande=(-20.47, -54.6), Corumba=(-19.0, -57.65),
              Uberlandia=(-18.92, -48.28), Campinas=(-22.9, -47.06), Londrina=(-23.3, -51.16), Concepcion=(-23.4, -57.43),
              Curitiba=(-25.43, -49.27), Ribeirao_Preto=(-21.17, -47.81), Rondonopolis=(-16.47, -54.64), Barra_do_Garcas=(-15.89, -52.25),
              Jatai=(-17.88, -51.72), Porangatu=(-13.44, -49.15), Formosa=(-15.54, -47.33), Paracatu=(-17.22, -46.87), Januaria=(-15.49, -44.36),
              Irece=(-11.3, -41.86), Jacobina=(-11.18, -40.52), Senhor_do_Bonfim=(-10.46, -40.19), Paulo_Afonso=(-9.4, -38.21),
              Garanhuns=(-8.89, -36.49), Mossoro=(-5.19, -37.34), Caico=(-6.46, -37.1), Iguatu=(-6.36, -39.3), Quixada=(-4.97, -39.02),
              Crateus=(-5.18, -40.67), Parnaiba=(-2.9, -41.77), Codo=(-4.45, -43.89), Bacabal=(-4.22, -44.78), Itabuna=(-14.79, -39.28),
              Jequie=(-13.86, -40.08), Brumado=(-14.2, -41.67), Guanambi=(-14.22, -42.78), Lencois=(-12.56, -41.39), Itaberaba=(-12.53, -40.3),
              Alagoinhas=(-12.13, -38.42), Eunapolis=(-16.37, -39.58), Almenara=(-16.18, -40.69), Aracuai=(-16.85, -42.07), Pirapora=(-17.34, -44.94),
              Curvelo=(-18.75, -44.43), Patos_de_Minas=(-18.58, -46.52), Divinopolis=(-20.14, -44.88), Linhares=(-19.39, -40.07),
              Colatina=(-19.54, -40.63), Pantanal=(-18.0, -57.0), Dourados=(-22.22, -54.8), Tres_Lagoas=(-20.75, -51.68), Caceres=(-16.07, -57.68),
              Sinop=(-11.86, -55.5), Barra=(-11.09, -43.14), Xique_Xique=(-10.82, -42.73), Remanso=(-9.62, -42.08), Oeiras=(-7.02, -42.13))
GAZ_BT = dict(Lhasa=(29.65, 91.1), Shigatse=(29.27, 88.88), Gyantse=(28.92, 89.6), Tingri=(28.66, 87.13), Saga=(29.33, 85.23), Nyalam=(28.16, 85.98),
              Yadong=(27.48, 88.9), Kathmandu=(27.7, 85.32), Gorkha=(28.0, 84.63), Janakpur=(26.73, 85.92), Biratnagar=(26.45, 87.27), Ilam=(26.91, 87.93),
              Gangtok=(27.33, 88.61), Darjeeling=(27.04, 88.26), Thimphu=(27.47, 89.64), Punakha=(27.58, 89.86), Paro=(27.43, 89.41), Trongsa=(27.5, 90.5),
              Bumthang=(27.55, 90.75), Jalpaiguri=(26.52, 88.72), Cooch_Behar=(26.32, 89.45), Rangpur=(25.74, 89.28), Dinajpur=(25.63, 88.64),
              Gaur=(24.87, 88.13), Pandua=(25.14, 88.15), Mahasthangarh=(24.96, 89.34), Rajshahi=(24.37, 88.6), Murshidabad=(24.18, 88.27),
              Pabna=(24.0, 89.24), Mymensingh=(24.75, 90.4), Sylhet=(24.9, 91.87), Dhaka=(23.71, 90.41), Sonargaon=(23.65, 90.6), Comilla=(23.46, 91.18),
              Agartala=(23.83, 91.28), Udaipur_Tripura=(23.53, 91.48), Chittagong=(22.36, 91.78), Noakhali=(22.87, 91.1), Barisal=(22.7, 90.37),
              Jessore=(23.17, 89.21), Khulna=(22.85, 89.54), Satgaon=(22.95, 88.4), Tamralipta=(22.3, 87.92), Bardhaman=(23.24, 87.86),
              Bishnupur=(23.07, 87.32), Midnapore=(22.42, 87.32), Balasore=(21.49, 86.93), Ranchi=(23.34, 85.31), Hazaribagh=(23.99, 85.36),
              Bhagalpur=(25.24, 86.97), Munger=(25.38, 86.47), Purnia=(25.78, 87.47), Darbhanga=(26.15, 85.9), Vaishali=(25.99, 85.13),
              Rajgir=(25.03, 85.42), Vikramashila=(25.33, 87.28), Shillong=(25.57, 91.88), Guwahati=(26.14, 91.74), Goalpara=(26.17, 90.62),
              Dhubri=(26.02, 89.97), Ngari=(30.3, 84.0), Zhongba=(29.77, 84.03), Lhatse=(29.08, 87.63), Nagqu=(31.48, 92.05), Damxung=(30.48, 91.1),
              Gerze=(32.3, 84.06), Shuanghu=(33.2, 88.8), Nyima=(31.8, 87.24))
existing_names = set(osett) | set(ocol.values()) | set(dsett.values()) | set(dcol.values())
existing_names |= {n.replace("_Province", "") for n in existing_names}
low_existing = {n.lower() for n in existing_names}
GAZ_BR = {k: v for k, v in GAZ_BR.items() if k.lower() not in low_existing}
GAZ_BT = {k: v for k, v in GAZ_BT.items() if k.lower() not in low_existing}


def to_tile_br(la, lo):
    return 1020 + (lo + 35.2) * TPD, LAT3_ROW + (-3 - la) * TPD


def to_tile_bt(la, lo):
    return (lo + 82.954) / 0.1013, (65.705 - la) / 0.067


def strip_provinces(group, elig, spacing, gaz, to_tile, reach=46.0, min_tiles=60):
    """seed the eligible Wasteland by farthest-point sampling, partition it, name each province by the nearest unused place"""
    cand = valid_seed_mask(elig, min_dist=9)
    seeds = pick_seeds(cand, spacing, avoid=[(y, x) for (x, y) in sett_positions(R, prov_name).values()], rs=sum(map(ord, group)))
    if not seeds:
        say(f"{group}: no seeds"); return
    ids = list(range(len(seeds)))
    lab = geo_partition(elig, seeds, ids, reach=reach, imp_cost=5.0)
    lab[is_(R, SETTLE) | is_(R, PORT)] = -1
    gz = {k: to_tile(*v) for k, v in gaz.items()}
    usedn = set(); made = 0
    for i, (y, x) in enumerate(seeds):
        mm = lab == i
        if mm.sum() < min_tiles:
            continue
        free = {k: (gx - x) ** 2 + (gy - y) ** 2 for k, (gx, gy) in gz.items() if k not in usedn}
        nm = min(free, key=free.get) if free else f"{group}_{i}"
        usedn.add(nm)
        nc = new_colour(); R[mm] = nc; R[y, x] = SETTLE
        cl = tuple(int(v) for v in C[2 * y + 1, 2 * x + 1])
        grp = group
        if group == "brazil" and cl == STEPPE:
            grp = "variags_steppe"
        NEW.append(dict(prov=nm + "_Province", sett=nm, disp=nm.replace("_", " "), sett_disp=nm.replace("_", " "), colour=nc, tile=(x, y),
                        group=grp, kind="town", level="village", pop=700, place_km=round(float(np.sqrt(free.get(nm, 0))) * 7.5)))
        made += 1
    say(f"{group}: {made} provinces (seeds {len(seeds)}), {int((elig & (lab < 0)).sum())} eligible tiles left as Wasteland")


land_t = ~cen(vsea())
br_elig = is_(R, WASTE) & land_t & (cen(SRC) == 3)
strip_provinces("brazil", br_elig, 25, GAZ_BR, to_tile_br)
bt_elig = is_(R, WASTE) & land_t & (cen(SRC) == 4) & (TY >= 505) & (TY <= 700) & (TX >= 1600)
strip_provinces("bengal_tibet", bt_elig, 22, GAZ_BT, to_tile_bt, reach=40.0)
reconcile("after provinces")
for e in NEW:
    prov_name[e["colour"]] = e["prov"]; col_of[e["prov"]] = e["colour"]
say(f"new provinces: {len(NEW)} = " + str(dict(Counter(e['group'] for e in NEW))))

if "--stage2" in sys.argv:
    pass

if "--stage2" in sys.argv:
    preview_terrain(H, G, C, R, os.path.join(PV, "_s2_lindon.png"), crop=(600, 1040, 920, 1440), scale=2)
    preview_terrain(H, G, C, R, os.path.join(PV, "_s2_me.png"), crop=(500, 900, 2500, 1975), scale=0.5)
    preview_terrain(H, G, C, R, os.path.join(PV, "_s2_bengal.png"), crop=(3150, 950, 3457, 1450), scale=1.5)
    np.save(os.path.join(OUT, "_R.npy"), R)
    raise SystemExit
if "--stage2" in sys.argv:
    preview_terrain(H, G, C, R, os.path.join(PV, "_s2_lindon.png"), crop=(600, 1040, 920, 1440), scale=2)
    preview_terrain(H, G, C, R, os.path.join(PV, "_s2_me.png"), crop=(500, 900, 2500, 1975), scale=0.5)
    preview_terrain(H, G, C, R, os.path.join(PV, "_s2_bengal.png"), crop=(3150, 950, 3457, 1450), scale=1.5)
    np.save(os.path.join(OUT, "_R.npy"), R)
    raise SystemExit
if "--dbg" in sys.argv:
    for y, x in zip(*np.nonzero(DT & ~me_t & (is_(sub, SETTLE) | is_(sub, PORT)))):
        dy_, dx_ = y - DY, x - DX
        nb = [tuple(int(v) for v in dreg[dy_ + a, dx_ + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        nb = [dcol.get(c) for c in nb if c in dcol]
        print("dropped", "settle" if is_(sub[y:y+1, x:x+1], SETTLE)[0, 0] else "port", (x, y), "dac", (dx_, dy_), set(nb),
              "old tile", ocol.get(tuple(int(v) for v in reg0[y, x])) if y < TH0 else None, "SRC", SRC_T[y, x], "prot", PROT_T[y, x], "keptprov", kept_prov_t[y, x])
    dkey = key3(dreg)
    for c, nc in cmap.items():
        tot = int((dkey == (c[0] << 16 | c[1] << 8 | c[2])).sum()); now = int(is_(R, nc).sum())
        if now < 0.8 * tot:
            print(f"  {dcol[c]:28s} {now}/{tot} tiles survive")
    raise SystemExit


# ====================================================================== 9. seams, coasts, pockets
LANDV = lambda: ~vsea()
prot_all_t = PROT_T.copy()
for y, x in zip(*np.nonzero(is_(R, SETTLE))):
    prot_all_t[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = True
for y, x in zip(*np.nonzero(is_(R, PORT))):
    prot_all_t[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = True
PROT_V = tiles_to_v(prot_all_t, VH, VW) | KEEP_V


def warp_band(band_v, amp, sigma, seed, heights=True):
    rr = np.random.default_rng(seed)
    def f(s):
        a = ndimage.gaussian_filter(rr.standard_normal((VH, VW)), s); return a / a.std()
    dy = amp * f(sigma) + 0.3 * amp * f(sigma / 3); dx = amp * f(sigma) + 0.3 * amp * f(sigma / 3)
    sy = np.clip(np.round(VY + dy), 0, VH - 1).astype(int); sx = np.clip(np.round(VX + dx), 0, VW - 1).astype(int)
    sea = vsea()
    m = band_v & ~sea & ~sea[sy, sx] & ~PROT_V & ~PROT_V[sy, sx]
    g, c, h = G.copy(), C.copy(), H.copy()
    G[m] = g[sy[m], sx[m]]; C[m] = c[sy[m], sx[m]]
    if heights:
        H[m] = h[sy[m], sx[m]]
    return int(m.sum())


# (0) first the Brazil land next to Middle-earth takes its climate / ground (the warp below then bends the line)
meland = LANDV() & (SRC == 2)
brland = LANDV() & (SRC == 3)
dM, (my_, mx_) = ndimage.distance_transform_edt(~meland, return_indices=True)
nd2 = nz(6, (VH, VW))
d2 = brland & (dM + 8 * nd2 < 16) & ~PROT_V
C[d2] = C[my_[d2], mx_[d2]]
d3 = brland & (dM + 8 * nd2 < 9) & ~PROT_V
G[d3] = G[my_[d3], mx_[d3]]
hb2 = brland & (dM < 14) & ~PROT_V
w2 = np.clip(dM / 14.0, 0, 1)
hv2 = np.round(H[my_, mx_, 0].astype(float) * (1 - w2) + H[..., 0].astype(float) * w2).clip(1, 255).astype(np.uint8)
for k_ in range(3):
    H[..., k_] = np.where(hb2, hv2, H[..., k_])
say(f"Middle-earth / Brazil dither: {int(d2.sum())} climate, {int(d3.sum())} ground vertices")
# (a) Middle-earth's straight east edge against the Brazil underlay: terrain resampled across a wandering line
eb = (np.abs(VX - 2 * (DX + DTW)) < 2 * 16) & (VY >= 2 * 545) & (VY < 2 * 905)
say(f"seam east edge: {warp_band(eb, 13.0, 9.0, 41)} vertices resampled")
eb2 = (np.abs(VX - 2 * (DX + DTW)) < 2 * 7) & (VY >= 2 * 545) & (VY < 2 * 905)
say(f"seam east edge (fine): {warp_band(eb2, 5.0, 3.0, 42)} vertices resampled")
# (b) dither: new land next to kept land takes the kept land's climate in a noisy fringe, heights blend over 8 tiles
newland = LANDV() & (SRC != 0) & (SRC != 6)
oldland = LANDV() & ((SRC == 0) | (SRC == 6))
dO, (oy, ox) = ndimage.distance_transform_edt(~oldland, return_indices=True)
nd = nz(5, (VH, VW))
dith = newland & (dO + 7 * nd < 14) & ~PROT_V
C[dith] = C[oy[dith], ox[dith]]
hb_ = newland & (dO < 16) & ~PROT_V
w_ = np.clip(dO / 16.0, 0, 1)
hv = np.round(H[oy, ox, 0].astype(float) * (1 - w_) + H[..., 0].astype(float) * w_).clip(1, 255).astype(np.uint8)
for k_ in range(3):
    H[..., k_] = np.where(hb_, hv, H[..., k_])
say(f"seam dither: {int(dith.sum())} climate vertices, {int(hb_.sum())} height vertices blended")
# Central America's east coast was cut along old province borders: re-thresholded with noise (kept tiles stay)
cab = (VX >= 2 * 352) & (VX <= 2 * 390) & (VY >= 2 * 520) & (VY <= 2 * 690)
sea_ = vsea(); land_ = ~sea_
sd = ndimage.distance_transform_edt(land_) - ndimage.distance_transform_edt(sea_)
nl_ = (sd + 5.0 * nz(6, (VH, VW)) + 1.3 * nz(2, (VH, VW))) > 0
okv = cab & ~PROT_V & ((SRC == 0) | (SRC == 1)) & ~tiles_to_v(PROT_T, VH, VW)
okv &= ~tiles_to_v(ndimage.binary_dilation(is_(R, SETTLE) | is_(R, PORT), iterations=3), VH, VW)
to_land = okv & nl_ & sea_
to_sea = okv & ~nl_ & land_
_, (ly2, lx2) = ndimage.distance_transform_edt(sea_, return_indices=True)
G[to_land] = G[ly2[to_land], lx2[to_land]]; C[to_land] = C[ly2[to_land], lx2[to_land]]
for c0, c1 in ((MNT_HI, HILLS), (MNT_LO, HILLS), (DENSE, SPARSE), (IMPASS, WILD)):
    G[to_land & is_(G, c0)] = c1
H[to_land] = (3, 3, 3)
H[to_sea] = (0, 0, 240); G[to_sea] = SEA_SH; C[to_sea] = SEA_CLI
SRC[to_land | to_sea] = 7
say(f"Central America coast roughened: {int(to_land.sum())} vertices to land, {int(to_sea.sum())} to sea")
# (c) the old desert creep along the former east edge (a sandy stripe inside the kept provinces) is undone
creep = oldland & is_(C, SANDY) & (VX >= 2 * 1585) & (VX < 2 * TW0)
okc = LANDV() & ~is_(C, SANDY) & ~creep & ~is_(C, SNOWMT)
_, (cy, cx) = ndimage.distance_transform_edt(~okc, return_indices=True)
C[creep] = C[cy[creep], cx[creep]]
say(f"east desert creep undone: {int(creep.sum())} climate vertices (climate only)")
# (d) sea pockets of the new parts smaller than 25 tiles are filled (land copied from the nearest land vertex)
seat = cen(vsea()) & ((cen(SRC) != 0) & (cen(SRC) != 6))
lbp, kp = ndimage.label(cen(vsea()), structure=np.ones((3, 3)))
szp = np.bincount(lbp.ravel()); szp[0] = 0
pocket_t = seat & (szp[lbp] < 25) & ~is_(R, PORT)
nb_port = ndimage.binary_dilation(is_(R, PORT), structure=np.ones((5, 5)))
pocket_t &= ~nb_port
pv = tiles_to_v(pocket_t, VH, VW) & vsea() & ~PROT_V
_, (ly, lx) = ndimage.distance_transform_edt(vsea(), return_indices=True)
G[pv] = G[ly[pv], lx[pv]]; C[pv] = C[ly[pv], lx[pv]]
H[pv] = (4, 4, 4)
reconcile("after pockets")
say(f"sea pockets filled: {int(pocket_t.sum())} tiles")
# (e) coasts: land next to sea tapers to 1-3 grey (new land, and kept land next to new sea)
sea = vsea()
dsh = ndimage.distance_transform_edt(~sea)
newsea = sea & (SRC != 0)
near_new = ndimage.binary_dilation(newsea, iterations=4)
tap = ~sea & (dsh <= 3) & ((SRC != 0) | near_new) & ~KEEP_V
hv = np.minimum(H[..., 0], (1 + 2 * dsh)).clip(1, 255).astype(np.uint8)
for k_ in range(3):
    H[..., k_] = np.where(tap, hv, H[..., k_])
# sea depth of the cleared / new sea: deeper with distance from land
dl = ndimage.distance_transform_edt(sea)
ns = sea & (SRC == 1)
bl = np.clip(250 - dl * 1.6, 170, 250).astype(np.uint8)
H[ns] = np.stack([np.zeros_like(bl), np.zeros_like(bl), bl], -1)[ns]
G[ns & (dl <= 10)] = SEA_SH; G[ns & (dl > 10)] = SEA_DEEP
C[ns] = SEA_CLI
# beaches only on coasts: a pasted beach vertex that is now inland becomes wild
inland_beach = is_(G, BEACH) & (dsh > 3) & (SRC != 0)
G[inland_beach] = WILD
say(f"coast taper {int(tap.sum())} vertices; inland beach -> wild {int(inland_beach.sum())}")
# features: no river on sea tiles of the new parts; no 2x2 river blocks
F[cen(vsea()) & (cen(SRC) != 0) & ~is_(R, PORT)] = 0
fixed2 = []
for _ in range(50):
    rv = F.any(-1)
    b2 = rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:]
    if not b2.any():
        break
    y, x = [int(v) for v in np.argwhere(b2)[0]]
    # drop the block pixel with the most river neighbours (a doubled-back corner); never a source
    best_ = None
    for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
        q = (y + a, x + b)
        if tuple(int(v) for v in F[q]) == SOURCE_F:
            continue
        nbs = int(rv[max(0, q[0] - 1):q[0] + 2, max(0, q[1] - 1):q[1] + 2].sum())
        if best_ is None or nbs > best_[0]:
            best_ = (nbs, q)
    F[best_[1]] = 0; fixed2.append((best_[1][1], best_[1][0]))
rv = F.any(-1)
say(f"river 2x2 blocks broken: {fixed2}; left {int((rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:]).sum())}")

# ====================================================================== 9a. southern ice wall under Middle-earth (user review 2026-11-24)
# an impassable ice-mountain band along the bottom edge between the two moved bottom-frame pieces, over sea only,
# >= 7 tiles of open water from any coast; ragged inner edge; joins the frame on both sides
pa_before = port_access()
SX0, SX1 = 330, 1150
rs_ = np.random.default_rng(2811)
def n1(s, n):
    a = ndimage.gaussian_filter1d(rs_.standard_normal(n), s); return a / a.std()
th_t = np.clip(9.5 + 3.0 * n1(18, VW) + 1.0 * n1(4, VW), 5.0, 15.0)            # thickness in tiles per vertex column
nb2 = ndimage.gaussian_filter(rs_.standard_normal((VH, VW)), 3.0); nb2 /= nb2.std()
db_ = (VH - 1) - VY                                                              # vertices from the bottom edge
x_lo = 2 * (SX0 + 8 * n1(12, VH))[:, None]; x_hi = 2 * (SX1 + 8 * n1(12, VH))[:, None]
coast_land = ~vsea() & (SRC != 6)                                                # real coasts (not the frame itself)
dL_ = ndimage.distance_transform_edt(~coast_land)
sw = (db_ < 2 * th_t[None, :] + 2.5 * nb2) & vsea() & (dL_ > 2 * 7) & ~KEEP_V & (VX >= x_lo) & (VX <= x_hi)
lbs, _ = ndimage.label(sw)                                                       # only pieces that reach the bottom row
sw &= np.isin(lbs, list(set(np.unique(lbs[-1])) - {0}))
sw = ndimage.binary_opening(sw, iterations=1) & sw
sw_sea_d = ndimage.distance_transform_edt(sw)                                    # depth into the band (vertices)
core_s = sw & (sw_sea_d > 4 + 1.5 * nb2)
G[sw] = MNT_HI; G[core_s] = IMPASS; C[sw] = SNOWMT
hs_ = np.clip(140 + 12 * sw_sea_d + 18 * nb2, 120, 235)
hs_ = np.where(sw_sea_d <= 3, np.minimum(hs_, 1 + 2 * sw_sea_d), hs_).clip(1, 255).astype(np.uint8)
H[sw] = np.stack([hs_] * 3, -1)[sw]
SRC[sw] = 8
swt = cen(sw)
R[swt] = WASTE; F[swt] = 0
cols_ = sw.any(0); depth_ = sw.sum(0)[cols_] / 2.0
pa_after = port_access()
lost_pa = {k: (v, pa_after.get(k)) for k, v in pa_before.items() if pa_after.get(k, 0) < 0.8 * v}
say(f"southern ice wall: {int(sw.sum())} vertices, {int(swt.sum())} tiles, x {int(np.nonzero(cols_)[0].min()) // 2}..{int(np.nonzero(cols_)[0].max()) // 2}, "
    f"thickness {depth_.min():.1f}..{depth_.max():.1f} tiles (median {np.median(depth_):.1f}); ports with less sea after it: {len(lost_pa)} {lost_pa}")

# ====================================================================== 9b. ports of the new parts follow the engine rules
def fix_ports():
    nfix = []
    vs = vsea()
    for y, x in zip(*np.nonzero(is_(R, PORT) & (cen(SRC) != 0))):
        ring = [(y + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b)]
        provs = [tuple(int(v) for v in R[q]) for q in ring]
        provs = [c for c in provs if c not in NONLAND]
        if not provs:
            continue
        own = max(set(provs), key=provs.count)
        if len(set(provs)) > 1:
            for q in ring:
                c = tuple(int(v) for v in R[q])
                near_s = is_(R[max(0, q[0] - 1):q[0] + 2, max(0, q[1] - 1):q[1] + 2], SETTLE).any()
                if c not in NONLAND and c != own and not PROT_T[q] and not near_s:
                    R[q] = own
            nfix.append(("ring", x, TH - 1 - y))
        blk = vs[2 * y:2 * y + 3, 2 * x:2 * x + 3]
        if blk.sum() > 4 or blk[1, 1]:
            dock = [(a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if is_(R[y + a:y + a + 1, x + b:x + b + 1], SEA_R)[0, 0]]
            keep_sea = set()
            for a, b in dock[:1]:
                keep_sea = {(1 + a, j) for j in range(3)} if a else {(i, 1 + b) for i in range(3)}
            _, (ly_, lx_) = ndimage.distance_transform_edt(vs, return_indices=True)
            order_v = sorted(((i, j) for i in range(3) for j in range(3) if blk[i, j] and (i, j) not in keep_sea),
                             key=lambda ij: (ij != (1, 1), abs(ij[0] - 1) + abs(ij[1] - 1)))
            for i, j in order_v:
                if vs[2 * y:2 * y + 3, 2 * x:2 * x + 3].sum() <= 4 and not vs[2 * y + 1, 2 * x + 1]:
                    break
                vy_, vx_ = 2 * y + i, 2 * x + j
                G[vy_, vx_] = G[ly_[vy_, vx_], lx_[vy_, vx_]]; C[vy_, vx_] = C[ly_[vy_, vx_], lx_[vy_, vx_]]
                H[vy_, vx_] = (2, 2, 2)
                vs[vy_, vx_] = False
            nfix.append(("jetty", x, TH - 1 - y))
    return nfix


say(f"ports fixed: {fix_ports()}")

# ====================================================================== 10. orphans (pieces cut off from their settlement go to a neighbour)
def rehome_orphans(colours):
    so = sett_positions(R, prov_name)
    moved = 0
    for c in colours:
        n = prov_name.get(c)
        if n not in so:
            continue
        sx, sy = so[n]
        kk = key3(R) == (c[0] << 16 | c[1] << 8 | c[2])
        ys_, xs_ = np.nonzero(kk)
        if not len(ys_):
            continue
        y0_, y1_ = max(0, min(ys_.min(), sy) - 2), min(TH, max(ys_.max(), sy) + 3)
        x0_, x1_ = max(0, min(xs_.min(), sx) - 2), min(TW, max(xs_.max(), sx) + 3)
        m = np.zeros((TH, TW), bool); m[y0_:y1_, x0_:x1_] = kk[y0_:y1_, x0_:x1_]; m[sy, sx] = True
        lb = np.zeros((TH, TW), np.int32)
        lb[y0_:y1_, x0_:x1_], k = ndimage.label(m[y0_:y1_, x0_:x1_], structure=np.ones((3, 3)))
        if k <= 1:
            continue
        for j in range(1, k + 1):
            if j == lb[sy, sx]:
                continue
            pc = lb == j
            ring = np.zeros((TH, TW), bool)
            ring[y0_:y1_, x0_:x1_] = ndimage.binary_dilation(pc[y0_:y1_, x0_:x1_], structure=np.ones((3, 3)))
            ring &= ~pc
            nbc = [tuple(int(v) for v in R[q]) for q in zip(*np.nonzero(ring))]
            nbc = [v for v in nbc if v not in NONLAND and v != c]
            if c in kept_cols and (pc & (cen(SRC) == 0)).any():
                continue                       # a kept province's own exclave stays as the live map has it
            if nbc and (pc.sum() < 400 or c in kept_cols):
                R[pc] = max(set(nbc), key=nbc.count); moved += int(pc.sum())
            elif c in kept_cols:
                R[pc] = WASTE; moved += int(pc.sum())
    return moved


kept_cols = {c for c, n in ocol.items() if n not in REMOVED}
_present = set(map(tuple, R.reshape(-1, 3)[::7].tolist()))


def redraw_band(band_t, seed=19):
    provm = ~np.isin(key3(R), [c[0] << 16 | c[1] << 8 | c[2] for c in NONLAND])
    fixed_t = np.zeros((TH, TW), bool)
    for y, x in zip(*np.nonzero(is_(R, SETTLE))):
        fixed_t[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = True
    for y, x in zip(*np.nonzero(is_(R, PORT))):
        fixed_t[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = True
    elig_ = band_t & provm & ~fixed_t & ~PROT_T & ~kept_prov_t
    ring_ = ndimage.binary_dilation(elig_, structure=np.ones((3, 3))) & provm & ~elig_
    seeds_ = [(int(y), int(x)) for y, x in zip(*np.nonzero(ring_))]
    cols_ = [tuple(int(v) for v in R[q]) for q in seeds_]
    ucols = sorted(set(cols_)); cid = {c: i for i, c in enumerate(ucols)}
    lab_ = geo_partition(elig_ | ring_, seeds_, [cid[c] for c in cols_], noise_seed=seed, imp_cost=2.0, river_cost=6.0)
    n = 0
    for c, i in cid.items():
        mm = elig_ & (lab_ == i) & ~is_(R, c)
        R[mm] = c; n += int(mm.sum())
    return n


band_t = (np.abs(TX - (DX + DTW)) <= 11) & (TY >= 545) & (TY <= 905)
say(f"borders along Middle-earth's east edge redrawn: {redraw_band(band_t)} tiles changed owner")
# new land (Middle-earth / Brazil / east strip) never joins a kept province: nearest new province or Wasteland
kk_ = np.isin(key3(R), [c[0] << 16 | c[1] << 8 | c[2] for c in kept_cols])
stray_k = kk_ & np.isin(cen(SRC), [2, 3, 4]) & ~PROT_T
newp = ~kk_ & ~np.isin(key3(R), [c[0] << 16 | c[1] << 8 | c[2] for c in NONLAND]) & ~stray_k
dn_, (ny_, nx_) = ndimage.distance_transform_edt(~newp, return_indices=True)
near_ = stray_k & (dn_ <= 6)
R[near_] = R[ny_[near_], nx_[near_]]
R[stray_k & ~near_] = WASTE
say(f"new land tiles taken back from kept provinces: {int(stray_k.sum())} ({int((stray_k & ~near_).sum())} to Wasteland)")
say(f"orphan pieces re-homed: {rehome_orphans(list(cmap.values()) + [e['colour'] for e in NEW] + sorted(kept_cols))} tiles")

# ====================================================================== 11. text side (staged copies)
def rd(p, enc="latin-1"):
    t = open(p, "rb").read().decode(enc); return t, ("\r\n" if "\r\n" in t else "\n")


def wr(p, t, enc="latin-1", nl="\n"):
    open(p, "wb").write(t.encode(enc))


ALLNEW = []            # (prov, sett, disp, sett_disp, colour, tile, group, castle, level, pop, port, template)
dstrat = open(os.path.join(DC, "descr_strat.txt"), "rb").read().decode("latin-1")
dlev = {}
for m in re.finditer(r"(?ms)^settlement(\s+castle)?\s*\n\{(.*?)\n\}", dstrat):
    rg = re.search(r"region\s+(\S+)", m.group(2)).group(1)
    pop = re.search(r"population\s+(\d+)", m.group(2))
    dlev[rg] = (bool(m.group(1)), re.search(r"level\s+(\w+)", m.group(2)).group(1), int(pop.group(1)) if pop else 800)
dnames = {}
for l in open(os.path.join(MODS, "Divide_and_Conquer_EUR", "data", "text", "imperial_campaign_regions_and_settlement_names.txt"), "rb").read().decode("utf-16").splitlines():
    m = re.match(r"^\{([^}]+)\}(.*)$", l.strip("﻿"))
    if m:
        dnames[m.group(1)] = m.group(2).strip()
so_now = sett_positions(R, prov_name)
ports_of = {}
for y, x in zip(*np.nonzero(is_(R, PORT))):
    ring = {tuple(int(v) for v in R[y + a, x + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)} - NONLAND
    if len(ring) == 1:
        ports_of[prov_name.get(ring.pop())] = (int(x), int(y))
rm_pos = {n: opos[n] for n in REMOVED}
kept_pos = {n: p for n, p in opos.items() if n not in REMOVED}


def nearest(pos, table):
    return min(table, key=lambda n: (table[n][0] - pos[0]) ** 2 + (table[n][1] - pos[1]) ** 2)


for c, nc in cmap.items():
    n = dcol[c]; s = dsett[n]
    if n not in so_now:
        say(f"  !! {n} has no settlement - skipped"); continue
    castle, level, pop = dlev.get(n, (False, "village", 700))
    ALLNEW.append(dict(prov=n, sett=s, disp=dnames.get(n, n.replace("_Province", "").replace("_", " ")), sett_disp=dnames.get(s, s.replace("_", " ")),
                       colour=nc, tile=so_now[n], group="middle_earth", castle=castle, level=level, pop=max(pop, 500),
                       port=n in ports_of, template=nearest(so_now[n], rm_pos)))
for e in NEW:
    if e["prov"] not in so_now:
        say(f"  !! {e['prov']} has no settlement - skipped"); continue
    tbl = kept_pos if e["group"] == "bengal_tibet" else rm_pos
    ALLNEW.append(dict(prov=e["prov"], sett=e["sett"], disp=e["disp"], sett_disp=e["sett_disp"], colour=e["colour"], tile=so_now[e["prov"]],
                       group=e["group"], castle=False, level=e["level"], pop=e["pop"], port=e["prov"] in ports_of,
                       template=nearest(so_now[e["prov"]], tbl), **({"donor": e["donor"]} if "donor" in e else {})))
say(f"text side: {len(ALLNEW)} provinces to add, {len(REMOVED)} to remove")
OBODY = {n: b for n, b in OENT}
# --- descr_regions
t, nl = rd(os.path.join(LB, "descr_regions.txt"))
lines = t.split(nl); out = []; skip = False
for l in lines:
    if l and not l[0].isspace() and not l.startswith(";"):
        skip = l.strip() in REMOVED
    if not skip:
        out.append(l)
while out and not out[-1].strip():
    out.pop()
for e in ALLNEW:
    body = [b for b in OBODY[e["template"]]]
    li = 1 if body[0].strip().startswith("legion") else 0
    body[li] = "\t" + e["sett"]
    body[li + 3] = "\t" + " ".join(map(str, e["colour"]))
    res = [r_.strip() for r_ in body[li + 4].split(",")]
    body[li + 4] = "\t" + ", ".join(r_ for r_ in res if r_ and not re.fullmatch(r"wonder\d+|\w*chapter_house", r_))
    out += [e["prov"]] + body
wr(os.path.join(OB, "descr_regions.txt"), nl.join(out) + nl)
# --- descr_terrain
t, nl = rd(os.path.join(LB, "descr_terrain.txt"))
t = re.sub(r"width\s+\d+", f"width  {TW}", t, 1); t = re.sub(r"height\s+\d+", f"height  {TH}", t, 1)
t = re.sub(r"(lattitude\s*\{\s*min\s+)-?[\d.]+", lambda m: m.group(1) + "-21.000", t, 1)
wr(os.path.join(OB, "descr_terrain.txt"), t)
# --- descr_strat: removed settlements / resources / characters out, y + 100, new rebel settlements in, DaC resources
t, nl = rd(os.path.join(LC, "descr_strat.txt"))
L_ = t.split(nl); out = []; i = 0; n_rm_s = 0
while i < len(L_):
    if re.match(r"^settlement\b", L_[i]):
        j, depth, seen = i + 1, 0, False
        while j < len(L_):
            depth += L_[j].count("{") - L_[j].count("}"); seen |= "{" in L_[j]; j += 1
            if seen and depth == 0:
                break
        blk = L_[i:j]
        m = next((re.search(r"region\s+(\S+)", x) for x in blk if re.search(r"^\s*region\s", x)), None)
        if m and m.group(1) in REMOVED:
            n_rm_s += 1; i = j; continue
        out += blk; i = j; continue
    out.append(L_[i]); i += 1
L_ = out
cleared_t = np.zeros((TH, TW), bool); cleared_t[:TH0, :TW0] = zt_full[:TH0, :TW0]
newsrc_t = cen(SRC)


def old_tile_bad(x, y):
    """an old coordinate (game y in the old frame) that the new map no longer serves the same way"""
    r = TH0 - 1 - y
    if not (0 <= r < TH0 and 0 <= x < TW0):
        return "outside"
    if cleared_t[r, x] or rm_t[r, x]:
        return "removed"
    a = (tuple(int(v) for v in reg0[r, x]), tuple(int(v) for v in gro0[2 * r + 1, 2 * x + 1]))
    b = (tuple(int(v) for v in R[r, x]), tuple(int(v) for v in G[2 * r + 1, 2 * x + 1]))
    return None if a == b else f"changed {a} -> {b}"


out = []; dropped_chars = []; n_res_rm = 0; i = 0
while i < len(L_):
    l = L_[i]
    m = re.match(r"^character\s+([^,]+),.*?x (\d+), y (\d+)", l)
    if m:
        j = i + 1
        while j < len(L_) and L_[j].strip() and not re.match(r"^(character|character_record|relative|faction)\b", L_[j]):
            j += 1
        why = old_tile_bad(int(m.group(2)), int(m.group(3)))
        if why:
            dropped_chars.append(dict(name=m.group(1).strip(), line=l.strip(), why=why, units=sum(1 for x in L_[i:j] if x.strip().startswith("unit"))))
            i = j
            while i < len(L_) and not L_[i].strip() and out and not out[-1].strip():
                i += 1
            continue
        out += L_[i:j]; i = j; continue
    m = re.match(r"^resource\s+\w+,\s*(\d+),\s*(\d+)", l)
    if m and old_tile_bad(int(m.group(1)), int(m.group(2))):
        n_res_rm += 1; i += 1; continue
    out.append(l); i += 1
L_ = out
# family lines that name a dropped character
gone = {d["name"] for d in dropped_chars}
out = []
for l in L_:
    m = re.match(r"^relative\s+(.*)$", l)
    if m:
        names = [x.strip() for x in m.group(1).split(",")]
        if names and names[0] in gone:
            continue
        keep = [x for x in names if x not in gone]
        if len([x for x in keep if x and x != "end"]) < 2:
            continue
        l = "relative \t" + ",\t".join(keep)
    out.append(l)
L_ = out
t = nl.join(L_)
n_xy = len(re.findall(r"x \d+, y \d+", t))
t = re.sub(r"x (\d+), y (\d+)", lambda m: f"x {m.group(1)}, y {int(m.group(2)) + GROW}", t)
t, n_res = re.subn(r"(?m)^(resource\s+\w+,)(\s*)(\d+)(,\s*)(\d+)", lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}{m.group(4)}{int(m.group(5)) + GROW}", t)
# new rebel settlements: before the first character of faction slave
sys.path.insert(0, os.path.join(MOD, "_session_tools"))
import settlement_presets as SP
blocks = []
for e in ALLNEW:
    kind = "settlement castle" if e["castle"] else "settlement"
    lvl = e["level"]
    if e["castle"] and lvl == "huge_city":
        lvl = "large_city"
    blk = [kind, "{", f"\tlevel {lvl}", f"\tregion {e['prov']}", "", "\tyear_founded 0", f"\tpopulation {e['pop']}",
           "\tplan_set default_set", "\tfaction_creator slave"]
    for b in SP.presets(e["castle"], lvl, "slave", bool(e["port"]) and lvl != "village"):
        blk += ["\tbuilding", "\t{", f"\t\ttype {b}", "\t}"]
    blk += ["}", ""]
    blocks += blk
fs = re.search(r"(?m)^faction\s+slave\b", t).end()
at = fs + re.search(r"(?m)^character\b", t[fs:]).start()
t = t[:at] + nl.join(blocks) + t[at:]
# DaC resources (types we have), at most 3 per province, on passable land of that province
known_res = set(re.findall(r"(?m)^type\s+(\w+)", open(os.path.join(MOD, "data", "descr_sm_resources.txt"), encoding="latin-1").read()))
per = Counter(); res_lines = []
for m in re.finditer(r"(?m)^resource\s+(\w+),\s*(\d+),\s*(\d+)", dstrat):
    rt_, x, y = m.group(1), int(m.group(2)) + DX, int(m.group(3))
    r = TH - 1 - y
    if rt_ not in known_res or not (0 <= r < TH and 0 <= x < TW):
        continue
    c = tuple(int(v) for v in R[r, x])
    pn = prov_name.get(c)
    if pn is None or c in NONLAND or c not in cmap.values() or cen(vsea())[r, x] or tile_imp()[r, x] or per[pn] >= 3:
        continue
    if any(abs(x - a) + abs(r - b) == 0 for a, b in [(p[0], p[1]) for p in so_now.values()]):
        continue
    per[pn] += 1; res_lines.append(f"resource\t{rt_},\t{x},\t{y}")
last = list(re.finditer(r"(?m)^resource\s[^\n]*\n", t))[-1]
t = t[:last.end()] + nl.join(res_lines) + nl + t[last.end():]
wr(os.path.join(OC, "descr_strat.txt"), t)
say(f"descr_strat: {n_rm_s} settlement blocks removed, {n_res_rm} resources removed, {len(dropped_chars)} characters dropped "
    f"({dict(Counter(d['why'].split()[0] for d in dropped_chars))}); {n_xy} xy + {n_res} resources shifted y+{GROW}; "
    f"{len(ALLNEW)} rebel settlements added; {len(res_lines)} DaC resources added")
# --- display names (UTF-16), lookup, mercenaries, music
p = os.path.join(MOD, "data", "text", "imperial_campaign_regions_and_settlement_names.txt"); t, nl = rd(p, "utf-16")
rmkeys = set(REMOVED) | {osett[n] for n in REMOVED}
L2 = [l for l in t.split(nl) if not (re.match(r"^\{([^}]+)\}", l) and re.match(r"^\{([^}]+)\}", l).group(1) in rmkeys)]
while L2 and not L2[-1].strip():
    L2.pop()
for e in ALLNEW:
    L2 += ["{" + e["prov"] + "}" + e["disp"], "{" + e["sett"] + "}" + e["sett_disp"]]
wr(os.path.join(OT, os.path.basename(p)), nl.join(L2) + nl, "utf-16")
p = os.path.join(LC, "descr_regions_and_settlement_name_lookup.txt"); t, nl = rd(p)
L2 = [l for l in t.split(nl) if l.strip() not in rmkeys]
while L2 and not L2[-1].strip():
    L2.pop()
for e in ALLNEW:
    L2 += [e["prov"], e["sett"]]
wr(os.path.join(OC, os.path.basename(p)), nl.join(L2) + nl)
for p, pat, dst in ((os.path.join(LC, "descr_mercenaries.txt"), r"\tregions", OC), (os.path.join(LB, "descr_sounds_music_types.txt"), r"regions", OB)):
    t, nl = rd(p)
    miss = 0
    for e in ALLNEW:
        t, k = re.subn(rf"(?m)^({pat}[^\r\n]*?(?<![\w-]){e['template']}(?![\w-])[^\r\n]*?)([ \t]*)(?=\r?$)", lambda m: m.group(1) + " " + e["prov"] + m.group(2), t, count=1)
        miss += k == 0
    for x in REMOVED:
        t = re.sub(rf"[ \t]+{re.escape(x)}(?=[ \t\r\n])", "", t)
    empty = len(re.findall(rf"(?m)^{pat}[ \t]*$", t))
    wr(os.path.join(dst, os.path.basename(p)), t)
    say(f"{os.path.basename(p)}: new provinces added next to their template ({miss} templates not found), empty regions lines now {empty}")


# ====================================================================== 12. write the layers + aux images
def tga_out(name, a, like):
    hdr = bytearray(L[like][1]); h, w = a.shape[:2]
    hdr[12], hdr[13], hdr[14], hdr[15] = w & 255, w >> 8, h & 255, h >> 8
    b = a if hdr[17] & 0x20 else a[::-1]
    open(os.path.join(OB, name), "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + L[like][2])


# no ground / climate colour the live map does not have (an unknown ground colour crashes M2EX)
g_ok = set(map(tuple, gro0.reshape(-1, 3).tolist())); c_ok = set(map(tuple, cli0.reshape(-1, 3).tolist()))
g_new = set(map(tuple, G.reshape(-1, 3).tolist())) - g_ok; c_new = set(map(tuple, C.reshape(-1, 3).tolist())) - c_ok
assert not g_new, f"new ground colours {g_new}"
assert not c_new, f"new climate colours {c_new}"
tga_out("map_regions.tga", R, "map_regions.tga")
tga_out("map_heights.tga", H, "map_heights.tga")
tga_out("map_ground_types.tga", G, "map_ground_types.tga")
tga_out("map_climates.tga", C, "map_climates.tga")
tga_out("map_features.tga", F, "map_features.tga")
# connectivity: a new province whose passable land is in more pieces than DaC had (new groups: more than one)
# gets the cheapest corridors opened through its own impassable tiles (worldlib.repair_connectivity; rivers get fords)
import worldlib as wl
Wd = wl.World(OB)
pas_now = Wd.tile_land() & ~Wd.imp_tiles() & ~Wd.river_block()
dimp_t = np.zeros((DTH, DTW), bool)
for c_ in IMPG:
    dimp_t |= is_(dgro[1::2, 1::2][:DTH, :DTW], c_)
dpas_t = ~((dhei[1::2, 1::2][:DTH, :DTW, 0] == 0) & (dhei[1::2, 1::2][:DTH, :DTW, 1] == 0)) & ~dimp_t & ~(is_(dfea, (0, 0, 255)) | is_(dfea, (255, 255, 255)))
force = set()
for e in ALLNEW:
    c_ = tuple(e["colour"])
    k_ = ndimage.label(is_(Wd.reg, c_) & pas_now, structure=np.ones((3, 3)))[1]
    if e["group"] == "middle_earth":
        dc_ = [c0 for c0, n0 in dcol.items() if n0 == e["prov"]][0]
        k0 = ndimage.label(is_(dreg, dc_) & dpas_t, structure=np.ones((3, 3)))[1]
        if k_ > k0:
            force.add(c_)
    elif k_ > 1:
        force.add(c_)
Wd.repair_connectivity(force=force, label="new provinces", min_piece=1)
Wd.write()
say(f"connectivity repair for {len(force)} provinces: {Wd.report[-1]}")
R, H, G, C, F = Wd.reg, Wd.hei, Wd.gro, Wd.cli, Wd.fea
fog0, rou0, trr0 = L["map_fog.tga"][0], L["map_roughness.tga"][0], L["map_trade_routes.tga"][0]
FOG = np.zeros((VH, VW, 3), np.uint8); FOG[...] = 255; FOG[:VH0, :VW0] = fog0
ROU = np.zeros((2 * TH, 2 * TW, 3), np.uint8); ROU[:rou0.shape[0], :rou0.shape[1]] = rou0
TRR = np.zeros((TH, TW, 3), np.uint8); TRR[:TH0, :TW0] = trr0
TRR[cen(SRC) != 0] = 0
tga_out("map_fog.tga", FOG, "map_fog.tga"); tga_out("map_roughness.tga", ROU, "map_roughness.tga"); tga_out("map_trade_routes.tga", TRR, "map_trade_routes.tga")
import shutil
for f in ("map_FE.tga", "water_surface.tga", "descr_disasters.txt"):
    shutil.copy2(os.path.join(LB, f), os.path.join(OB, f))
# disasters.tga: same scale, padded (the old image keeps its place; the new parts carry the background value)
dis = np.array(Image.open(os.path.join(LC, "disasters.tga")).convert("RGB"))
dw, dh = round(dis.shape[1] * TW / TW0), round(dis.shape[0] * TH / TH0)
D2 = np.zeros((dh, dw, 3), np.uint8); D2[...] = Counter(map(tuple, dis.reshape(-1, 3).tolist())).most_common(1)[0][0]
D2[:dis.shape[0], :dis.shape[1]] = dis
Image.fromarray(D2).save(os.path.join(OC, "disasters.tga"))
say(f"disasters.tga {dis.shape[1]}x{dis.shape[0]} -> {dw}x{dh}")
# radar / minimap: render_radar.py with the learned palette, sizes scaled like the map
r2 = Image.open(os.path.join(LC, "radar_map2.tga")).size; r1 = Image.open(os.path.join(LC, "radar_map1.tga")).size
s2 = (round(r2[0] * TW / TW0), round(r2[1] * TH / TH0)); s1 = (round(r1[0] * TW / TW0), round(r1[1] * TH / TH0))
if not NO_RADAR:
    import render_radar
    render_radar.render(OB, os.path.join(HERE, "radar_palette.json"), OC, s2, s1, preview=os.path.join(PV, "radar_full.png"))
    say(f"radar rendered: radar_map2 {r2} -> {s2}, radar_map1 {r1} -> {s1}")

# ====================================================================== 13. manifests
json.dump(dict(new=[dict(prov=n, sett=osett[n], res_tiles=[]) for n in REMOVED],
               owners={n: owner0.get(n) for n in REMOVED}, dropped_characters=dropped_chars),
          open(os.path.join(OUT, "me_removed.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for e in ALLNEW:
    x, r = e["tile"]; e["game_xy"] = (x, TH - 1 - r); e["colour"] = list(e["colour"])
json.dump(ALLNEW, open(os.path.join(OUT, "me_provinces.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
src_wt = open(os.path.join(HERE, "gen_watchtowers.py"), encoding="utf-8").read()
src_wt = src_wt.replace('BASE = os.path.join(MOD, "data", "world", "maps", "base")', f'BASE = r"{OB}"')
src_wt = src_wt.replace('CAMP = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign")', f'CAMP = r"{OC}"')
src_wt = src_wt.replace('BACKUP = os.path.join(CAMP, "_backup_watchtowers_2026-11-15")', f'BACKUP = r"{os.path.join(OUT, "_wt_backup")}"')
src_wt = src_wt.replace("BLOCKED = {(479, 458)}", f"BLOCKED = {{(479, {458 + GROW})}}")
assert f'BASE = r"{OB}"' in src_wt and f'CAMP = r"{OC}"' in src_wt
_argv = sys.argv; sys.argv = ["gen_watchtowers.py", "--apply"]
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    exec(compile(src_wt, "gen_watchtowers.py", "exec"), {"__name__": "__main__", "__file__": os.path.join(HERE, "gen_watchtowers.py")})
sys.argv = _argv
for l_ in buf.getvalue().splitlines():
    say("watchtowers (staged): " + l_)
open(os.path.join(OUT, "build_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")

# ====================================================================== 14. previews of the staged world
PREV = {"whole_map": (None, 0.33), "middle_earth": ((700, 950, 1850, 1975), 0.7),
        "join_lindon_bridges": ((640, 1040, 900, 1260), 3), "join_africa_north": ((760, 940, 1800, 1200), 1),
        "join_north_blend": ((1200, 1000, 1800, 1160), 2), "east_strip_ice_wall": ((3120, 0, 3457, 1975), 0.7),
        "east_bengal_tibet": ((3150, 950, 3457, 1450), 1.5), "brazil_underlay": ((1680, 1080, 2120, 1840), 1),
        "hell_tip": ((1040, 1740, 1440, 1975), 2), "south_ice_wall": ((620, 1760, 2360, 1975), 0.8)}
for nm_, (cr, sc) in PREV.items():
    preview_terrain(H, G, C, R, os.path.join(PV, nm_ + ".png"), crop=cr, scale=sc)
say("previews: " + ", ".join(PREV))
open(os.path.join(OUT, "build_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
np.save(os.path.join(OUT, "_src_final.npy"), SRC)
