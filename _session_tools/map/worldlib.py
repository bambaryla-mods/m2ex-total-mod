"""Shared helpers for whole-map terrain passes on the 1674x887 map (2026-11-13).
Layers are numpy arrays, north up: tiles (TH, TW, 3) and vertices (2*TH+1, 2*TW+1, 3); tile (x, row) <-> vertex
block [2*row..2*row+2, 2*x..2*x+2], centre vertex (2*row+1, 2*x+1). Game y = TH - 1 - row.
"""
import os, re, heapq
import numpy as np
from scipy import ndimage

SEA_R, PORT, SETTLE, WASTE = (41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)
NONLAND = {SEA_R, PORT, SETTLE, WASTE}
# the engine's own table (M2EX.exe). Until 2026-12-18 three of them were mixed up here and in the older one-off scripts
# (extend_*, build_middle_earth, polish_*, aland*: their SPARSE is really low fertility): woods came out as bare farmland
WILD, SPARSE, DENSE, HILLS, LOWF, MEDF, HIGHF = (0, 0, 0), (0, 128, 0), (0, 64, 0), (128, 128, 64), (0, 128, 128), (96, 160, 64), (101, 124, 0)
SWAMP, IMPASS, MNT_HI, MNT_LO = (0, 255, 128), (64, 64, 64), (196, 128, 128), (98, 65, 65)
SEA_SH, SEA_DEEP, SEA_CLI, LAKE_CLI = (196, 0, 0), (64, 0, 0), (0, 0, 249), (0, 0, 252)
CONIF, DECID, STEPPE, SANDY, ROCKY, SEMI, TROP, MEDIT, HIGHL, ALPINE, SNOWMT, PERMA = (
    (247, 148, 29), (242, 101, 34), (237, 28, 36), (102, 45, 145), (146, 39, 143), (0, 114, 188), (0, 166, 81),
    (236, 0, 140), (141, 198, 63), (57, 181, 74), (237, 20, 91), (255, 242, 0))
IMPG = (DENSE, MNT_LO, IMPASS, MNT_HI)
RIVER, FORD, SOURCE = (0, 0, 255), (0, 255, 255), (255, 255, 255)
FILES = ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga")


def tga_read(path):
    raw = open(path, "rb").read()
    idlen = raw[0]
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20); off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    return (a.copy() if top else a[::-1].copy()), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header)
    b = a if hdr[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


is_ = lambda a, c: (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2])      # three compares, 5x quicker than all(-1)


class World:
    def __init__(self, base, seed=1):
        self.base = base
        self.L = {f: tga_read(os.path.join(base, f)) for f in FILES}
        self.reg, self.hei, self.gro, self.cli, self.fea = (self.L[f][0] for f in FILES)
        self.TH, self.TW = self.reg.shape[:2]
        self.VH, self.VW = self.hei.shape[:2]
        self.g0 = set(map(tuple, self.gro.reshape(-1, 3).tolist()))
        self.c0 = set(map(tuple, self.cli.reshape(-1, 3).tolist()))
        self.rng = np.random.default_rng(seed)
        self.VY, self.VX = np.mgrid[0:self.VH, 0:self.VW]
        self.report = []
        self._resources()
        self.base_pieces = self.pieces_all()

    def pieces_all(self):
        """passable pieces per province colour (8-connected; rivers without a ford block)"""
        k = (self.reg[..., 0].astype(np.int64) << 16) | (self.reg[..., 1].astype(np.int64) << 8) | self.reg[..., 2]
        u, idx = np.unique(k, return_inverse=True); idx = idx.reshape(k.shape) + 1
        pas = self.tile_land() & ~self.imp_tiles() & ~self.river_block()
        out = {}
        for i, sl in enumerate(ndimage.find_objects(idx)):
            if sl is None:
                continue
            c = (int(u[i] >> 16), int((u[i] >> 8) & 255), int(u[i] & 255))
            if c in NONLAND:
                continue
            m = (idx[sl] == i + 1) & pas[sl]
            out[c] = ndimage.label(m, structure=np.ones((3, 3)))[1]
        return out

    # ---------------------------------------------------------------- noise
    def nz(self, sigma, shape=None):
        shape = shape or (self.VH, self.VW)
        a = ndimage.gaussian_filter(self.rng.standard_normal(shape), sigma)
        return a / a.std()

    def n01(self, sigma, shape=None):
        return np.clip(self.nz(sigma, shape) * 0.3 + 0.5, 0, 1)

    # ---------------------------------------------------------------- masks
    def vsea(self):
        return (self.hei[..., 0] == 0) & (self.hei[..., 1] == 0)

    def tile_land(self):
        return ~self.vsea()[1::2, 1::2][:self.TH, :self.TW]

    def cg(self):
        return self.gro[1::2, 1::2][:self.TH, :self.TW]

    def imp_tiles(self):
        g = self.cg(); m = np.zeros((self.TH, self.TW), bool)
        for c in IMPG:
            m |= is_(g, c)
        return m

    def imp_v(self):
        m = np.zeros((self.VH, self.VW), bool)
        for c in IMPG:
            m |= is_(self.gro, c)
        return m

    def prov_tiles(self):
        m = np.ones((self.TH, self.TW), bool)
        for c in NONLAND:
            m &= ~is_(self.reg, c)
        return m

    def _resources(self):
        p = os.path.join(self.base, "..", "campaign", "imperial_campaign", "descr_strat.txt")
        if not os.path.exists(p):
            p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
        t = open(p, encoding="latin-1").read()
        self.res = [(int(x), self.TH - 1 - int(y)) for x, y in re.findall(r"(?m)^resource\s+\w+,\s*(\d+),\s*(\d+)", t)]

    def protect(self, sett_r=1, port_r=2, res_r=0):
        """tiles that must keep their region colour and stay passable land"""
        k = np.zeros((self.TH, self.TW), bool)
        for y, x in zip(*np.where(is_(self.reg, SETTLE))):
            k[max(0, y - sett_r):y + sett_r + 1, max(0, x - sett_r):x + sett_r + 1] = True
        for y, x in zip(*np.where(is_(self.reg, PORT))):
            k[max(0, y - port_r):y + port_r + 1, max(0, x - port_r):x + port_r + 1] = True
        for x, y in self.res:
            k[max(0, y - res_r):y + res_r + 1, max(0, x - res_r):x + res_r + 1] = True
        return k

    def tiles_to_v(self, t):
        """tile mask -> vertex mask of their full 3x3 blocks"""
        v = np.zeros((self.VH, self.VW), bool)
        tv = t.repeat(2, 0).repeat(2, 1)
        v[:2 * self.TH, :2 * self.TW] |= tv
        v[1:2 * self.TH + 1, 1:2 * self.TW + 1] |= tv
        v[1:2 * self.TH + 1, :2 * self.TW] |= tv
        v[:2 * self.TH, 1:2 * self.TW + 1] |= tv
        return v

    T = lambda self, p: tuple(int(v) for v in self.reg[p])

    def sett_of(self):
        out = {}
        for y, x in zip(*np.where(is_(self.reg, SETTLE))):
            nb = [self.T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            nb = [v for v in nb if v not in NONLAND]
            if nb:
                out[max(set(nb), key=nb.count)] = (int(y), int(x))
        return out

    # ---------------------------------------------------------------- region fixes
    def rehome_orphans(self, colours=None, touched=None):
        """pieces of a province cut off from its settlement go to the neighbour they touch most (or Wasteland).
        touched (tile mask): only pieces overlapping it are handled - exclaves elsewhere (islands, port pockets) stay"""
        so = self.sett_of(); moved = 0
        for c in (colours if colours is not None else list(so)):
            if c not in so:
                continue
            m = is_(self.reg, c); sy, sx = so[c]; m[sy, sx] = True
            lb, k = ndimage.label(m, structure=np.ones((3, 3)))
            if k <= 1:
                continue
            orphan = m & (lb != lb[sy, sx])
            ol, ok_ = ndimage.label(orphan, structure=np.ones((3, 3)))
            for j in range(1, ok_ + 1):
                pc = ol == j
                if touched is not None and not (pc & touched).any():
                    continue
                ring = ndimage.binary_dilation(pc, structure=np.ones((3, 3))) & ~pc
                nbc = [self.T(tuple(q)) for q in np.argwhere(ring)]
                nbc = [v for v in nbc if v not in NONLAND and v != c]
                if nbc:                                   # an island piece with no neighbour stays as it is
                    self.reg[pc] = max(set(nbc), key=nbc.count)
                    moved += int(pc.sum())
        return moved

    def river_block(self):
        f = self.fea
        return is_(f, RIVER) | is_(f, SOURCE)

    def repair_connectivity(self, box=None, label="", min_piece=1, force=()):
        """every province's passable tiles form one piece with its settlement: impassable tiles of the province along
        the cheapest corridor are opened (mountain -> hills/alpine, dense forest -> sparse, impassable -> wild);
        a river in the way gets a ford"""
        so = self.sett_of(); land = self.tile_land(); opened = 0; fords = 0
        now = self.pieces_all()
        for c, (sy, sx) in so.items():
            if box and not (box[0] <= sx < box[1] and box[2] <= sy < box[3]):
                continue
            # only provinces this pass split (more pieces than before), or ones asked for explicitly
            if c not in force and now.get(c, 0) <= self.base_pieces.get(c, 10 ** 6):
                continue
            for _ in range(40):
                mine = is_(self.reg, c); mine[sy, sx] = True
                imp = self.imp_tiles(); rb = self.river_block()
                pas = mine & land & ~imp & ~rb
                pas[sy, sx] = True
                lb, k = ndimage.label(pas, structure=np.ones((3, 3)))
                if k <= 1:
                    break
                main = lb == lb[sy, sx]
                sizes = np.bincount(lb.ravel())
                others = [j for j in range(1, k + 1) if j != lb[sy, sx] and sizes[j] >= min_piece]
                if not others:
                    break
                # Dijkstra from the main piece through the province's own tiles; passable 0, impassable 1, river 1
                cost = np.where(pas, 0.01, 1.0) + np.where(rb, 0.5, 0)
                dist = np.full((self.TH, self.TW), np.inf); prev = {}
                pq = []
                for y, x in zip(*np.where(main)):
                    dist[y, x] = 0; heapq.heappush(pq, (0.0, int(y), int(x)))
                target = np.isin(lb, others)
                hit = None
                while pq:
                    d, y, x = heapq.heappop(pq)
                    if d > dist[y, x]:
                        continue
                    if target[y, x]:
                        hit = (y, x); break
                    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                        q = (y + a, x + b)
                        if 0 <= q[0] < self.TH and 0 <= q[1] < self.TW and mine[q] and land[q]:
                            nd = d + cost[q] * (1.4 if a and b else 1.0)
                            if nd < dist[q]:
                                dist[q] = nd; prev[q] = (y, x); heapq.heappush(pq, (nd, *q))
                if hit is None:
                    # unreachable inside the province: give the pieces to the neighbour they touch most
                    for j in others:
                        pc = (lb == j) & mine
                        ring = ndimage.binary_dilation(pc, structure=np.ones((3, 3))) & ~pc
                        nbc = [self.T(tuple(q)) for q in np.argwhere(ring)]
                        nbc = [v for v in nbc if v not in NONLAND and v != c]
                        if nbc:
                            self.reg[pc] = max(set(nbc), key=nbc.count)
                    continue
                q = hit
                while q in prev:
                    y, x = q
                    if rb[y, x]:
                        self.fea[y, x] = FORD; fords += 1
                    elif imp[y, x]:
                        self.open_tile(y, x); opened += 1
                    q = prev[q]
        self.report.append(f"repair {label}: opened {opened} tiles, {fords} fords")
        return opened

    def open_tile(self, y, x):
        sl = (slice(2 * y, 2 * y + 3), slice(2 * x, 2 * x + 3))
        g = self.gro[sl]; c = self.cli[sl]
        for i in range(3):
            for j in range(3):
                gg = tuple(int(v) for v in g[i, j])
                if gg in (MNT_HI, MNT_LO):
                    g[i, j] = HILLS; c[i, j] = ALPINE
                elif gg == DENSE:
                    g[i, j] = SPARSE
                elif gg == IMPASS:
                    g[i, j] = WILD
        h = self.hei[sl]
        if not ((h[..., 0] == 0) & (h[..., 1] == 0)).any():
            hv = np.minimum(h[..., 0], 150)
            self.hei[sl] = np.stack([hv] * 3, -1)

    # ---------------------------------------------------------------- rivers
    def river_path(self, pts, forbid, cost_extra=None, stop_at=None):
        """4-connected least-cost tile path through the waypoints [(x, row), ...]; forbid = tiles never used
        (stop_at: tiles next to which the path ends, e.g. a main river)"""
        land = self.tile_land()
        base = 1.0 + 0.6 * np.clip(ndimage.gaussian_filter(self.rng.standard_normal((self.TH, self.TW)), 2.0) * 2, -0.9, 3)
        if cost_extra is not None:
            base = base + cost_extra
        path = []
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            dist = {(y0, x0): 0.0}; prev = {}; pq = [(0.0, y0, x0)]; goal = (y1, x1); found = None
            while pq:
                d, y, x = heapq.heappop(pq)
                if d > dist.get((y, x), np.inf):
                    continue
                if (y, x) == goal or (stop_at is not None and stop_at[y, x]):
                    found = (y, x); break
                for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (y + a, x + b)
                    if not (0 <= q[0] < self.TH and 0 <= q[1] < self.TW) or forbid[q]:
                        continue
                    if not land[q] and q != goal:
                        continue
                    nd = d + base[q]
                    if nd < dist.get(q, np.inf):
                        dist[q] = nd; prev[q] = (y, x); heapq.heappush(pq, (nd, *q))
            assert found is not None, f"no river path {pts}"
            seg = [found]
            while seg[-1] in prev:
                seg.append(prev[seg[-1]])
            seg = seg[::-1]
            path += seg if not path else seg[1:]
            if stop_at is not None and stop_at[found]:
                break
        return path

    # ---------------------------------------------------------------- write
    def check_colours(self):
        assert set(map(tuple, self.gro.reshape(-1, 3).tolist())) <= self.g0, "new ground colour"
        assert set(map(tuple, self.cli.reshape(-1, 3).tolist())) <= self.c0, "new climate colour"

    def check_rivers(self):
        rv = self.fea.any(-1)
        b2 = rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:]
        land = self.tile_land()
        wet = rv & ~land
        return int(b2.sum()), int(wet.sum())

    def write(self):
        self.check_colours()
        for f, a in zip(FILES, (self.reg, self.hei, self.gro, self.cli, self.fea)):
            tga_write(os.path.join(self.base, f), a, self.L[f][1], self.L[f][2])


def redraw_borders(W, band, seed=9):
    """region borders inside the tile mask `band` are redrawn by noisy geodesic distance from the regions' tiles
    outside the band (settlement 3x3 and port 5x5 stay put) - the seam step of east_regions.py as a helper"""
    rng = np.random.default_rng(seed)
    reg = W.reg; TH, TW = W.TH, W.TW
    regt = W.prov_tiles()
    elig = regt & band
    fixed = regt & ~elig
    keep = W.protect(sett_r=1, port_r=2, res_r=0) & regt
    for y, x in zip(*np.where(keep & elig)):
        pass
    # settlement 3x3 / port 5x5 take their settlement's colour and are fixed
    for y, x in zip(*np.where(is_(reg, SETTLE))):
        nb = [W.T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if W.T((y + a, x + b)) not in NONLAND]
        if not nb:
            continue
        c = max(set(nb), key=nb.count)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if elig[y + a, x + b]:
                    reg[y + a, x + b] = c; elig[y + a, x + b] = False; fixed[y + a, x + b] = True
    for y, x in zip(*np.where(is_(reg, PORT))):
        nb = {W.T((y + a, x + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)} - NONLAND
        if len(nb) == 1:
            c = nb.pop()
            for a in range(-2, 3):
                for b in range(-2, 3):
                    if 0 <= y + a < TH and 0 <= x + b < TW and elig[y + a, x + b]:
                        reg[y + a, x + b] = c; elig[y + a, x + b] = False; fixed[y + a, x + b] = True
    n2 = ndimage.gaussian_filter(rng.standard_normal((TH, TW)), 3.0); n2 /= n2.std()
    n3 = ndimage.gaussian_filter(rng.standard_normal((TH, TW)), 11.0); n3 /= n3.std()
    stp = np.where(W.imp_tiles(), 2.2, 1.0) * np.exp(0.45 * n2 + 0.75 * n3)
    head = {}; bd = np.full((TH, TW), np.inf); bown = {}; pq = []
    for y, x in zip(*np.where(fixed & ndimage.binary_dilation(elig, structure=np.ones((3, 3))))):
        c = W.T((y, x))
        if c not in head:
            head[c] = float(rng.uniform(0, 9))
        bd[y, x] = head[c]; bown[(int(y), int(x))] = c; heapq.heappush(pq, (head[c], int(y), int(x)))
    while pq:
        d, y, x = heapq.heappop(pq)
        if d > bd[y, x]:
            continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                q = (y + a, x + b)
                if (a or b) and 0 <= q[0] < TH and 0 <= q[1] < TW and elig[q]:
                    nd = d + (1.414 if a and b else 1.0) * stp[q]
                    if nd < bd[q]:
                        bd[q] = nd; bown[q] = bown[(y, x)]; heapq.heappush(pq, (nd, *q))
    nch = 0
    for q, c in bown.items():
        if elig[q] and W.T(q) != c:
            reg[q] = c; nch += 1
    moved = W.rehome_orphans(list(set(bown.values())), touched=ndimage.binary_dilation(band, iterations=2))
    W.report.append(f"borders redrawn: {nch} tiles changed owner, {moved} re-homed")
    return nch


def warp_seam(W, band_v, amp=10.0, sigma=8.0, seed=5, heights=True):
    """break a straight terrain line: inside the vertex mask band_v, ground / climate / heights are resampled from
    smoothly displaced positions (land from land only), so the line wanders and interlocks"""
    rng = np.random.default_rng(seed)
    def f(s):
        a = ndimage.gaussian_filter(rng.standard_normal((W.VH, W.VW)), s); return a / a.std()
    dy = amp * f(sigma) + 0.3 * amp * f(sigma / 3); dx = amp * f(sigma) + 0.3 * amp * f(sigma / 3)
    sy = np.clip(np.round(W.VY + dy), 0, W.VH - 1).astype(int); sx = np.clip(np.round(W.VX + dx), 0, W.VW - 1).astype(int)
    sea = W.vsea()
    m = band_v & ~sea & ~sea[sy, sx]
    g, c, h = W.gro.copy(), W.cli.copy(), W.hei.copy()
    W.gro[m] = g[sy[m], sx[m]]; W.cli[m] = c[sy[m], sx[m]]
    if heights:
        W.hei[m] = h[sy[m], sx[m]]
    W.report.append(f"seam warp: {int(m.sum())} vertices resampled")
    return m


def meander_cost(W, pts, amp=2.2, wave=10.0, seed=3, weight=7.0):
    """tile cost field that is cheap along a smooth meandering curve through the waypoints [(x, row), ...]:
    Catmull-Rom spline + sinusoidal meanders with drifting phase; use as cost_extra for World.river_path"""
    rng = np.random.default_rng(seed)
    P = np.array(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    cur = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        nseg = max(8, int(np.hypot(*(p2 - p1)) * 4))
        for t in np.linspace(0, 1, nseg, endpoint=False):
            t2, t3 = t * t, t * t * t
            cur.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    cur.append(P[-2]); cur = np.array(cur)
    seg = np.diff(cur, axis=0); L = np.hypot(seg[:, 0], seg[:, 1]); s = np.concatenate([[0], np.cumsum(L)])
    tang = np.vstack([seg, seg[-1:]]); tang /= np.maximum(np.hypot(tang[:, 0], tang[:, 1]), 1e-9)[:, None]
    nrm = np.stack([-tang[:, 1], tang[:, 0]], -1)
    ph = np.cumsum(rng.normal(0, 0.08, len(s))); am = amp * (0.6 + 0.4 * np.abs(np.sin(s / (3.1 * wave) + rng.uniform(0, 6))))
    off = am * np.sin(2 * np.pi * s / wave + ph)
    off[:6] *= np.linspace(0, 1, 6); off[-6:] *= np.linspace(1, 0, 6)
    C = cur + nrm * off[:, None]
    line = np.zeros((W.TH, W.TW), bool)
    for x, y in C:
        yi, xi = int(round(y - 0.5)), int(round(x - 0.5))
        if 0 <= yi < W.TH and 0 <= xi < W.TW:
            line[yi, xi] = True
    d = ndimage.distance_transform_edt(~line)
    return weight * d


def ragged_coast(W, box_v, amp=5.0, sigma=6.0, seed=8):
    """make a straight coastline irregular inside the vertex mask box_v: land / sea re-thresholded on the signed
    distance to the coast + smooth noise; region tiles follow their centre vertex (settlements/ports kept)"""
    rng = np.random.default_rng(seed)
    def f(s):
        a = ndimage.gaussian_filter(rng.standard_normal((W.VH, W.VW)), s); return a / a.std()
    sea = W.vsea(); land = ~sea
    sd = ndimage.distance_transform_edt(land) - ndimage.distance_transform_edt(sea)
    nl = (sd + amp * f(sigma) + 0.25 * amp * f(sigma / 3)) > 0
    # no crumbs: tiny islands and ponds the noise would leave are dropped
    lb, k = ndimage.label(nl & box_v); szl = np.bincount(lb.ravel()); szl[0] = 10 ** 9
    nl &= ~((szl[lb] < 60) & (lb > 0) & ~land)
    lb, k = ndimage.label(~nl & box_v); szl = np.bincount(lb.ravel()); szl[0] = 10 ** 9
    nl |= (szl[lb] < 60) & (lb > 0) & land
    prot_v = W.tiles_to_v(W.protect(sett_r=2, port_r=3, res_r=1))
    to_land = box_v & nl & sea & ~prot_v
    to_sea = box_v & ~nl & land & ~prot_v
    _, (ly, lx) = ndimage.distance_transform_edt(sea, return_indices=True)
    W.gro[to_land] = W.gro[ly[to_land], lx[to_land]]; W.cli[to_land] = W.cli[ly[to_land], lx[to_land]]
    for c, to in ((MNT_HI, HILLS), (MNT_LO, HILLS), (DENSE, SPARSE)):
        W.gro[to_land & is_(W.gro, c)] = to
    W.hei[to_land] = (3, 3, 3)
    W.hei[to_sea] = (0, 0, 240); W.gro[to_sea] = SEA_SH; W.cli[to_sea] = SEA_CLI
    sea = W.vsea()
    dsh = ndimage.distance_transform_edt(~sea)
    near = box_v & ~sea & (dsh <= 3)
    hv = np.minimum(W.hei[..., 0], 1 + 2 * dsh).astype(np.uint8)
    W.hei[near] = np.stack([hv] * 3, -1)[near]
    cv = sea[1::2, 1::2][:W.TH, :W.TW]
    bt = box_v[1::2, 1::2][:W.TH, :W.TW]
    pt = W.protect(sett_r=2, port_r=3, res_r=1)
    prov = W.prov_tiles() | is_(W.reg, WASTE)
    _, (py, px) = ndimage.distance_transform_edt(~prov, return_indices=True)
    a = bt & ~cv & is_(W.reg, SEA_R) & ~pt
    W.reg[a] = W.reg[py[a], px[a]]
    b = bt & cv & prov & ~pt
    W.reg[b] = SEA_R
    W.report.append(f"ragged coast: {int(to_land.sum())} v to land, {int(to_sea.sum())} v to sea; tiles {int(a.sum())} land, {int(b.sum())} sea")
