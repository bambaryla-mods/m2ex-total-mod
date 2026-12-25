"""Two repairs on Middle-earth's southern edge (user 2026-12-18: "Dor En-Ernil has weird mountains", "Andrast river is spotty").
  peaks  world_build.py took impassable ridges for leftovers of the old ice frame and flattened them to a table (height 26)
         with single spikes left: they come back from the old map (real ice leftovers hold permafrost, these hold none)
  river  the old coast of Andrast, now joined to Brazil, was a chain of puddles: they are filled, and one river with fords
         runs along it from the western sea to Andrast Cape.
  inlet  from there on it is sea again, an arm of the Bay of Belfalas, so the harbours of Andrast Cape and Andrast work
         (user: "yes, make the sea inlet so the harbours work"). On foot Brazil is reached west of the cape's harbour.
Called by world_relief.py on its input."""
import os
import numpy as np
from scipy import ndimage
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
import worldlib as wl
from worldlib import *
import proj as P
S8 = np.ones((3, 3), bool); edt = ndimage.distance_transform_edt; BEACH = (255, 255, 255)
BOX = (slice(930, 982), slice(1160, 1256)); POOLS = ((1223, 963), (1200, 963)); FORD_EVERY = 4


def ice_chip(meV, lnd, south, cli, gro):
    """world_build.py's leftovers of the old ice frame: patches that hold permafrost"""
    core = meV & lnd & south & (is_(cli, PERMA) | is_(cli, SNOWMT) | is_(gro, IMPASS)); lab, _ = ndimage.label(core, structure=S8); k = np.unique(lab[core & is_(cli, PERMA)]); return core & np.isin(lab, k[k > 0]), core


def peaks(hei, gro, cli, meV, src):
    VH, VW = meV.shape; ys, xs = np.where(meV); old = []
    for f in ("map_heights.tga", "map_ground_types.tga", "map_climates.tga"):
        o = wl.tga_read(os.path.join(src, f))[0]; a = np.zeros((VH, VW, 3), np.uint8); a[ys, xs] = o[ys - 2 * P.MDY, xs - 2 * P.MDX]; old.append(a)
    h, g, c = old; lnd = meV & ~((h[..., 0] == 0) & (h[..., 1] == 0)); south = np.arange(VH)[:, None] / 2 > P.MDY + 760
    ice, core = ice_chip(meV, lnd, south, c, g); dil = lambda m: ndimage.binary_dilation(m, iterations=2) & lnd
    back = dil(core) & ~dil(ice) & ~((hei[..., 0] == 0) & (hei[..., 1] == 0))
    for a, b in zip((hei, gro, cli), old):
        a[back] = b[back]
    print("seam: flattened ridges restored", int(back.sum()), "vertices")


def river(hei, gro, cli, reg, fea):
    TH, TW = reg.shape[:2]; vs = (hei[..., 0] == 0) & (hei[..., 1] == 0); sea = is_(reg, SEA_R); lab, _ = ndimage.label(sea, structure=S8); z = np.bincount(lab.ravel()); z[0] = 0
    box = np.zeros((TH, TW), bool); box[BOX] = True; pool = np.isin(lab, [lab[y, x] for x, y in POOLS]) & sea; assert pool.any() and z[lab[pool]].max() < 60
    small = sea & box & (z[lab] < 60) & ~pool; wet = np.zeros((TH, TW), bool)                                          # tiles the old channel touches
    for a in (0, 1, 2):
        for b in (0, 1, 2):
            wet |= vs[a::2, b::2][:TH, :TW]
    big = sea & ~small & ~pool; wet &= box & ~big
    # ---- puddles become land
    stay = np.zeros_like(vs); yy, xx = np.where(big | pool | is_(reg, PORT))
    for a in (0, 1, 2):
        for b in (0, 1, 2):
            stay[2 * yy + a, 2 * xx + b] = True
    vb = np.zeros_like(vs); vb[2 * BOX[0].start:2 * BOX[0].stop, 2 * BOX[1].start:2 * BOX[1].stop] = True
    fill = vs & vb & ~stay; now = vs & ~fill; shore = vb & ~now & is_(gro, BEACH) & (edt(~now) > 2.5); good = ~vs & ~is_(gro, BEACH) & ~is_(gro, IMPASS) & ~is_(gro, MNT_LO) & ~is_(gro, MNT_HI) & ~is_(gro, HILLS) & ~is_(gro, DENSE) & ~is_(gro, SEA_SH) & ~is_(gro, SEA_DEEP)
    _, (iy, ix) = edt(~good, return_indices=True); m = fill | shore | (vb & ~now & (is_(gro, SEA_SH) | is_(gro, SEA_DEEP))); gro[m] = gro[iy[m], ix[m]]; cli[m] = cli[iy[m], ix[m]]; hei[fill] = 2
    land_t = ~sea & ~is_(reg, PORT) & ~is_(reg, SETTLE) & ~is_(reg, WASTE); _, (iy, ix) = edt(~land_t, return_indices=True); reg[small] = reg[iy[small], ix[small]]
    # ---- the river, sea to sea
    imp = np.any([is_(gro[1::2, 1::2], c) for c in IMPG], 0); old = fea.any(-1); town = is_(reg, SETTLE) | is_(reg, PORT); near = ndimage.binary_dilation(town, structure=S8)
    h = hei[1::2, 1::2, 0].astype(float); d = edt(~wet)[BOX]; ok = (box & ~big & ~town)[BOX]; cost = (.25 + .9 * d + h[BOX] / 25 + np.where(imp[BOX], 3, 0) + np.where(old[BOX], 25, 0) + np.where(near[BOX], 6, 0) + np.where(pool[BOX], .05, 0))
    BH, BW = ok.shape; touch = ndimage.binary_dilation(big, structure=ndimage.generate_binary_structure(2, 1))[BOX] & ok; idx = np.arange(BH * BW).reshape(BH, BW); R, C, V = [], [], []
    for a, b in (((slice(None), slice(0, -1)), (slice(None), slice(1, None))), ((slice(0, -1), slice(None)), (slice(1, None), slice(None)))):
        q = ok[a] & ok[b]; R.append(idx[a][q]); C.append(idx[b][q]); V.append((cost[a] + cost[b])[q] / 2)
    gr = csr_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), shape=(BH * BW,) * 2); bl = lab[BOX]; w_, e_ = [np.zeros((BH, BW), bool) for _ in (0, 1)]
    ids = [int(k) for k in np.unique(bl[big[BOX]])]; ids.sort(key=lambda k: np.where(bl == k)[1].mean()); assert len(ids) == 2, ids       # the western sea, the bay
    for m_, k_ in ((w_, ids[0]), (e_, ids[1])):
        m_ |= ndimage.binary_dilation(lab == k_, structure=ndimage.generate_binary_structure(2, 1))[BOX] & touch
    # by way of the tip of the cape and the two pools
    stops = [np.where(w_.ravel())[0], (972 - BOX[0].start) * BW + 1169 - BOX[1].start, *[(y - BOX[0].start) * BW + x - BOX[1].start for x, y in POOLS[::-1]], np.where(e_.ravel())[0]]; path = []
    for s, t in zip(stops[:-1], stops[1:]):
        src = np.atleast_1d(s) if not path else np.array([path[-1]]); dist, pred, _ = dijkstra(gr, directed=False, indices=src, return_predecessors=True, min_only=True); t = np.atleast_1d(t); k = t[dist[t].argmin()]; assert np.isfinite(dist[k]); seg = []
        while k >= 0:
            seg.append(int(k)); k = pred[k]
        path += seg[::-1][1 if path else 0:]
    seq = []                                                                                                          # no loops, no 2x2 blocks: shortcut where the line touches itself
    for k in path:
        p = (k // BW + BOX[0].start, k % BW + BOX[1].start); hit = [i for i, q in enumerate(seq[:-1]) if abs(q[0] - p[0]) + abs(q[1] - p[1]) <= 1]
        if hit:
            seq = seq[:hit[0] + 1]
        if not seq or seq[-1] != p:
            seq.append(p)
    runs, run = [], []
    for p in seq:                                                                                                     # a run starts and ends one tile into the water
        if pool[p]:
            if len(run) > 1 or (run and not runs):
                runs.append(run + [p])
            run = [p]
        else:
            run.append(p)
    runs.append(run); NB = ((0, 1), (1, 0), (0, -1), (-1, 0)); n = f = 0

    def sea_next(p, not_):
        return next(((p[0] + a, p[1] + b) for a, b in NB if big[p[0] + a, p[1] + b] and (p[0] + a, p[1] + b) != not_), None)
    runs[0] = [sea_next(runs[0][0], None)] + runs[0]; assert runs[0][0] is not None and len(runs) == 3, len(runs)
    arm = [p for r_ in runs[1:] for p in r_]; runs = runs[:1]
    allr = {p for r in runs for p in r} | set(map(tuple, np.argwhere(old & box).tolist()))
    for r in runs:
        since = 1
        for i, p in enumerate(r):
            if old[p]:
                continue                                                                                              # joins a river that is there
            straight = 0 < i < len(r) - 1 and (r[i - 1][0] == r[i + 1][0] or r[i - 1][1] == r[i + 1][1]); side = () if not straight else (((p[0] + 1, p[1]), (p[0] - 1, p[1])) if r[i - 1][0] == r[i + 1][0] else ((p[0], p[1] + 1), (p[0], p[1] - 1)))
            good_ = straight and 1 < i < len(r) - 2 and all(not imp[q] and not sea_(q, big, pool) and q not in allr for q in side) and not imp[p]; since += 1
            if good_ and since >= FORD_EVERY:
                fea[p] = FORD; since = 0; f += 1
            else:
                fea[p] = RIVER
            n += 1
        if not old[r[0]]:
            fea[r[0]] = SOURCE
    mine = {p for r_ in runs for p in r_}
    for _ in range(6):                                                                                                # an old mouth beside the new river gets shorter, not doubled
        rv = fea.any(-1); q = np.argwhere(rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:] & ~(old[:-1, :-1] & old[1:, :-1] & old[:-1, 1:] & old[1:, 1:]))
        cut = [(y + a, x + b) for y, x in q.tolist() for a in (0, 1) for b in (0, 1) if (y + a, x + b) not in mine and sum(old[y + a + c, x + b + d] and fea[y + a + c, x + b + d].any() for c, d in NB) <= 1]
        if not cut:
            break
        fea[cut[0]] = 0
    rv = fea.any(-1); b2 = rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:]; b0 = old[:-1, :-1] & old[1:, :-1] & old[:-1, 1:] & old[1:, 1:]; assert not (b2 & ~b0).any(), np.argwhere(b2 & ~b0)
    inlet(hei, gro, cli, reg, fea, arm, big | pool)
    print(f"seam: {int(small.sum())} puddle tiles and {int(fill.sum())} vertices filled, river {n} tiles in {len(runs)} runs with {f} fords")


def inlet(hei, gro, cli, reg, fea, arm, water):
    """sea along the line `arm` (Andrast Cape's pool -> Andrast's pool -> the bay), wider towards the bay"""
    TH, TW = reg.shape[:2]; rng = np.random.default_rng(77); y0, y1, x0, x1 = BOX[0].start, BOX[0].stop, BOX[1].start, BOX[1].stop
    n = ndimage.gaussian_filter(rng.standard_normal((y1 - y0, x1 - x0)), 2.5); n /= n.std(); yy, xx = np.mgrid[y0:y1, x0:x1]; a = np.array(arm); d2 = (yy[..., None] - a[:, 0]) ** 2 + (xx[..., None] - a[:, 1]) ** 2
    k = d2.argmin(-1); d = np.sqrt(d2.min(-1)); t = k / (len(arm) - 1); wide = np.clip(1.45 + 2.2 * t ** 1.5 + .75 * n, 1.42, 4.2)
    town, port = is_(reg, SETTLE), is_(reg, PORT); far = ndimage.distance_transform_cdt(~town, "chessboard") > 2; dig = np.zeros((TH, TW), bool); dig[BOX] = d <= wide; dig &= far & ~port & ~water & ~is_(reg, WASTE)
    land = ~is_(reg, SEA_R) & ~dig; lb, _ = ndimage.label(land); z = np.bincount(lb.ravel()); spot = land & (z[lb] < 12) & ndimage.binary_dilation(dig, structure=S8, iterations=3) & ~town & ~port & ~is_(reg, WASTE); dig |= spot       # no crumbs of land
    reg[dig] = SEA_R; fea[dig] = 0; V = np.zeros(hei.shape[:2], bool); Y, X = np.where(dig); PV = np.zeros_like(V); py, px = np.where(port)
    for i in (0, 1, 2):
        for j in (0, 1, 2):
            V[2 * Y + i, 2 * X + j] = True; PV[2 * py + i, 2 * px + j] = True
    V &= ~PV | ((hei[..., 0] == 0) & (hei[..., 1] == 0)); hei[V] = (0, 0, 244); gro[V] = SEA_SH; cli[V] = SEA_CLI
    vs = (hei[..., 0] == 0) & (hei[..., 1] == 0); box = np.zeros_like(V); box[2 * y0:2 * y1, 2 * x0:2 * x1] = True; dv = edt(~vs); near = box & ~vs & (edt(~V) <= 12)
    h = hei[..., 0].astype(float); low = np.minimum(h, 1 + 2.2 * (dv - 1) + 1.3 * np.maximum(dv - 3, 0) ** 2); hei[near] = np.maximum(np.round(low), 1).astype(np.uint8)[near][:, None]                                                                     # shores climb gently
    nv = ndimage.zoom(n, 2, order=1); shore = np.zeros_like(V); shore[2 * y0:2 * y1, 2 * x0:2 * x1] = nv > -.2; m = shore & ~vs & (dv <= 1.01) & (edt(~V) <= 1.5) & ~np.any([is_(gro, c) for c in IMPG], 0); gro[m] = BEACH
    # bits of a province left on the far shore go to the land next to them
    code = (reg[..., 0].astype(np.int64) << 16) | (reg[..., 1].astype(np.int64) << 8) | reg[..., 2]; non = [(q[0] << 16) | (q[1] << 8) | q[2] for q in NONLAND]; moved = 0
    sl = (slice(y0 - 40, y1 + 60), slice(x0 - 40, x1 + 60)); c = code[sl]
    for q in np.unique(c[ndimage.binary_dilation(dig, structure=S8, iterations=2)[sl]]):
        if q in non:
            continue
        lb, k_ = ndimage.label(c == q, structure=S8); z = np.bincount(lb.ravel()); z[0] = 0
        for i in range(1, k_ + 1):
            if i != z.argmax() and z[i] < 60:
                ring = ndimage.binary_dilation(lb == i, structure=S8) & (lb != i) & ~np.isin(c, non)
                if ring.any():
                    u, w = np.unique(c[ring], return_counts=True); u = u[w.argmax()]; reg[sl][lb == i] = (u >> 16, (u >> 8) & 255, u & 255); c[lb == i] = u; moved += int(z[i])
    sea = is_(reg, SEA_R); lb, _ = ndimage.label(sea); assert all(any(lb[p[1] + i, p[0] + j] == lb[955, 1252] for i, j in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))) for p in POOLS); assert (sea == vs[1::2, 1::2]).all() or not (sea != vs[1::2, 1::2])[BOX].any()
    print(f"seam: inlet {int(dig.sum())} sea tiles, {moved} land tiles changed province")


def sea_(q, big, pool):
    return big[q] or pool[q]
