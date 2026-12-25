"""Provinces, settlements, rivers and ports of the satellite world map (after world_build.py) -> ws_stage/base,
ws_stage/places.json. usage: python world_regions.py
Europe/Asia borders are carried over from the old map by a smooth warp through the settlements; the Americas (and land
the old map did not have) are divided by noisy least-cost distance; Middle-earth tiles are copied."""
import os, sys, json, re, heapq
HERE = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]; os.chdir(MOD)
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.interpolate import RBFInterpolator
import worldlib as wl
from worldlib import *
import proj as P, setts, geo as G, new_provinces as N, towns as TWN
ST = os.path.join(HERE, "ws_stage"); SRC = os.path.join(ST, "old_base") + "/"; OUT = os.path.join(ST, "base")
W, H = P.W, P.H; S8 = np.ones((3, 3)); rng = np.random.default_rng(7)
_load = setts.load; setts.load = lambda base=SRC: _load(SRC)
oreg, oregs, opos, geo, me = G.table()                              # frozen old map
col_of = {v[1]: k for k, v in oregs.items()}; prov_of = {v[1]: v[0] for v in oregs.values()}
hei, gro, cli, fea = (wl.tga_read(os.path.join(OUT, f))[0] for f in FILES[1:])
M = np.load(os.path.join(ST, "masks.npz")); meT, ice, landA, new = M["me"], M["ice"], M["landA"], M["new"]
OH, OW = oreg.shape[:2]
vsea = (hei[..., 0] == 0) & (hei[..., 1] == 0); land = ~vsea[1::2, 1::2]
rep = []; say = lambda *a: (print(*a), rep.append(" ".join(map(str, a))))


def nz(s):
    a = ndimage.gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), s); return a / a.std()


def cg():
    return gro[1::2, 1::2]


def imp_t():
    g = cg(); m = np.zeros((H, W), bool)
    for c in IMPG:
        m |= is_(g, c)
    return m


def open_tile(y, x, flat=150):
    sl = (slice(2 * y, 2 * y + 3), slice(2 * x, 2 * x + 3)); g = gro[sl]; c = cli[sl]
    for a, b, gg in ((MNT_HI, HILLS, 1), (MNT_LO, HILLS, 1), (DENSE, SPARSE, 0), (IMPASS, WILD, 0)):
        m = is_(g, a); g[m] = b
        if gg:
            c[m & is_(c, SNOWMT)] = ALPINE
    h = hei[sl]; s = (h[..., 0] == 0) & (h[..., 1] == 0)
    if not s.any():
        hei[sl] = np.minimum(h, flat)


# ------------------------------------------------------------------ 1. rivers (Natural Earth)
RIV = np.zeros((H, W), bool); RIV[meT] = fea.any(-1)[meT]; me_riv = RIV.copy()
block = ndimage.binary_dilation(meT, structure=S8, iterations=3) | ice | ndimage.binary_dilation(new, structure=S8, iterations=1)
lines = []
for ft in json.load(open(os.path.join(HERE, "data", "ne_10m_rivers_lake_centerlines.geojson"), encoding="utf-8"))["features"]:
    p = ft["properties"]; sr = p.get("scalerank"); g = ft["geometry"]
    if sr is None or sr > 6 or not g:
        continue
    for ln in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
        lo, la = np.array(ln)[:, 0], np.array(ln)[:, 1]
        if lo.max() > 100 or la.max() > 74 or (lo.min() > -12 and la.mean() < 19 and lo.max() < 52) or la.mean() < -54.5:
            continue
        f = P.ame if lo.mean() < -30 else P.eur
        pts = np.array([f(a, b) for a, b in zip(lo, la)]); L = np.hypot(*np.diff(pts, axis=0).T).sum() if len(pts) > 1 else 0
        lines.append((sr, -L, p.get("name") or "", pts))
lines.sort(key=lambda t: (t[0], t[1]))
NB = ((1, 0), (-1, 0), (0, 1), (0, -1)); nriv = 0


def add_river(path):
    """path: 4-connected land tiles in downstream order, maybe a last sea tile; returns tiles drawn"""
    mine = []; idx = {}
    for q in path:
        if q in idx:
            for z in mine[idx[q] + 1:]:
                del idx[z]
            mine = mine[:idx[q] + 1]; continue
        nbm = [idx[(q[0] + a, q[1] + b)] for a, b in NB if (q[0] + a, q[1] + b) in idx]
        if nbm and min(nbm) < len(mine) - 1:
            k = min(nbm)
            for z in mine[k + 1:]:
                del idx[z]
            mine = mine[:k + 1]
        idx[q] = len(mine); mine.append(q)
        touch = [(q[0] + a, q[1] + b) for a, b in NB if RIV[q[0] + a, q[1] + b]]
        if touch and len(mine) > 1:
            return mine, True
        if touch and len(mine) == 1:                                  # leaves an existing river: only from a dead end
            t = touch[0]
            deg = sum(RIV[t[0] + a, t[1] + b] for a, b in NB)
            if len(touch) > 1 or deg != 1 or not land[t]:
                return [], False
    return mine, False


for sr, mL, name, pts in lines:
    if -mL < (14 if sr <= 4 else 26):
        continue
    # densify -> 4-connected tiles
    seq = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = max(1, int(np.hypot(x1 - x0, y1 - y0) * 3))
        for t in np.linspace(0, 1, n, endpoint=False):
            q = (int(y0 + (y1 - y0) * t), int(x0 + (x1 - x0) * t))
            if not seq or q != seq[-1]:
                if seq and q[0] != seq[-1][0] and q[1] != seq[-1][1]:
                    seq.append((q[0], seq[-1][1]))
                seq.append(q)
    run = []
    runs = []
    for q in seq + [None]:
        ok = q is not None and 10 < q[0] < H - 10 and 10 < q[1] < W - 10 and not block[q]
        if ok and land[q]:
            run.append(q); continue
        if run:
            if ok and not land[q]:
                run.append(q)                                         # the first sea tile ends the river
            runs.append(run); run = []
    for run in runs:
        if len(run) < 8:
            continue
        mine, joined = add_river(run)
        if len(mine) >= (8 if sr <= 4 else 14):
            for q in mine:
                RIV[q] = True
            nriv += 1
b2 = lambda r: r[:-1, :-1] & r[1:, :-1] & r[:-1, 1:] & r[1:, 1:]
for y, x in zip(*np.where(b2(RIV) & ~(b2(me_riv)))):                  # safety: never a 2x2 block
    for q in ((y, x), (y, x + 1), (y + 1, x), (y + 1, x + 1)):
        if not me_riv[q]:
            RIV[q] = False; break
say("rivers drawn", nriv, "tiles", int((RIV & ~me_riv).sum()), "2x2 left", int(b2(RIV).sum()))

# ------------------------------------------------------------------ 2. settlements
E = {}                                                                # sett -> dict(x, y, me, col, new)
for n, (x, y) in opos.items():
    if n in N.REMOVED:
        continue
    if n in me and x < 1100:
        E[n] = dict(x=x + P.MDX, y=y + P.MDY, me=1)
    else:
        E[n] = dict(me=0, want=P.fwd(*geo[n][:2]))
for e in N.NEW:
    E[e["sett"]] = dict(me=0, want=e.get("tile") or P.fwd(e["lon"], e["lat"]), new=1)
open5 = ndimage.minimum_filter(land.astype(np.uint8), 5).astype(bool) & ~block
open5 &= ~ndimage.maximum_filter(RIV, 3) & ~vsea[1::2, 1::2]
blk_sea = ndimage.maximum_filter(vsea, 7)[1::2, 1::2]; good = open5 & ~blk_sea
good_br = ndimage.minimum_filter(land.astype(np.uint8), 5).astype(bool) & ~ndimage.binary_dilation(meT, structure=S8, iterations=3) & ~ice & ~ndimage.maximum_filter(RIV, 3) & ~blk_sea      # the land bridges too
taken = [(e["x"], e["y"]) for e in E.values() if e["me"]]
IMP0 = imp_t(); rough = ndimage.uniform_filter(IMP0.astype(np.float32), 5); far = []
order = sorted((n for n in E if not E[n]["me"]), key=lambda n: (n not in opos, n))
for n in order:
    e = E[n]; wx, wy = e["want"]
    for rad in (5, 9, 16, 26):
        ys, xs = np.mgrid[int(wy) - rad:int(wy) + rad + 1, int(wx) - rad:int(wx) + rad + 1]
        ok = (ys > 12) & (xs > 12) & (ys < H - 12) & (xs < W - 12); ys, xs = ys[ok], xs[ok]
        d = np.hypot(xs + .5 - wx, ys + .5 - wy); c = d + 2.5 * rough[ys, xs]
        g = (good_br if n in TWN.CHANGED else good) if rad < 26 else (ndimage.minimum_filter(land.astype(np.uint8), 3).astype(bool) & ~ndimage.maximum_filter(RIV, 3) & ~block)
        ok = g[ys, xs] & (d <= rad)
        for tx, ty in taken:
            if abs(tx - wx) < rad + 8 and abs(ty - wy) < rad + 8:
                ok &= np.hypot(xs - tx, ys - ty) >= 6.5
        if ok.any():
            break
    assert ok.any(), n
    k = np.where(ok)[0][np.argmin(c[ok])]; e["x"], e["y"] = int(xs[k]), int(ys[k]); taken.append((e["x"], e["y"])); e["off"] = round(float(d[k]), 1)
    if d[k] > 6:
        far.append((n, e["off"]))
    for a in range(-1, 2):
        for b in range(-1, 2):
            open_tile(e["y"] + a, e["x"] + b)
say("settlements", len(E), "moved > 6 tiles:", far)

# ------------------------------------------------------------------ 3. colours and province map (index -1 = none)
used = {tuple(c) for c in map(tuple, np.unique(oreg.reshape(-1, 3), axis=0))} | set(oregs)
for n in E:
    if not E[n].get("new"):
        E[n]["col"] = [int(v) for v in col_of[n]]
pool = [(r, g, b) for r in range(20, 250, 15) for g in range(25, 250, 15) for b in range(22, 250, 15)]; rng.shuffle(pool)
for n in E:
    if E[n].get("new"):
        while True:
            c = tuple(int(v) for v in pool.pop())
            if c not in used and c not in NONLAND and min(sum(abs(a - b) for a, b in zip(c, u)) for u in NONLAND) > 40:
                break
        used.add(c); E[n]["col"] = list(c)
names = list(E); idx = {n: i for i, n in enumerate(names)}
okey = wl_key = (oreg[..., 0].astype(int) << 16) | (oreg[..., 1].astype(int) << 8) | oreg[..., 2]
kk = lambda c: (c[0] << 16) | (c[1] << 8) | c[2]
k2i = {kk(E[n]["col"]): i for n, i in idx.items()}
oi = np.full(okey.shape, -1, np.int32); uq, inv = np.unique(okey, return_inverse=True)
oi = np.array([k2i.get(int(u), -1) for u in uq])[inv].reshape(okey.shape)
prov = np.full((H, W), -1, np.int32)
eur = [n for n in names if not E[n]["me"] and not E[n].get("new") and geo[n][0] >= -30]; still = [n for n in eur if n not in TWN.MOVED]   # a moved town does not bend the borders
ame = [n for n in names if not E[n]["me"] and (E[n].get("new") or geo[n][0] < -30)]
Pold = np.array([opos[n] for n in still], float) + .5; Qnew = np.array([(E[n]["x"] + .5, E[n]["y"] + .5) for n in still], float)
rbf = RBFInterpolator(Qnew, Pold, neighbors=30, smoothing=1.0, kernel="linear")
st = 4; gy, gx = np.mgrid[0:H + st:st, 0:W + st:st]; v = rbf(np.c_[gx.ravel(), gy.ravel()].astype(float)).reshape(gy.shape + (2,))
eland = land & ~ice & ~meT & ~landA & ~new; eland[:, :int(P.XI) - 25] = False
yy, xx = np.where(eland); c = [(yy + .5) / st, (xx + .5) / st]
n1, n2 = nz(4) * 1.2, nz(4) * 1.2
ox = ndimage.map_coordinates(v[..., 0], c, order=1) + n1[yy, xx]; oy = ndimage.map_coordinates(v[..., 1], c, order=1) + n2[yy, xx]
eset = np.zeros(len(names), bool); eset[[idx[n] for n in eur]] = True
om = (oi >= 0) & eset[np.maximum(oi, 0)]; dd, (iy, ix) = ndimage.distance_transform_edt(~om, return_indices=True)
ins = (ox > 0) & (ox < OW) & (oy > 0) & (oy < OH); oy_, ox_ = np.clip(oy, 0, OH - 1).astype(int), np.clip(ox, 0, OW - 1).astype(int)
ins &= dd[oy_, ox_] <= 4
prov[yy[ins], xx[ins]] = oi[iy[oy_[ins], ox_[ins]], ix[oy_[ins], ox_[ins]]]
say("carried tiles", int(ins.sum()), "of", len(yy), "Old World land tiles")
ty, tx = np.where(meT); prov[ty, tx] = oi[ty - P.MDY, tx - P.MDX]
for n in names:
    e = E[n]; r = 1 if e["me"] else 2; sl = (slice(e["y"] - r, e["y"] + r + 1), slice(e["x"] - r, e["x"] + r + 1))
    m = land[sl] & (prov[sl] != idx[n]) & (~meT[sl] if not e["me"] else True); prov[sl][m] = idx[n]
towns = np.array([(E[n]["y"], E[n]["x"]) for n in names])
pnear = np.zeros((H, W), bool)
for y, x in zip(*np.where(is_(oreg, PORT) & np.load(os.path.join(ST, 'me_mask.npy')))):
    pnear[y + P.MDY - 2:y + P.MDY + 3, x + P.MDX - 2:x + P.MDX + 3] = True
waste_me = meT & land & (prov < 0) & ~pnear; say("ownerless Middle-earth tiles given away", int(waste_me.sum()))
free = land & ~ice & (~meT | waste_me)                                             # tiles whose owner may change


# ------------------------------------------------------------------ 4. filling by least cost
def fill(todo, src, cost, stay=None):
    """every `todo` tile takes the owner of the src tile cheapest to reach over land"""
    dom = todo | src; y, x = np.where(dom); nid = np.full((H, W), -1, np.int64); nid[y, x] = np.arange(len(y)); I, J, V_ = [], [], []
    for a, b in ((0, 1), (1, 0), (1, 1), (1, -1)):
        y2, x2 = y + a, x + b; ok = (y2 < H) & (x2 < W) & (x2 >= 0); u = np.where(ok)[0]; w = nid[y2[ok], x2[ok]]; g = w >= 0; u, w = u[g], w[g]
        I.append(u); J.append(w); V_.append((1.414 if a and b else 1.0) * .5 * (cost[y[u], x[u]] + cost[y[w], x[w]]))
    I, J, V_ = map(np.concatenate, (I, J, V_)); g = coo_matrix((V_, (I, J)), shape=(len(y),) * 2).tocsr()
    seeds = nid[src & ndimage.binary_dilation(todo, structure=S8)]
    if not len(seeds):
        return 0
    d, _, s = dijkstra(g, directed=False, indices=seeds, min_only=True, return_predecessors=True)
    t = nid[todo]; s_ = s[t]; hit = s_ >= 0; ty_, tx_ = np.where(todo)
    prov[ty_[hit], tx_[hit]] = prov[y[s_[hit]], x[s_[hit]]]; return int(hit.sum())


IMP = imp_t(); cost = np.where(IMP, 3.0, 1.0) * np.exp(.35 * nz(3) + .55 * nz(11)); cost = np.where(is_(cg(), DENSE), cost * .45, cost) + np.where(RIV, 3.5, 0)
# in the far north the carried borders are only stretched lines: a tile much nearer to another town goes to that town
seedn = np.zeros((H, W), bool); seedn[towns[:, 0], towns[:, 1]] = True; keep_ = prov.copy()
dom_ = eland.copy(); dom_[int(P.eur(0, 57)[1]):] = False; seed0 = seedn.copy()
for n in TWN.NEW:                                                     # the towns of 2026-12-18 come after this step
    seed0[E[n["sett"]]["y"], E[n["sett"]]["x"]] = False
fill(dom_ & ~seed0, seed0 & eland, cost); near_t = prov; prov = keep_
yy, xx = np.where(dom_ & (near_t >= 0)); o_ = prov[yy, xx]; n_ = near_t[yy, xx]
dn = np.hypot(yy - towns[n_, 0], xx - towns[n_, 1]); do = np.where(o_ >= 0, np.hypot(yy - towns[o_, 0], xx - towns[o_, 1]), 1e9)
north_ = np.clip((P.eur(0, 60.5)[1] - yy) / 25, 0, 1); sw = do * (1 + .18 * nz(8)[yy, xx]) > dn * (1.2 + 2.5 * (1 - north_)) + 12
prov[yy[sw], xx[sw]] = n_[sw]; say("far north: tiles given to a nearer town", int(sw.sum()))
# moved and new towns (towns.py): they take the land that is nearest to them, and a moved town gives its old land away. The
# two sides of the Urals are divided separately, so that the wall (world_ural.py follows this border) stays where it is
import re as _re
_src = open(os.path.join(HERE, "world_ural.py"), encoding="utf-8").read(); _q = np.array([P.fwd(*map(float, m)) for m in _re.findall(r"\((\d+\.\d), (\d+\.\d)\)", _src[_src.index("CREST = "):_src.index("GATES = ")])])
newt = {e["sett"] for e in TWN.NEW}; east = np.array([_q[0, 1] - 60 <= E[n]["y"] <= _q[-1, 1] + 40 and E[n]["x"] > np.interp(E[n]["y"], _q[:, 1], _q[:, 0]) for n in names])
for n in TWN.CHANGED:                                                 # a town on a filled-in pond still counts as land there
    if n not in TWN.CROSSING and not next((e["tile"] for e in TWN.NEW if e["sett"] == n), None) and E[n]["x"] > P.XI:
        y, x = E[n]["y"], E[n]["x"]; eland[y - 2:y + 3, x - 2:x + 3] |= land[y - 2:y + 3, x - 2:x + 3]
old_ = prov.copy(); no_new = np.array([n not in newt for n in names]); tmp = np.where((old_ >= 0) & no_new[np.maximum(old_, 0)], old_, -1)
_, (iy, ix) = ndimage.distance_transform_edt(tmp < 0, return_indices=True); eastT = east[tmp[iy, ix]] & eland        # side of a tile = side of its owner so far
near_c = np.full((H, W), -1, np.int32)
for side in (eastT, eland & ~eastT):
    prov = np.full((H, W), -1, np.int32); sd = seedn & side; sy_, sx_ = np.where(sd); ti = {(int(a), int(b)): i for i, (a, b) in enumerate(towns)}
    prov[sy_, sx_] = [ti[(int(a), int(b))] for a, b in zip(sy_, sx_)]; fill(side & ~sd, sd, cost ** .4); near_c[side] = prov[side]
prov = old_; ch = np.isin(names, TWN.CHANGED + TWN.GROW); mv = np.isin(names, list(TWN.MOVED))
give = eland & (near_c >= 0) & ch[np.maximum(near_c, 0)] & (prov != near_c); lose = eland & (prov >= 0) & mv[np.maximum(prov, 0)] & (near_c != prov)
prov[give | lose] = near_c[give | lose]; say("moved and new towns: tiles taken", int(give.sum()), "given away", int((lose & ~give).sum()))
for n, (x0, y0, x1, y1) in TWN.CROSSING.items():
    b_ = np.zeros((H, W), bool); b_[y0:y1, x0:x1] = True; prov[b_ & new & land] = idx[n]
say("filled", fill((prov < 0) & free, (prov >= 0) & land, cost))
left = (prov < 0) & free                                              # islands nobody reaches: the nearest province
_, (iy, ix) = ndimage.distance_transform_edt(prov < 0, return_indices=True); prov[left] = prov[iy[left], ix[left]]
say("island tiles given to the nearest province", int(left.sum()))


def orphans():
    """tiles of a province cut off from its town by other provinces go to whoever is next to them"""
    n = 0
    for i, sl in enumerate(ndimage.find_objects(prov + 1)):
        if sl is None:
            continue
        m = prov[sl] == i; lb, k = ndimage.label(m, structure=S8)
        ty_, tx_ = towns[i]; t = lb[ty_ - sl[0].start, tx_ - sl[1].start] if sl[0].start <= ty_ < sl[0].stop and sl[1].start <= tx_ < sl[1].stop else 0
        if not t:
            say("  !! town outside its province", names[i]); continue
        if k > 1:
            big = (slice(max(0, sl[0].start - 1), sl[0].stop + 1), slice(max(0, sl[1].start - 1), sl[1].stop + 1))
            for j in range(1, k + 1):
                if j == t:
                    continue
                pc = np.zeros((H, W), bool)[big] if False else None
                q = lb == j; qq = np.pad(q, ((sl[0].start - big[0].start, big[0].stop - sl[0].stop), (sl[1].start - big[1].start, big[1].stop - sl[1].stop)))
                qq = qq[:prov[big].shape[0], :prov[big].shape[1]]
                ring = ndimage.binary_dilation(qq, structure=S8) & ~qq; nb = prov[big][ring]; nb = nb[(nb >= 0)]
                if len(nb) and not meT[big][qq].any():
                    prov[big][qq] = np.bincount(nb).argmax(); n += int(qq.sum())
    return n


for _ in range(4):
    r = orphans(); say("orphan tiles re-homed", r)
    if not r:
        break

# ------------------------------------------------------------------ 5. fords, then passability
FORDS = np.zeros((H, W), bool); FORDS[meT] = is_(fea, FORD)[meT]
deg = sum(np.roll(RIV, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))).astype(int)
strait = RIV & (deg == 2) & ((np.roll(RIV, 1, 0) & np.roll(RIV, -1, 0)) | (np.roll(RIV, 1, 1) & np.roll(RIV, -1, 1))) & land & ~me_riv
near = np.zeros((H, W), bool)
for y, x in towns:
    near[y - 4:y + 5, x - 4:x + 5] = True
for y, x in sorted(zip(*np.where(strait & ~IMP)), key=lambda q: (not near[q], rng.random())):
    r = 5 if near[y, x] else 9
    if not FORDS[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].any():
        FORDS[y, x] = True
say("fords", int((FORDS & ~meT).sum()))


def passable():
    return land & ~imp_t() & (~RIV | FORDS) & ~ice


def carve(targets, src, dom, label):
    """open the cheapest corridor from the src tiles to every target tile inside dom"""
    pas = passable(); y, x = np.where(dom); nid = np.full((H, W), -1, np.int64); nid[y, x] = np.arange(len(y)); cst = np.where(pas, .02, 1.0) + np.where(RIV & ~FORDS, np.where(strait, .6, 6), 0) + np.where(is_(cg(), MNT_HI), .8, 0)
    I, J, V_ = [], [], []
    for a, b in ((0, 1), (1, 0), (1, 1), (1, -1)):
        y2, x2 = y + a, x + b; ok = (y2 < H) & (x2 < W) & (x2 >= 0); u = np.where(ok)[0]; w = nid[y2[ok], x2[ok]]; g = w >= 0; u, w = u[g], w[g]
        I.append(u); J.append(w); V_.append((1.5 if a and b else 1.0) * .5 * (cst[y[u], x[u]] + cst[y[w], x[w]]))
    g = coo_matrix((np.concatenate(V_), (np.concatenate(I), np.concatenate(J))), shape=(len(y),) * 2).tocsr()
    d, pr, s = dijkstra(g, directed=False, indices=nid[src & dom], min_only=True, return_predecessors=True); n = f = 0
    for q in targets:
        k = nid[tuple(q)]; assert k >= 0 and np.isfinite(d[k]), (label, q)
        while k >= 0:
            a, b = y[k], x[k]
            if RIV[a, b] and not FORDS[a, b]:
                FORDS[a, b] = True; f += 1
            if not pas[a, b] and not RIV[a, b]:
                open_tile(a, b); n += 1
            elif RIV[a, b]:
                open_tile(a, b)
            k = pr[k]
    return n, f


# 5a. every town on one landmass reaches every other
LB, _ = ndimage.label(land & ~ice, structure=S8); bodies = {}
for i, (y, x) in enumerate(towns):
    bodies.setdefault(LB[y, x], []).append(i)
for b, ts in bodies.items():
    if len(ts) < 2:
        continue
    for _ in range(6):
        lb, _n = ndimage.label(passable() & (LB == b), structure=S8); l = [lb[tuple(towns[i])] for i in ts]; main = np.bincount([q for q in l if q]).argmax()
        out = [i for i, q in zip(ts, l) if q != main]
        if not out:
            break
        say("  body with", len(ts), "towns:", len(out), "cut off:", [names[i] for i in out][:30], "opened/fords", carve([towns[i] for i in out], lb == main, LB == b, "towns"))
# 5b. inside each province: pieces cut off by mountains go to the neighbour they open to, else a pass is opened


def inner(apply):
    n = moved = 0; pas = passable(); todo = []
    for i, sl in enumerate(ndimage.find_objects(prov + 1)):
        if sl is None or E[names[i]]["me"]:
            continue
        sl = (slice(max(0, sl[0].start - 1), sl[0].stop + 1), slice(max(0, sl[1].start - 1), sl[1].stop + 1))
        m = prov[sl] == i; lb, k = ndimage.label(m & pas[sl], structure=S8)
        if k < 2:
            continue
        t = lb[towns[i][0] - sl[0].start, towns[i][1] - sl[1].start]; sz = np.bincount(lb.ravel())
        for j in range(1, k + 1):
            if j == t or sz[j] < 10:
                continue
            q = lb == j; ring = ndimage.binary_dilation(q, structure=S8) & ~q & pas[sl] & (prov[sl] >= 0) & ~meT[sl]; nb = prov[sl][ring]; nb = nb[nb != i]
            if len(nb) >= 2 and apply and names[i] not in newt:       # a new town keeps its valleys, a pass is opened below
                prov[sl][q] = np.bincount(nb).argmax(); moved += int(sz[j])
            else:
                todo.append((i, (int(np.where(q)[0][0]) + sl[0].start, int(np.where(q)[1][0]) + sl[1].start)))
            n += 1
    return n, moved, todo


for _ in range(5):
    n, mv, todo = inner(True); say("cut-off pieces", n, "tiles moved to a neighbour", mv, "closed pockets", len(todo)); r = orphans()
    if not mv and not r:
        break
o = 0
pid = {}
for i, q in todo:
    pid.setdefault(i, []).append(q)
LBp = None
for i, qs in pid.items():
    m = np.zeros((H, W), bool); m[tuple(towns[i])] = True; dom = (prov == i) & land; dl, _ = ndimage.label(dom, structure=S8)
    qs = [q for q in qs if dl[q] == dl[tuple(towns[i])]]
    if qs:
        # corridors are searched from the town inside the province's own box
        ys, xs = np.where(dom); a = carve(qs, m, dom, names[i]); o += a[0]
say("passes opened inside provinces", o, "fords now", int((FORDS & ~meT).sum())); say("left", inner(False)[0])

# ------------------------------------------------------------------ 6. ports
reg = np.zeros((H, W, 3), np.uint8); reg[:] = SEA_R
cols = np.array([E[n]["col"] for n in names], np.uint8); m = land & (prov >= 0); reg[m] = cols[prov[m]]
reg[ice] = WASTE; reg[land & (prov < 0)] = WASTE
ry, rx = np.where(meT); src_ = oreg[ry - P.MDY, rx - P.MDX]; m = ~waste_me[ry, rx] | is_(src_, PORT) | is_(src_, SETTLE); reg[ry[m], rx[m]] = oreg[ry[m] - P.MDY, rx[m] - P.MDX]
for y, x in towns:
    reg[y, x] = SETTLE
had = {}
for y, x in zip(*np.where(is_(oreg, PORT))):
    nb = [int(oi[y + a, x + b]) for a in range(-1, 2) for b in range(-1, 2) if oi[y + a, x + b] >= 0]
    if nb:
        had[names[max(set(nb), key=nb.count)]] = (int(x), int(y))
lab_s, _ = ndimage.label(vsea, structure=S8); sz = np.bincount(lab_s.ravel()); sz[0] = 0; OPENV = sz[lab_s] > 12000
cnt = lambda y, x: int(vsea[2 * y:2 * y + 3, 2 * x:2 * x + 3].sum()); T_ = lambda q: tuple(int(v) for v in reg[q])


def place_port(n, R):
    i = idx[n]; sy, sx = towns[i]; best = None
    for y in range(max(3, sy - R), min(H - 3, sy + R + 1)):
        for x in range(max(3, sx - R), min(W - 3, sx + R + 1)):
            if max(abs(y - sy), abs(x - sx)) < 2 or meT[y, x] or ice[y - 3:y + 4, x - 3:x + 4].any():
                continue
            own = prov[y, x] == i and land[y, x]
            if not own or RIV[y - 1:y + 2, x - 1:x + 2].any() or vsea[2 * y + 1, 2 * x + 1]:
                continue
            p5 = prov[y - 2:y + 3, x - 2:x + 3]
            if ((p5 >= 0) & (p5 != i)).any() or (~land[y - 1:y + 2, x - 1:x + 2]).sum() < 1 or (p5[1:4, 1:4] == i).sum() < 3:
                continue
            ss = cnt(y, x)
            if ss > 4:
                continue
            for a, b in NB:
                if not land[y + a, x + b] and OPENV[2 * (y + a) + 1, 2 * (x + b) + 1]:
                    deep = cnt(y + a, x + b) < 6
                    k = ((x - sx) ** 2 + (y - sy) ** 2 + 8 * deep, ss)
                    if best is None or k < best[0]:
                        best = (k, y, x, y + a, x + b)
    return best


ports = {}; fail = []
want = [n for n in names if not E[n]["me"] and (n in had or n in TWN.WANT_PORT) and n not in TWN.NO_PORT] + [e["sett"] for e in N.NEW if "fish" in e["res"]]
for n in want:
    b = place_port(n, 9) or place_port(n, 16) or place_port(n, 45)
    if b is None:
        fail.append(n); continue
    _, y, x, py, px = b
    for vy in range(2 * py, 2 * py + 3):                              # a clear dock
        for vx in range(2 * px, 2 * px + 3):
            if not (2 * y <= vy <= 2 * y + 2 and 2 * x <= vx <= 2 * x + 2) and not vsea[vy, vx] and not (vy % 2 and vx % 2):
                vsea[vy, vx] = True; hei[vy, vx] = (0, 0, 250); gro[vy, vx] = SEA_SH; cli[vy, vx] = SEA_CLI
    open_tile(y, x); reg[y, x] = PORT; ports[n] = (x, y)
for n, (x, y) in had.items():
    if E[n]["me"]:
        ports[n] = (x + P.MDX, y + P.MDY)
say("ports", len(ports), "failed", fail, "far", [(n, round(float(np.hypot(ports[n][0] - E[n]["x"], ports[n][1] - E[n]["y"])))) for n in ports if not E[n]["me"] and np.hypot(ports[n][0] - E[n]["x"], ports[n][1] - E[n]["y"]) > 20])
land = ~vsea[1::2, 1::2]

# ------------------------------------------------------------------ 7. write features + regions
F_ = np.zeros((H, W, 3), np.uint8); F_[RIV] = RIVER; F_[FORDS] = FORD; lb, k = ndimage.label(RIV)
F_[meT] = fea[meT]
for i, sl in enumerate(ndimage.find_objects(lb)):
    m = lb[sl] == i + 1
    if (m & me_riv[sl]).any():
        continue
    ys, xs = np.where(m); ys, xs = ys + sl[0].start, xs + sl[1].start
    ends = [(y, x) for y, x in zip(ys, xs) if sum(RIV[y + a, x + b] for a, b in NB) <= 1 and land[y, x]]
    if not ends:
        ends = [max(zip(ys, xs), key=lambda q: hei[2 * q[0] + 1, 2 * q[1] + 1, 0])]
    for q in ends:
        F_[q] = SOURCE
for f, a in (("map_regions.tga", reg), ("map_heights.tga", hei), ("map_ground_types.tga", gro), ("map_climates.tga", cli), ("map_features.tga", F_)):
    hd, tail = wl.tga_read(SRC + f)[1:]; hd = bytearray(hd); h, w = a.shape[:2]; hd[12], hd[13], hd[14], hd[15] = w & 255, w >> 8, h & 255, h >> 8
    wl.tga_write(os.path.join(OUT, f), a, bytes(hd), tail)
np.save(os.path.join(ST, "prov.npy"), prov.astype(np.int16))
json.dump(dict(W=W, H=H, names=names, towns=E, ports=ports, old_ports=had, old_towns=opos, prov_of=prov_of), open(os.path.join(ST, "places.json"), "w"), default=lambda o: o.item() if hasattr(o, "item") else str(o))

# ------------------------------------------------------------------ 8. land connection compared with the old map
osea_ = wl.tga_read(SRC + "map_heights.tga")[0]; ol = ~((osea_[..., 0] == 0) & (osea_[..., 1] == 0))[1::2, 1::2]; oi_ = is_(wl.tga_read(SRC + "map_ground_types.tga")[0][1::2, 1::2], IMPASS)
lo, _ = ndimage.label(ol & ~oi_, structure=S8); ln, _ = ndimage.label(land & ~ice, structure=S8)
grp = {}
for n in names:
    grp.setdefault(int(ln[E[n]["y"], E[n]["x"]]), []).append(n)
big = max(grp, key=lambda k_: len(grp[k_])); say("land bodies with towns:", len(grp), "main", len(grp[big]), "others", [v_ for k_, v_ in grp.items() if k_ != big])
pl, _ = ndimage.label(land & ~imp_t() & (~RIV | FORDS) & ~ice, structure=S8); t = [pl[E[n]["y"], E[n]["x"]] for n in grp[big]]; m_ = np.bincount(t).argmax()
say("main-body towns not reachable on foot:", [n for n, q in zip(grp[big], t) if q != m_])
sz = np.bincount(prov[prov >= 0], minlength=len(names)); o_ = np.argsort(sz)
say("smallest", [(names[i], int(sz[i])) for i in o_[:14]], "largest", [(names[i], int(sz[i])) for i in o_[-14:]])
open(os.path.join(ST, "regions_report.txt"), "w", encoding="utf-8").write("\n".join(rep))
