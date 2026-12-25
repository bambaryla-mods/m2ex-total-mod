"""Cuts the oversized provinces of split_towns.py into smaller ones. MAP PART: writes the new map_regions.tga and split.json
(town tiles, colours, main donors, resource tiles) into an output folder; split_text.py does the text side.
usage: python split_regions.py <out dir> [--base <dir>] [--data split_towns_na]     (reads only; ~30 s)
Inside a group every tile goes to the town with the smallest geodesic distance (noise makes borders wander, rivers and
blocked ground cost more); per-town offsets even out the walkable size. Town 3x3 and port 5x5 stay with their owner."""
import collections, json, os, re, sys
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
HERE = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import worldlib as wl
from worldlib import *
import proj as P, split_towns
S = split_towns.load(sys.argv)
OUT = sys.argv[1]; BASE = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else os.path.join(MOD, "data/world/maps/base")
CAMP = os.path.join(MOD, "data/world/maps/campaign/imperial_campaign")
rng = np.random.default_rng(2412); S8 = np.ones((3, 3), bool)
L = {f: wl.tga_read(os.path.join(BASE, f)) for f in FILES}; reg, hei, gro, cli, fea = (L[f][0] for f in FILES); H, W = reg.shape[:2]
key = (reg[..., 0].astype(int) << 16) | (reg[..., 1].astype(int) << 8) | reg[..., 2]; kk = lambda c: (c[0] << 16) | (c[1] << 8) | c[2]
SK, PK = kk(SETTLE), kk(PORT); NL = [kk(c) for c in NONLAND]
t = open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1").read(); col, prov_of = {}, {}
for m in re.finditer(r"(?m)^(\S+_Province)[ \t]*\r?\n(?:\s*legion[^\n]*\n)?\s*(\S+)[ \t]*\r?\n[^\n]*\n[^\n]*\n\s*(\d+)\s+(\d+)\s+(\d+)", t):
    col[m[2]] = kk((int(m[3]), int(m[4]), int(m[5]))); prov_of[m[2]] = m[1]
assert not [e["sett"] for e in S.NEW if e["sett"] in col], "already split"
name = {v: k for k, v in col.items()}; town = {}
for y, x in zip(*np.where(key == SK)):
    c = collections.Counter(int(v) for v in key[y - 1:y + 2, x - 1:x + 2].ravel() if int(v) in name)
    if c: town[name[c.most_common(1)[0][0]]] = (int(y), int(x))
sea = ((hei[..., 0] == 0) & (hei[..., 1] == 0) & (hei[..., 2] > 0)); g = gro[1::2, 1::2]; bad = np.zeros((H, W), bool)
for c in IMPG + (SWAMP,): bad |= is_(g, c)
riv = fea.any(-1); ford = is_(fea, FORD); landc = ~sea[1::2, 1::2]; walk = landc & ~bad & ~(riv & ~ford)
comp, _ = ndimage.label(walk & (key != SK)); big = np.bincount(comp.ravel()); big[0] = 0; MAIN = big.argmax()
# tiles something already stands on
used = np.zeros((H, W), bool)
for f in ("descr_strat.txt", "campaign_script.txt"):
    for a, b in re.findall(r"(?m)^(?:resource\s+\w+,\s*|(?!;)[^\n;]*?\bx\s+)(\d+)\s*,\s*(?:y\s+)?(\d+)", open(os.path.join(CAMP, f), encoding="latin-1").read()):
        if int(a) < W and int(b) < H: used[H - 1 - int(b), int(a)] = True
nz = lambda s: (lambda a: a / a.std())(ndimage.gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), s))
step = np.exp(0.35 * nz(3) + 0.35 * nz(9)) * np.where(bad, 1.6, 1.0) + np.where(riv, 4.0, 0)
relief = ndimage.maximum_filter(hei[..., 0], 5)[1::2, 1::2].astype(int) - ndimage.minimum_filter(hei[..., 0], 5)[1::2, 1::2]
nosea = ~ndimage.maximum_filter(sea, 7)[1::2, 1::2]; clear = ndimage.minimum_filter((walk & (key != SK) & ~riv).astype(np.uint8), 5) > 0
taken = list(town.values()); new, seeds = {e["sett"]: e for e in S.NEW}, {}
donors = [n for gr in S.GROUPS for n in gr]; dk = [col[n] for n in donors]; inU = np.isin(key, dk); core = ndimage.minimum_filter(inU.astype(np.uint8), 5) > 0
for e in S.NEW:
    wx, wy = e["tile"] or P.fwd(e["lon"], e["lat"]); best = None
    for R in (6, 10, 16, 26):
        ys, xs = np.mgrid[int(wy) - R:int(wy) + R + 1, int(wx) - R:int(wx) + R + 1]; d = np.hypot(xs - wx, ys - wy)
        ok = clear[ys, xs] & nosea[ys, xs] & core[ys, xs] & (comp[ys, xs] == MAIN) & ~used[ys, xs] & (d <= R)
        for ty, tx in taken: ok &= np.hypot(xs - tx, ys - ty) >= 13
        if ok.any():
            sc = d + 0.15 * relief[ys, xs]; sc[~ok] = 1e9; q = np.unravel_index(sc.argmin(), sc.shape); best = (int(ys[q]), int(xs[q])); break
    assert best, ("no tile for", e["sett"], int(wx), int(wy)); seeds[e["sett"]] = best; taken.append(best)
    if R > 6: print("  moved", e["sett"], "by", round(float(np.hypot(best[1] - wx, best[0] - wy)), 1), "tiles")
colours, usedc = {}, set(np.unique(key).tolist()); cr = np.random.default_rng(777); U = np.array([[v >> 16, v >> 8 & 255, v & 255] for v in usedc])
for n in seeds:
    while True:
        c = cr.integers(30, 226, 3)
        if np.abs(U - c).sum(1).min() > 24: break
    U = np.vstack([U, c]); colours[n] = tuple(int(v) for v in c)
nk = key.copy(); info = []
allcol = {**col, **{n: kk(c) for n, c in colours.items()}}; owner_seed = {n: name[int(key[s])] for n, s in seeds.items()}
for gr in S.GROUPS:
    towns_ = gr + [n for n in seeds if owner_seed[n] in gr]; pos = [town.get(n) or seeds[n] for n in towns_]
    M = np.isin(key, [col[n] for n in gr])
    for p in pos: M[p] = True
    ys, xs = np.where(M); y0, y1, x0, x1 = ys.min() - 1, ys.max() + 2, xs.min() - 1, xs.max() + 2; box = (slice(y0, y1), slice(x0, x1))
    m = M[box]; idx = -np.ones(m.shape, int); idx[m] = np.arange(m.sum()); st = step[box]; I, J, V = [], [], []
    for a, b, w in ((0, 1, 1), (1, 0, 1), (1, 1, 1.414), (1, -1, 1.414)):
        A = m[:m.shape[0] - a, max(0, -b):m.shape[1] - max(0, b)]; B = m[a:, max(0, b):m.shape[1] + min(0, b)]; q = A & B
        ia = idx[:m.shape[0] - a, max(0, -b):m.shape[1] - max(0, b)][q]; ib = idx[a:, max(0, b):m.shape[1] + min(0, b)][q]
        sa = st[:m.shape[0] - a, max(0, -b):m.shape[1] - max(0, b)][q]; sb = st[a:, max(0, b):m.shape[1] + min(0, b)][q]; I.append(ia); J.append(ib); V.append(w * (sa + sb) / 2)
    n_ = int(m.sum()); G = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (n_, n_)).tocsr()
    D = dijkstra(G, directed=False, indices=[idx[p[0] - y0, p[1] - x0] for p in pos])
    yy, xx = np.where(m); Y, X = yy + y0, xx + x0; walkm = walk[Y, X]; old = key[Y, X]
    reach = np.isfinite(D).any(0)
    fixed = -np.ones(n_, int)
    for i, (py, px) in enumerate(pos): fixed[(abs(Y - py) <= 1) & (abs(X - px) <= 1)] = i
    ports = []
    for py, px in zip(*np.where(key == PK)):
        own = {int(v) for v in key[py - 1:py + 2, px - 1:px + 2].ravel()} & {col[n] for n in gr}
        if own:
            i = gr.index(name[own.pop()]); fixed[(abs(Y - py) <= 2) & (abs(X - px) <= 2)] = i; ports.append((i, py, px))
    off = np.zeros(len(pos)); tgt = walkm.sum() / len(pos)
    for it in range(60):
        lab = np.where(fixed >= 0, fixed, (D + off[:, None]).argmin(0)); n = np.bincount(lab[walkm & reach], minlength=len(pos)); off = np.clip(off + 1.2 * (n - tgt) / tgt, -11, 11); off -= off.mean()
    # a harbour keeps a 3-wide way to its town
    for i, py, px in ports:
        d = D[i]; near = np.where((abs(Y - py) <= 2) & (abs(X - px) <= 2) & np.isfinite(d))[0]
        if not len(near): continue
        cur = near[d[near].argmin()]
        _, pr = dijkstra(G, directed=False, indices=idx[pos[i][0] - y0, pos[i][1] - x0], return_predecessors=True)
        while cur >= 0:
            lab[(abs(Y - Y[cur]) <= 1) & (abs(X - X[cur]) <= 1) & (fixed < 0)] = i; cur = pr[cur]
    # what cannot be reached (islands) keeps its owner; cut-off pieces go to the neighbour they touch most
    grid = -np.ones(m.shape, int); grid[yy, xx] = np.where(reach, lab, -1)
    if getattr(S, "ISLANDS", False): near_ = ndimage.distance_transform_edt(grid < 0, return_distances=False, return_indices=True); grid = np.where(m, grid[tuple(near_)], -1)
    for _ in range(8):
        moved = 0
        for i, p in enumerate(pos):
            lb, k = ndimage.label(grid == i, S8); home = lb[p[0] - y0, p[1] - x0]
            for j in range(1, k + 1):
                if j == home: continue
                pc = lb == j; ring = grid[ndimage.binary_dilation(pc, S8) & ~pc]; ring = ring[ring >= 0]
                if len(ring): grid[pc] = np.bincount(ring).argmax(); moved += int(pc.sum())
        if not moved: break
    gl = grid[yy, xx]; kv = np.array([allcol[n] for n in towns_]); nk[Y, X] = np.where(gl >= 0, kv[gl], old)
    for i, p in enumerate(pos): nk[p] = SK
    for i, n in enumerate(towns_): info.append((n, int((nk == allcol[n]).sum()), int(((nk == allcol[n]) & walk).sum()), int((key == allcol[n]).sum())))
print(f"{'town':16s} tiles walkable before"); [print(f"{a:16s} {b:6d} {c:6d} {d:6d}") for a, b, c, d in info]
# resources: a free tile 3-10 from the town
res = {}
for n, (y, x) in seeds.items():
    res[n] = []; ys, xs = np.mgrid[y - 10:y + 11, x - 10:x + 11]; d = np.hypot(xs - x, ys - y)
    for r in new[n]["res"]:
        ok = walk[ys, xs] & ~riv[ys, xs] & (nk[ys, xs] == allcol[n]) & ~used[ys, xs] & (d >= 3) & (d <= 10); assert ok.any(), (n, r)
        q = np.argwhere(ok)[rng.integers(ok.sum())]; ry, rx = int(ys[tuple(q)]), int(xs[tuple(q)]); used[ry - 2:ry + 3, rx - 2:rx + 3] = True; res[n].append([r, rx, H - 1 - ry])
out = np.stack([nk >> 16, nk >> 8 & 255, nk & 255], -1).astype(np.uint8)
assert ((nk != key) <= (inU | np.isin(nk, [SK]))).all(), "touched a tile outside the groups"
os.makedirs(OUT, exist_ok=True); wl.tga_write(os.path.join(OUT, "map_regions.tga"), out, L["map_regions.tga"][1], L["map_regions.tga"][2])
json.dump({n: dict(x=s[1], y=s[0], col=list(colours[n]), donor=owner_seed[n], res=res[n]) for n, s in seeds.items()}, open(os.path.join(OUT, "split.json"), "w"), indent=1)
print("written", len(seeds), "new provinces to", OUT)
