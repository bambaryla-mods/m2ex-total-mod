"""Minimap (radar_map1/2.tga) and disasters.tga of the world map (2026-12-17): render_radar.py on the live layers; in the
tropical climate thin woodland is drawn as rainforest. disasters.tga: 1 pixel per 4 tiles, grey = height (as the old one).
usage: python world_radar.py <preview.png>"""
import os, shutil, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); M = os.path.dirname(HERE); MOD = os.path.abspath(os.path.join(M, "..", "..")); sys.path.insert(0, M)
import render_radar as R, worldlib as wl
B = os.path.join(MOD, "data/world/maps/base"); C = os.path.join(MOD, "data/world/maps/campaign/imperial_campaign")
with tempfile.TemporaryDirectory() as T:
    for f in ("map_heights.tga", "map_climates.tga"): shutil.copy(os.path.join(B, f), T)
    L = lambda f: np.array(Image.open(os.path.join(B, f)).convert("RGB"))
    g, c, h = L("map_ground_types.tga"), L("map_climates.tga"), L("map_heights.tga")
    eq = lambda a, k: (a == np.array(k)).all(-1)
    jungle = eq(c, (0, 166, 81)) & (eq(g, (0, 128, 128)) | eq(g, (0, 64, 0)) | eq(g, (0, 128, 0)))
    g[jungle] = (0, 64, 0); c[jungle] = c[2 * 520 + 1, 2 * 800 + 1]      # the palette knows forest from the eastern woods
    Image.fromarray(c).save(os.path.join(T, "map_climates.tga"))
    Image.fromarray(g).save(os.path.join(T, "map_ground_types.tga"))
    W, H = (h.shape[1] - 1) // 2, (h.shape[0] - 1) // 2
    R.render(T, os.path.join(M, "radar_palette.json"), C, (980, round(980 * H / W)), (490, round(490 * H / W)), preview=sys.argv[1])
d = h.copy(); d[(h[..., 0] == 0) & (h[..., 1] == 0)] = (0, 0, 124)
Image.fromarray(d).resize((round(W / 4), round(H / 4)), Image.NEAREST).save(os.path.join(C, "disasters.tga")); print("ok")
