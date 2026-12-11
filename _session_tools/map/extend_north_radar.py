"""Grow the minimap images (radar_map1/2.tga) and disasters.tga to match a map extended north by N rows.
usage: python extend_north_radar.py <camp_dir> <staged_base_dir> <out_dir> <N> <old_tile_rows>
The new strip is rendered satellite-style from the staged (already extended) heights / ground / climate layers."""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage
CAMP, STB, OUT, N, OLDH = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
os.makedirs(OUT, exist_ok=True)
L = lambda f: np.array(Image.open(os.path.join(STB, f)).convert("RGB")).astype(int)
h, g, c = L("map_heights.tga"), L("map_ground_types.tga"), L("map_climates.tga")
NV = 2 * N
h, g, c = h[:NV], g[:NV], c[:NV]
m = lambda a, col: (a == col).all(-1)
sea = (h[..., 0] == 0) & (h[..., 1] == 0)
v = h[..., 0] / 255.0
rng = np.random.default_rng(3)
tex = ndimage.gaussian_filter(rng.random(v.shape), 1.5); tex = (tex - tex.min()) / np.ptp(tex)
img = np.zeros(v.shape + (3,))
img[...] = np.array([0.55, 0.58, 0.52])                                  # tundra base
img[m(c, (255, 242, 0))] = np.array([0.78, 0.80, 0.80])                 # permafrost: pale, frosty
img[m(g, (0, 128, 128))] = np.array([0.42, 0.50, 0.44])
img[m(g, (0, 64, 0))] = np.array([0.13, 0.25, 0.15])                    # taiga
mt = m(g, (196, 128, 128)) | m(g, (98, 65, 65))
img[mt] = (np.array([0.62, 0.62, 0.64]) * (1 - v[mt])[:, None] + np.array([0.97, 0.97, 1.0]) * v[mt][:, None])
img *= (0.85 + 0.3 * tex)[..., None]
shade = np.clip(1 + (np.roll(v, 1, 1) - v) * 6, 0.7, 1.3)               # hill shading from the west
img *= shade[..., None]


def grow(name):
    p = os.path.join(CAMP, name)
    im = np.array(Image.open(p).convert("RGB")).astype(float) / 255
    im[0:2] = im[2]                                                     # the old top rows are hazy: reuse row 2
    H0, W0 = im.shape[:2]
    add = int(round(H0 * N / OLDH))
    sea_col = np.median(im[:max(2, H0 // 20), :max(2, W0 // 12)].reshape(-1, 3), 0)
    strip = img.copy(); strip[sea] = sea_col
    s = np.array(Image.fromarray((np.clip(strip, 0, 1) * 255).astype(np.uint8)).resize((W0, add), Image.LANCZOS)).astype(float) / 255
    s = ndimage.gaussian_filter(s, (0.6, 0.6, 0))
    k = min(3, add)
    for i in range(k):                                                   # soften the seam
        w = (i + 1) / (k + 1)
        s[add - 1 - i] = s[add - 1 - i] * (1 - w) + im[0] * w
    out = np.concatenate([s, im], 0)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name))
    print(name, (W0, H0), "->", (W0, H0 + add))


grow("radar_map1.tga"); grow("radar_map2.tga")
d = np.array(Image.open(os.path.join(CAMP, "disasters.tga")).convert("RGB"))
add = int(round(d.shape[0] * N / OLDH))
Image.fromarray(np.concatenate([np.repeat(d[0:1], add, 0), d], 0)).save(os.path.join(OUT, "disasters.tga"))
print("disasters.tga", d.shape[1::-1], "->", (d.shape[1], d.shape[0] + add))
