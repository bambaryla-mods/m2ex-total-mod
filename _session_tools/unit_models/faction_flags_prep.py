"""Prepare the faction banner images (2026-11-17): flag_sources/factions_src/<key>.img (the user's downloads) ->
flag_sources/factions/<key>.png, with the per-flag fixes the user asked for after seeing them in battle.
usage: python faction_flags_prep.py"""
import os, sys, colorsys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, "flag_sources", "factions_src"), os.path.join(HERE, "flag_sources", "factions")
KEYS = ['adunaim', 'gondor', 'arnor', 'amroth', 'rohan', 'dale', 'thorns', 'eriador', 'rhun', 'europa', 'imperium', 'dominion']


def letterbox(im):            # adunaim: black bars left/right
    a = np.asarray(im.convert("RGB")).astype(int)
    cols = np.nonzero(a.max(axis=(0, 2)) > 40)[0]; rows = np.nonzero(a.max(axis=(1, 2)) > 40)[0]
    return im.crop((cols.min(), rows.min(), cols.max() + 1, rows.max() + 1))


def product_photo(im):        # eriador: the green flag on a white product photo
    a = np.asarray(im.convert("RGB")).astype(int)
    g = (a[..., 1] > a[..., 0] + 15) & (a[..., 1] > a[..., 2] + 15)
    rows = np.nonzero(g.sum(1) > g.shape[1] * 0.3)[0]; cols = np.nonzero(g.sum(0) > g.shape[0] * 0.15)[0]
    return im.crop((cols.min() + 6, rows.min() + 6, cols.max() - 5, rows.max() - 5))


def inset(l, t, r, b):        # crop fixed borders (pixels from each edge)
    return lambda im: im.crop((l, t, im.width - r, im.height - b))


def recolour_bg(new, tol=120):
    """replace the flag's background (its most common colour) by `new`; anti-aliased edges keep their mix"""
    def f(im):
        a = np.asarray(im.convert("RGBA")).astype(np.float32)
        q = (a[..., :3] // 8).reshape(-1, 3).astype(int)
        v, c = np.unique(q, axis=0, return_counts=True)
        bg = a[..., :3].reshape(-1, 3)[np.all(q == v[c.argmax()], axis=1)].mean(0)
        d = np.linalg.norm(a[..., :3] - bg, axis=2)
        alpha = np.clip(d / tol, 0, 1)[..., None]          # 0 = pure background, 1 = foreground
        a[..., :3] = a[..., :3] + (1 - alpha) * (np.array(new, np.float32) - bg)
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    return f


def hue_to(target_deg, keep=(18, 70), min_sat=0.12):
    """move every hue outside `keep` (gold/yellow) to target_deg, keeping saturation and value (purple/red -> blue)"""
    def f(im):
        a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255
        rgb = a[..., :3]
        mx, mn = rgb.max(2), rgb.min(2)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
        hsv = np.vectorize(colorsys.rgb_to_hsv, otypes=[float, float, float])(rgb[..., 0], rgb[..., 1], rgb[..., 2])
        h = hsv[0] * 360
        move = ~((h >= keep[0]) & (h <= keep[1])) & (sat >= min_sat)
        hn = np.where(move, target_deg / 360, hsv[0])
        out = np.stack(np.vectorize(colorsys.hsv_to_rgb, otypes=[float, float, float])(hn, hsv[1], hsv[2]), -1)
        a[..., :3] = out
        return Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "RGBA")
    return f


def trim(im):                 # thin off-colour edge lines (officer_flags_compose.trim_border)
    import sys
    sys.path.insert(0, HERE)
    from officer_flags_compose import trim_border
    return trim_border(im)


def darker(k):
    def f(im):
        a = np.asarray(im.convert("RGBA")).astype(np.float32); a[..., :3] *= k
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    return f



# ---------------- frames (user 2026-11-17: "a decent frame, like rohan has") ----------------
def frame(metal, style="rohan", thick=0.07, band_dark=0.7):
    """a border style from flag_borders + an inner rule around the OUTSIDE of the flag (nothing of the flag is
    covered): ink and rule in `metal`, the band in the flag's own edge colour darkened"""
    import flag_borders
    def f(im):
        im = im.convert("RGBA"); W, H = im.size
        bh0, bv0 = flag_borders.band_size(style)
        T = max(8, round(thick * H)); rule = max(2, round(T * 8 / 57))       # Rohan's rule : band proportion
        sc = (T - rule) / max(bh0, bv0)                                     # style px -> flag px
        th, tv = round(bh0 * sc), round(bv0 * sc)                          # band thickness top/bottom, left/right
        Wc, Hc = W + 2 * (tv + rule), H + 2 * (th + rule)
        Wu, Hu = round(Wc / sc), round(Hc / sc)                            # the frame in style px
        p = flag_borders.style(style)(Wu - 2 * bv0, Hu - 2 * bh0)
        m = np.zeros((Hu, Wu))
        bh, bv = bh0, bv0
        m[:bh, bv:Wu - bv] = p["top"]; m[Hu - bh:, bv:Wu - bv] = p["bottom"]
        m[bh:Hu - bh, :bv] = p["left"]; m[bh:Hu - bh, Wu - bv:] = p["right"]
        m[:bh, :bv] = p["tl"]; m[:bh, Wu - bv:] = p["tr"]; m[Hu - bh:, :bv] = p["bl"]; m[Hu - bh:, Wu - bv:] = p["br"]
        mask = np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).resize((Wc, Hc), Image.LANCZOS)) / 255.0
        x0, y0 = tv + rule, th + rule
        mask = mask.copy(); mask[th:Hc - th, tv:Wc - tv] = 1.0             # the inner rule
        a = np.asarray(im.convert("RGB")).astype(np.float32)
        edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
        q = (edge // 16).astype(int); v, cnt = np.unique(q, axis=0, return_counts=True)
        band = edge[np.all(q == v[cnt.argmax()], axis=1)].mean(0) * band_dark
        out = np.empty((Hc, Wc, 3), np.float32); out[:] = band
        out = out * (1 - mask[..., None]) + np.array(metal, np.float32) * mask[..., None]
        out[y0:y0 + H, x0:x0 + W] = a                                       # the flag itself untouched
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return f


# borders by people (user 2026-11-17: "Northmen flags should have the same border, dunedain should have the same
# border etc"); the metal is per faction, from its own flag. Rohan keeps the knotwork in its own image.
FRAMES = {
    # Northmen: Rohan's knotwork
    "dale": ("rohan", (225, 180, 90)), "eriador": ("rohan", (195, 215, 160)), "thorns": ("rohan", (240, 195, 40)),
    # Eneidain: Ostell floral chain
    "gondor": ("floral", (225, 225, 225)), "arnor": ("floral", (225, 225, 225)), "amroth": ("floral", (215, 222, 235)),
    # Europeans (Europa, Imperium): Ostell scrollwork
    "europa": ("scroll", (250, 200, 30)), "imperium": ("scroll", (215, 170, 75)),
    # peoples of their own
    "adunaim": ("meander", (205, 150, 105)),     # near-Eneidain conquerors: Greek key
    "rhun": ("wolftooth", (212, 170, 80)),       # not Men: geometric
    "dominion": ("fence", (150, 156, 168)),      # Angmar: iron fence of spikes
}

OPS = {
    "adunaim": [letterbox],
    # user: "15% darker" twice, then "switch to the background colour of its other banners": their green measured
    # in a battle screenshot next to ours, converted back to a texture colour
    "imperium": [inset(43, 43, 44, 43)],                     # its gold border off: the European scrollwork instead
    "eriador": [product_photo, darker(0.85), darker(0.85), recolour_bg((44, 92, 73))],
    "dominion": [trim, recolour_bg((10, 50, 130), tol=45)],           # Angmar (Commons, red field): "needs recolour" -> the navy
    "rhun": [inset(12, 12, 10, 11)],                          # user: "black border" (frame line 7-11 px in)
    "rohan": [inset(19, 18, 20, 19)],                         # user: "has an outline too" (outer gold band)
    "amroth": [recolour_bg((1, 0, 102))],                     # user's swatch: replace the cyan background
    "dale": [inset(34, 29, 37, 31), hue_to(228)],   # user: "too much outline", "hued into blueish"; gold frame off too (Northmen knotwork)
    "thorns": [trim],                                         # new source (2026-11-17); any thin edge line trimmed
}

if __name__ == "__main__":
    for k in KEYS:
        im = Image.open(os.path.join(SRC, k + ".img")).convert("RGBA")
        for op in OPS.get(k, []):
            im = op(im)
        if k in FRAMES and "--no-frames" not in sys.argv:
            st, metal = FRAMES[k]
            im = frame(metal, st)(im)
        im.save(os.path.join(OUT, k + ".png")); print(k, im.size)
