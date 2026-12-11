"""Render the campaign minimap (radar_map1/2.tga) from the map layers, in the style of the original SS satellite art.
(2026-11-13)

usage:
  python render_radar.py train <orig_base_dir> <orig_radar_map2.tga> <palette.json>
      learns the colour of every terrain class (climate x ground x height band; water by shallow/deep x distance to
      the coast) from the original artwork laid over the original map layers.
  python render_radar.py render <base_dir> <palette.json> <out_dir> <w2>x<h2> <w1>x<h1> [--preview file.png]
      renders the whole current map with that palette + relief shading + soft texture, then resamples to the
      radar sizes (radar_map2 = in-game minimap, radar_map1 = the small one).
"""
import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage

HB = [0, 8, 16, 30, 55, 90, 140, 256]                  # land height bands (grey)
CB = [0, 2, 5, 10, 20, 40, 10 ** 6]                    # water: distance to the coast (vertices)


def load(base):
    L = lambda f: np.array(Image.open(os.path.join(base, f)).convert("RGB"))
    return L("map_heights.tga"), L("map_ground_types.tga"), L("map_climates.tga")


def keys(h, g, c):
    water = (h[..., 0] == 0) & (h[..., 1] == 0)
    gk = (g[..., 0].astype(np.int64) << 16) | (g[..., 1].astype(np.int64) << 8) | g[..., 2]
    ck = (c[..., 0].astype(np.int64) << 16) | (c[..., 1].astype(np.int64) << 8) | c[..., 2]
    hb = np.digitize(h[..., 0], HB) - 1
    dc = ndimage.distance_transform_edt(water)
    cb = np.digitize(dc, CB) - 1
    deep = np.isin(gk, [(64 << 16), (128 << 16)])
    return water, gk, ck, hb, cb, deep


def train(obase, oradar, out):
    h, g, c = load(obase)
    VH, VW = h.shape[:2]
    rad = np.array(Image.open(oradar).convert("RGB")).astype(float) / 255
    col = np.array(Image.fromarray((rad * 255).astype(np.uint8)).resize((VW, VH), Image.BILINEAR)).astype(float) / 255
    water, gk, ck, hb, cb, deep = keys(h, g, c)
    # keep away from class borders (the artwork bleeds): erode each land class a little
    tab = {}

    def acc(name, key, mask):
        k = key[mask]; v = col[mask]
        for u in np.unique(k):
            m = k == u
            if m.sum() >= 12:
                tab.setdefault(name, {})[str(int(u))] = [*v[m].mean(0).round(4).tolist(), int(m.sum())]

    core = ~ndimage.binary_dilation(water, iterations=2)
    acc("land_cgh", (ck * 1000 + (gk % 997)) * 10 + hb, core)
    acc("land_cg", ck * 1000 + (gk % 997), core)
    acc("land_c", ck, core)
    acc("land_g", gk, core)
    acc("land_h", hb, core)
    acc("water", deep * 10 + cb, water)
    acc("coast", hb, ~water & ~core)
    json.dump(tab, open(out, "w"), indent=0)
    print({k: len(v) for k, v in tab.items()})


def look(tab, name, key):
    out = np.full(key.shape + (3,), np.nan)
    for u, v in tab.get(name, {}).items():
        out[key == int(u)] = v[:3]
    return out


def render(base, pal, outdir, s2, s1, preview=None):
    tab = json.load(open(pal))
    h, g, c = load(base)
    water, gk, ck, hb, cb, deep = keys(h, g, c)
    img = look(tab, "land_cgh", (ck * 1000 + (gk % 997)) * 10 + hb)
    for name, key in (("land_cg", ck * 1000 + (gk % 997)), ("land_c", ck), ("land_g", gk), ("land_h", hb)):
        miss = np.isnan(img[..., 0])
        if not miss.any():
            break
        img[miss] = look(tab, name, key)[miss]
    # water by distance to the coast only (the artwork's 'deep' samples are misaligned and come out too light)
    wcol = look(tab, "water", 0 * deep + cb)
    img[water] = wcol[water]
    img[np.isnan(img)] = 0.5
    # mountains: the artwork never lined up with the map's peaks, so their learned colour is green;
    # paint rock and snow by height (snow climate / high peaks whiter)
    hv = h[..., 0].astype(float)
    mhi = gk == ((196 << 16) | (128 << 8) | 128); mlo = gk == ((98 << 16) | (65 << 8) | 65)
    snowc = ck == ((237 << 16) | (20 << 8) | 91)
    rock = np.array([0.60, 0.57, 0.52]); snow = np.array([0.94, 0.95, 0.98])
    img[mlo] = img[mlo] * 0.55 + rock * 0.45
    img[mhi] = img[mhi] * 0.3 + rock * 0.7
    ws = np.clip((hv - 110) / 110, 0, 0.9) * np.where(snowc, 1.0, 0.55)
    img[mhi] = img[mhi] * (1 - ws[mhi, None]) + snow * ws[mhi, None]
    # permafrost wasteland (the map's frame, 2026-11-14): pale ice-grey, not the learned (desert-ish) fallback
    perma = (ck == ((255 << 16) | (242 << 8) | 0)) & (gk == ((64 << 16) | (64 << 8) | 64))
    img[perma] = img[perma] * 0.12 + np.array([0.86, 0.89, 0.93]) * 0.88
    rng = np.random.default_rng(91)
    VH, VW = h.shape[:2]
    # land: relief shading (light from the north-west) + soft texture
    hs = ndimage.gaussian_filter(h[..., 0].astype(float), 1.2)
    gy, gx = np.gradient(hs)
    shade = np.clip(1 - 0.045 * (gx + gy), 0.55, 1.45)
    nz = ndimage.gaussian_filter(rng.standard_normal((VH, VW)), 3.0); nz /= nz.std()
    nz2 = ndimage.gaussian_filter(rng.standard_normal((VH, VW)), 1.0); nz2 /= nz2.std()
    tex = 1 + 0.06 * nz + 0.04 * nz2
    land = ~water
    # averaging the artwork washes colours out: restore saturation, add broad hue drift (ochre <-> pale)
    grey = img.mean(-1, keepdims=True)
    img[land] = (grey + (img - grey) * 1.35)[land]
    big = ndimage.gaussian_filter(rng.standard_normal((VH, VW)), 14.0); big /= big.std()
    img[land] *= (1 + 0.05 * big[..., None] * np.array([1.0, 0.35, -0.7]))[land]
    img[land] *= (shade * tex)[land][:, None]
    # water: gentle blend of colours across the coast-distance bands + faint texture
    wsm = img.copy()
    for k in range(3):
        a = np.where(water, img[..., k], 0); w = ndimage.gaussian_filter(water.astype(float), 2.0)
        wsm[..., k] = ndimage.gaussian_filter(a, 2.0) / np.maximum(w, 1e-6)
    img[water] = (wsm * (1 + 0.025 * nz)[..., None])[water]
    img = np.clip(img, 0, 1)
    full = Image.fromarray((img * 255).astype(np.uint8))
    os.makedirs(outdir, exist_ok=True)
    for name, (w_, h_) in (("radar_map2.tga", s2), ("radar_map1.tga", s1)):
        full.resize((w_, h_), Image.LANCZOS).save(os.path.join(outdir, name))
        print(name, (w_, h_))
    if preview:
        full.resize((VW // 2, VH // 2), Image.LANCZOS).save(preview)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "train":
        train(a[1], a[2], a[3])
    else:
        sz = lambda s: tuple(int(v) for v in s.split("x"))
        render(a[1], a[2], a[3], sz(a[4]), sz(a[5]), a[a.index("--preview") + 1] if "--preview" in a else None)
