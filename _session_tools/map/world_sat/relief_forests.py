"""Dense forest where the satellite shows forest (user 2026-12-18: "Canada, Scandinavia and Sybir are super empty. Are there
no forests there?"). Dense and sparse forest draw trees on the campaign map; the old map had 45% of its conifer country in
dense forest, the satellite one 7%. The northern conifer belt also gets open (sparse) forest, which armies cross: the
satellite calls most of it savanna or scrub, but it is taiga up to the tree line. Dense forest cannot be crossed, so every town keeps a 3-tile way to every neighbouring town, and to
the castle sites, characters, forts, towers, resources and script spawns around it. Called by world_relief.py."""
import os, re
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse import csgraph
from worldlib import *
S8 = np.ones((3, 3), bool); t = lambda a: a[1::2, 1::2]
SHARE = {"CONIF": .42, "DECID": .25, "TROP": .34, "MEDIT": .07, "HIGHL": .03, "SEMI": .03}     # of the climate's land


def places(MOD, TH, TW):
    """tiles (row, x) the game or its scripts put something on"""
    C = os.path.join(MOD, "data/world/maps/campaign/imperial_campaign"); rd = lambda p: open(os.path.join(MOD, p), encoding="latin-1").read(); out = set()
    files = [rd(os.path.join(C, f)) for f in ("descr_strat.txt", "campaign_script.txt")] + [rd("youneuoy_data/plugins/lua/start_shuffle/data.lua")]
    for s in files:
        out |= set(re.findall(r"\bx (\d+), ?y (\d+)", s))
    out |= set(re.findall(r"(?m)^(?:watchtower|fort)\s+(\d+)[ ,]+(\d+)", files[0])) | set(re.findall(r"(?m)^resource\s+[^\n]*?(\d+),\s*(\d+)", files[0]))
    for f in ("castle_data", "start_pool_data", "evil_marches", "evil_sets_data"):
        s = rd(f"script/ss63/{f}.nut"); out |= set(re.findall(r"\[(\d{2,4}), (\d{2,4})\]", s)) | set(re.findall(r"\bx = (\d+), y = (\d+)", s))
    return {(TH - 1 - int(y), int(x)) for x, y in out if int(x) < TW and int(y) < TH}


def plant(hei, gro, cli, reg, fea, lcv, kgv, skip, gates, ways, ends, grove, nz, MOD):
    TH, TW = reg.shape[:2]; sea = t((hei[..., 0] == 0) & (hei[..., 1] == 0)); g, c = t(gro), t(cli)
    imp = np.any([is_(g, q) for q in IMPG], 0); pas = ~sea & ~imp & ~(is_(fea, RIVER) | is_(fea, SOURCE))
    town, port = is_(reg, SETTLE), is_(reg, PORT); rr, cc = np.where(town & pas); src = rr * TW + cc
    # ------------------------------------------------ where the woods would stand
    lc = t(lcv); wood = ndimage.gaussian_filter(np.isin(lc, (1, 2, 3, 4, 5)).astype(np.float32), 2.2); thin = ndimage.gaussian_filter((lc == 8).astype(np.float32), 2.2)
    wood = np.maximum(wood, np.clip(1.5 * ndimage.gaussian_filter(t(grove).astype(np.float32), 1.8) - .35, 0, 1))       # relief_lowland's new woods have dense hearts
    taiga = is_(c, CONIF) & np.isin(t(kgv), (16, 19, 20, 23, 24, 27, 28)); scrub = ndimage.gaussian_filter((np.isin(lc, (7, 9, 10, 11)) & taiga).astype(np.float32), 2.2)
    thin = np.where(taiga, 1.25 * thin + .55 * scrub, thin)                  # the far north's thin woods count as woods
    n1, n2, n3, n4 = t(nz(8)), t(nz(20)), t(nz(3)), t(nz(9))     # woods and glades of every size, not one slab
    score = .42 * np.minimum(wood + .7 * thin, 1) + .30 * n1 + .20 * n2 + .13 * n3
    may = np.any([is_(g, q) for q in (SPARSE, MEDF, LOWF, WILD)], 0) & (wood + .7 * thin > .3) & ~t(skip); want = np.zeros((TH, TW), bool); land = ~sea & ~t(skip)
    for n, sh in SHARE.items():
        m = is_(c, globals()[n]) & land; k = int(sh * m.sum()) - int((m & is_(g, DENSE)).sum()); cand = np.sort(score[m & may])[::-1]
        if k > 0 and len(cand):
            want |= m & may & (score >= cand[min(k * 100 // 78, len(cand) - 1)])       # some is given back to the roads below
    # ------------------------------------------------ what must stay open, the passes (ways) too
    pts = places(MOD, TH, TW) | ends; P_ = np.zeros((TH, TW), bool)
    for y, x in pts:
        P_[y, x] = True
    grow = lambda m, r: ndimage.distance_transform_cdt(~m, "chessboard") <= r
    keep = grow(town, 4) | grow(port, 3) | grow(P_, 1) | grow(ways, 1) | grow(fea.any(-1), 1) | grow(sea, 1) | (ndimage.distance_transform_edt(~gates) <= 5 + 2.5 * n1 + 1.5 * n3)
    # roads: the cheapest way between neighbouring towns, around the woods where it can
    cost = np.where(want, 2.6, 1.0) * np.exp(.75 * n4 + .35 * n3); idx = np.arange(TH * TW).reshape(TH, TW); R, C, V = [], [], []
    for dy, dx, w in ((0, 1, 1), (1, 0, 1)):                                  # armies move side to side only
        a = (slice(0, TH - dy), slice(max(0, -dx), TW - max(0, dx))); b = (slice(dy, TH), slice(max(0, dx), TW - max(0, -dx))); m = pas[a] & pas[b]
        R.append(idx[a][m]); C.append(idx[b][m]); V.append(w * (cost[a][m] + cost[b][m]) / 2)
    R, C, V = map(np.concatenate, (R, C, V)); gr = sparse.csr_matrix((V, (R, C)), (TH * TW,) * 2)
    dist, pred, own = csgraph.dijkstra(gr, directed=False, indices=src, return_predecessors=True, min_only=True)
    way = np.zeros(TH * TW, bool)

    def trace(i):
        while i >= 0 and not way[i]:
            way[i] = True; i = pred[i]
    ok = np.isfinite(dist[R]) & np.isfinite(dist[C]) & (own[R] != own[C]); r, c_, tot = R[ok], C[ok], dist[R[ok]] + V[ok] + dist[C[ok]]
    key = np.minimum(own[r], own[c_]).astype(np.int64) * TH * TW + np.maximum(own[r], own[c_]); o = np.lexsort((tot, key)); first = o[np.r_[True, np.diff(key[o]) != 0]]
    for k in first:
        trace(r[k]); trace(c_[k])
    for y, x in pts:
        if pas[y, x] and np.isfinite(dist[y * TW + x]):
            trace(y * TW + x)
    road = way.reshape(TH, TW); keep |= ndimage.distance_transform_edt(~road) <= np.clip(2.4 + 1.5 * n1 + .8 * n3, 1.5, 6);     # clearings of uneven width
    D = want & ~keep
    D = ndimage.binary_opening(D, structure=ndimage.generate_binary_structure(2, 1)); lb, k = ndimage.label(D); D &= np.r_[0, np.bincount(lb.ravel())[1:]][lb] >= 12
    # closed glades become forest
    def reach(p):
        l, _ = ndimage.label(p & ~town); u = np.unique(l[ndimage.binary_dilation(town)]); return np.isin(l, u[u > 0]) | (town & p)
    r0 = reach(pas); now = pas & ~D; gap = r0 & now & ~reach(now); assert not (gap & (town | P_)).any(); D |= gap & ~fea.any(-1)
    now = pas & ~D; lost = r0 & now & ~reach(now); assert not (lost & (town | P_)).any(), "something is shut in"

    # provinces that could be entered from each other still can
    col = (reg[..., 0].astype(np.int64) << 16) | (reg[..., 1].astype(np.int64) << 8) | reg[..., 2]; bad = [(a << 16) | (b << 8) | q for a, b, q in NONLAND]

    def pairs(p):
        s = set()
        for dy, dx in ((0, 1), (1, 0)):
            a = (slice(0, TH - dy), slice(max(0, -dx), TW - max(0, dx))); b = (slice(dy, TH), slice(max(0, dx), TW - max(0, -dx))); m = p[a] & p[b] & (col[a] != col[b]) & ~np.isin(col[a], bad) & ~np.isin(col[b], bad)
            s |= set(map(tuple, np.unique(np.sort(np.stack([col[a][m], col[b][m]], 1), 1), axis=0).tolist()))
        return s
    was = pairs(r0)
    for _ in range(14):
        gone = was - pairs(reach(pas & ~D))
        if not gone:
            break
        for a, b in gone:                                                     # open the woods between the two
            _ > 4 and print('  still shut', _, *(('%d %d %d' % (q >> 16, q >> 8 & 255, q & 255)) for q in (a, b)))
            A, B = grow_box(col == a, col == b); q = D[A] & ndimage.binary_dilation(col[A] == a, structure=S8, iterations=3 + 2 * _) & ndimage.binary_dilation(col[A] == b, structure=S8, iterations=3 + 2 * _); D[A] &= ~q
    gone = was - pairs(reach(pas & ~D)); now = pas & ~D; D |= r0 & now & ~reach(now) & ~fea.any(-1) & ~P_ & ~town
    # ------------------------------------------------ paint
    v = np.zeros(gro.shape[:2], bool); ty, tx = np.where(D)
    for a in (0, 1, 2):
        for b in (0, 1, 2):
            v[2 * ty + a, 2 * tx + b] = True
    ctr = np.zeros_like(v); ctr[1::2, 1::2] = True; hard = np.any([is_(gro, q) for q in (MNT_LO, MNT_HI, IMPASS, SEA_SH, SEA_DEEP)], 0); gro[v & ~hard & ~(ctr & ~up_(D, v.shape))] = DENSE
    g = t(gro); woods = taiga & land & ~D & np.any([is_(g, q) for q in (SPARSE, MEDF, LOWF, WILD)], 0) & ~grow(town, 1) & ~grow(port, 1) & ~fea.any(-1)
    woods &= wood + .8 * thin + .22 * n1 + .16 * n3 > .46; v[:] = False; ty, tx = np.where(woods)      # open woods, with clearings
    for a in (0, 1, 2):
        for b in (0, 1, 2):
            v[2 * ty + a, 2 * tx + b] = True
    gro[v & np.any([is_(gro, q) for q in (SPARSE, MEDF, LOWF, WILD)], 0)] = SPARSE
    g = t(gro); print(f"forest: {int(D.sum())} tiles planted, roads kept {len(first)} between towns, {len(pts)} places kept open, province borders closed {len(gone)} of {len(was)}")
    for n in SHARE:
        m = is_(c, globals()[n]) & land; print(f"  {n}: dense forest {100 * (is_(g, DENSE) & m).sum() / m.sum():.0f}%, open forest {100 * (is_(g, SPARSE) & m).sum() / m.sum():.0f}% of the land")
    assert (np.any([is_(g, q) for q in IMPG], 0) == (imp | D)).all() and not gone, f"borders closed: {len(gone)}"
    return D


def up_(D, shape):
    v = np.zeros(shape, bool); v[1::2, 1::2] = D; return v


def grow_box(a, b):
    ys, xs = np.where(a | b); s = (slice(max(0, ys.min() - 12), ys.max() + 13), slice(max(0, xs.min() - 12), xs.max() + 13)); return s, s
