"""Find regions whose land is split by impassable ground: parts of the region
that the settlement cannot reach without leaving the region or crossing
impassable / high-mountain tiles.

usage: python mountain_splits.py [min_tiles]
Writes _session_tools/map_layers/mountain_splits.png and .txt
"""
import sys, os
from collections import deque
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE = os.path.join(ROOT, "data", "world", "maps", "base")
OUT = os.path.join(ROOT, "_session_tools", "map_layers")
MIN = int(sys.argv[1]) if len(sys.argv) > 1 else 15
SEA_R, PORT, SETTLE = (41, 140, 233), (255, 255, 255), (0, 0, 0)
IMPASS, HIGH = (64, 64, 64), (196, 128, 128)


def img(f):
    return np.array(Image.open(os.path.join(BASE, f)).convert("RGB")).astype(int)


r, g = img("map_regions.tga"), img("map_ground_types.tga")
H, W = r.shape[:2]
gc = g[1::2, 1::2][:H, :W]                     # ground at each tile's centre vertex
impass = (gc == IMPASS).all(-1)
high = (gc == HIGH).all(-1)

# region colour -> name
names, lines = {}, [l.rstrip("\n") for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1")
                    if l.strip() and not l.lstrip().startswith(";")]
for i, l in enumerate(lines):
    if not l.startswith((" ", "\t")):
        try:
            names[tuple(int(v) for v in lines[i + 5].split())] = l.strip()
        except (ValueError, IndexError):
            pass

key = r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2]
special = {c[0] * 65536 + c[1] * 256 + c[2] for c in (SEA_R, PORT, SETTLE)}

# settlement tile -> region: majority non-special neighbour colour
owner = {}
for y, x in zip(*np.where(key == 0)):
    nb = [key[yy, xx] for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2)
          if 0 <= yy < H and 0 <= xx < W and key[yy, xx] not in special]
    if nb:
        owner[max(set(nb), key=nb.count)] = (y, x)


def flood(mask, start):
    seen = np.zeros_like(mask); q = deque([start]); seen[start] = True
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not seen[yy, xx]:
                seen[yy, xx] = True; q.append((yy, xx))
    return seen


def pieces(mask):
    left, out = mask.copy(), []
    while left.any():
        s = flood(left, tuple(np.argwhere(left)[0])); out.append(s); left &= ~s
    return out


rows, cut_imp, cut_high = [], np.zeros((H, W), bool), np.zeros((H, W), bool)
for k, (sy, sx) in owner.items():
    reg = key == k
    land = reg.copy(); land[sy, sx] = True     # region tiles incl. its settlement
    total = int(reg.sum())
    whole = flood(land, (sy, sx))               # reachable ignoring terrain
    for barrier, tag, cut in ((impass, "impassable", cut_imp), (impass | high, "+high mtn", cut_high)):
        ok = land & ~barrier; ok[sy, sx] = True
        reach = flood(ok, (sy, sx))
        lost = whole & ~barrier & ~reach        # same land body, but walled off
        for p in pieces(lost):
            n = int(p.sum())
            if n >= MIN:
                cut |= p
                cy, cx = np.argwhere(p).mean(0).astype(int)
                rows.append((tag, k, n, total, cx, cy))

kname = {c[0] * 65536 + c[1] * 256 + c[2]: n for c, n in names.items()}
rows = [(t, kname.get(k, hex(k)), n, tot, cx, cy) for t, k, n, tot, cx, cy in rows]
# a piece already cut by impassable alone also shows in "+high mtn"; keep the
# high-mountain list to pieces that are new
imp_set = {(nm, cx // 4, cy // 4) for t, nm, n, tot, cx, cy in rows if t == "impassable"}
rows = [row for row in rows if row[0] == "impassable" or (row[1], row[4] // 4, row[5] // 4) not in imp_set]
rows.sort(key=lambda t: (t[0] != "impassable", -t[2] / t[3]))

with open(os.path.join(OUT, "mountain_splits.txt"), "w") as f:
    f.write(f"pieces of >= {MIN} tiles walled off from their own settlement\n")
    f.write("tag         region                         cut  /total   share  centre tile (x,row)\n")
    for t, nm, n, tot, cx, cy in rows:
        f.write(f"{t:11} {nm:30} {n:5} /{tot:5}  {100 * n / tot:5.1f}%  ({cx},{cy})\n")

# picture: regions faded over heights, cut pieces painted red (impassable) / orange (high mountains)
hts = np.array(Image.open(os.path.join(BASE, "map_heights.tga")).convert("RGB").resize((W, H), Image.BOX)).astype(float)
pic = 0.5 * hts + 0.5 * r
pic[impass | high] = pic[impass | high] * 0.4
pic[cut_high & ~cut_imp] = (255, 150, 0)
pic[cut_imp] = (255, 0, 0)
pic[key == 0] = (255, 255, 255)
Image.fromarray(pic.clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, "mountain_splits.png"))
print(f"{sum(t == 'impassable' for t, *_ in rows)} impassable cuts, "
      f"{sum(t != 'impassable' for t, *_ in rows)} extra cuts by high mountains")
