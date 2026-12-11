"""Grow the minimap images (radar_map1/2.tga) and disasters.tga for a map extended EAST by A columns.
usage: python extend_east_radar.py <camp_dir> <staged_base_dir> <out_dir> <A> <old_tile_cols>
The new strip is rendered satellite-style from the staged heights / ground / climate."""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage
CAMP, STB, OUT, A, OLDW = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
os.makedirs(OUT, exist_ok=True)
L = lambda f: np.array(Image.open(os.path.join(STB, f)).convert("RGB")).astype(int)
h, g, c = L("map_heights.tga"), L("map_ground_types.tga"), L("map_climates.tga")
x0 = 2 * OLDW + 1
h, g, c = h[:, x0:], g[:, x0:], c[:, x0:]
m = lambda a, col: (a == np.array(col)).all(-1)
sea = (h[..., 0] == 0) & (h[..., 1] == 0); v = h[..., 0] / 255.0
CL = {(247, 148, 29): (0.22, 0.32, 0.20), (237, 28, 36): (0.62, 0.60, 0.40), (102, 45, 145): (0.86, 0.74, 0.52),
      (146, 39, 143): (0.70, 0.60, 0.46), (0, 114, 188): (0.58, 0.60, 0.40), (0, 166, 81): (0.33, 0.48, 0.25),
      (236, 0, 140): (0.45, 0.55, 0.32), (141, 198, 63): (0.60, 0.56, 0.44), (57, 181, 74): (0.74, 0.74, 0.74),
      (237, 20, 91): (0.95, 0.95, 0.97), (255, 242, 0): (0.80, 0.82, 0.82)}
img = np.zeros(v.shape + (3,)); img[...] = (0.58, 0.58, 0.45)
for k, col in CL.items():
    img[m(c, k)] = col
img[m(g, (0, 64, 0))] = (0.13, 0.24, 0.14); img[m(g, (0, 128, 0))] = (0.30, 0.45, 0.22)
mt = m(g, (196, 128, 128)) | m(g, (98, 65, 65))
img[mt] = np.array([0.62, 0.60, 0.58]) * (1 - v[mt])[:, None] + np.array([0.97, 0.97, 1.0]) * v[mt][:, None]
rng = np.random.default_rng(5)
tex = ndimage.gaussian_filter(rng.random(v.shape), 1.5); tex = (tex - tex.min()) / np.ptp(tex)
img *= (0.85 + 0.3 * tex)[..., None]
img *= np.clip(1 + (np.roll(v, 1, 1) - v) * 6, 0.7, 1.3)[..., None]


def grow(name):
    p = os.path.join(CAMP, name)
    im = np.array(Image.open(p).convert("RGB")).astype(float) / 255
    H0, W0 = im.shape[:2]
    add = int(round(W0 * A / OLDW))
    sea_col = np.median(im[H0 // 3:2 * H0 // 3, :max(2, W0 // 25)].reshape(-1, 3), 0)    # open Atlantic at the west edge
    strip = img.copy(); strip[sea] = sea_col
    s = np.array(Image.fromarray((np.clip(strip, 0, 1) * 255).astype(np.uint8)).resize((add, H0), Image.LANCZOS)).astype(float) / 255
    s = ndimage.gaussian_filter(s, (0.6, 0.6, 0))
    for i in range(min(3, add)):                       # soften the seam
        w = (3 - i) / 4.0
        s[:, i] = s[:, i] * (1 - w) + im[:, -1] * w
    out = np.concatenate([im, s], 1)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name))
    print(name, (W0, H0), "->", (W0 + add, H0))


grow("radar_map1.tga"); grow("radar_map2.tga")
d = np.array(Image.open(os.path.join(CAMP, "disasters.tga")).convert("RGB"))
add = int(round(d.shape[1] * A / OLDW))
Image.fromarray(np.concatenate([d, np.repeat(d[:, -1:], add, 1)], 1)).save(os.path.join(OUT, "disasters.tga"))
print("disasters.tga", d.shape[1::-1], "->", (d.shape[1] + add, d.shape[0]))
