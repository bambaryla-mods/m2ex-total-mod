"""Ground textures of the campaign map without a visible repeat (user 2026-12-18: "bothered by the repeated pattern, looks
very unnatural"). The worst was temperate_hills_small.tga (mountains_low): a 512 px image with one pale rock, so wide
ranges showed a grid of pale spots. Each texture is rebuilt from randomly placed pieces of itself, its large light and dark
blotches are levelled and its contrast evened; the 512 px ones become 1024 px, so they repeat half as often.
Writes data/terrain/aerial_map/ground_types/even_<name>.tga and points descr_aerial_map_ground_types_hd.txt at them.
Since M2EX 24/12 the HD mountains take their rock, peak and snow from this same list (mountains_low, mountains_high, snow), so
SS6.3 no longer needs its own descr_aerial_map_ex.txt.
Run after gen_hd_ground.py --apply (that rewrites the list).   python smooth_ground.py [--apply] [--preview out.png]"""
import os, re, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy import ndimage
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAME = os.path.dirname(os.path.dirname(MOD))
TEX = "data/terrain/aerial_map/ground_types/"; LIST = os.path.join(MOD, "data", "descr_aerial_map_ground_types_hd.txt")
KEYS = ("hills", "mountains_high", "mountains_low", "snow")       # grass keeps its own light and dark patches: evened out it looked like a carpet (user: "so flaaaaaaat")
SKIP = ("farm", "cultivated", "impassable_", "beach", "scorched")


def G(a, s):
    """wrapping blur; large ones on a small copy (same result to the eye, far quicker)"""
    f = 1
    while s / f > 8 and a.shape[0] % (f * 2) == 0 and a.shape[0] // f > 64:
        f *= 2
    h = a.shape[0] // f; b = a.reshape(h, f, h, f, -1).mean((1, 3)) if f > 1 else a
    b = np.stack([ndimage.gaussian_filter(b[..., i], s / f, mode="wrap") for i in range(b.shape[-1])], -1)
    if f == 1:
        return b
    c = (np.arange(a.shape[0]) + .5) / f - .5; i0 = np.floor(c).astype(int); t = c - i0; i1 = (i0 + 1) % h; i0 %= h
    b = b[i0] * (1 - t)[:, None, None] + b[i1] * t[:, None, None]
    return b[:, i0] * (1 - t)[None, :, None] + b[:, i1] * t[None, :, None]


def find(n):
    for d in (MOD, GAME):
        if os.path.exists(os.path.join(d, TEX, n)):
            return os.path.join(d, TEX, n)


def level(a, keep=.12):
    """large blotches down to `keep`, local contrast evened; the mean colour stays"""
    s = a.shape[0] / 22; lo = G(a, s); m = a.mean((0, 1)); hi = a - lo
    v = np.sqrt(G((hi ** 2).mean(-1, keepdims=True), s)); hi = hi * np.clip(v.mean() / np.maximum(v, 1e-3), .55, 1.5)
    return m + (lo - m) * keep + hi


def pieces(a, size, rng, cell=160):
    """a size x size tile made of overlapping pieces of a, each taken from a random place (edges wrap)"""
    n = size // cell; g = size / n; h = a.shape[0]; R = int(g * .95); yy, xx = np.mgrid[-R:R, -R:R]
    wob = [G(rng.standard_normal((size, size, 1)), 18)[..., 0] for _ in range(2)]
    wob = [w / w.std() * g * .12 for w in wob]; m = a.mean((0, 1)); acc = np.zeros((size, size, 3)); w2 = np.zeros((size, size, 1))
    for i in range(n):
        for j in range(n):
            Y, X = (yy + int((i + .5) * g)) % size, (xx + int((j + .5) * g)) % size
            w = np.clip(1.16 - np.maximum(abs(yy + wob[0][Y, X]), abs(xx + wob[1][Y, X])) / (g / 2) * .8, 0, .72)[..., None] / .72
            oy, ox = rng.integers(0, h, 2)
            acc[Y, X] += w ** 2 * (a[(yy + oy) % h, (xx + ox) % h] - m); w2[Y, X] += w ** 4
    return m + acc / np.sqrt(np.maximum(w2, 1e-6))


def one(n):
    a = np.asarray(Image.open(find(n)).convert("RGB"), np.float64); rng = np.random.default_rng(len(n) * 7919 + a.shape[0])
    b = level(pieces(level(a), 1024, rng), .25).clip(0, 255); lf = lambda q: G(q, q.shape[0] / 16).std((0, 1)).max()
    return n, b.round().astype(np.uint8), f"{n:36s} {a.shape[0]} px  blotches {lf(a):5.1f} -> {lf(b):4.1f}  contrast {a.std((0, 1)).mean():5.1f} -> {b.std((0, 1)).mean():5.1f}"


def main():
    text = open(LIST, encoding="latin-1", newline="").read(); names = []
    for k, rest in re.findall(r"(?m)^[ \t]+(\w+)[ \t]+([^\r\n;]+)", text):
        if k in KEYS:
            names += [t[5:] if t.startswith("even_") else t for t in rest.split()]
    names = sorted({n for n in names if not any(s in n for s in SKIP)}); out = {}
    with Pool(5) as pool:
        for n, b, line in pool.imap(one, names):
            out[n] = b; print(line)
    if "--preview" in sys.argv:
        sel = ["temperate_hills_small.tga", "temperate_mountain_small.tga", "texture1_hilly_g.tga", "snow_mountain.tga"]; W = Image.new("RGB", (1600, 800))
        for i, n in enumerate(sel):
            if n in out:
                for r, im in enumerate((Image.open(find(n)).convert("RGB"), Image.fromarray(out[n]))):
                    q = im.resize((im.width * 133 // 512,) * 2, Image.LANCZOS)      # the same ground scale for both
                    for y in range(0, 400, q.height):
                        for x in range(0, 400, q.width):
                            W.paste(q.crop((0, 0, min(q.width, 400 - x), min(q.height, 400 - y))), (i * 400 + x, r * 400 + y))
        W.save(sys.argv[sys.argv.index("--preview") + 1])
    if "--apply" in sys.argv:
        for n, b in out.items():
            p = os.path.join(MOD, TEX, "even_" + n); Image.fromarray(b).save(p)
            if os.path.exists(p[:-3] + "dds"):
                os.remove(p[:-3] + "dds")                    # the engine's converted copy of an earlier run
        new = re.sub(r"(?m)^([ \t]+(?:%s)[ \t]+)([^\r\n;]+)" % "|".join(KEYS),
                     lambda m: m[1] + re.sub(r"[A-Za-z0-9_]+\.tga", lambda t: "even_" + t[0] if t[0] in out else t[0], m[2]), text)
        new = re.sub(r"(?m)^[ \t]+(?!(?:%s)\b)\w+[ \t][^\r\n]*" % "|".join(KEYS), lambda m: m[0].replace("even_", ""), new)
        open(LIST, "w", encoding="latin-1", newline="").write(new)
        print("applied", len(out), "textures")


if __name__ == "__main__":
    main()
