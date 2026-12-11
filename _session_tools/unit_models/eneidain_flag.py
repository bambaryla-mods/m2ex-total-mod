"""Eneidain Refugees banner (user 2026-12-07): a full rectangle (no Lithuanian tail) in a plain gold
border, black field, a gold diagonal band from the top-right corner to the bottom-left, the white Polish eagle top-left and the White Tree of Gondor
bottom-right. Eagle = the crowned Piast eagle of extra_3 (keyed off its red field); tree + seven stars = vector art drawn
here (the mod's Gondor flag tree, data/banners/etw_flags/gondor.tga, is a 256 px blur and ESRGAN made it muddy).
Drawn at the knight cloth's own 1.75:1 so the no-tail knightfit cloth keeps its full size (build_officer_flags NOTAIL).
usage: python eneidain_flag.py [out.png]   (default: flag_sources/officers/eneidain_refugee.png + sources.tsv row)"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
FS = os.path.join(HERE, "flag_sources")
KEY = "eneidain_refugee"
W, H = 1260, 720                       # 1.75:1 = the knight pole05 cloth (ASPECT["knight"] 1.748)
BLACK, GOLD = (14, 14, 16), (212, 168, 58)
BAND = 0.12                            # band width across the diagonal, share of the height (0.20 was too thick, user)
BORDER = 0.05                          # plain gold border round the flag (user 2026-12-07: "just add a border")
EDGE = BORDER + 0.04                   # emblems keep this far from the flag's edges (inside the border)
MARGIN = 0.05                          # black kept between an emblem and the band, share of the height (stars touched it)


def keyed(im, field, lo=60, hi=150):
    """im with `field` keyed out: alpha from the colour distance, colour un-mixed from the field"""
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    d = np.sqrt(((a - np.array(field, np.float32)) ** 2).sum(-1))
    al = np.clip((d - lo) / (hi - lo), 0, 1)
    c = (a - (1 - al[..., None]) * np.array(field, np.float32)) / np.maximum(al[..., None], 1e-3)
    out = np.dstack([np.clip(c, 0, 255), al * 255]).astype(np.uint8)
    o = Image.fromarray(out, "RGBA")
    return o.crop(o.getbbox())


def eagle():
    im = Image.open(os.path.join(FS, "officers_composed", "extra_3.png")).convert("RGB")
    a = np.asarray(im).astype(np.int32)
    field = tuple(int(v) for v in np.median(a[:40, :40].reshape(-1, 3), 0))
    return keyed(im, field)


def tree(w, h):
    """the White Tree under seven stars, drawn as clean vector art at w x h (the mod's own Gondor flag tree is a
    256 px blur; ESRGAN made it muddy): tapering bezier strokes, symmetric, supersampled"""
    k = 4; W2, H2 = w * k, h * k
    im = Image.new("L", (W2, H2), 0); d = ImageDraw.Draw(im)
    sc = min(W2 / 1.2, H2 / 1.2)                                  # design units: x -0.6..0.6, y 0..1.2 (down)
    P = lambda x, y: (W2 / 2 + x * sc, (H2 - 1.2 * sc) / 2 + y * sc)

    def stroke(p0, c, p1, r0, r1, n=90):
        for i in range(n + 1):
            t = i / n
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]
            r = (r0 + (r1 - r0) * t) * sc; X, Y = P(x, y)
            d.ellipse((X - r, Y - r, X + r, Y + r), fill=255)

    def star(x, y, R, pts=5):
        X, Y = P(x, y); q = []
        for i in range(2 * pts):
            a = -np.pi / 2 + i * np.pi / pts; rr = R * sc * (1 if i % 2 == 0 else 0.42)
            q.append((X + rr * np.cos(a), Y + rr * np.sin(a)))
        d.polygon(q, fill=255)

    def branch(x, y, ang, ln, wd, depth):
        """a curved limb from (x, y) at `ang` (radians from vertical, + = right) that bends upward, forking twice"""
        ang2 = ang * 0.55                                          # the tip turns toward the sky
        c = (x + 0.5 * ln * np.sin(ang), y - 0.5 * ln * np.cos(ang))
        e = (c[0] + 0.5 * ln * np.sin(ang2), c[1] - 0.5 * ln * np.cos(ang2))
        stroke((x, y), c, e, wd, wd * 0.62)
        if depth:
            for da in (-0.42, 0.38):
                branch(e[0], e[1], ang2 + da, ln * 0.62, wd * 0.70, depth - 1)
        else:
            stroke(e, e, e, wd * 0.9, wd * 0.9, 1)                 # rounded tip

    stroke((0, 1.13), (0, 0.78), (0, 0.39), 0.038, 0.018)           # trunk
    for sg in (-1, 1):
        stroke((0, 0.98), (sg * 0.06, 1.12), (sg * 0.24, 1.15), 0.024, 0.007)   # roots
        stroke((0, 1.04), (sg * 0.10, 1.13), (sg * 0.15, 1.17), 0.016, 0.006)
        for y0, ang, ln, wd in ((0.82, 1.25, 0.26, 0.022), (0.68, 1.05, 0.23, 0.020), (0.55, 0.80, 0.19, 0.018),
                                (0.44, 0.45, 0.15, 0.016)):
            branch(0, y0, sg * ang, ln, wd, 2)
    branch(0, 0.40, 0.0, 0.10, 0.016, 1)                             # the leader
    R, C = 0.58, 0.64                                              # seven stars on an arc over the crown
    for th in np.linspace(np.radians(22), np.radians(158), 7):
        star(R * np.cos(th), C - R * np.sin(th), 0.046)
    a = im.resize((w, h), Image.LANCZOS)
    o = Image.new("RGBA", (w, h), (245, 245, 245, 0)); o.putalpha(a)
    return o.crop(o.getbbox())


def fit(im, box_w, box_h):
    s = min(box_w / im.width, box_h / im.height)
    return Image.merge("RGBA", [c.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS) for c in im.split()])


def band_line():
    """the band's centre line runs between the INNER corners of the border (top-right -> bottom-left): through the
    outer corners it missed them on a non-square flag (user 2026-12-07: "the band is not in the middle of used area").
    -> unit normal (nx, ny) pointing to the lower-right, offset c: signed distance of p = p.n - c"""
    b0 = BORDER * H
    dx, dy = W - 2 * b0, H - 2 * b0
    n = np.array([dy, dx]) / np.hypot(dx, dy)
    return n, float(np.dot(n, [W - b0, b0]))


def clear_of_band(im, cx, cy, side):
    """top-left paste position for `im` centred at (cx, cy), pushed along the band's normal (away from it, side -1 =
    upper-left triangle, +1 = lower-right) until none of its pixels comes within MARGIN of the band"""
    (nx, ny), c = band_line()
    ys, xs = np.nonzero(np.asarray(im.split()[3]) > 40)
    ox, oy = cx - im.width / 2, cy - im.height / 2
    proj = xs * nx + ys * ny
    lim = BAND * H / 2 + MARGIN * H
    off = ox * nx + oy * ny - c
    need = (lim - (off + proj.min())) if side > 0 else ((off + proj.max()) + lim)
    if need > 0:
        ox += side * need * nx; oy += side * need * ny
    return round(ox), round(oy)


def flag():
    k = 4                                                       # supersampled band edges
    base = Image.new("RGB", (W * k, H * k), BLACK)
    d = ImageDraw.Draw(base)
    (nx, ny), c = band_line()
    hw = BAND * H / 2
    n = np.array([nx, ny]); t = np.array([-ny, nx])               # across / along the band
    p0 = n * c                                                  # a point on the centre line
    far = 2 * (W + H)
    q = [p0 + t * far + n * hw, p0 - t * far + n * hw, p0 - t * far - n * hw, p0 + t * far - n * hw]
    d.polygon([(x * k, y * k) for x, y in q], fill=GOLD)
    b = round(BORDER * H * k)
    for r_ in ((0, 0, W * k, b), (0, H * k - b, W * k, H * k), (0, 0, b, H * k), (W * k - b, 0, W * k, H * k)):
        d.rectangle(r_, fill=GOLD)                             # the band runs into it, so both corners close
    base = base.resize((W, H), Image.LANCZOS).convert("RGBA")
    # the two free triangles of the area inside the border: emblems centred on each one's incentre, sized to its
    # inscribed circle minus the band
    b0 = BORDER * H; Wi, Hi = W - 2 * b0, H - 2 * b0
    r = (Wi + Hi - np.hypot(Wi, Hi)) / 2
    free = r - BAND * H / 4
    eg = eagle()
    for make, cx, cy, side in ((lambda k: fit(eg, 2 * free * 0.90 * k, 2 * free * 0.95 * k), b0 + r * 1.06, b0 + r * 0.97, -1),
                               (lambda k: tree(round(2 * free * 1.05 * k), round(2 * free * 1.05 * k)),
                                W - b0 - r * 1.0, H - b0 - r * 0.94, 1)):
        for k in np.arange(1.0, 0.5, -0.03):                   # shrink until it is clear of the band AND the edges
            im = make(k); x, y = clear_of_band(im, cx, cy, side)
            m = EDGE * H
            if x >= m and y >= m and x + im.width <= W - m and y + im.height <= H - m:
                break
        print(f"emblem {'eagle' if side < 0 else 'tree'}: scale {k:.2f} at {x},{y} size {im.size}")
        base.alpha_composite(im, (x, y))
    return base.convert("RGB")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FS, "officers", KEY + ".png")
    flag().save(out)
    print("wrote", out)
    if len(sys.argv) == 1:
        tsv = os.path.join(FS, "officers", "sources.tsv")
        rows = [r for r in open(tsv, encoding="utf-8").read().splitlines() if r and not r.startswith(KEY + "\t")]
        rows.append(f"{KEY}\tflag\tEneidain Refugees banner (eagle from extra_3, White Tree drawn by the script)\tmade for SS6.3 (eneidain_flag.py)\t-")
        open(tsv, "w", encoding="utf-8").write("\n".join(rows) + "\n")
        print("sources.tsv row", KEY)
