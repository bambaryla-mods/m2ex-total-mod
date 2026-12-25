"""Per-province terrain facts for faction placement and garrison choice (2026-11-13).
usage: python province_terrain.py [out.json]     (default: _session_tools/province_terrain.json)

For every province (descr_regions): settlement name and tile, realm (script/ss63/realm_data.nut), owner (descr_strat),
tiles, forest share (dense + sparse forest ground), desert share (sandy/rocky desert climate) inside the province,
desert share of a RING band (tiles within RING of the province), and the settlement's distance to the nearest sea tile.
"""
import os, re, sys, json
import numpy as np
from PIL import Image
from scipy import ndimage

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(MOD, "data", "world", "maps", "base")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
RING = 6

reg = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
TH, TW = reg.shape[:2]
gro = np.array(Image.open(os.path.join(BASE, "map_ground_types.tga")).convert("RGB"))[1::2, 1::2][:TH, :TW]
cli = np.array(Image.open(os.path.join(BASE, "map_climates.tga")).convert("RGB"))[1::2, 1::2][:TH, :TW]
eq = lambda a, c: (a == np.array(c, dtype=a.dtype)).all(-1)
forest = eq(gro, (0, 64, 0)) | eq(gro, (0, 128, 0))
desert = eq(cli, (102, 45, 145)) | eq(cli, (146, 39, 143))
sea = eq(gro, (64, 0, 0)) | eq(gro, (196, 0, 0)) | eq(gro, (128, 0, 0)) | eq(reg, (41, 140, 233))

col2prov, prov2sett = {}, {}
cur = None
for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1"):
    s = l.rstrip("\r\n")
    if not s.strip() or s.lstrip().startswith(";"):
        continue
    if not s[0].isspace():
        cur = [s.strip()]; continue
    if cur is None:
        continue
    cur.append(s.strip().split(";")[0].strip())
    body = [x for x in cur[1:] if not x.startswith("legion")]
    if len(body) == 4 and re.fullmatch(r"\d+\s+\d+\s+\d+", body[3]):
        col2prov[tuple(map(int, body[3].split()))] = cur[0]
        prov2sett[cur[0]] = body[0]

key = reg[..., 0].astype(np.int64) * 65536 + reg[..., 1].astype(np.int64) * 256 + reg[..., 2]
pid = np.full((TH, TW), -1, np.int32)
plist = sorted(col2prov.values())
for c, p in col2prov.items():
    pid[key == c[0] * 65536 + c[1] * 256 + c[2]] = plist.index(p)

realm = {}
t = open(os.path.join(MOD, "script", "ss63", "realm_data.nut"), encoding="utf-8").read()
for m in re.finditer(r'\{ id = "[^"]+", name = "([^"]+)", capital = "[^"]+", provinces = \[([^\]]*)\]', t):
    for p in re.findall(r'"([^"]+)"', m.group(2)):
        realm[p] = m.group(1)
owner, fac = {}, None
for l in open(STRAT, encoding="latin-1"):
    m = re.match(r"faction\s+(\w+),", l)
    if m:
        fac = m.group(1)
    m = re.match(r"\s+region\s+(\S+)", l)
    if m and fac:
        owner[m.group(1)] = fac

seadist = ndimage.distance_transform_edt(~sea)
out = {}
st = (reg == 0).all(-1)
boxes = ndimage.find_objects(pid + 1, max_label=len(plist))                 # work in each province's own box
for i, p in enumerate(plist):
    if boxes[i] is None:
        continue
    r0, c0 = (max(0, s.start - RING - 1) for s in boxes[i]); sl = (slice(r0, boxes[i][0].stop + RING + 1), slice(c0, boxes[i][1].stop + RING + 1))
    mask = pid[sl] == i
    n = int(mask.sum())
    if n == 0:
        continue
    ring = ndimage.binary_dilation(mask, iterations=RING) & ~mask & ~sea[sl]
    rows, xs = np.where(mask)
    # settlement: the black pixel adjacent to this province
    near = ndimage.binary_dilation(mask, iterations=1) & st[sl]
    sr, sx = (np.where(near)[0][0], np.where(near)[1][0]) if near.any() else (int((rows + r0).mean()) - r0, int((xs + c0).mean()) - c0)
    sr, sx = sr + r0, sx + c0
    out[p] = dict(settlement=prov2sett[p], realm=realm.get(p, ""), owner=owner.get(p, ""), tiles=n,
                  x=int(sx), y=int(TH - 1 - sr), forest=round(float(forest[sl][mask].mean()), 3),
                  desert=round(float(desert[sl][mask].mean()), 3),
                  ring_desert=round(float(desert[sl][ring].mean()) if ring.any() else 0.0, 3),
                  coast=round(float(seadist[sr, sx]), 1))
dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(MOD, "_session_tools", "province_terrain.json")
json.dump(out, open(dst, "w", encoding="utf-8"), indent=0)
print(len(out), "provinces ->", dst)
