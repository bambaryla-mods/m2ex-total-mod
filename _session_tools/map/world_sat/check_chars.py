"""Whose land does every descr_strat general / army stand on? Prints those on foreign land, water or bad ground, and where
the named changed factions stand."""
import os, re, sys, collections
import numpy as np
from PIL import Image
from scipy import ndimage
MOD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); B = os.path.join(MOD, "data/world/maps/base")
r = np.array(Image.open(B + "/map_regions.tga").convert("RGB")).astype(int) @ (65536, 256, 1); H = r.shape[0]
L = [l.split(";")[0].rstrip() for l in open(B + "/descr_regions.txt", encoding="latin-1")]; col = {}
for i, l in enumerate(L):
    if re.match(r"\w+_Province$", l):
        for m in L[i + 1:i + 8]:
            q = re.fullmatch(r"\s*(\d+)\s+(\d+)\s+(\d+)\s*", m)
            if q: col[int(q[1]) * 65536 + int(q[2]) * 256 + int(q[3])] = l; break
land = np.isin(r, list(col)); idx = ndimage.distance_transform_edt(~land, return_distances=False, return_indices=True)
s = open(os.path.join(MOD, "data/world/maps/campaign/imperial_campaign/descr_strat.txt"), encoding="latin-1").read()
secs = re.split(r"(?m)^(?=faction\s)", s)[1:]; own = {}; C = []; cap = {}
for x in secs:
    f = re.match(r"faction\s+(\w+)", x)[1]
    R = re.findall(r"(?m)^[ \t]+region\s+(\w+)", x); own.update(dict.fromkeys(R, f)); cap[f] = R[:1]
    C += [(f, n.split(",")[0], int(a), int(b), "admiral" in n) for n, a, b in re.findall(r"(?m)^character\s+([^\n]*?)\bx (\d+), y (\d+)", x)]
bad = 0
for f, n, x, y, sea in C:
    j = H - 1 - y; yy, xx = idx[0][j, x], idx[1][j, x]; p = col[r[yy, xx]]
    if sea: continue
    if own.get(p) != f or f in sys.argv[1:]: print(f"{f:12}{n:16}({x},{y}) {p:24} held by {own.get(p)}"); bad += own.get(p) != f
print(len(C), "characters,", bad, "on foreign land"); print({f: cap[f] for f in sys.argv[1:]})
