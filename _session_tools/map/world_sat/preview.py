"""usage: preview.py <out.png> [x0 y0 x1 y1 zoom] - provinces by owner with borders, towns, ports, rivers"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]; os.chdir(os.path.join(HERE, "..", "..", ".."))
import numpy as np; from PIL import Image, ImageDraw
import worldlib as wl; from worldlib import *; import new_provinces as N, setts
st = os.path.join(HERE, "ws_stage"); pl = json.load(open(st + "/places.json")); pv = np.load(st + "/prov.npy"); H, W = pv.shape
gro = wl.tga_read(st + "/base/map_ground_types.tga")[0][1::2, 1::2]; fea = wl.tga_read(st + "/base/map_features.tga")[0]; hei = wl.tga_read(st + "/base/map_heights.tga")[0][1::2, 1::2]
o = setts.owners(); po = pl["prov_of"]; own = {n: N.OWNER.get(n) or o.get(po.get(n), "slave") for n in pl["names"]}; own.update({e["sett"]: e["owner"] for e in N.NEW})
fs = sorted(set(own.values()) - {"slave"}); rng = np.random.default_rng(3); import colorsys
pal = {f: np.array(colorsys.hsv_to_rgb((i * .618) % 1, .55 + .4 * (i % 2), .75 + .25 * (i % 3) / 2)) * 255 for i, f in enumerate(fs)}; pal["slave"] = np.array([165, 165, 160.])
lut = np.array([pal[own[n]] for n in pl["names"]] + [[235, 240, 245]]); a = lut[pv].astype(float); land = ~((hei[..., 0] == 0) & (hei[..., 1] == 0))
a *= np.where(is_(gro, MNT_HI), .55, np.where(is_(gro, MNT_LO), .7, np.where(is_(gro, HILLS), .87, np.where(is_(gro, DENSE), .8, 1))))[..., None]
a[~land] = (40, 80, 140); rv = is_(fea, RIVER) | is_(fea, SOURCE); a[rv] = (50, 110, 230); a[is_(fea, FORD)] = (0, 255, 255)
e = np.zeros((H, W), bool); e[:, 1:] |= (pv[:, 1:] != pv[:, :-1]) & land[:, 1:] & land[:, :-1]; e[1:] |= (pv[1:] != pv[:-1]) & land[1:] & land[:-1]; a[e] = (25, 20, 20)
b = [int(v) for v in sys.argv[2:6]] or [0, 0, W, H]; z = int(sys.argv[6]) if len(sys.argv) > 6 else 1
im = Image.fromarray(a[b[1]:b[3], b[0]:b[2]].clip(0, 255).astype(np.uint8)); im = im.resize((im.width * z, im.height * z), Image.NEAREST); d = ImageDraw.Draw(im)
for n in pl["names"]:
    t = pl["towns"][n]; x, y = (t["x"] - b[0] + .5) * z, (t["y"] - b[1] + .5) * z
    d.rectangle([x - z, y - z, x + z, y + z], fill=(230, 30, 20), outline=(0, 0, 0))
    if z > 2 and 0 < x < im.width and 0 < y < im.height: d.text((x + 5, y - 5), n, fill=(255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0))
for n, (x, y) in pl["ports"].items():
    x, y = (x - b[0] + .5) * z, (y - b[1] + .5) * z; d.ellipse([x - z, y - z, x + z, y + z], fill=(255, 255, 255), outline=(0, 0, 0))
im.save(sys.argv[1]); print(im.size, {f: sum(v == f for v in own.values()) for f in fs})
