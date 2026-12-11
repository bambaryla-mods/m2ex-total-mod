"""Build script/ss63/region_outlines.nut: every province's outline as smooth polygons in TILE coordinates.

For the on-map tint (script/ss63/map_tint.nut): the polygons are projected to the screen each frame and filled
with the holder's colour. Reads map_regions.tga (1 px per tile) and descr_regions.txt.

Each province also gets a LABEL line: where its name fits best. lx, ly = its middle; ldx, ldy = from the middle to
the line's east end (half the room along it); lpx, lpy = from the middle to the edge of the room across it. Tiles.

The borders are also listed on their own (arcs): each with the province on either side (b = "" for a coast or the
map edge), so the tint can draw a border once and thicker where two realms meet.

A border between two provinces is traced ONCE (an "arc" between two junction points) and simplified once, so
neighbours share exactly the same points: no gaps and no overlaps between their fills.

Coordinates are the game's: x east, y NORTH (row 0 of the image is the top), a whole number = a tile centre.
usage: python gen_region_outlines.py [--tol 1.5] [--smooth 2]
"""
import os, re, sys, argparse
import numpy as np
from PIL import Image
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument("--tol", type=float, default=1.5, help="Douglas-Peucker tolerance in tiles")
ap.add_argument("--smooth", type=int, default=2, help="Chaikin corner-cutting passes")
ap.add_argument("--post", type=float, default=0.12, help="second Douglas-Peucker pass after the smoothing, in tiles")
ap.add_argument("--min-area", type=float, default=6.0, help="drop loops smaller than this many tiles")
args = ap.parse_args()

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(MOD, "data", "world", "maps", "base")
OUT = os.path.join(MOD, "script", "ss63", "region_outlines.nut")

img = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB")).astype(np.int64)
H, W, _ = img.shape

# descr_regions: unindented line = province name; the first indented line of three ints is its colour
col2name, name, n = {}, None, 0
for line in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1"):
    s = line.rstrip("\r\n")
    if not s.strip() or s.lstrip().startswith(";"):
        continue
    if not s[0].isspace():
        name, n = s.strip(), 0
        continue
    m = re.fullmatch(r"\s*(\d+)\s+(\d+)\s+(\d+)\s*", s)
    if m and name and n == 0:
        n = 1
        col2name[tuple(int(x) for x in m.groups())] = name

names = sorted(set(col2name.values()))
pid = {nm: i + 1 for i, nm in enumerate(names)}            # 0 = sea / nothing

key = img[:, :, 0] * 65536 + img[:, :, 1] * 256 + img[:, :, 2]
L = np.zeros((H, W), dtype=np.int32)
for c, nm in col2name.items():
    L[key == c[0] * 65536 + c[1] * 256 + c[2]] = pid[nm]

# settlement (black) and port (white) pixels belong to the province around them
settle_px = key == 0
PLATE_HALF, PLATE_N, PLATE_S = 5, 1, 3                        # tiles a settlement's name plate keeps clear
special = (key == 0) | (key == 0xFFFFFF)
ys, xs = np.nonzero(special & (L == 0))
for y, x in zip(ys, xs):
    best = {}
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and L[yy, xx] > 0:
                best[L[yy, xx]] = best.get(L[yy, xx], 0) + 1
    if best:
        L[y, x] = max(best, key=best.get)
print(f"map {W}x{H}, {len(names)} provinces, {len(ys)} settlement/port pixels")

P = np.full((H + 2, W + 2), -1, dtype=np.int32)             # padded: -1 outside the map
P[1:-1, 1:-1] = L

# junction vertices: grid points where 3+ labels meet, or two meet diagonally. Vertex (vx, vy) has the cells
# (vy-1, vx-1) (vy-1, vx) (vy, vx-1) (vy, vx) around it, in image coordinates.
a, b, c, d = P[:-1, :-1], P[:-1, 1:], P[1:, :-1], P[1:, 1:]
st = np.sort(np.stack([a, b, c, d], axis=-1), axis=-1)
changes = (st[..., 1:] != st[..., :-1]).sum(axis=-1)
junction = (changes >= 2) | ((a == d) & (b == c) & (a != b))  # (H+1, W+1), indexed [vy, vx]

# directed boundary edges, the province on the right-hand side (clockwise in image coordinates)
edges = {}                                                    # label -> {start vertex: [end vertices]}
def add(mask, sx, sy, ex, ey):
    rs, cs = np.nonzero(mask)
    labs = L[rs, cs]
    for r, cc, lab in zip(rs.tolist(), cs.tolist(), labs.tolist()):
        edges.setdefault(lab, {}).setdefault((cc + sx, r + sy), []).append((cc + ex, r + ey))
C = P[1:-1, 1:-1]
land = C > 0
add(land & (P[:-2, 1:-1] != C), 0, 0, 1, 0)      # top edge, left -> right
add(land & (P[1:-1, 2:] != C), 1, 0, 1, 1)       # right edge, top -> bottom
add(land & (P[2:, 1:-1] != C), 1, 1, 0, 1)       # bottom edge, right -> left
add(land & (P[1:-1, :-2] != C), 0, 1, 0, 0)      # left edge, bottom -> top


def loops_of(lab):
    out = edges[lab]
    loops = []
    while out:
        start = next(iter(out))
        loop, cur, prev = [start], start, None
        while True:
            nxts = out[cur]
            if len(nxts) == 1 or prev is None:
                nxt = nxts.pop()
            else:
                # a pinch (the province touches itself diagonally): take the tightest right turn, so the two
                # sides become separate loops
                din = (cur[0] - prev[0], cur[1] - prev[1])
                def turn(v):
                    do = (v[0] - cur[0], v[1] - cur[1])
                    return din[0] * do[1] - din[1] * do[0]
                nxt = max(nxts, key=turn)
                nxts.remove(nxt)
            if not nxts:
                del out[cur]
            if nxt == start:
                break
            loop.append(nxt)
            prev, cur = cur, nxt
        loops.append(loop)
    return loops


def area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return s / 2


def dp(pts, tol):
    if len(pts) < 3:
        return list(pts)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i0, i1 = stack.pop()
        x0, y0 = pts[i0]
        x1, y1 = pts[i1]
        dx, dy = x1 - x0, y1 - y0
        ln = (dx * dx + dy * dy) ** 0.5
        best, bi = -1.0, -1
        for i in range(i0 + 1, i1):
            px, py = pts[i]
            dist = abs(dx * (py - y0) - dy * (px - x0)) / ln if ln > 0 else ((px - x0) ** 2 + (py - y0) ** 2) ** 0.5
            if dist > best:
                best, bi = dist, i
        if best > tol:
            keep[bi] = True
            stack.append((i0, bi))
            stack.append((bi, i1))
    return [p for p, k in zip(pts, keep) if k]


def chaikin_open(pts, passes):
    for _ in range(passes):
        if len(pts) < 3:
            return pts
        out = [pts[0]]
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            if i > 0:
                out.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            if i < len(pts) - 2:
                out.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        out.append(pts[-1])
        pts = out
    return pts


def chaikin_closed(pts, passes):
    for _ in range(passes):
        if len(pts) < 3:
            return pts
        out = []
        for i in range(len(pts)):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
            out.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            out.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        pts = out
    return pts


def other_side(lab, v0, v1):
    """The label across the boundary edge v0 -> v1 from province lab (0 sea, -1 off the map)."""
    if v0[1] == v1[1]:
        xm = min(v0[0], v1[0])
        cells = ((v0[1] - 1, xm), (v0[1], xm))
    else:
        ym = min(v0[1], v1[1])
        cells = ((ym, v0[0] - 1), (ym, v0[0]))
    for r, c in cells:
        got = L[r, c] if 0 <= r < H and 0 <= c < W else -1
        if got != lab:
            return int(got)
    return -1


arc_cache = {}
arc_sides = {}                                                # arc key -> (label, label across)
def arc(pts, lab=None):
    """Simplified arc between two junctions; the same answer whichever neighbour asks, in either direction."""
    fwd = tuple(pts)
    rev = fwd[::-1]
    flip = rev < fwd
    k = rev if flip else fwd
    got = arc_cache.get(k)
    if got is None:
        got = dp(chaikin_open(dp(list(k), args.tol), args.smooth), args.post)
        arc_cache[k] = got
        if lab is not None:
            arc_sides[k] = (lab, other_side(lab, pts[0], pts[1]))
    return got[::-1] if flip else got


loose_arcs = []                                               # islands: (label, closed ring)
def smooth_loop(loop, lab):
    jidx = [i for i, v in enumerate(loop) if junction[v[1], v[0]]]
    if not jidx:
        # an island on its own: start at the lowest vertex so the cut is stable
        i0 = loop.index(min(loop))
        ring = loop[i0:] + loop[:i0]
        half = len(ring) // 2
        a1 = dp(ring[:half + 1], args.tol)
        a2 = dp(ring[half:] + [ring[0]], args.tol)
        ring2 = chaikin_closed(a1[:-1] + a2[:-1], args.smooth)
        h2 = len(ring2) // 2
        got = dp(ring2[:h2 + 1], args.post)[:-1] + dp(ring2[h2:] + [ring2[0]], args.post)[:-1]
        loose_arcs.append((lab, other_side(lab, loop[0], loop[1]), got + [got[0]]))
        return got
    out = []
    n = len(loop)
    for k, i in enumerate(jidx):
        j = jidx[(k + 1) % len(jidx)]
        seg = [loop[(i + t) % n] for t in range(((j - i) % n or n) + 1)]
        out.extend(arc(seg, lab)[:-1])
    return out


def label_line(lab):
    """Where the province's name goes: a straight line through the deep interior, along the province's long axis."""
    ys_, xs_ = np.nonzero(L == lab)
    y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
    m = np.zeros((y1 - y0 + 2, x1 - x0 + 2), dtype=bool)
    m[1:-1, 1:-1] = L[y0:y1, x0:x1] == lab
    cl, n = ndimage.label(m)
    if n > 1:
        sizes = ndimage.sum(m, cl, range(1, n + 1))
        m = cl == (1 + int(np.argmax(sizes)))
    py, px = np.nonzero(m)
    cxm, cym = px.mean(), py.mean()
    # long axis: PCA of the pixels (image coordinates, y down)
    if len(px) >= 3:
        cov = np.cov(np.stack([px - cxm, py - cym]))
        ev, evec = np.linalg.eigh(cov)
        ax = evec[:, 1]
        ratio = (ev[1] / ev[0]) ** 0.5 if ev[0] > 1e-9 else 99.0
    else:
        ax, ratio = np.array([1.0, 0.0]), 1.0
    if ratio < 1.35:
        ax = np.array([1.0, 0.0])                             # roundish: level text reads best
    if ax[0] < 0:
        ax = -ax
    ang = np.degrees(np.arctan2(-ax[1], ax[0]))               # game coordinates: y north
    if abs(ang) > 65:                                         # near-vertical text is hard to read
        ang = 65.0 if ang > 0 else -65.0
        ax = np.array([np.cos(np.radians(ang)), -np.sin(np.radians(ang))])
    # Keep the name off the settlement's name plate, which hangs just south of the settlement - unless that
    # costs it too much of the room it would have had (the plate is then drawn over the name).
    sy_, sx_ = np.nonzero(settle_px[y0:y1, x0:x1] & (L[y0:y1, x0:x1] == lab))
    free = fit_line(m, ax, cxm, cym)
    if len(sx_):
        m2 = m.copy()
        for qx, qy in zip(sx_ + 1, sy_ + 1):
            m2[max(qy - PLATE_N, 0):qy + PLATE_S + 1, max(qx - PLATE_HALF, 0):qx + PLATE_HALF + 1] = False
        if m2.any():
            clear = fit_line(m2, ax, cxm, cym)
            if clear[2] >= 0.55 * free[2] and clear[3] >= 0.4 * free[3]:
                free = clear
    mx_, my_, ln, across = free
    # crop image coordinates -> game tile coordinates
    gx = mx_ - 1 + x0
    gy = (H - 1) - (my_ - 1 + y0)
    ln, across = max(ln, 1.0), max(across, 1.0)
    c, sn = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    return gx, gy, c * ln / 2, sn * ln / 2, -sn * across / 2, c * across / 2


def fit_line(m, ax, cxm, cym):
    """The label line inside mask m along direction ax: (middle x, middle y, room along, room across)."""
    dt = ndimage.distance_transform_edt(m)
    # anchor: deep inside, near the middle
    deep = dt >= 0.8 * dt.max()
    dy_, dx_ = np.nonzero(deep)
    k = int(np.argmin((dx_ - cxm) ** 2 + (dy_ - cym) ** 2))
    ax0, ay0 = float(dx_[k]), float(dy_[k])
    def run(sign):
        t = 0.0
        while True:
            t2 = t + 0.5
            xx, yy = int(round(ax0 + sign * ax[0] * t2)), int(round(ay0 + sign * ax[1] * t2))
            if not (0 <= yy < m.shape[0] and 0 <= xx < m.shape[1]) or not m[yy, xx]:
                return t
            t = t2
    tp, tm = run(1), run(-1)
    mid = (tp - tm) / 2
    mx_, my_ = ax0 + ax[0] * mid, ay0 + ax[1] * mid
    ln = tp + tm
    # room across the line: the clearance along its middle 60 %
    cl_ = []
    for f in np.linspace(-0.3, 0.3, 9):
        xx, yy = int(round(mx_ + ax[0] * ln * f)), int(round(my_ + ax[1] * ln * f))
        if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1]:
            cl_.append(dt[yy, xx])
    across = 2 * float(np.percentile(cl_, 30)) if cl_ else 1.0
    return mx_, my_, ln, across


def to_game(p):                                               # image vertex -> game tile coordinates
    return (p[0] - 0.5, (H - p[1]) - 0.5)


provinces = []
total_pts = 0
for nm in names:
    lab = pid[nm]
    if lab not in edges:
        provinces.append(None)
        continue
    loops = loops_of(lab)
    loops.sort(key=lambda lp: -abs(area(lp)))
    outer_sign = 1 if area(loops[0]) > 0 else -1
    polys = []
    for lp in loops:
        ar = area(lp)
        if ar * outer_sign <= 0 or abs(ar) < args.min_area:   # holes and specks
            continue
        pts = [to_game(p) for p in smooth_loop(lp, lab)]
        if len(pts) >= 3:
            polys.append(pts)
    if not polys:
        provinces.append(None)
        continue
    xs_ = [p[0] for pl in polys for p in pl]
    ys_ = [p[1] for pl in polys for p in pl]
    lbl = label_line(lab)
    provinces.append({"bb": (min(xs_), min(ys_), max(xs_), max(ys_)), "lbl": lbl, "polys": polys})
    total_pts += sum(len(pl) for pl in polys)

f1 = lambda v: ("%.1f" % v).rstrip("0").rstrip(".") if "." in ("%.1f" % v) else "%.1f" % v
f2 = lambda v: ("%.2f" % v).rstrip("0").rstrip(".") if "." in ("%.2f" % v) else "%.2f" % v
lines = ["// GENERATED by _session_tools/gen_region_outlines.py - do not edit. Province outlines in TILES, game",
         "// coordinates (x east, y north, whole number = tile centre). polys: flat [x, y, x, y, ...] per loop.",
         "// Label line: lx, ly its middle; ldx, ldy to its east end; lpx, lpy to the edge of the room across it.",
         "return {",
         f"  tilesW = {W}",
         f"  tilesH = {H}",
         "  provinces = {"]
for nm, pr in zip(names, provinces):
    if pr is None:
        continue
    polys = ", ".join("[" + ", ".join(f1(v) for p in pl for v in p) + "]" for pl in pr["polys"])
    bb = ", ".join(f1(v) for v in pr["bb"])
    lines.append(f'    "{nm}" : {{ bb = [{bb}], lx = {f1(pr["lbl"][0])}, ly = {f1(pr["lbl"][1])}, ldx = {f2(pr["lbl"][2])}, ldy = {f2(pr["lbl"][3])}, lpx = {f2(pr["lbl"][4])}, lpy = {f2(pr["lbl"][5])}, polys = [{polys}] }}')
lines += ["  }", "  // every border once: a, b = the provinces on either side (b empty: coast or map edge)", "  arcs = ["]
name_of = {v: k for k, v in pid.items()}
kept = {nm for nm, pr in zip(names, provinces) if pr is not None}
n_arcs = 0
def emit_arc(la, lb, pts):
    global n_arcs
    a = name_of.get(la, "")
    b = name_of.get(lb, "")
    if a not in kept:
        a, b = b, ""
    if b not in kept:
        b = ""
    if a == "" or len(pts) < 2:
        return
    flat = ", ".join(f1(v) for p in pts for v in to_game(p))
    lines.append(f'    {{ a = "{a}", b = "{b}", pts = [{flat}] }}')
    n_arcs += 1
for k, pts in arc_cache.items():
    la, lb = arc_sides[k]
    emit_arc(la, lb, pts)
for la, lb, pts in loose_arcs:
    emit_arc(la, lb, pts)
lines += ["  ]", "}", ""]
with open(OUT, "wb") as f:
    f.write("\r\n".join(lines).encode("utf-8"))
print(f"wrote {OUT}: {sum(p is not None for p in provinces)} provinces, {total_pts} points, "
      f"{os.path.getsize(OUT) // 1024} KB, {n_arcs} arcs")
