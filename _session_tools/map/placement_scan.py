"""Scan settlement placement against real geography (Europe, Near East, North Africa, Arabia). READ-ONLY.
For every settlement in placement_gazetteer.S: a leave-one-out, distance-weighted, outlier-robust local affine fit
(lon/lat -> tile) from its neighbours gives where it SHOULD sit; the inverse gives what real place lies under its
CURRENT tile (nearest gazetteer town). Room for a new city = distance from the real spot to the nearest settlement.
usage: python placement_scan.py   -> writes placement_scan.json and prints a table"""
import os, re, json, math
import numpy as np
from PIL import Image
from placement_gazetteer import S, EXTRA

HERE = os.path.dirname(os.path.abspath(__file__)); SS = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(SS, "data", "world", "maps", "base")
STRAT = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
SEA = (41, 140, 233)

# settlement tiles + colours
cols = {}
lines = [l.split(";")[0].rstrip() for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1")]
lines = [l for l in lines if l.strip() and "legion:" not in l]
for i, l in enumerate(lines):
    if not l.startswith((" ", "\t")):
        for j in range(i + 1, min(i + 8, len(lines))):
            m = re.match(r"^\s*(\d+)\s+(\d+)\s+(\d+)\s*$", lines[j])
            if m:
                cols[tuple(map(int, m.groups()))] = (l.strip(), lines[i + 1].strip()); break
img = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB")).astype(int)
H = img.shape[0]
pos, prov_of = {}, {}
for y, x in zip(*np.where((img == 0).all(axis=2))):
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        c = tuple(img[y + dy, x + dx])
        if c in cols:
            pos[cols[c][1]] = (int(x), int(H - 1 - y)); prov_of[cols[c][1]] = cols[c][0]; break

# settlement level + owner
lvl, owner, fac = {}, {}, None
st = open(STRAT, encoding="latin-1").read().replace("\r", "")
for blk in re.finditer(r"(?m)^faction\s+([\w]+)|^settlement[^\n]*\n\{(.*?)\n\}", st, re.S):
    if blk.group(1):
        fac = blk.group(1); continue
    b = blk.group(2)
    r = re.search(r"region\s+(\S+)", b); lv = re.search(r"level\s+(\S+)", b)
    if r:
        sett = r.group(1).replace("_Province", "")
        lvl[sett] = lv.group(1) if lv else "?"; owner[sett] = fac

names = [n for n in S if n in pos]
missing = [n for n in S if n not in pos]
LL = np.array([[S[n][0], S[n][1]] for n in names]); XY = np.array([pos[n] for n in names], float)


def local_fit(i_excl, lon, lat, sigma=5.0):
    d = np.hypot((LL[:, 0] - lon) * math.cos(math.radians(lat)), LL[:, 1] - lat)
    w = np.exp(-(d / sigma) ** 2)
    if i_excl is not None:
        w[i_excl] = 0
    X = np.c_[LL, np.ones(len(LL))]
    rw = np.ones(len(LL))
    for _ in range(6):                         # robust: down-weight cities that disagree with the fit
        ww = w * rw
        M = np.linalg.lstsq(X * ww[:, None] ** .5, XY * ww[:, None] ** .5, rcond=None)[0]
        res = np.hypot(*(X @ M - XY).T)
        s = max(np.median(res[ww > 0.05]) * 2.5, 4.0)
        rw = 1.0 / (1.0 + (res / s) ** 4)
    return M


out = []
for i, n in enumerate(names):
    lon, lat, imp = S[n]
    M = local_fit(i, lon, lat)
    want = np.array([lon, lat, 1]) @ M
    off = float(np.hypot(*(np.array(pos[n]) - want)))
    A = np.vstack([M.T, [0, 0, 1]]); inv = np.linalg.inv(A) @ np.array([pos[n][0], pos[n][1], 1])
    deg = float(np.linalg.norm(M[0]) + np.linalg.norm(M[1])) / 2      # tiles per degree here
    # what lies under the current tile
    cand = [(k, v) for k, v in list(EXTRA.items()) + [(k, (v[0], v[1], v[2])) for k, v in S.items()] if k != n]
    near = sorted(cand, key=lambda kv: math.hypot((kv[1][0] - inv[0]) * math.cos(math.radians(inv[1])), kv[1][1] - inv[1]))[:3]
    under = [(k, round(math.hypot((v[0] - inv[0]) * math.cos(math.radians(inv[1])), v[1] - inv[1]) * deg), v[2]) for k, v in near]
    # room at the real spot
    wx, wy = int(round(want[0])), int(round(want[1]))
    others = [(m, math.hypot(pos[m][0] - want[0], pos[m][1] - want[1])) for m in pos if m != n]
    nb = min(others, key=lambda t: t[1])
    row = H - 1 - wy
    on_land = 0 <= row < H and 0 <= wx < img.shape[1] and tuple(img[row, wx]) not in (SEA, (255, 255, 255))
    out.append({"sett": n, "prov": prov_of[n], "imp": imp, "now": pos[n], "want": [round(want[0]), round(want[1])],
                "off": round(off), "deg": round(deg, 1), "under": under, "nearest_to_real": [nb[0], round(nb[1])],
                "real_on_land": bool(on_land), "level": lvl.get(n, "?"), "owner": owner.get(n, "?")})

json.dump(out, open(os.path.join(HERE, "placement_scan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("not on map:", missing)
for r in sorted(out, key=lambda r: -r["off"]):
    if r["off"] < 12:
        continue
    print(f"{r['sett']:14s} imp{r['imp']} off {r['off']:3d} ({r['off']/r['deg']:.1f} deg) now {r['now']} want {r['want']} "
          f"| under: {', '.join(f'{k}({d})' for k, d, _ in r['under'])} | real spot: nearest {r['nearest_to_real'][0]} "
          f"{r['nearest_to_real'][1]}, land={r['real_on_land']} | {r['level']} {r['owner']}")
