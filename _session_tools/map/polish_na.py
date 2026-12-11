"""North America polish (2026-11-13): the Rockies as a proper mountain chain with passes; the Great Lakes reshaped
(less stretched, irregular shores). Works in place on the 1674x887 map.
usage: python polish_na.py <base_dir> [--dry]
NA projection (extend_americas.py v2): lat = 19 + (396 + dxb(row) - x)/7.4, row = 530 - Gu(km east of 96.1W).
"""
import sys
import numpy as np
from scipy import ndimage
from scipy.special import erf
from PIL import Image, ImageDraw
import worldlib as wl
from worldlib import *

BASE = sys.argv[1]; DRY = "--dry" in sys.argv
W = wl.World(BASE, seed=1803)
reg, hei, gro, cli = W.reg, W.hei, W.gro, W.cli
VH, VW, TH, TW = W.VH, W.VW, W.TH, W.TW
xt, rt = W.VX / 2.0, W.VY / 2.0
A_, C_, W_ = 2.43, 780.0, 900.0


def Gu(u):
    return (u + A_ * W_ * np.sqrt(np.pi) / 2 * (erf((u - C_) / W_) + erf(C_ / W_))) / 15.0


def dxb(r):
    return 54.0 * np.exp(-((r - 222.0) / 80.0) ** 2) + 45.0 * np.exp(-((r - 565.0) / 60.0) ** 2)


def fwd(lon, lat):
    row = 530 - Gu((lon + 96.1) * 111.2 * np.cos(np.radians(lat)))
    return 396 + dxb(row) - 7.4 * (lat - 19), row


sea = W.vsea()
NAV = (xt < 432) & (rt > 90) & (rt < 760) & ~sea
prot = W.protect(sett_r=2, port_r=2, res_r=1)
prot_v = W.tiles_to_v(prot)

# ================================================================ 1. the Rockies
# (lon, lat, half-width in km) along the main chain, north to south, then the Sierra Madre Occidental
CHAIN = [(-133.5, 65.0, 110), (-130.0, 62.6, 140), (-126.5, 59.8, 130), (-123.5, 56.8, 120), (-120.5, 54.0, 120),
         (-117.8, 51.9, 130), (-115.2, 50.0, 140), (-113.3, 47.8, 170), (-111.6, 46.0, 210), (-110.2, 44.3, 240),
         (-108.6, 42.6, 230), (-106.8, 40.8, 220), (-105.9, 39.0, 210), (-105.7, 37.0, 170), (-105.7, 35.4, 110)]
SMO = [(-109.6, 31.2, 120), (-108.2, 28.8, 150), (-106.8, 26.4, 160), (-105.4, 24.0, 150), (-104.2, 21.9, 120)]
COAST = [(-131.5, 57.5, 80), (-128.0, 53.5, 90), (-124.6, 50.4, 90), (-121.6, 48.6, 80), (-121.8, 46.0, 70),
         (-122.0, 43.4, 70), (-121.7, 41.0, 70), (-120.4, 38.7, 80), (-118.6, 36.4, 80)]
PASSES = [(-125.0, 58.6), (-118.6, 52.9), (-114.7, 49.6), (-112.2, 46.6), (-108.9, 42.3), (-106.0, 38.2),
          (-107.6, 27.6), (-105.0, 23.6), (-121.4, 47.3), (-120.0, 39.2)]


def raster(chains):
    """vertex image of the chain lines carrying their half-width (in vertices; 1 tile = 15 km = 2 vertices)"""
    line = np.zeros((VH, VW), bool); hw = np.zeros((VH, VW))
    for ch in chains:
        pts = []
        for (lo0, la0, w0), (lo1, la1, w1) in zip(ch[:-1], ch[1:]):
            for t in np.linspace(0, 1, 40, endpoint=False):
                pts.append((lo0 + (lo1 - lo0) * t, la0 + (la1 - la0) * t, w0 + (w1 - w0) * t))
        pts.append(ch[-1])
        for lo, la, w in pts:
            x, r = fwd(lo, la)
            vy, vx = int(round(2 * r)), int(round(2 * x))
            if 0 <= vy < VH and 0 <= vx < VW:
                line[vy, vx] = True; hw[vy, vx] = w / 7.5
        im = Image.fromarray(line.astype(np.uint8) * 255); dr = ImageDraw.Draw(im)
        xy = [tuple(int(round(2 * v)) for v in fwd(lo, la)) for lo, la, _ in pts]
        dr.line(xy, fill=255, width=1)
        newl = np.array(im) > 0
        # carry the half-width to the drawn pixels from the nearest sample
        _, (iy, ix) = ndimage.distance_transform_edt(~(hw > 0), return_indices=True)
        hw = np.where(newl & (hw == 0), hw[iy, ix], hw)
        line |= newl
    # domain warp: wandering, not geometric
    wy = 7 * W.nz(18) + 2.5 * W.nz(6); wx = 7 * W.nz(18) + 2.5 * W.nz(6)
    d, (iy, ix) = ndimage.distance_transform_edt(~line, return_indices=True)
    coords = [np.clip(W.VY + wy, 0, VH - 1), np.clip(W.VX + wx, 0, VW - 1)]
    d = ndimage.map_coordinates(d, coords, order=1)
    hwv = ndimage.map_coordinates(hw[iy, ix], coords, order=0)
    return d, np.maximum(hwv, 1)


d_main, hw_main = raster([CHAIN, SMO])
hw_main = hw_main * 1.2
d_coast, hw_coast = raster([COAST])
r_main = np.clip(1 - d_main / (hw_main * (1 + 0.25 * W.nz(10))), 0, 1)
r_coast = np.clip(1 - d_coast / (hw_coast * (1 + 0.3 * W.nz(8))), 0, 1) * 0.85
R = np.maximum(r_main, r_coast) * NAV
def anis(sr, sx):
    a = ndimage.gaussian_filter(W.rng.standard_normal((VH, VW)), (sr, sx)); return a / a.std()


# ridges run along the chain (roughly along x on this rotated map): anisotropic noise, folded into crest lines
rid = 1 - np.abs(anis(3.0, 14.0) + 0.35 * W.nz(6)); rid = np.clip(rid / max(rid.max(), 1e-6), 0, 1)
rid2 = 1 - np.abs(anis(1.6, 5.0))
M = R ** 0.6 * (0.72 + 0.28 * rid) + 0.08 * rid2 * R

# passes: a meandering valley across the range at each pass
for lo, la in PASSES:
    px, pr = fwd(lo, la)
    if not (0 <= pr < TH and 0 <= px < TW):
        continue
    # the chain runs roughly along the x axis here (north = west); the valley crosses it in the row direction
    cy, cx = 2 * pr, 2 * px
    hw_here = float(np.max(hw_main[int(cy) - 2:int(cy) + 3, int(cx) - 2:int(cx) + 3])) if r_main[int(cy), int(cx)] > 0 else 30.0
    L_ = int(hw_here * 1.5 + 12)
    # the valley follows the lowest ground across the range: least-cost path through M (+ noise) in a local window
    y0, y1 = max(0, int(cy) - L_), min(VH, int(cy) + L_ + 1); x0, x1 = max(0, int(cx) - 40), min(VW, int(cx) + 41)
    cst = np.exp(5 * M[y0:y1, x0:x1]) * np.exp(0.5 * W.nz(3, (y1 - y0, x1 - x0)))
    import heapq
    st = (0, int(cx) - x0); dist = {st: 0.0}; prev = {}; pq = [(0.0, *st)]; end = None
    while pq:
        d, y, x = heapq.heappop(pq)
        if d > dist.get((y, x), 1e18):
            continue
        if y == y1 - y0 - 1:
            end = (y, x); break
        for a_, b_ in ((1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 0)):
            q = (y + a_, x + b_)
            if 0 <= q[0] < y1 - y0 and 0 <= q[1] < x1 - x0:
                nd = d + cst[q] * (1.414 if a_ and b_ else 1.0)
                if nd < dist.get(q, 1e18):
                    dist[q] = nd; prev[q] = (y, x); heapq.heappush(pq, (nd, *q))
    pv = np.zeros((VH, VW), bool); q = end
    while q is not None:
        pv[q[0] + y0, q[1] + x0] = True; q = prev.get(q)
    dv = ndimage.distance_transform_edt(~pv)
    wv = 3.0 + 1.5 * W.n01(4)
    M = np.where(dv < 10, np.minimum(M, 0.38 + np.clip((dv - wv) / 6.0, 0, 1) * 0.5), M)
    W.report.append(f"pass at {lo},{la} -> tile ({px:.0f},{pr:.0f})")

# settlements, ports, resources keep open ground around them
pts_t = W.protect(sett_r=0, port_r=0, res_r=0)                       # the tiles themselves (centres)
pv_ = np.zeros((VH, VW), bool); pv_[1::2, 1::2][:TH, :TW] = pts_t
dprot = ndimage.distance_transform_edt(~pv_) * (1 + 0.25 * W.nz(3))
M = np.where(dprot < 12, np.minimum(M, 0.22 + np.clip(dprot - 4, 0, None) * 0.05), M)

hv = hei[..., 0].astype(float)
up = 175 * np.clip(M, 0, 1) ** 1.4 * (0.7 + 0.3 * rid2)
newh = np.where(NAV, np.clip(hv + up, 1, 245), hv)
hi_ = NAV & (M > 0.76); lo_ = NAV & (M > 0.5) & ~hi_
hills = NAV & (M > 0.28) & (M <= 0.5)
forest = is_(gro, DENSE) | is_(gro, SPARSE)
gro[hills & ~forest] = HILLS; cli[hills & ~forest] = HIGHL
gro[hills & forest] = SPARSE; cli[hills & forest & (M > 0.45)] = CONIF
cli[hills & (M > 0.44)] = ALPINE
gro[lo_] = MNT_LO; cli[lo_] = ALPINE
gro[hi_] = MNT_HI; cli[hi_] = np.where((newh[hi_] > 170)[:, None], np.array(SNOWMT, np.uint8), np.array(ALPINE, np.uint8))
foot = NAV & (M > 0.18) & (M <= 0.3) & is_(gro, WILD)
cli[foot & (W.n01(4) > 0.5)] = HIGHL
hn = np.round(newh).astype(np.uint8)
hei[NAV] = np.stack([hn] * 3, -1)[NAV]
W.report.append(f"Rockies: high {int(hi_.sum())} v, low {int(lo_.sum())} v, hills {int(hills.sum())} v")

# ================================================================ 2. lakes
# the v2 lakes were rough hand polygons stretched ~3.4x along the rows (the Florida stretch peaks at the Great Lakes).
# They are replaced by Natural Earth 1:50m outlines (data/ne_50m_lakes.geojson) at half scale: the Great Lakes as one
# group around their projected centre with a mild 1.5x row stretch (so they stay joined), the others one by one.
import json, os
sea = W.vsea()
lab, k = ndimage.label(sea)
sz = np.bincount(lab.ravel())
lakes = []
for j in range(1, k + 1):
    if sz[j] > 40000 or sz[j] < 60:
        continue
    ys, xs = np.where(lab == j)
    if xs.max() < 2 * 420 and ys.min() > 2 * 150 and ys.max() < 2 * 560:
        lakes.append(j)
old_lake = np.isin(lab, lakes)
W.report.append(f"old lakes in NA: {len(lakes)} ({[int(sz[j]) for j in lakes]})")
NE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ne_50m_lakes.geojson"), encoding="utf-8"))
rings = {}
for f in NE["features"]:
    g = f["geometry"]; nm = f["properties"].get("name")
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    rings.setdefault(nm, []).extend(p[0] for p in polys)
GROUP = ["Lake Superior", "Lake Michigan", "Lake Huron", "Lake Erie", "Lake Ontario", "Lake Saint Clair", "Lake Nipigon"]
SINGLE = ["Lake Winnipeg", "Cedar Lake", "Lake of the Woods", "Great Slave Lake", "Great Bear Lake", "Lake Athabasca",
          "Reindeer Lake", "Wollaston Lake", "Lake Mistassini", "Great Salt Lake", "Lake Champlain", "Lac Saint-Jean",
          "Dubawnt Lake", "Cree Lake", "Kasba Lake"]
S_ROW = 1.5
im = Image.new("L", (2 * VW, 2 * VH), 0); dr = ImageDraw.Draw(im)


def place(names_):
    pts = [p for nm in names_ for r_ in rings[nm] for p in r_]
    lonc = float(np.mean([p[0] for p in pts])); latc = float(np.mean([p[1] for p in pts]))
    xc, rc = fwd(lonc, latc)
    for nm in names_:
        for r_ in rings[nm]:
            xy = []
            for lon_, lat_ in r_:
                x_ = xc - (lat_ - latc) * 7.4
                row_ = rc - (lon_ - lonc) * 111.2 * np.cos(np.radians(latc)) / 15.0 * S_ROW
                xy.append((4 * x_, 4 * row_))                # 2x supersampled vertex coords
            dr.polygon(xy, fill=255)
    W.report.append(f"lakes {names_[0]}{'...' if len(names_) > 1 else ''} at tile ({xc:.0f},{rc:.0f})")


place(GROUP)
for nm in SINGLE:
    place([nm])
ss = np.array(im.resize((VW, VH), Image.BILINEAR)).astype(float) / 255
wy = 1.3 * W.nz(3); wx = 1.3 * W.nz(3)
ss = ndimage.map_coordinates(ss, [np.clip(W.VY + wy, 0, VH - 1), np.clip(W.VX + wx, 0, VW - 1)], order=1)
new_lake = ss > 0.45
new_lake = ndimage.binary_opening(new_lake, iterations=1) | (ss > 0.8)
new_lake &= ~prot_v
ocean = sea & ~old_lake
new_lake &= ~ndimage.binary_dilation(ocean, iterations=6)
lbn, kn = ndimage.label(new_lake); szn = np.bincount(lbn.ravel()); szn[0] = 0
new_lake &= szn[lbn] >= 25
to_land = old_lake & ~new_lake
to_lake = new_lake & ~old_lake & ~sea
# new land: low ground, copying the nearest dry land's ground / climate
dry = ~sea
_, (ly, lx) = ndimage.distance_transform_edt(~(dry & ~ndimage.binary_dilation(old_lake, iterations=2)), return_indices=True)
# copy ground / climate from the nearest dry land at a jittered spot (patches, not streaks)
jy = np.clip(W.VY + 6 * W.nz(4), 0, VH - 1).astype(int); jx = np.clip(W.VX + 6 * W.nz(4), 0, VW - 1).astype(int)
sy_, sx_ = ly[jy, jx], lx[jy, jx]
gro[to_land] = gro[sy_[to_land], sx_[to_land]]; cli[to_land] = cli[sy_[to_land], sx_[to_land]]
gro[to_land & (is_(gro, MNT_HI) | is_(gro, MNT_LO) | is_(gro, DENSE) | is_(gro, SEA_SH))] = LOWF
# heights: the surrounding land's level (normalised convolution) + a little texture: no trench where a lake was
ring_ = dry & ndimage.binary_dilation(old_lake, iterations=6) & ~old_lake & ~new_lake & ~prot_v
valid = (dry & ~ndimage.binary_dilation(old_lake, iterations=6)).astype(float)
hv = hei[..., 0].astype(float)
hs_ = ndimage.gaussian_filter(hv * valid, 6) / np.maximum(ndimage.gaussian_filter(valid, 6), 1e-3)
hfill = np.clip(hs_ + 3 * W.nz(3), 3, 200).astype(np.uint8)
hei[to_land | ring_] = np.stack([hfill] * 3, -1)[to_land | ring_]
cli[to_land & is_(cli, LAKE_CLI)] = DECID
hei[to_lake] = (0, 0, 250); gro[to_lake] = SEA_SH; cli[to_lake] = LAKE_CLI
# shore heights
sea = W.vsea()
dsh = ndimage.distance_transform_edt(~(sea & ndimage.binary_dilation(new_lake, iterations=1)))
shore = ~sea & (dsh <= 3) & (xt < 432)
hv = hei[..., 0].astype(float)
hs = np.minimum(hv, 1 + 2 * dsh).astype(np.uint8)
hei[shore] = np.stack([hs] * 3, -1)[shore]
# region tiles follow the centre vertex
cv = W.vsea()[1::2, 1::2][:TH, :TW]
box_t = np.zeros((TH, TW), bool); box_t[90:760, :432] = True
lake_t = old_lake[1::2, 1::2][:TH, :TW] | new_lake[1::2, 1::2][:TH, :TW]
was_sea = is_(reg, SEA_R)
prov = W.prov_tiles()
_, (py, px) = ndimage.distance_transform_edt(~prov, return_indices=True)
tl = box_t & lake_t & ~cv & was_sea
reg[tl] = reg[py[tl], px[tl]]
tw = box_t & lake_t & cv & prov & ~prot
reg[tw] = SEA_R
W.report.append(f"lakes: {int(to_land.sum())} v to land, {int(to_lake.sum())} v to water; tiles: {int(tl.sum())} to land, {int(tw.sum())} to water")
W.report.append(f"orphans re-homed: {W.rehome_orphans(touched=ndimage.binary_dilation(tl | tw, iterations=3))}")
W.repair_connectivity(box=(0, 440, 80, 780), label="NA")
print("\n".join(W.report))
print("rivers 2x2 / wet:", W.check_rivers())
if not DRY:
    W.write(); print("written")
