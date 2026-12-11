"""Build data/ui/ss63/region_map_bg.png (+ .tga): flat 2D parchment map for the in-game Map panel.

Reads map_regions.tga (510x288, 1 px per tile), descr_regions.txt and script/ss63/realm_data.nut (regions).
Output is exactly SCALE x the tile grid (MapImage.makeTexture needs a whole multiple), north up.
usage: python gen_region_map_bg.py
"""
import os, re, collections
import numpy as np
from PIL import Image

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(MOD, "data", "world", "maps", "base")
OUTDIR = os.path.join(MOD, "data", "ui", "ss63")
SCALE = 4 if Image.open(os.path.join(BASE, "map_regions.tga")).size[0] <= 510 else 2   # keep the png ~2040 px wide
SEA, LAND = (38, 62, 92), (214, 200, 164)
PROV_B, REGION_B, COAST = (150, 132, 100), (60, 46, 32), (30, 40, 55)

img = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
H, W, _ = img.shape

# descr_regions: unindented line = region name; the first indented line of three ints is "R G B"
col2name, name, n = {}, None, 0
for line in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1"):
    s = line.rstrip("\r\n")
    if not s.strip() or s.lstrip().startswith(";"):
        continue
    if not s[0].isspace():
        name, n = s.strip(), 0
        continue
    m = re.fullmatch(r"\s*(\d+)\s+(\d+)\s+(\d+)\s*", s)   # first 3-int line (legion: line is optional)
    if m and name and n == 0:
        n = 1
        col2name[tuple(int(x) for x in m.groups())] = name

# province -> cluster from realm_data.nut
txt = open(os.path.join(MOD, "script", "ss63", "realm_data.nut"), encoding="utf-8").read()
txt = txt[txt.index("  regions = ["):]
prov2cl = {}
for m in re.finditer(r'\{\s*id = "([^"]+)".*?provinces = \[([^\]]*)\]', txt):
    for p in re.findall(r'"([^"]+)"', m.group(2)):
        prov2cl[p] = m.group(1)

flat = img.reshape(-1, 3)
cols, inv, cnt = np.unique(flat, axis=0, return_inverse=True, return_counts=True)
cols = [tuple(int(v) for v in c) for c in cols]
sea_col = max((c for c, k in zip(cols, cnt) if c not in col2name), key=lambda c: cnt[cols.index(c)])
print("sea colour", sea_col, "pixels", int(cnt[cols.index(sea_col)]))

names = sorted(set(col2name.values()))
pid = {nm: i + 1 for i, nm in enumerate(names)}           # province index, 0 = none
cid_of = {}
clu = np.zeros(len(names) + 1, dtype=np.int32)
for nm in names:
    cl = prov2cl.get(nm, nm)
    clu[pid[nm]] = cid_of.setdefault(cl, len(cid_of) + 1)

prov = np.zeros((H, W), dtype=np.int32)
sea = np.all(img == np.array(sea_col), axis=2)
for c, nm in col2name.items():
    prov[np.all(img == np.array(c), axis=2)] = pid[nm]
unres = (prov == 0) & ~sea
print("unresolved (settlement/port/other) pixels:", int(unres.sum()))
for _ in range(10):
    if not unres.any():
        break
    new = prov.copy()
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        sh = np.roll(prov, (dy, dx), axis=(0, 1))
        take = unres & (new == 0) & (sh > 0)
        new[take] = sh[take]
    prov = new
    unres = (prov == 0) & ~sea
print("still unresolved:", int(unres.sum()))
sea |= unres
prov[sea] = 0
cl = clu[prov]
cl[sea] = 0

up = lambda a: np.repeat(np.repeat(a, SCALE, 0), SCALE, 1)
P, C, S = up(prov), up(cl), up(sea)

def diff(a):  # pixels that differ from their right or lower neighbour (or are that neighbour)
    d = np.zeros(a.shape, bool)
    d[:, :-1] |= a[:, :-1] != a[:, 1:]
    d[:-1, :] |= a[:-1, :] != a[1:, :]
    return d

land = ~S
prov_b = diff(P) & land
reg_b = diff(C) & land & ~np.roll(S, 1, 0) & ~np.roll(S, 1, 1)
dil = reg_b.copy()
for ax in (0, 1):
    dil |= np.roll(reg_b, 1, ax)
reg_b = dil & land
coast = np.zeros(S.shape, bool)
for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
    coast |= np.roll(S, (dy, dx), axis=(0, 1))
coast &= land

out = np.empty((H * SCALE, W * SCALE, 3), np.uint8)
out[:] = LAND
out[S] = SEA
out[prov_b] = PROV_B
out[reg_b] = REGION_B
out[coast] = COAST
os.makedirs(OUTDIR, exist_ok=True)
im = Image.fromarray(out, "RGB")
im.save(os.path.join(OUTDIR, "region_map_bg.png"))
im.save(os.path.join(OUTDIR, "region_map_bg.tga"))
assert im.size == (W * SCALE, H * SCALE), im.size

# The same picture with the land left transparent: drawn ON TOP of the opaque owner tint, so the tint never hides
# the sea, the coast or the borders.
lines_img = np.zeros((H * SCALE, W * SCALE, 4), np.uint8)
for mask, colr in ((S, SEA), (prov_b, PROV_B), (reg_b, REGION_B), (coast, COAST)):
    lines_img[mask, :3] = colr
    lines_img[mask, 3] = 255
Image.fromarray(lines_img, "RGBA").save(os.path.join(OUTDIR, "region_map_lines.png"))
print("wrote", im.size, "= %dx the %dx%d tile grid" % (SCALE, W, H), "clusters:", len(cid_of))

# --- province rectangles for the in-game tint (daRg ROBJ_VECTOR_CANVAS) ---------------------------------------
# The texture route (MapImage.makeTexture) builds fine but daRg has no way to draw an engine texture handle, so the
# owner tint is drawn as filled rectangles over the background picture instead. Each province's tiles are covered
# by row runs, merged downwards while the run below is identical. Coordinates are tiles, north up (row 0 = north).
def rects_of(mask):
    out, open_runs = [], {}          # (x0, x1) -> [x, y, w, h] still growing downwards
    for y in range(H):
        row = mask[y]
        runs, x = [], 0
        while x < W:
            if row[x]:
                x0 = x
                while x < W and row[x]:
                    x += 1
                runs.append((x0, x))
            else:
                x += 1
        nxt = {}
        for r in runs:
            if r in open_runs:
                rc = open_runs.pop(r)
                rc[3] += 1
                nxt[r] = rc
            else:
                nxt[r] = [r[0], y, r[1] - r[0], 1]
        out.extend(open_runs.values())   # runs that did not continue are finished
        open_runs = nxt
    out.extend(open_runs.values())
    return out

lines = ["// GENERATED by _session_tools/gen_region_map_bg.py - do not edit. Province rectangles in TILES, north up",
         "// (row 0 = north): flat [x, y, w, h, x, y, w, h, ...] per descr_regions province name.",
         "return {", f"  tilesW = {W}", f"  tilesH = {H}", "  provinces = {"]
total = 0
# The panel draws a limited number of items per frame; on the 1674x887 map single-tile rectangles (~7100 after the
# in-game merge) left no room for the labels in the full-tint modes (Diplomatic, Regions). So the tint is built on
# TINT_BLOCK x TINT_BLOCK blocks (majority province, sea if the block is mostly sea): ~3000 rectangles. The lines
# image drawn on top hides the spill at borders and coasts.
TINT_BLOCK = 4 if W > 1300 else 1
Hc, Wc = (H + TINT_BLOCK - 1) // TINT_BLOCK, (W + TINT_BLOCK - 1) // TINT_BLOCK
_pad = np.zeros((Hc * TINT_BLOCK, Wc * TINT_BLOCK), np.int32); _pad[:H, :W] = prov
_blk = _pad.reshape(Hc, TINT_BLOCK, Wc, TINT_BLOCK).transpose(0, 2, 1, 3).reshape(Hc, Wc, -1)
coarse = np.zeros((Hc, Wc), np.int32)
for _i in range(Hc):
    for _j in range(Wc):
        _v = _blk[_i, _j]; _nz = _v[_v > 0]
        if len(_nz) * 2 >= len(_v):
            coarse[_i, _j] = np.bincount(_nz).argmax()
def rects_coarse(p):
    out = []
    for x, y, w, h in rects_of_grid(coarse == p):
        x0, y0 = x * TINT_BLOCK, y * TINT_BLOCK
        out.append([x0, y0, min(w * TINT_BLOCK, W - x0), min(h * TINT_BLOCK, H - y0)])
    return out
def rects_of_grid(mask):
    global H, W
    H0, W0 = H, W
    H, W = mask.shape
    try:
        return rects_of(mask)
    finally:
        H, W = H0, W0
for nm in names:
    rs = rects_coarse(pid[nm]) if TINT_BLOCK > 1 else rects_of(prov == pid[nm])
    if not rs:
        continue
    total += len(rs)
    flat_r = ", ".join(str(v) for r in rs for v in r)
    lines.append(f'    "{nm}" : [{flat_r}]')
lines.append("  }")

# Label anchor per realm region: the land tile deepest inside the region (most erosion steps to survive), ties
# broken by distance to the region's centroid. Works for concave and coastal shapes, where a centroid can fall in
# the sea or in a neighbour. Tiles, north up, like the rectangles.
cl_tiles = {}
for nm in names:
    cl_tiles.setdefault(prov2cl.get(nm, nm), []).append(pid[nm])
lines.append("  centers = {")
for cid, pids in sorted(cl_tiles.items()):
    if cid not in set(prov2cl.values()):
        continue                      # provinces outside every realm region (e.g. wasteland)
    mask = np.isin(prov, pids)
    if not mask.any():
        continue
    depth = np.zeros(mask.shape, np.int32)
    cur = mask.copy()
    while cur.any():
        depth[cur] += 1
        er = cur.copy()
        er[1:, :] &= cur[:-1, :]
        er[:-1, :] &= cur[1:, :]
        er[:, 1:] &= cur[:, :-1]
        er[:, :-1] &= cur[:, 1:]
        er[0, :] = er[-1, :] = False
        er[:, 0] = er[:, -1] = False
        cur = er
    ys, xs = np.nonzero(mask)
    cy, cx = ys.mean(), xs.mean()
    best = depth[ys, xs].max()
    cand = [(float((y - cy) ** 2 + (x - cx) ** 2), x, y) for y, x in zip(ys, xs) if depth[y, x] == best]
    _, bx, by = min(cand)
    lines.append(f'    "{cid}" : [{int(bx)}, {int(by)}]')
lines += ["  }", "}", ""]
with open(os.path.join(MOD, "script", "ss63", "region_map_rects.nut"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines))
print("rects:", total, "over", len(names), "provinces")
