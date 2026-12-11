"""Extra checks for the staged Middle-earth world (2026-11-24).
usage: python check_me_joins.py <stage_root>
- new provinces whose passable land is in more pieces than DaC had (new groups: more than one)
- passable-land connectivity between named settlements (Africa / Central America / Middle-earth / Brazil / India)
"""
import sys, re, json, os
import numpy as np
from scipy import ndimage
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import worldlib as wl

ST = sys.argv[1]
S = os.path.join(ST, "data", "world", "maps", "base")
DB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "Divide_and_Conquer_EUR", "data", "world", "maps", "base")
W = wl.World(S)
reg = W.reg
pas = W.tile_land() & ~W.imp_tiles() & ~W.river_block()
P = json.load(open(os.path.join(ST, "me_provinces.json"), encoding="utf-8"))


def cols_of(path):
    out = {}
    for m in re.finditer(r"(?ms)^ *([A-Za-z]\S*)[ \t]*\r?\n(.*?)(?=^ *[A-Za-z;]|\Z)", open(path, encoding="latin-1").read()):
        for l in m.group(2).splitlines():
            mm = re.fullmatch(r"\s*(\d+)\s+(\d+)\s+(\d+)\s*", l)
            if mm:
                out[m.group(1)] = tuple(map(int, mm.groups())); break
    return out


D = np.array(Image.open(os.path.join(DB, "map_regions.tga")).convert("RGB"))
Dg = np.array(Image.open(os.path.join(DB, "map_ground_types.tga")).convert("RGB"))[1::2, 1::2][:487, :510]
Dh = np.array(Image.open(os.path.join(DB, "map_heights.tga")).convert("RGB"))[1::2, 1::2][:487, :510]
Df = np.array(Image.open(os.path.join(DB, "map_features.tga")).convert("RGB"))
dimp = np.zeros(D.shape[:2], bool)
for c in wl.IMPG:
    dimp |= wl.is_(Dg, c)
dpas = ~((Dh[..., 0] == 0) & (Dh[..., 1] == 0)) & ~dimp & ~(wl.is_(Df, (0, 0, 255)) | wl.is_(Df, (255, 255, 255)))
dcols = cols_of(os.path.join(DB, "descr_regions.txt"))
multi = []
for e in P:
    c = tuple(e["colour"]); k = ndimage.label(wl.is_(reg, c) & pas, structure=np.ones((3, 3)))[1]
    k0 = ndimage.label(wl.is_(D, dcols[e["prov"]]) & dpas, structure=np.ones((3, 3)))[1] if e["group"] == "middle_earth" else None
    if k > 1 and (k0 is None or k > k0):
        multi.append((e["prov"], e["group"], k, k0))
print("new provinces with more passable pieces than in DaC (new groups: more than 1):", len(multi))
for x in multi:
    print("  ", x)
scols = cols_of(os.path.join(S, "descr_regions.txt"))
so = W.sett_of()
lab, _ = ndimage.label(pas, structure=np.ones((3, 3)))
probe = ["Marrakesh_Province", "San_Antonio_Province", "Tenochtitlan_Province", "Cairo_Province", "Delhi_Province", "Forlindon_Province",
         "Anorien_Province", "Umbar_Province", "Rhun_Province", "Erebor_Province", "Deep_Far_Harad_Province"]
probe += [e["prov"] for e in P if e["group"] in ("brazil", "variags_steppe", "bengal_tibet")][:3]
print("passable land component of each settlement (same number = connected by land):")
for n in probe:
    c = scols.get(n)
    if c is None or c not in so:
        print("  ", n, "not found"); continue
    y, x = so[c]
    ring = [lab[y + a, x + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if lab[y + a, x + b]]
    print(f"   {n:28s} component {max(set(ring), key=ring.count) if ring else None}")
