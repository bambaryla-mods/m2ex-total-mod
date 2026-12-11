"""Rescale the SS6.3 campaign map 2x (same world, double distances).
usage: python rescale2x.py <mod_root> <out_dir>
Reads the live map from <mod_root>/data/world/maps, writes the converted files into <out_dir>
(mirroring base/ and campaign/imperial_campaign/). Never writes into the mod.

Geometry: regions 510x288 -> 1020x576, vertex layers 1021x577 -> 2041x1153 (old vertex i = new vertex 2i).
Old tile (x,row) -> new block (2x..2x+1, 2row..2row+1). Game y = H-1-row, so old game (x,y) -> new (2x,2y)
lands on sub-tile (2x, 2row+1) of the same block: same region, same terrain.
"""
import sys, os, re
import numpy as np

MOD, OUT = sys.argv[1], sys.argv[2]
MAPS = os.path.join(MOD, "data", "world", "maps")
BASE = os.path.join(MAPS, "base")
CAMP = os.path.join(MAPS, "campaign", "imperial_campaign")
OB = os.path.join(OUT, "base"); OC = os.path.join(OUT, "campaign", "imperial_campaign")
os.makedirs(OB, exist_ok=True); os.makedirs(OC, exist_ok=True)

SEA_R, PORT, SETTLE = (41, 140, 233), (255, 255, 255), (0, 0, 0)


# ---------------------------------------------------------------- TGA io (keeps header fields, new size)
def tga_read(path):
    raw = open(path, "rb").read()
    idlen, cmtype, itype = raw[0], raw[1], raw[2]
    assert cmtype == 0 and itype == 2 and raw[16] == 24, path
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20)
    off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    if not top:
        a = a[::-1]
    return a.copy(), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header)
    h, w = a.shape[:2]
    hdr[12], hdr[13], hdr[14], hdr[15] = w & 255, w >> 8, h & 255, h >> 8
    top = bool(hdr[17] & 0x20)
    b = a if top else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


# ---------------------------------------------------------------- region map
reg, rh, rt = tga_read(os.path.join(BASE, "map_regions.tga"))
H, W = reg.shape[:2]
isS = (reg == SETTLE).all(-1); isP = (reg == PORT).all(-1); isSea = (reg == SEA_R).all(-1)
base_reg = reg.copy()
settlements = list(zip(*np.where(isS)))
ports = list(zip(*np.where(isP)))
for y, x in settlements:
    nb = [tuple(reg[yy, xx]) for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2) if (yy, xx) != (y, x)]
    land = [c for c in nb if c not in (SEA_R, PORT, SETTLE)]
    base_reg[y, x] = max(set(land), key=land.count)
for y, x in ports:
    base_reg[y, x] = SEA_R
reg2 = base_reg.repeat(2, 0).repeat(2, 1)
print(f"regions {W}x{H} -> {reg2.shape[1]}x{reg2.shape[0]}; settlements {len(settlements)}, ports {len(ports)}")

# ---------------------------------------------------------------- vertex layers
hei, hh, ht = tga_read(os.path.join(BASE, "map_heights.tga"))
VH, VW = hei.shape[:2]
assert (VW, VH) == (2 * W + 1, 2 * H + 1)
hi = hei.astype(int)
sea_v = (hi[..., 0] == 0) & (hi[..., 1] == 0) & (hi[..., 2] > 0)
grey = (hi[..., 0] == hi[..., 1]) & (hi[..., 1] == hi[..., 2])
odd = ~(sea_v | grey)
print("heights: sea px", int(sea_v.sum()), "land px", int((grey & ~sea_v).sum()), "odd px", int(odd.sum()))
NVH, NVW = 2 * VH - 1, 2 * VW - 1


def contributors(i, n):
    return [i // 2] if i % 2 == 0 else [i // 2, i // 2 + 1]


# land/sea of every new vertex: majority of its 1/2/4 old contributors; ties -> land when 2:2 diagonal-cross, else
# follow a checkerboard so straight coast steps alternate instead of all growing one way.
rows = [contributors(i, VH) for i in range(NVH)]
cols = [contributors(j, VW) for j in range(NVW)]


def upsample_vertex(a, sea_mask, land_val_fn, sea_val_fn):
    """a: old vertex RGB. Returns new vertex RGB, new sea mask."""
    out = np.zeros((NVH, NVW, 3), np.uint8)
    nsea = np.zeros((NVH, NVW), bool)
    for i in range(NVH):
        ri = rows[i]
        for j in range(NVW):
            cj = cols[j]
            pts = [(r, c) for r in ri for c in cj]
            ns = sum(sea_mask[p] for p in pts)
            nl = len(pts) - ns
            if ns > nl:
                s = True
            elif nl > ns:
                s = False
            else:
                s = ((i // 2 + j // 2) % 2 == 0)
            nsea[i, j] = s
            sel = [p for p in pts if sea_mask[p] == s]
            out[i, j] = sea_val_fn([a[p] for p in sel]) if s else land_val_fn([a[p] for p in sel])
    return out, nsea


def avg_grey(vals):
    v = int(round(sum(int(x[0]) for x in vals) / len(vals)))
    return (v, v, v)


def avg_blue(vals):
    return (0, 0, int(round(sum(int(x[2]) for x in vals) / len(vals))))


def first(vals):
    return vals[0]


hei2, nsea = upsample_vertex(hei, sea_v, avg_grey, avg_blue)
print("new heights", hei2.shape[1], "x", hei2.shape[0], "sea px", int(nsea.sum()))

SEA_DEFAULT = {"map_ground_types.tga": (196, 0, 0), "map_climates.tga": (0, 0, 252), "map_fog.tga": (0, 0, 0)}

# ---------------------------------------------------------------- settlements: least-sea sub-tile of the old tile
new_sea_tile = lambda ty, tx: int(nsea[2 * ty:2 * ty + 3, 2 * tx:2 * tx + 3].sum())
SMAP = {}   # new game (2x,2y) -> chosen new game coords
for y, x in settlements:
    cands = [(new_sea_tile(ty, tx), (ty, tx) != (2 * y + 1, 2 * x), ty, tx) for ty in (2 * y, 2 * y + 1) for tx in (2 * x, 2 * x + 1)]
    s, _, ty, tx = min(cands)
    reg2[ty, tx] = SETTLE
    SMAP[(2 * x, 2 * (H - 1 - y))] = (tx, 2 * H - 1 - ty)
    if s:
        print(f"  settlement old ({x},{H-1-y}) -> ({tx},{2*H-1-ty}) still has {s}/9 sea")
print("settlements moved off the default sub-tile:", sum(1 for k, v in SMAP.items() if k != v))

# ---------------------------------------------------------------- ports: need self <=4/9 sea and a 9/9-sea neighbour (dock)
port_report = []
carved = 0
for y, x in ports:
    nb = [tuple(base_reg[yy, xx]) for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2)
          if 0 <= yy < H and 0 <= xx < W and tuple(base_reg[yy, xx]) != SEA_R]
    owner = max(set(nb), key=nb.count)
    best = None
    for ty in range(2 * y - 1, 2 * y + 3):
        for tx in range(2 * x - 1, 2 * x + 3):
            if tuple(reg2[ty, tx]) != SEA_R:
                continue
            ring = [(yy, xx) for yy in range(ty - 1, ty + 2) for xx in range(tx - 1, tx + 2)
                    if (yy, xx) != (ty, tx) and 0 <= yy < 2 * H and 0 <= xx < 2 * W]
            touch = [tuple(reg2[p]) for p in ring]
            if owner not in touch:
                continue
            # engine: the dock must be an ORTHOGONAL region-sea neighbour whose centre vertex is sea
            orth = [(ty - 1, tx), (ty + 1, tx), (ty, tx - 1), (ty, tx + 1)]
            seas = [(bool(nsea[2 * p[0] + 1, 2 * p[1] + 1]), new_sea_tile(*p), p) for p in orth
                    if 0 <= p[0] < 2 * H and 0 <= p[1] < 2 * W and tuple(reg2[p]) == SEA_R]
            if not seas:
                continue
            self_sea = new_sea_tile(ty, tx)
            dock = max(seas)
            others = any(c not in (SEA_R, owner, SETTLE, PORT) for c in touch)
            outside = not (2 * y <= ty <= 2 * y + 1 and 2 * x <= tx <= 2 * x + 1)
            good_dock = dock[0] and dock[1] >= 6
            key = (others, self_sea > 4, not good_dock, outside, -dock[1], self_sea)
            if best is None or key < best[0]:
                best = (key, ty, tx, dock)
    if best is None:
        port_report.append(f"  !! port ({x},{H-1-y}) no valid sub-tile"); continue
    key, ty, tx, (dcentre, dsea, (dy, dx)) = best
    if key[2]:   # carve the dock block to sea, except the vertices it shares with the port block
        carved += 1
        for vy in range(2 * dy, 2 * dy + 3):
            for vx in range(2 * dx, 2 * dx + 3):
                if 2 * ty <= vy <= 2 * ty + 2 and 2 * tx <= vx <= 2 * tx + 2:
                    continue
                if not nsea[vy, vx]:
                    nsea[vy, vx] = True
                    hei2[vy, vx] = (0, 0, 250)
    reg2[ty, tx] = PORT
    if new_sea_tile(ty, tx) > 4 or key[0]:
        port_report.append(f"  !! port old ({x},{H-1-y}) -> new ({tx},{2*H-1-ty}): {new_sea_tile(ty, tx)}/9 sea, other region={key[0]}")
print(f"ports placed (docks carved: {carved}); problems:", len(port_report)); print(chr(10).join(port_report))

# ground / climates / fog: pick a contributor whose land/sea class matches the new heights pixel
OUTS = {}
for name, seafn in (("map_ground_types.tga", lambda a: (a[..., 1] == 0) & (a[..., 2] == 0) & (a[..., 0] > 0)),
                    ("map_climates.tga", lambda a: (a[..., 0] == 0) & (a[..., 1] == 0) & (a[..., 2] > 0)),
                    ("map_fog.tga", None)):
    a, hd, tl = tga_read(os.path.join(BASE, name))
    assert a.shape[:2] == (VH, VW), name
    m = sea_v if seafn is None else seafn(a.astype(int))
    if seafn is not None:
        print(name, "land/sea mismatch vs heights (old):", int((m != sea_v).sum()))
    out = np.zeros((NVH, NVW, 3), np.uint8)
    for i in range(NVH):
        for j in range(NVW):
            pts = [(r, c) for r in rows[i] for c in cols[j]]
            want = nsea[i, j]
            sel = [p for p in pts if sea_v[p] == want]
            if not sel:   # carved sea next to a port: no sea contributor
                out[i, j] = SEA_DEFAULT[name] if want else a[pts[0]]
                continue
            # prefer a contributor whose own layer class agrees too, then the old TILE CENTRE (odd,odd):
            # every new tile centre has its old tile centre as a contributor, so tile classes are kept exactly
            sel2 = [p for p in sel if m[p] == want] or sel
            sel3 = [p for p in sel2 if p[0] % 2 == 1 and p[1] % 2 == 1] or sel2
            out[i, j] = a[sel3[0]]
    OUTS[name] = (out, hd, tl)

tga_write(os.path.join(OB, "map_heights.tga"), hei2, hh, ht)
for name, (out, hd, tl) in OUTS.items():
    tga_write(os.path.join(OB, name), out, hd, tl)

# roughness 1020x576 (tile grid x2) -> 2040x1152
rou, rh_, rt_ = tga_read(os.path.join(BASE, "map_roughness.tga"))
tga_write(os.path.join(OB, "map_roughness.tga"), rou.repeat(2, 0).repeat(2, 1), rh_, rt_)

# trade routes (all black) and regions
tr, trh, trt = tga_read(os.path.join(BASE, "map_trade_routes.tga"))
tga_write(os.path.join(OB, "map_trade_routes.tga"), tr.repeat(2, 0).repeat(2, 1), trh, trt)

tga_write(os.path.join(OB, "map_regions.tga"), reg2, rh, rt)

# ---------------------------------------------------------------- features: re-rasterise rivers as 1-px lines
fea, fh, ft = tga_read(os.path.join(BASE, "map_features.tga"))
fea2 = np.zeros((2 * H, 2 * W, 3), np.uint8)
RIVER, FORD, SRC = (0, 0, 255), (0, 255, 255), (255, 255, 255)
fi = fea.astype(int)
isriv = (fi == RIVER).all(-1) | (fi == FORD).all(-1) | (fi == SRC).all(-1)
other = (fi.sum(-1) > 0) & ~isriv
for y, x in zip(*np.where(fea.any(-1))):
    fea2[2 * y + 1, 2 * x] = fea[y, x]
links4 = linksd = 0
for y, x in zip(*np.where(isriv)):
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        yy, xx = y + dy, x + dx
        if not (0 <= yy < H and 0 <= xx < W and isriv[yy, xx]):
            continue
        if dy and dx:
            # diagonal link: only if not already joined through a shared orthogonal neighbour
            if isriv[y, xx] or isriv[yy, x]:
                continue
            linksd += 1
        else:
            links4 += 1
        my, mx = (2 * y + 1 + 2 * yy + 1) // 2, (2 * x + 2 * xx) // 2
        if not fea2[my, mx].any():
            fea2[my, mx] = RIVER
print(f"features: river px {int(isriv.sum())} -> {int(((fea2 == RIVER).all(-1) | (fea2 == FORD).all(-1) | (fea2 == SRC).all(-1)).sum())}"
      f" (links: {links4} orthogonal, {linksd} diagonal); other features {int(other.sum())}")
tga_write(os.path.join(OB, "map_features.tga"), fea2, fh, ft)

# ---------------------------------------------------------------- text files
def scale_file(src, dst, pattern, repl, enc="latin-1"):
    t = open(src, encoding=enc, newline="").read()
    t2, n = re.subn(pattern, repl, t)
    open(dst, "w", encoding=enc, newline="").write(t2)
    print(os.path.basename(src), "coords scaled:", n)


dbl = lambda m: str(2 * int(m))
scale_file(os.path.join(BASE, "descr_terrain.txt"), os.path.join(OB, "descr_terrain.txt"),
           r"(?m)(^[ \t]*width[ \t]+)(\d+)(?=[ \t]*\r?$)|(^[ \t]*height[ \t]+)(\d+)(?=[ \t]*\r?$)",
           lambda m: (m.group(1) + dbl(m.group(2))) if m.group(1) else (m.group(3) + dbl(m.group(4))))
G_OLD = tga_read(os.path.join(BASE, "map_ground_types.tga"))[0]
G_NEW = OUTS["map_ground_types.tga"][0]
moved = []


def place(ox, oy):
    """old game coords -> new game coords: the settlement's chosen tile, else the sub-tile whose centre ground
    matches the old tile centre (so coastal characters/fleets keep land/sea and terrain class)."""
    if (2 * ox, 2 * oy) in SMAP:
        return SMAP[(2 * ox, 2 * oy)]
    orow = H - 1 - oy
    want = tuple(G_OLD[2 * orow + 1, 2 * ox + 1])
    for ty, tx in ((2 * orow + 1, 2 * ox), (2 * orow, 2 * ox), (2 * orow + 1, 2 * ox + 1), (2 * orow, 2 * ox + 1)):
        if tuple(G_NEW[2 * ty + 1, 2 * tx + 1]) == want:
            if (ty, tx) != (2 * orow + 1, 2 * ox):
                moved.append((ox, oy))
            return tx, 2 * H - 1 - ty
    moved.append((ox, oy, "nomatch"))
    return 2 * ox, 2 * oy


def xy(m):
    nx, ny = place(int(m.group(2)), int(m.group(4)))
    return f"{m.group(1)}{nx}{m.group(3)}{ny}"
scale_file(os.path.join(CAMP, "descr_strat.txt"), os.path.join(OC, "descr_strat.txt"),
           r"(\bx\s+)(\d+)(\s*,\s*y\s+)(\d+)", xy)
t = open(os.path.join(OC, "descr_strat.txt"), encoding="latin-1", newline="").read()
t, n = re.subn(r"(?m)^(\s*resource\s+\w+,\s*)(\d+)(,\s*)(\d+)", xy, t)
open(os.path.join(OC, "descr_strat.txt"), "w", encoding="latin-1", newline="").write(t)
print("descr_strat resources scaled:", n)
scale_file(os.path.join(CAMP, "campaign_script.txt"), os.path.join(OC, "campaign_script.txt"),
           r"(\bx\s+)(\d+)(\s*,\s*y\s+)(\d+)", xy)
scale_file(os.path.join(CAMP, "descr_events.txt"), os.path.join(OC, "descr_events.txt"),
           r"(?m)^(position\s+)(\d+)(\s*,\s*)(\d+)", xy)

# ---------------------------------------------------------------- sanity: scaled characters on valid tiles
t = open(os.path.join(OC, "descr_strat.txt"), encoding="latin-1").read()
NH = 2 * H
bad = 0
for m in re.finditer(r"\bx\s+(\d+)\s*,\s*y\s+(\d+)", t):
    gx, gy = int(m.group(1)), int(m.group(2))
    ox, oy = gx // 2, gy // 2
    old = tuple(reg[H - 1 - oy, ox]); new = tuple(reg2[NH - 1 - gy, gx])
    if (old == SEA_R) != (new == SEA_R) and new != PORT and old != PORT:
        bad += 1; print("  !! character tile class changed", gx, gy, old, new)
print("character tile-class changes:", bad); print("positions moved to a matching sub-tile:", moved)

# ---------------------------------------------------------------- hand fixes (pre-existing SS6.3 bugs)
# Aldor and Baldor (rohan) stood on a river tile in the ORIGINAL map too ("invalid tile"). Move them one tile west,
# onto Edoras's side of the river.
FIXES = [("Aldor, named character", "x 596, y 418", "x 595, y 418"), ("Baldor, named character", "x 594, y 420", "x 593, y 420")]
p = os.path.join(OC, "descr_strat.txt")
t = open(p, encoding="latin-1", newline="").read()
for who, a, b in FIXES:
    t, n = re.subn(r"(?m)^(character\s+" + re.escape(who) + r"[^\n]*?)" + re.escape(a), lambda m: m.group(1) + b, t)
    print("hand fix", who.split(",")[0], n)
open(p, "w", encoding="latin-1", newline="").write(t)
