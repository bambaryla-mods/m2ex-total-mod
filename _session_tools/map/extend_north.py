"""Extend the SS6.3 campaign map NORTH by N tile rows (2026-11-13). Game coordinates count y from the SOUTH edge,
so nothing in descr_strat / campaign_script / descr_events changes; only the map images grow at the top.
usage: python extend_north.py <base_dir> <out_dir> [--rows 86]
Writes every enlarged layer + descr_terrain.txt into <out_dir> (never into the mod).

New strip design (west -> east):
- the Norwegian Sea continues west of a coast drifting north-east, with fjord notches
- the Scandinavian massif (x <= ~470): high mountains (impassable), snow-mountain climate; the two river valleys
  (Hamar x=320, Elverum x=346) continue north as winding permafrost valleys with their rivers extended
- east of the massif: an impassable dense conifer belt along the top edge with 4 narrow paths through it, and
  permafrost tundra between the belt and the old map; the Urals ridge at the east edge continues
- the lake at x~596-623 gets a rounded northern end
- regions: existing ones reach only 3-8 tiles into the strip, everything else is Wasteland (1,1,1)
Climate (255,242,0) = the formerly unused "unused2" slot, redefined as permafrost in descr_climates /
descr_aerial_map_ground_types (done separately).
"""
import sys, os
import numpy as np
from scipy import ndimage

BASE, OUT = sys.argv[1], sys.argv[2]
N = int(sys.argv[sys.argv.index("--rows") + 1]) if "--rows" in sys.argv else 86
NV = 2 * N
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(65)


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


L = {f: tga_read(os.path.join(BASE, f)) for f in ("map_regions.tga", "map_heights.tga", "map_ground_types.tga",
                                                  "map_climates.tga", "map_features.tga", "map_fog.tga",
                                                  "map_roughness.tga", "map_trade_routes.tga")}
reg = L["map_regions.tga"][0]; hei = L["map_heights.tga"][0]; gro = L["map_ground_types.tga"][0]
cli = L["map_climates.tga"][0]; fea = L["map_features.tga"][0]
TH, TW = reg.shape[:2]; VH, VW = hei.shape[:2]
SEA_R, WASTE = (41, 140, 233), (1, 1, 1)
SEA_SH, SEA_DEEP, SEA_CLI = (196, 0, 0), (64, 0, 0), (0, 0, 249)
WILD, SPARSE, DENSE, HILLS, LOWF = (0, 0, 0), (0, 128, 128), (0, 64, 0), (128, 128, 64), (101, 124, 0)
MNT_HI, MNT_LO = (196, 128, 128), (98, 65, 65)
CONIF, ALPINE, SNOWMT, PERMA, HIGHLAND = (247, 148, 29), (57, 181, 74), (237, 20, 91), (255, 242, 0), (141, 198, 63)


def n2(shape, sigma):
    a = ndimage.gaussian_filter(rng.random(shape), sigma)
    return (a - a.min()) / np.ptp(a)


def n1(n, sigma):
    a = ndimage.gaussian_filter1d(rng.random(n), sigma)
    return (a - a.min()) / np.ptp(a)


# ---------------------------------------------------------------- vertex-level strip (NV rows, row NV-1 touches old row 0)
vy, vx = np.mgrid[0:NV, 0:VW]
uv = NV - vy                                   # 1 .. NV : distance (vertices) from the old map's top edge
old_sea0 = (hei[0, :, 0] == 0) & (hei[0, :, 1] == 0)
old_h0 = hei[0, :, 0].astype(float)
# west coast: first land vertex of old row 0 west of Scandinavia, drifting NE, with fjords
coast0 = int(np.argmax(~old_sea0[300:]) + 300)
fj = n1(NV, 1.2) * 16 + n1(NV, 4) * 18 + n1(NV, 12) * 20
coast = coast0 + 0.45 * np.arange(1, NV + 1) + fj - 12          # indexed by uv-1
land = vx >= coast[uv - 1]
# the lake: old row-0 water east of x~560 tiles -> rounded northern end
lake_cols = np.where(old_sea0 & (np.arange(VW) > 2 * 560) & (np.arange(VW) < 2 * 660))[0]
lake = np.zeros((NV, VW), bool)
if len(lake_cols):
    c0, w0 = (lake_cols.min() + lake_cols.max()) / 2, (lake_cols.max() - lake_cols.min()) / 2 + 1
    llen = 22
    wl = w0 * np.sqrt(np.clip(1 - (uv / llen) ** 2, 0, 1))
    lake = (np.abs(vx - c0) <= wl) & (uv <= llen)
sea = ~land | lake
# zones
edge_x = 2 * 470 + 60 * n1(NV, 10) + 30 * n1(NV, 3) - 40           # ragged eastern edge of the massif, per row
spur = n2((NV, VW), 5) - 0.5                                         # spurs and bays along that edge
mx = np.clip((edge_x[(vy)] - vx) / 70.0 + spur * 0.9, 0, 1)
mx = mx * np.clip((vx - coast[(uv - 1)]) / 6.0, 0, 1)              # drop to the coast
u_c = 2 * 1006 + 14 * np.sin(np.arange(NV) / 21.0) + 10 * n1(NV, 4) - 5
u_w = 14 + 16 * n1(NV, 8)
ural = np.clip(1 - np.abs(vx - u_c[vy]) / u_w[vy], 0, 1) ** 0.7 * np.clip(0.6 + n2((NV, VW), 3), 0, 1)
# valleys along the two rivers
valley = np.zeros((NV, VW))
centres = {}
for x0, length, ph in ((2 * 320 + 1, 150, 0.0), (2 * 346 + 1, 125, 1.7)):
    u = np.arange(1, NV + 1)
    cx = x0 + 16 * np.sin(u / 37.0 + ph) * np.clip(u / 30.0, 0, 1) + 5 * np.sin(u / 11.0 + 2 * ph)
    centres[x0] = cx
    half = 7 + 3 * np.clip(1 - u / 40.0, 0, 1)                       # a bit wider at the mouth
    d = np.abs(vx - cx[uv - 1])
    inside = np.clip((half[uv - 1] + 6 - d) / 6.0, 0, 1) * (uv <= length)
    fade = np.clip((length - uv) / 12.0, 0, 1)
    valley = np.maximum(valley, inside * fade)
mount = np.maximum(mx * (1 - valley), ural) * ~sea
# east forest belt + paths
fdepth = 2 * (15 + 12 * n1(VW, 18))                                  # vertices from the top edge
forest = (vy < fdepth[None, :]) & (mx < 0.2) & (ural < 0.3) & ~sea
paths = np.zeros((NV, VW), bool)
for xt, ph in ((520, 0.3), (660, 2.1), (800, 4.0), (930, 5.2)):
    u = np.arange(NV)
    pc = 2 * xt + 12 * np.sin(u / 23.0 + ph) + 6 * np.sin(u / 9.0 + ph * 2)
    paths |= (np.abs(vx - pc[vy]) <= 1.5) & (vy < fdepth[None, :] + 8)
forest &= ~paths
# ---------------------------------------------------------------- heights
base = 12 + 20 * n2((NV, VW), 6)
ridge = 1 - np.abs(n2((NV, VW), 3) * 2 - 1)
ridge2 = 1 - np.abs(n2((NV, VW), 1.5) * 2 - 1)
hm = 110 + 120 * (0.6 * ridge + 0.4 * ridge2)
hgt = base + 10 * forest
hgt = hgt * (1 - mount) + hm * mount
valley_floor = 18 + 14 * n2((NV, VW), 4)
hgt = np.where(valley > 0, hgt * (1 - valley) + valley_floor * valley, hgt)
dsea = ndimage.distance_transform_edt(~sea)
hgt = np.where(dsea <= 3, np.minimum(hgt, 1 + dsea * 3), hgt)
blend = np.clip(uv / 12.0, 0, 1)                                     # meet the old top row smoothly
hgt = old_h0[None, :] * (1 - blend) + hgt * blend
hgt = np.clip(np.round(hgt), 1, 255).astype(np.uint8)
dland = ndimage.distance_transform_edt(sea)
new_hei = np.zeros((NV, VW, 3), np.uint8)
new_hei[...] = np.stack([hgt, hgt, hgt], -1)
seab = np.clip(255 - dland * 1.5, 170, 255).astype(np.uint8)
new_hei[sea] = np.stack([np.zeros_like(seab), np.zeros_like(seab), seab], -1)[sea]
# ---------------------------------------------------------------- ground + climate
gn = n2((NV, VW), 2.5)
new_g = np.zeros((NV, VW, 3), np.uint8)
new_g[...] = WILD
bleak = ~sea & ~forest & (mount < 0.25)
new_g[bleak & (gn > 0.72)] = SPARSE
new_g[bleak & (gn < 0.15)] = HILLS
new_g[bleak & (gn > 0.45) & (gn < 0.52)] = LOWF
new_g[forest] = DENSE
new_g[~sea & (mount >= 0.25)] = MNT_LO
new_g[~sea & (mount >= 0.55)] = MNT_HI
new_g[sea] = SEA_SH
new_g[sea & (dland > 8)] = SEA_DEEP
pn = n1(VW, 10)
perma_from = 2 * (6 + 8 * pn)                                         # permafrost starts this far north of the seam
new_c = np.zeros((NV, VW, 3), np.uint8)
new_c[...] = CONIF
new_c[(uv > perma_from[None, :]) & ~forest] = PERMA
new_c[~sea & (mount >= 0.25)] = ALPINE
new_c[~sea & (mount >= 0.55)] = SNOWMT
new_c[sea] = SEA_CLI
# ---------------------------------------------------------------- the Russian taiga (user, 2026-11-13)
# East of the massif the whole strip is SOLID dense forest (impassable), joined to the old forest at the seam, with
# frosty meadows, the 4 beastmen paths running the full depth (and cut through old forest until open ground), and
# 3 dead-end paths from the old map into the forest. Own RNG, so the mountains above keep their exact shape.
rng2 = np.random.default_rng(1240)


def n2b(shape, sigma):
    a = ndimage.gaussian_filter(rng2.random(shape), sigma)
    return (a - a.min()) / np.ptp(a)

east = ~sea & (mount < 0.25) & (ural < 0.3) & (vx > 2 * 440)   # (made ragged below, once n2b exists)
TP = np.zeros((N, TW), bool)          # path tiles (tile grid of the strip)
OLD_CARVE = []                         # old-map tiles cut through old forest to reach open ground
old_g_c = lambda y, x: tuple(int(v) for v in gro[2 * y + 1, 2 * x + 1])
BLOCK = {DENSE, MNT_HI, (64, 64, 64)}
tile_sea = tsea_ = sea[2 * np.arange(N) + 1][:, 1::2][:, :TW]


def walk(x0, y_from, y_to, wob, ph):
    """a 4-connected meandering tile path from row y_from to y_to (rows step by +-1), returns the cells"""
    cells, x = [], x0
    step = 1 if y_to >= y_from else -1
    last, ups = 0, 2
    for i, y in enumerate(range(y_from, y_to + step, step)):
        tx = int(round(x0 + wob * np.sin(i / 7.0 + ph) + 0.5 * wob * np.sin(i / 2.7 + 2 * ph)))
        cells.append((y, x))
        d = (tx > x) - (tx < x)
        if d and (d == last or ups >= 2):
            while x != tx:
                x += d; cells.append((y, x))
            last, ups = d, 0
        else:
            ups += 1
    return cells


for xt, ph in ((520, 0.3), (660, 2.1), (800, 4.0), (930, 5.2)):
    cells = walk(xt, 0, N - 1, 6, ph)
    for y, x in cells:
        TP[y, x] = True
    # continue into the old map until an open tile is reached
    x = cells[-1][1]
    for y in range(0, 14):
        if tuple(int(v) for v in reg[y, x]) == SEA_R:
            break
        if old_g_c(y, x) not in BLOCK and y > 0:
            break
        OLD_CARVE.append((y, x))
meadow_t = np.zeros((N, TW), bool)
for xt, ph, length in ((560, 1.1, 22), (735, 3.3, 40), (870, 5.0, 30)):
    cells = walk(xt, N - 1, N - length, 5, ph)
    for y, x in cells:
        TP[y, x] = True
    y, x = cells[-1]
    meadow_t[max(0, y - 3):y + 4, max(0, x - 3):x + 4] = True        # each ends in a clearing
for _ in range(12):                                                    # scattered meadows
    cy, cx = int(rng2.integers(6, N - 10)), int(rng2.integers(480, 1000))
    rr = int(rng2.integers(2, 5))
    yy, xx = np.ogrid[0:N, 0:TW]
    meadow_t |= (yy - cy) ** 2 + (xx - cx) ** 2 <= rr * rr
mv = np.zeros((NV, VW), bool)
pv = np.zeros((NV, VW), bool)
for y, x in zip(*np.where(meadow_t)):
    mv[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
for y, x in zip(*np.where(TP)):
    pv[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
mv = ndimage.binary_dilation(mv, iterations=1) & (n2b((NV, VW), 1.5) > 0.25) | (mv & ndimage.binary_erosion(mv, iterations=2))
# ragged edges (user: "not a straight line"): the western limit wanders, and along the seam the old map's top rows
# continue north (mirrored) for 2..14 tiles before the solid forest starts
_rng_edge = np.random.default_rng(1241)
_e1 = ndimage.gaussian_filter1d(_rng_edge.random(NV), 6); _e1 = (_e1 - _e1.min()) / np.ptp(_e1)
west_lim = 2 * 425 + 40 * _e1                                          # per vertex row
east = ~sea & (mount < 0.25) & (ural < 0.3) & (vx > west_lim[vy]) & (valley <= 0)
_s1 = ndimage.gaussian_filter1d(_rng_edge.random(VW), 14); _s1 = (_s1 - _s1.min()) / np.ptp(_s1)
_s2 = ndimage.gaussian_filter(_rng_edge.random((NV, VW)), 2.5); _s2 = (_s2 - _s2.min()) / np.ptp(_s2)
start = 4 + 20 * _s1[None, :] + 10 * (_s2 - 0.5)                       # vertices above the seam
mirror = east & (uv <= start) & ~pv
mr = np.clip(uv - 1, 0, VH - 1)
mg_old = gro[mr, vx]; mc_old = cli[mr, vx]
_old_sea = (mg_old[..., 1] == 0) & (mg_old[..., 2] == 0) & (mg_old[..., 0] > 0)
new_g[mirror] = np.where(_old_sea[..., None], np.array(WILD, np.uint8), mg_old)[mirror]
new_c[mirror] = np.where(_old_sea[..., None], np.array(CONIF, np.uint8), mc_old)[mirror]
taiga = east & ~mv & ~pv & ~mirror & (uv > 2)
new_g[taiga] = DENSE
new_c[taiga] = CONIF
mg = n2b((NV, VW), 1.2)
mead = east & mv & ~pv
new_g[mead] = WILD
new_g[mead & (mg > 0.6)] = SPARSE
new_g[mead & (mg < 0.25)] = LOWF
new_c[mead] = PERMA
new_g[east & pv] = WILD
new_c[east & pv] = PERMA
for y, x in OLD_CARVE:                                                # cut the paths through the old forest
    for vy_ in range(2 * y, 2 * y + 3):
        for vx_ in range(2 * x, 2 * x + 3):
            if tuple(int(v) for v in gro[vy_, vx_]) in BLOCK:
                gro[vy_, vx_] = WILD
taiga_report = f"taiga: {int(taiga.sum())} forest px, {int(meadow_t.sum())} meadow tiles, {int(TP.sum())} path tiles, {len(OLD_CARVE)} old tiles cut"

# right at the seam keep the old row's ground/climate so the join is invisible
seam = (uv <= 2) & ~pv
new_g[seam] = gro[0][None, :, :].repeat(NV, 0)[seam]
new_c[seam] = cli[0][None, :, :].repeat(NV, 0)[seam]
new_hei[seam & ~sea] = hei[0][None, :, :].repeat(NV, 0)[seam & ~sea]
# lake keeps the old lake's look
if len(lake_cols):
    lh, lg, lc = hei[0, lake_cols[len(lake_cols) // 2]], gro[0, lake_cols[len(lake_cols) // 2]], cli[0, lake_cols[len(lake_cols) // 2]]
    new_hei[lake] = lh; new_g[lake] = lg; new_c[lake] = lc

# ---------------------------------------------------------------- tiles: regions + features
ty = np.arange(N)
tsea = sea[2 * ty + 1][:, 1::2][:, :TW]                               # tile centre vertex
tu = N - ty                                                           # 1..N tiles from the seam
k = 3 + 5 * n1(TW, 8)
new_r = np.zeros((N, TW, 3), np.uint8)
new_r[...] = WASTE
row0 = reg[0].astype(int)
special = lambda c: tuple(c) in (SEA_R, (0, 0, 0), (255, 255, 255), WASTE)
src = np.zeros((TW, 3), int); has = np.zeros(TW, bool)
for x in range(TW):
    for dx in (0, -1, 1, -2, 2, -3, 3):
        xx = x + dx
        if 0 <= xx < TW and not special(row0[xx]):
            src[x] = row0[xx]; has[x] = True; break
for x in range(TW):
    if has[x]:
        m = tu <= k[x]
        new_r[m, x] = src[x]
new_r[tsea] = SEA_R
new_f = np.zeros((N, TW, 3), np.uint8)
# rivers: extend the two valley rivers north along the valley centres
RIV, SRC = (0, 0, 255), (255, 255, 255)
fe = fea.copy()
river_report = []
for x0v, length in ((2 * 320 + 1, 150), (2 * 346 + 1, 125)):
    xt = x0v // 2
    col_ = [y for y in range(0, 6) if fe[y, xt - 2:xt + 3].any()]
    if not col_:
        river_report.append(f"river near x {xt}: none at the top - skipped"); continue
    top = col_[0]
    xs = [x for x in range(xt - 2, xt + 3) if fe[top, x].any()]
    sx = xs[0]
    fe[top, sx] = RIV                                                 # old source becomes river
    # connect old top pixel up through old rows to row 0 if needed
    for y in range(top - 1, -1, -1):
        fe[y, sx] = RIV
    cx = centres[x0v]
    end = max(4, (length - 20) // 2)                                  # tiles into the strip
    prev_x = sx
    pts = []
    last_dir, ups = 0, 2
    for u in range(1, end + 1):
        t_row = N - u
        tx = int(round(cx[min(2 * u, NV) - 1] / 2.0 - 0.5))
        pts.append((t_row, prev_x))            # straight up from the tile below (orthogonal link)
        d = (tx > prev_x) - (tx < prev_x)
        if d and (d == last_dir or ups >= 2):  # never step back the way the row below went: no 2x2 blocks
            while prev_x != tx:                # then sideways along this row
                prev_x += d
                pts.append((t_row, prev_x))
            last_dir, ups = d, 0
        else:
            ups += 1
    for (yy, xx) in pts:
        if 0 <= yy < N:
            new_f[yy, xx] = RIV
    yy, xx = pts[-1]
    new_f[yy, xx] = SRC
    river_report.append(f"river x {xt}: extended {end} tiles north, source at tile ({xx}, {yy})")
# a river must be one pixel wide: no 2x2 blocks, no branching
_rv = np.concatenate([new_f, fe], 0).any(-1)
assert not (_rv[:-1, :-1] & _rv[1:, :-1] & _rv[:-1, 1:] & _rv[1:, 1:]).any(), "2x2 river block"
_nb = sum(np.roll(np.roll(_rv, a, 0), b, 1) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
assert not (_rv & (_nb > 2))[:N + 4].any(), "river branches in the new strip"
# river tiles must be land and the valley floor: force those vertices to valley floor heights
for (yy, xx) in zip(*np.where(new_f.any(-1))):
    for vy_ in range(2 * yy, 2 * yy + 3):
        for vx_ in range(2 * xx, 2 * xx + 3):
            if vy_ < NV and not sea[vy_, vx_]:
                new_hei[vy_, vx_] = (24, 24, 24); new_g[vy_, vx_] = WILD

# ---------------------------------------------------------------- assemble + write
def cat(new, old):
    return np.concatenate([new, old], 0)


fog, fh, ft = L["map_fog.tga"]
rou, rh, rt = L["map_roughness.tga"]
tr, trh, trt = L["map_trade_routes.tga"]
out = {
    "map_regions.tga": cat(new_r, reg),
    "map_heights.tga": cat(new_hei, hei),
    "map_ground_types.tga": cat(new_g, gro),
    "map_climates.tga": cat(new_c, cli),
    "map_features.tga": cat(new_f, fe),
    "map_fog.tga": cat(np.repeat(fog[0:1], NV, 0), fog),
    "map_roughness.tga": cat(np.repeat(rou[0:1], NV, 0), rou),
    "map_trade_routes.tga": cat(np.zeros((N, TW, 3), np.uint8), tr),
}
for f, a in out.items():
    tga_write(os.path.join(OUT, f), a, L[f][1], L[f][2])
t = open(os.path.join(BASE, "descr_terrain.txt"), "rb").read()
t = t.replace(b"height  %d" % TH, b"height  %d" % (TH + N), 1).replace(b"max  56.000", b"max  61.000", 1)
open(os.path.join(OUT, "descr_terrain.txt"), "wb").write(t)
print(f"regions {TW}x{TH} -> {TW}x{TH + N}; vertices {VW}x{VH} -> {VW}x{VH + NV}")
print(f"strip: sea {int(sea.sum())} px, mountains {int((mount >= 0.55).sum())} px, forest {int(forest.sum())} px, paths {int(paths.sum())} px, lake {int(lake.sum())} px")
print(f"strip tiles: wasteland {int((new_r == 1).all(-1).sum())}, region {int(((new_r != 1).any(-1) & ~tsea).sum())}, sea {int(tsea.sum())}")
print(taiga_report)
print("\n".join(river_report))

