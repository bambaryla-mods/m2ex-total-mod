"""Freeze the live map we start from and the Middle-earth tile mask -> ws_stage (run once)."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
os.chdir(os.path.join(HERE, "..", "..", ".."))
import numpy as np, worldlib as wl
from scipy import ndimage
from geo import table
st = os.path.join(HERE, "ws_stage"); ob = os.path.join(st, "old_base"); B = "data/world/maps/base/"; C = "data/world/maps/campaign/imperial_campaign/"
assert not os.path.exists(ob), "already frozen"
os.makedirs(ob); os.makedirs(os.path.join(st, "old_camp"))
for f in os.listdir(B):
    if os.path.isfile(B + f) and f != "map.rwm": shutil.copy2(B + f, ob)
for f in ("campaign_script.txt", "descr_events.txt", "descr_mercenaries.txt", "descr_regions_and_settlement_name_lookup.txt", "descr_strat.txt", "descr_win_conditions.txt", "disasters.tga", "radar_map1.tga", "radar_map2.tga"):
    shutil.copy2(C + f, os.path.join(st, "old_camp"))
r, regs, pos, geo, me = table()
key = lambda a: (a[..., 0].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 2]
n2c = {v[1]: k for k, v in regs.items()}
m = np.isin(key(r), [key(np.array(n2c[n])) for n in me if n in n2c and n in pos and pos[n][0] < 1100 and not (pos[n][0] > 1600)])
for n in me:
    if n in pos and pos[n][0] < 1100: m[pos[n][1] - 1:pos[n][1] + 2, pos[n][0] - 1:pos[n][0] + 2] = True
m = ndimage.binary_closing(m, iterations=4); L, _ = ndimage.label(m); m = L == (np.argmax(np.bincount(L.ravel())[1:]) + 1)
m = ndimage.binary_fill_holes(m)
np.save(os.path.join(st, "me_mask.npy"), m); print("ME tiles", m.sum(), "towns", sum(1 for n in me if n in pos and pos[n][0] < 1100), "outside mask", [n for n in me if n in pos and pos[n][0] < 1100 and not m[pos[n][1], pos[n][0]]])
print("ME towns on the main map:", sorted(n for n in me if n in pos and pos[n][0] >= 1100))
others = [n for n, (x, y) in pos.items() if n not in me and m[y, x]]; print("non-ME towns inside the mask:", others)
# + the island of Tolfalas with two tiles of water (2026-12-17)
c = next(k for k, v in regs.items() if v[1] == "Tolfalas"); x, y = pos["Tolfalas"]; t = (r == np.array(c)).all(-1); t[y, x] = True
t |= (r == 255).all(-1) & ndimage.binary_dilation(t, structure=np.ones((3, 3))); m |= ndimage.binary_dilation(t, structure=np.ones((3, 3)), iterations=2)
np.save(os.path.join(st, "me_mask.npy"), m)
# + the harbours of Middle-earth on the rim of the mask, with their water
import json
for x, y in [(x, y) for y, x in zip(*np.where((r == 255).all(-1))) if x < 1100]:
    if m[max(0, y - 3):y + 4, max(0, x - 3):x + 4].any():
        m[y - 2:y + 3, x - 2:x + 3] = True
np.save(os.path.join(st, "me_mask.npy"), m)
