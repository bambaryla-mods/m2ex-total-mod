"""Passes (user 2026-12-18: "you placed a bunch of settlements in the mountains that are unreachable", "andes are impassable
from darien to apure"). Armies move side to side only: they do not squeeze diagonally between two blocked tiles. The first
builder thought they do, so its one-tile passes were often cut at the corners.
  1. corner contacts between passable tiles inside mountains are opened (they were meant to be ways)
  2. every town reaches every other one on its landmass, moving side to side and not through a town (new fords if needed)
  3. the real valleys and crossings of the Andes
  4. the ways between neighbouring towns are at least 3 tiles wide in the mountains, with the land sloping down to them
The Ural wall keeps its two gates, Middle-earth its DaC relief. Called by world_relief.py, before the forests."""
import os, re
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse import csgraph
from worldlib import *
import proj as P
HERE = os.path.dirname(os.path.abspath(__file__)); S8 = np.ones((3, 3), bool); t = lambda a: a[1::2, 1::2]
G = ndimage.gaussian_filter; edt = ndimage.distance_transform_edt
# name, half width of the open floor in tiles, lon/lat points
ANDES = [("Magdalena valley", 2.2, [(-74.4, 9.2), (-73.9, 7.6), (-74.5, 6.2), (-74.8, 4.6), (-75.2, 3.1), (-75.9, 2.1)]),
         ("Cauca valley", 2.0, [(-75.2, 8.1), (-75.7, 6.4), (-75.7, 5.1), (-76.2, 4.1), (-76.5, 3.2), (-76.6, 2.5)]),
         ("Quindio", 1.3, [(-75.9, 4.5), (-75.0, 4.3)]), ("Cucuta-Tachira", 1.8, [(-73.8, 8.2), (-72.6, 8.0), (-72.1, 7.7), (-71.2, 7.4)]),
         ("Catatumbo", 1.6, [(-72.5, 7.9), (-72.3, 9.0)]), ("Bogota-Girardot", 1.4, [(-74.1, 4.6), (-74.8, 4.3)]), ("Bogota-Villavicencio", 1.4, [(-74.1, 4.6), (-73.2, 4.0)]),
         ("Altiplano", 1.6, [(-74.1, 4.7), (-73.3, 5.5), (-72.9, 5.8)]), ("Sogamoso-Yopal", 1.3, [(-72.9, 5.8), (-72.0, 5.1)]), ("Merida", 1.3, [(-71.4, 9.4), (-70.8, 8.9), (-70.1, 8.5)]),
         ("Florencia", 1.3, [(-75.9, 2.1), (-75.2, 1.5)]), ("Pasto", 1.5, [(-76.6, 2.5), (-77.2, 1.3), (-77.8, .6), (-78.4, -.2)]),
         ("Santa Marta west", 1.3, [(-74.0, 11.0), (-74.6, 10.5)]), ("Santa Marta east", 1.3, [(-74.0, 11.0), (-73.0, 11.2), (-72.1, 11.0)]),
         # from Quito down to Chile (user 2026-12-18): the highland road, the coast road and the crossings
         ("highland road north", 1.5, [(-78.5, -.2), (-78.7, -1.7), (-79.0, -2.9), (-79.2, -4.0), (-78.5, -7.2), (-76.2, -9.9), (-75.2, -12.1), (-74.2, -13.2), (-72.0, -13.5)]),
         ("highland road south", 1.5, [(-72.0, -13.5), (-70.0, -15.8), (-68.7, -16.6), (-67.1, -18.0), (-65.8, -19.6), (-65.4, -22.5), (-65.4, -24.8)]),
         ("coast of Peru", 1.5, [(-80.3, -3.9), (-79.7, -6.7), (-78.9, -8.1), (-77.2, -11.5), (-76.1, -13.7), (-74.9, -14.9), (-73.3, -16.2), (-71.7, -17.1), (-70.2, -18.5)]),
         ("coast of Chile", 1.4, [(-70.2, -18.5), (-70.0, -20.8), (-70.2, -23.6), (-70.3, -27.2), (-71.1, -29.9), (-71.2, -32.5), (-70.8, -33.5), (-71.5, -35.4), (-72.3, -37.5)]),
         ("Guayaquil-Cuenca", 1.3, [(-79.7, -2.4), (-79.0, -2.9)]), ("Porculla", 1.3, [(-79.8, -5.7), (-79.2, -5.8), (-78.2, -5.5)]), ("Huanuco-Tingo Maria", 1.3, [(-76.2, -9.9), (-75.2, -9.0)]),
         ("Ticlio", 1.3, [(-76.9, -12.0), (-75.9, -11.6), (-74.9, -10.9)]), ("Abancay", 1.3, [(-74.9, -14.8), (-73.0, -13.8), (-72.0, -13.5)]), ("Arequipa-Puno", 1.3, [(-72.0, -16.7), (-71.4, -16.3), (-70.0, -15.8)]),
         ("Arica-La Paz", 1.3, [(-70.1, -18.4), (-68.7, -17.0)]), ("Yungas", 1.3, [(-68.4, -16.5), (-67.2, -15.3)]), ("Cochabamba-Santa Cruz", 1.3, [(-67.1, -17.9), (-66.1, -17.5), (-63.8, -17.9)]),
         ("Chuquisaca-Chaco", 1.3, [(-65.8, -19.6), (-64.9, -19.2), (-63.2, -19.9)]), ("Jama", 1.3, [(-70.0, -23.0), (-68.2, -22.9), (-66.8, -23.5), (-65.4, -24.3)]), ("San Francisco", 1.3, [(-70.3, -27.2), (-68.3, -26.9), (-67.2, -28.3)]),
         ("Agua Negra", 1.3, [(-71.0, -29.9), (-69.8, -30.2), (-68.6, -30.4)]), ("Uspallata", 1.4, [(-70.7, -33.1), (-70.0, -32.8), (-68.8, -32.9)]), ("Pehuenche", 1.3, [(-71.4, -35.6), (-70.4, -36.0), (-69.3, -35.8)]),
         ("Pino Hachado", 1.4, [(-72.3, -38.4), (-70.9, -38.7), (-69.8, -38.8)]), ("Puyehue", 1.4, [(-72.8, -40.6), (-71.6, -40.7), (-70.6, -40.9)]), ("Coyhaique", 1.3, [(-72.6, -45.4), (-71.4, -45.6), (-70.6, -45.6)])]


def grid(ok, cost):
    """side-to-side graph over the ok tiles"""
    TH, TW = ok.shape; idx = np.arange(TH * TW).reshape(TH, TW); R, C, V = [], [], []
    for a, b in (((slice(0, TH), slice(0, TW - 1)), (slice(0, TH), slice(1, TW))), ((slice(0, TH - 1), slice(0, TW)), (slice(1, TH), slice(0, TW)))):
        m = ok[a] & ok[b]; R.append(idx[a][m]); C.append(idx[b][m]); V.append((cost[a][m] + cost[b][m]) / 2)
    R, C, V = map(np.concatenate, (R, C, V)); return sparse.csr_matrix((V, (R, C)), (TH * TW,) * 2), R, C, V


def carve(hei, gro, cli, reg, fea, skip, gates, calm, nz):
    TH, TW = reg.shape[:2]; sea = t((hei[..., 0] == 0) & (hei[..., 1] == 0)); town, port = is_(reg, SETTLE), is_(reg, PORT)
    land = ~sea & ~is_(reg, SEA_R) & ~is_(reg, WASTE) & ~port; riv = is_(fea, RIVER) | is_(fea, SOURCE); ford = is_(fea, FORD); skip = t(skip)
    imp = np.any([is_(t(gro), q) for q in IMPG], 0); imp0 = imp.copy(); n1, n2, n3 = t(nz(4)), t(nz(8)), t(nz(16))
    # the Ural wall: nothing may be opened there
    src = open(os.path.join(HERE, "world_ural.py"), encoding="utf-8").read(); q = np.array([P.fwd(*map(float, m)) for m in re.findall(r"\((\d+\.\d), (\d+\.\d)\)", src[src.index("CREST = "):src.index("GATES = ")])])
    line = np.zeros((TH, TW), bool)
    for (xa, ya), (xb, yb) in zip(q[:-1], q[1:]):
        for s in np.linspace(0, 1, 200):
            line[int(np.clip(ya + (yb - ya) * s, 0, TH - 1)), int(np.clip(xa + (xb - xa) * s, 0, TW - 1))] = True
    wall = imp & (edt(~line) < 60); lw, _ = ndimage.label(imp, structure=S8); wall |= np.isin(lw, np.unique(lw[line & imp & (lw > 0)])) & (edt(~line) < 90)
    can = land & ~skip & ~wall; new = np.zeros((TH, TW), bool); fords = np.zeros((TH, TW), bool)
    free = lambda: land & ~imp & ~riv & ~town
    strait = riv & ~is_(fea, SOURCE) & ((np.roll(riv | ford, 1, 0) & np.roll(riv | ford, -1, 0) & ~np.roll(riv | ford, 1, 1) & ~np.roll(riv | ford, -1, 1)) | (np.roll(riv | ford, 1, 1) & np.roll(riv | ford, -1, 1) & ~np.roll(riv | ford, 1, 0) & ~np.roll(riv | ford, -1, 0)))

    def dig(m):
        nonlocal imp
        r = m & riv; fords[r] = True; riv[r] = False; m = m & imp; assert not (m & ~can).any(); imp &= ~m; new[m] = True
    # ------------------------------------------------ 1. corners
    n = 0; w = imp & can; rng = np.random.default_rng(5)
    for dx in (1, -1):
        a = (slice(0, TH - 1), slice(max(0, -dx), TW - max(0, dx))); b = (slice(1, TH), slice(max(0, dx), TW - max(0, -dx)))
        pas = land & ~imp & ~riv; pa, pb = pas[a], pas[b]; c1, c2 = (slice(0, TH - 1), b[1]), (slice(1, TH), a[1])
        both = pa & pb & ~pas[c1] & ~pas[c2]; m1 = both & w[c1]; m2 = both & ~m1 & w[c2]; z = np.zeros((TH, TW), bool); z[c1] |= m1; z[c2] |= m2; dig(z); n += int(z.sum())
    print("passes: corners opened", n)
    # ------------------------------------------------ 2. every town on its landmass
    h = t(hei)[..., 0].astype(np.float32); body, _ = ndimage.label(land | port, structure=S8); ty, tx = np.where(town); flat = lambda y, x: y * TW + x

    def state():
        lab, _ = ndimage.label(free()); lab = np.pad(lab, 1); z = np.bincount(lab.ravel()); z[0] = 0
        nb = np.stack([lab[ty + 1 + a, tx + 1 + b] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]); return lab[1:-1, 1:-1], nb[z[nb].argmax(0), np.arange(len(ty))], z
    for _ in range(8):
        lab, own, z = state(); todo = []; seed = np.zeros((TH, TW), bool); bt = body[ty, tx]
        for b in np.unique(bt):
            ks = own[bt == b]; cnt = np.bincount(ks, minlength=len(z)); cnt[0] = 0; main = cnt.argmax() if cnt.any() else 0; todo += [i for i in np.where(bt == b)[0] if own[i] != main]; seed |= (lab == main) & (main > 0)
        if not todo:
            break
        ok = free() | (imp & can & ~riv) | (strait & riv & ~skip & ~wall) | town; cost = np.where(imp, 1 + h / 140, .03) + np.where(riv, 5, 0) + np.where(town, 60, 0); gr, *_r = grid(ok, cost)
        dist, pred, _s = csgraph.dijkstra(gr, directed=False, indices=np.where(seed.ravel())[0], return_predecessors=True, min_only=True); m = np.zeros(TH * TW, bool); left = []
        for i in todo:
            k = flat(ty[i], tx[i])
            if not np.isfinite(dist[k]):
                left.append(i); continue
            while k >= 0:
                m[k] = True; k = pred[k]
        dig(m.reshape(TH, TW) & ~town); print(f"  towns cut off {len(todo)}, no way over land {len(left)}")
        if len(left) == len(todo):
            break
    island = {(int(tx[i]), int(ty[i])) for i in left} if todo else set()
    # ------------------------------------------------ 3. the Andes
    floor = np.zeros((TH, TW), bool); pass_ = np.zeros((TH, TW), bool); ends = set()
    for name, wd, pts in ANDES:
        for (a, b), (c, d) in zip(pts[:-1], pts[1:]):
            (xa, ya), (xb, yb) = (tuple(int(round(v)) for v in P.fwd(*p)) for p in ((a, b), (c, d))); y0, y1, x0, x1 = min(ya, yb) - 14, max(ya, yb) + 15, min(xa, xb) - 14, max(xa, xb) + 15; sl = (slice(y0, y1), slice(x0, x1))
            ok = (can | free())[sl] & (~riv | strait)[sl] & ~town[sl]; yy, xx = np.mgrid[y0:y1, x0:x1]; L_ = max(np.hypot(xb - xa, yb - ya), 1); off = abs((xx - xa) * (yb - ya) - (yy - ya) * (xb - xa)) / L_
            cost = (1 + .05 * off + h[sl] / 120 + np.where(imp[sl], .4, 0) + np.where(riv[sl], 8, 0)) * np.exp(.55 * n1[sl] + .45 * n2[sl]); gr, *_r = grid(ok, cost); o = np.argwhere(ok); near = lambda y, x: o[((o - (y - y0, x - x0)) ** 2).sum(1).argmin()]
            s, e = near(ya, xa), near(yb, xb); w_ = x1 - x0; dist, pred = csgraph.dijkstra(gr, directed=False, indices=s[0] * w_ + s[1], return_predecessors=True); k = e[0] * w_ + e[1]; assert np.isfinite(dist[k]), name; ends |= {(int(v[0]) + y0, int(v[1]) + x0) for v in (s, e)}; m = np.zeros(ok.size, bool)
            while k >= 0:
                m[k] = True; k = pred[k]
            m = m.reshape(ok.shape); z = np.zeros((TH, TW), bool); z[sl] = m; dig(z); pass_ |= z; box = (slice(y0 - 6, y1 + 6), slice(x0 - 6, x1 + 6)); floor[box] |= edt(~z[box]) <= np.maximum(wd + .5 * n2[box], 1.1)
    k = floor & imp & can & ~riv; dig(k);                                          # the rivers keep their fords
    print(f"  Andes: {len(ANDES)} ways, {int(k.sum())} tiles of valley floor")
    # ------------------------------------------------ 4. ways between neighbouring towns, three tiles wide
    pas = free(); wide = ndimage.binary_opening(pas, structure=S8); cost = np.where(wide, 1, 2.2) * np.exp(.3 * n1) + np.where(town, 500, 0); gr, R, C, V = grid(pas | town, cost); srcs = flat(ty, tx)
    dist, pred, own = csgraph.dijkstra(gr, directed=False, indices=srcs, return_predecessors=True, min_only=True); ok = np.isfinite(dist[R]) & np.isfinite(dist[C]) & (own[R] != own[C]); r, c, tot = R[ok], C[ok], dist[R[ok]] + V[ok] + dist[C[ok]]
    key = np.minimum(own[r], own[c]).astype(np.int64) * TH * TW + np.maximum(own[r], own[c]); o = np.lexsort((tot, key)); way = np.zeros(TH * TW, bool)
    for j in o[np.r_[True, np.diff(key[o]) != 0]]:
        for k in (r[j], c[j]):
            while k >= 0 and not way[k]:
                way[k] = True; k = pred[k]
    way = way.reshape(TH, TW); thin = way & ~wide & ~town; k = (edt(~thin) <= np.clip(1.6 + 1.1 * n1, 1.42, 3.7)) & imp & can & ~riv; dig(k);   # uneven edges, never under 3
    print(f"  ways widened: {int(k.sum())} tiles; opened in all {int(new.sum())}, new fords {int(fords.sum())}")
    # ------------------------------------------------ paint: ground cover, climate, sloping sides
    fea[fords] = FORD; V_ = np.zeros(gro.shape[:2], bool); yy, xx = np.where(new)
    for a in (0, 1, 2):
        for b in (0, 1, 2):
            V_[2 * yy + a, 2 * xx + b] = True
    ctr = np.zeros_like(V_); ctr[1::2, 1::2] = True; keep = np.zeros_like(V_); keep[1::2, 1::2] = ~new       # the centres of other tiles stay what they are
    vs = (hei[..., 0] == 0) & (hei[..., 1] == 0); m = V_ & ~keep & ~vs & np.any([is_(gro, q) for q in IMPG], 0); good = ~vs & ~np.any([is_(gro, q) for q in IMPG + (HILLS, SWAMP, (255, 255, 255))], 0) & ~is_(cli, ALPINE) & ~is_(cli, SNOWMT)
    _, (iy, ix) = edt(~good, return_indices=True); jy, jx = (np.round(6 * nz(4)).astype(int) for _ in (0, 1)); gy, gx = np.mgrid[0:gro.shape[0], 0:gro.shape[1]]; gy, gx = (gy + jy).clip(0, gro.shape[0] - 1), (gx + jx).clip(0, gro.shape[1] - 1)
    cov = gro[iy[gy, gx], ix[gy, gx]]; clm = cli[iy, ix]; fl = np.zeros_like(V_); fl[1::2, 1::2] = floor; fl = ndimage.binary_dilation(fl, structure=S8); rocky = nz(5) > np.where(fl, 1.0, -.1)
    gro[m] = np.where(rocky[..., None], np.array(HILLS, np.uint8), cov)[m]; cli[m & (fl | is_(cli, SNOWMT))] = clm[m & (fl | is_(cli, SNOWMT))]
    H_ = hei[..., 0].astype(np.float32); run = np.zeros_like(V_); run[1::2, 1::2] = (way & ndimage.binary_dilation(imp0 & can, structure=S8, iterations=2) & ~skip & ~wall) | new; run = ndimage.binary_dilation(run, structure=S8) & ~vs
    low = G(np.where(run, ndimage.minimum_filter(np.where(vs, 255, H_), 5), 0), 5) / np.maximum(G(run.astype(np.float32), 5), 1e-4); d, (iy, ix) = edt(~run, return_indices=True); lo = low[iy, ix]
    q = np.clip((d - 1) / (7 + 1.5 * nz(5)), 0, 1); q = q * q * (3 - 2 * q); target = np.minimum(H_, lo + np.maximum(H_ - lo, 0) * q); k = calm * (d < 12) * ~vs; H2 = np.maximum(np.round(H_ + (target - H_) * k), 1)
    ch = ~vs & (H2 < H_); hei[ch] = H2[ch].astype(np.uint8)[:, None]; hei[..., :][vs] = hei[vs]
    # ------------------------------------------------ checks
    now = np.any([is_(t(gro), q) for q in IMPG], 0); assert (now == imp).all(), int((now != imp).sum()); assert not (imp & ~imp0).any() and (hei[t2v(skip | wall, hei.shape)] >= 0).all()
    lab, own, z = state(); bt = body[ty, tx]; mains = {b: np.bincount(own[bt == b]).argmax() for b in np.unique(bt)}; bad = [(int(x), int(y)) for x, y, o_, b in zip(tx, ty, own, bt) if o_ != mains[b]]; assert set(bad) <= island, bad; print("  towns only ships reach, besides islands:", bad)
    return new | pass_, ends


def t2v(m, shape):
    v = np.zeros(shape[:2], bool); v[1::2, 1::2] = m; return v
