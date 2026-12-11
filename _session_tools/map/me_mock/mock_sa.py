"""Mock-up only: Middle-earth (unrotated) replaces the South America landmass under Africa.
- eastern real-elevation strip kept only to ~92E (Tripura)
- map grown GROW tile rows south so Middle-earth fits below North Africa at full size
- South America provinces -> sea; Middle-earth land on top; its open sea = sea; Forodwaith transparent (shows our map)
usage: mock_sa.py [DX DY GROW]"""
import numpy as np, os, re, sys
from PIL import Image, ImageDraw
from scipy import ndimage

S = os.path.dirname(os.path.abspath(__file__))
MODS = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods"
SB = os.path.join(MODS, r"SS6.3\data\world\maps\base"); DB = os.path.join(MODS, r"Divide_and_Conquer_EUR\data\world\maps\base")
ss = np.array(Image.open(os.path.join(SB, "map_ground_types.tga")).convert("RGB"))
ssr = np.array(Image.open(os.path.join(SB, "map_regions.tga")).convert("RGB"))
gt = np.array(Image.open(os.path.join(DB, "map_ground_types.tga")).convert("RGB"))
rg = np.array(Image.open(os.path.join(DB, "map_regions.tga")).convert("RGB"))

def region_cols(path):
    cur, out = None, {}
    for l in open(path, encoding="latin-1").read().splitlines():
        if l and not l[0].isspace() and not l.startswith(";"): cur = l.strip()
        elif re.fullmatch(r"\s*\d+ \d+ \d+\s*", l): out[tuple(map(int, l.split()))] = cur
    return out
scols = region_cols(os.path.join(SB, "descr_regions.txt"))
owner0 = {}; _f = None
for _l in open(os.path.join(MODS, r"SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt"), encoding="latin-1").read().splitlines():
    _m = re.match(r"^faction\s+(\w+)", _l)
    if _m: _f = _m.group(1)
    _m = re.match(r"^\s*region\s+(\S+)", _l)
    if _m and _f and _m.group(1) not in owner0: owner0[_m.group(1)] = _f
# South America provinces: settlement at row >= 560, x 381..1100 (tile coords)
H0, W0 = ssr.shape[:2]
blk = np.all(ssr == 0, axis=2); pos = {}
for y, x in zip(*np.nonzero(blk)):
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        c = tuple(int(v) for v in ssr[min(H0 - 1, max(0, y + dy)), min(W0 - 1, max(0, x + dx))])
        if c in scols: pos[scols[c]] = (x, y); break
ISLANDS = r"(Camaguey|Cubanacan|Nassau|Santiago_de_Cuba|Havana|Cap_Haitien|Port_au_Prince|San_Juan|Xaragua|Maguana)_Province"
sa_names = {n for n, (x, y) in pos.items() if y >= 540 and 381 <= x <= 1100 and not re.match(ISLANDS, n) and owner0.get(n) != "harad" and not (owner0.get(n) == "undead" and x >= 900)}
sa_cols = [c for c, n in scols.items() if n in sa_names]
sa_t = np.zeros((H0, W0), bool)
key = ssr[..., 0].astype(np.int64) * 65536 + ssr[..., 1].astype(np.int64) * 256 + ssr[..., 2]
sa_t[np.isin(key, [c[0] * 65536 + c[1] * 256 + c[2] for c in sa_cols])] = True
sa_t = ndimage.binary_closing(sa_t, iterations=2)
# pixel-level zone: everything south of row 540 between x 381 and 1100, except kept provinces
keep_names = {n for n in pos if re.match(ISLANDS, n) or owner0.get(n) in ("harad", "imperium") or (owner0.get(n) == "undead" and (pos[n][0] >= 900 or pos[n][1] < 540))}
keep_px = np.isin(key, [c[0] * 65536 + c[1] * 256 + c[2] for c, n in scols.items() if n in keep_names])
zone = np.zeros((H0, W0), bool); zone[540:, 381:1101] = True
sa_t |= zone & ~keep_px

foro = [c for c, n in region_cols(os.path.join(DB, "descr_regions.txt")).items() if n == "Forodwaith_Province"][0]
sea = np.all(rg == (41, 140, 233), axis=2)
lab, _ = ndimage.label(sea); edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
open_sea = np.isin(lab, list(edge)); forod = np.all(rg == foro, axis=2)

DX, DY, GROW = (int(a) for a in sys.argv[1:4]) if len(sys.argv) > 3 else (485, 500, 100)
XE = 1728                                         # east edge ~92E (Tripura)
H = max(H0 + GROW, DY + rg.shape[0])
VH, VW = 2 * H + 1, 2 * XE + 1
SEA_C = np.array((64, 0, 0), np.uint8)
canvas = np.zeros((VH, VW, 3), np.uint8); canvas[:] = SEA_C
canvas[:ss.shape[0], :min(VW, ss.shape[1])] = ss[:, :min(VW, ss.shape[1])]
# east strip 1624..1727 from real elevation
d = np.load(os.path.join(S, "dem", "etopo_66_150.npz")); lats, lons, Z = d["lats"], d["lons"], d["Z"]
X0 = 1624
vx = np.arange(2 * X0, VW); vy = np.arange(ss.shape[0])
lon = 0.1013 * (vx / 2) - 82.954; lat = 65.705 - 0.0670 * (vy / 2)
li = np.clip(np.round((lat - lats[0]) / 0.1).astype(int), 0, len(lats) - 1)
lo = np.clip(np.round((lon - lons[0]) / 0.1).astype(int), 0, len(lons) - 1)
E = Z[li[:, None], lo[None, :]]
col = np.zeros(E.shape + (3,), np.uint8)
col[:] = (96, 160, 64); col[E > 300] = (128, 128, 64); col[E > 1200] = (98, 65, 65); col[E > 3000] = (196, 128, 128)
col[E <= 0] = (128, 0, 0); col[E < -200] = (64, 0, 0)
canvas[:ss.shape[0], 2 * X0:] = col
# east ice-mountain wall: impassable core + high-mountain fringe, ragged, along the whole east edge (land only)
rng = np.random.default_rng(7)
nrow = ss.shape[0]
noise = ndimage.gaussian_filter1d(rng.normal(0, 1, nrow), 18); noise = noise / (np.abs(noise).max() + 1e-9)
noise2 = ndimage.gaussian_filter1d(rng.normal(0, 1, nrow), 5); noise2 = noise2 / (np.abs(noise2).max() + 1e-9)
width = 2 * (34 + 10 * noise + 3 * noise2)                  # vertex px (tiles*2)
# bend into the Himalaya: widen around the rim rows (~tile row 540-575 at the edge)
vr = np.arange(nrow)
width += 2 * 38 * np.exp(-((vr / 2 - 548) / 34.0) ** 2)
core_w = width * 0.65
xs_ = np.arange(VW)[None, :]
edge = VW - 1
d_edge = edge - xs_
land_here = ~(np.all(canvas[:nrow] == SEA_C, axis=2) | np.all(canvas[:nrow] == (128, 0, 0), axis=2))
fringe = (d_edge < width[:, None]) & land_here
core = (d_edge < core_w[:, None]) & land_here
canvas[:nrow][fringe] = (196, 128, 128)
canvas[:nrow][core] = (64, 64, 64)
# remove South America -> sea; old bottom desert band -> sea too (rows below old map handled by SEA fill)
sa_v = np.kron(sa_t, np.ones((2, 2), bool))[:ss.shape[0], :VW]
canvas[:sa_v.shape[0], :sa_v.shape[1]][sa_v] = SEA_C
orig_land_v = ~(np.all(canvas == SEA_C, axis=2) | np.all(canvas == (128, 0, 0), axis=2))   # kept original land, before Brazil
# Brazil underlay: real elevation fills SEA only (never overrides kept land), east of Middle-earth
BR = np.load(os.path.join(S, "dem", "etopo_brazil.npz")); blats, blons, BZ = BR["lats"], BR["lons"], BR["Z"]
NATAL_X, LAT3_ROW, TPD = 1020, 585, 14.8          # Natal bulge x, row of lat -3, tiles per degree
bvy = np.arange(2 * 560, VH); bvx = np.arange(2 * 450, min(VW, 2 * 1150))
blat = -3 - (bvy / 2 - LAT3_ROW) / TPD; blon = -35.2 + (bvx / 2 - NATAL_X) / TPD
bi = np.round((blat - blats[0]) / 0.1).astype(int); bj = np.round((blon - blons[0]) / 0.1).astype(int)
okr = (bi >= 0) & (bi < len(blats)); okc = (bj >= 0) & (bj < len(blons))
BE = np.full((len(bvy), len(bvx)), -1000.0)
BE[np.ix_(okr, okc)] = BZ[np.ix_(bi[okr], bj[okc])]
bcol = np.zeros(BE.shape + (3,), np.uint8)
bcol[:] = (96, 160, 64); bcol[BE > 300] = (128, 128, 64); bcol[BE > 1000] = (98, 65, 65)
bcol[BE <= 0] = (128, 0, 0); bcol[BE < -200] = (64, 0, 0)
reg = canvas[2 * 560:VH, 2 * 450:min(VW, 2 * 1150)]
is_sea = np.all(reg == SEA_C, axis=2) | np.all(reg == (128, 0, 0), axis=2)
reg[is_sea] = bcol[is_sea]
# southern rim: tilt the Brazil terrain down going south; where it drops below sea level it becomes sea (natural coast)
RIM0 = 330                                             # DaC tile row where the tilt starts
fv = np.kron(forod, np.ones((2, 2), bool)); fv = np.pad(fv, ((0, gt.shape[0] - fv.shape[0]), (0, gt.shape[1] - fv.shape[1])), mode="edge")
near_rim = np.kron(open_sea & (ndimage.distance_transform_edt(~forod) <= 14), np.ones((2, 2), bool))
near_rim = np.pad(near_rim, ((0, gt.shape[0] - near_rim.shape[0]), (0, gt.shape[1] - near_rim.shape[1])), mode="edge")
near_rim &= (np.arange(gt.shape[0])[:, None] >= 2 * 420)
cand = (fv | near_rim) & (np.arange(gt.shape[0])[:, None] >= 2 * RIM0)
dvy, dvx = np.nonzero(cand)
cy_, cx_ = dvy + 2 * DY, dvx + 2 * DX
inb = (cy_ >= 2 * 560) & (cy_ < VH) & (cx_ >= 2 * 450) & (cx_ < 2 * 450 + BE.shape[1])
elev = np.full(len(dvy), -1.0)
elev[inb] = BE[cy_[inb] - 2 * 560, cx_[inb] - 2 * 450]
nz = ndimage.gaussian_filter(np.random.default_rng(11).normal(0, 1, gt.shape[:2]), 9); nz /= np.abs(nz).max()
me_land_v = np.kron(~forod & ~open_sea, np.ones((2, 2), bool)); me_land_v = np.pad(me_land_v, ((0, gt.shape[0] - me_land_v.shape[0]), (0, gt.shape[1] - me_land_v.shape[1])), mode="edge")
dist_t = ndimage.distance_transform_edt(~me_land_v) / 2.0          # tiles from Middle-earth land
ramp = 45.0 * (dist_t[dvy, dvx] - 12) + 220.0 * nz[dvy, dvx] + 90.0 * np.clip(dvy / 2 - 455, 0, None)
rim_sea = (elev - ramp) <= 0
gt[dvy[rim_sea], dvx[rim_sea]] = SEA_C
keep_v_extra = np.zeros(gt.shape[:2], bool); keep_v_extra[dvy[rim_sea], dvx[rim_sea]] = True
show_under = np.zeros(gt.shape[:2], bool); show_under[dvy[~rim_sea], dvx[~rim_sea]] = True   # Brazil land shows here
# paste Middle-earth: land + open sea opaque, Forodwaith transparent
keep_t = ~forod
gt = gt.copy()
keep_v = np.kron(keep_t, np.ones((2, 2), bool))
keep_v = np.pad(keep_v, ((0, gt.shape[0] - keep_v.shape[0]), (0, gt.shape[1] - keep_v.shape[1])), mode="edge")
y0, x0 = 2 * DY, 2 * DX
hh = min(gt.shape[0], VH - y0); ww = min(gt.shape[1], VW - x0)
sub = canvas[y0:y0 + hh, x0:x0 + ww]; m = ((keep_v | keep_v_extra) & ~show_under)[:hh, :ww].copy()
osea_v = np.kron(open_sea, np.ones((2, 2), bool)); osea_v = np.pad(osea_v, ((0, gt.shape[0] - osea_v.shape[0]), (0, gt.shape[1] - osea_v.shape[1])), mode="edge")[:hh, :ww]
under_land = orig_land_v[y0:y0 + hh, x0:x0 + ww]
m &= ~(osea_v & under_land)
sub[m] = gt[:hh, :ww][m]

# what's lost
lost_owner = {}
t = open(os.path.join(MODS, r"SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt"), encoding="latin-1").read()
owner = {}; f = None
for line in t.splitlines():
    mm = re.match(r"^faction\s+(\w+)", line)
    if mm: f = mm.group(1)
    mm = re.match(r"^\s*region\s+(\S+)", line)
    if mm and f and mm.group(1) not in owner: owner[mm.group(1)] = f
cover_t = np.zeros((H0, W0), bool)
ty1, tx1 = min(H0, DY + rg.shape[0]), min(W0, DX + rg.shape[1])
if ty1 > DY: cover_t[DY:ty1, DX:tx1] = keep_t[:ty1 - DY, :tx1 - DX]
lost = set(sa_names)
for n, (x, y) in pos.items():
    if cover_t[y, x] and not (open_sea[y - DY, x - DX] if 0 <= y - DY < rg.shape[0] and 0 <= x - DX < rg.shape[1] else False): lost.add(n)
from collections import Counter
print("map tiles", XE, "x", H, "(grew %d rows south)" % (H - H0))
print("provinces removed:", len(lost), dict(Counter(owner.get(n, "?") for n in lost)))
nonsa = sorted(n.replace("_Province", "") for n in lost if n not in sa_names)
print("non-South-America provinces covered:", nonsa)

out = Image.fromarray(canvas); dr = ImageDraw.Draw(out)
dr.rectangle([x0, y0, x0 + gt.shape[1], y0 + gt.shape[0]], outline=(255, 0, 0), width=2)
dr.line([(0, 2 * H0), (VW, 2 * H0)], fill=(255, 255, 0), width=1)
for name, (rx, ry) in {"Mithlond": (75, 106), "Imladris": (246, 102), "Osgiliath": (328, 267), "Umbar": (265, 405), "Carn Dum": (207, 33), "Erebor/Iron Hills": (330, 55)}.items():
    cx, cy = x0 + 2 * rx, y0 + 2 * ry
    dr.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], outline=(255, 255, 255), width=3); dr.text((cx + 10, cy - 8), name, fill=(255, 255, 255))
for n in ("Cairo", "Tripoli", "Marrakesh", "Aden", "Delhi", "Havana"):
    k = n + "_Province"
    if k in pos:
        cx, cy = 2 * pos[k][0], 2 * pos[k][1]
        dr.rectangle([cx - 6, cy - 6, cx + 6, cy + 6], outline=(0, 220, 255), width=3); dr.text((cx + 10, cy - 8), n, fill=(0, 220, 255))
for n_, (lo_, la_) in {"Natal(BR)": (-35.2, -5.8), "Salvador": (-38.5, -13.0), "Rio": (-43.2, -22.9)}.items():
    cx, cy = 2 * (NATAL_X + (lo_ + 35.2) * TPD), 2 * (LAT3_ROW + (-3 - la_) * TPD)
    dr.rectangle([cx - 6, cy - 6, cx + 6, cy + 6], outline=(255, 160, 0), width=3); dr.text((cx + 10, cy - 8), n_, fill=(255, 160, 0))
out.save(os.path.join(S, "map_sa_full.png"))
out.resize((VW // 2, VH // 2)).save(os.path.join(S, "map_sa_half.png"))
out.crop((max(0, x0 - 500), max(0, y0 - 400), min(VW, x0 + gt.shape[1] + 500), VH)).save(os.path.join(S, "map_sa_crop.png"))
