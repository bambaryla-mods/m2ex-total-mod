"""Origo heater shields: white crosses -> Inquisition-style 'I' (stem, flared serifs, crossbar, skull) on the red field.
(2026-11-22). Edits att_Knights_of_origo_diff.texture in place (backup data/_backup_origo_shield_2026-11-22, which every
rerun starts from). The cwp_order_* builds copy this sheet, so rerun order_origo.py build + install afterwards.
usage: python origo_shield.py [--preview out.png]
"""
import sys, os, shutil
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import texio

SS = os.path.dirname(os.path.dirname(HERE))
ATT = os.path.join(SS, "data", "unit_models", "_units", "warhammer", "Merc", "model", "origo", "att_Knights_of_origo_diff.texture")
NORM = ATT.replace("_diff.texture", "_norm.texture")
BK = os.path.join(SS, "data", "_backup_origo_shield_2026-11-22")
UP = 2                                                 # sheet upscaled 1024 -> 2048 (user: 1024 was too crunchy)
FRONTS = [tuple(v * UP for v in b) for b in          # heater front faces, given on the 1024 sheet (shield_35, _36)
          [(0, 440, 92, 590), (126, 440, 220, 590)]]
SILVER, EDGE, BONE, SOCKET = (205, 205, 212), (28, 16, 16), (226, 214, 188), (18, 10, 10)
SS_K = 8                                               # supersampling for the symbol


def heater_mask(rgb):
    r, g, b = [rgb[..., i].astype(int) for i in range(3)]
    red = (r > 70) & (r > g + 40) & (r > b + 40)
    light = (r > 110) & (g > 110) & (b > 110)
    m = np.zeros(red.shape, bool)
    for y in range(red.shape[0]):
        xs = np.nonzero(red[y])[0]
        if len(xs) > 3:
            m[y, xs[0]:xs[-1] + 1] = True
    clean = red & (g < 0.42 * r) & (b < 0.42 * r)          # anything paler is cross or its anti-aliased rim
    hole = m & ~clean
    for _ in range(2):                                     # grow by 2 px to take the pink fringe too
        hole = hole | (np.roll(hole, 1, 0) | np.roll(hole, -1, 0) | np.roll(hole, 1, 1) | np.roll(hole, -1, 1)) & m
    return m, red, hole


def inpaint(rgb, hole, keep):
    out = rgb.astype(float).copy(); hole = hole.copy(); known = keep & ~hole
    for _ in range(200):
        if not hole.any():
            break
        acc = np.zeros_like(out); n = np.zeros(hole.shape)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            s = np.roll(np.roll(known, dy, 0), dx, 1); v = np.roll(np.roll(out, dy, 0), dx, 1)
            acc += v * s[..., None]; n += s
        fill = hole & (n > 0)
        out[fill] = acc[fill] / n[fill][:, None]
        known |= fill; hole &= ~fill
    return out


def symbol(w, h):
    """RGBA symbol for a heater front w x h (pixels)."""
    W, H = w * SS_K, h * SS_K
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = W * 0.5
    y0, y1 = H * 0.13, H * 0.68                       # I from top serif to bottom serif
    st, sh = W * 0.085, H * 0.055                     # half stem width, serif height
    ol = max(2, int(W * 0.022))

    def poly(p, fill):
        d.polygon(p, fill=EDGE + (255,)); c = np.mean(p, 0)
        shrink = [(x + (c[0] - x) * 0, y) for x, y in p]
        d.polygon(p, fill=EDGE + (255,), outline=EDGE + (255,), width=ol)
        d.polygon(shrink, fill=fill + (255,))

    def serif(y, half):                                # flared bar with pointed ends
        return [(cx - half, y), (cx - half - W * 0.06, y - sh * 0.9), (cx + half + W * 0.06, y - sh * 0.9),
                (cx + half, y), (cx + half + W * 0.06, y + sh * 0.9), (cx - half - W * 0.06, y + sh * 0.9)]
    for p in ([(cx - st, y0), (cx + st, y0), (cx + st, y1), (cx - st, y1)],      # stem
              serif(y0, W * 0.24), serif(y1, W * 0.17)):
        d.polygon(p, fill=EDGE + (255,))
    ym = H * 0.40                                      # crossbar behind the skull
    d.polygon([(cx - W * 0.33, ym - sh * 0.45), (cx + W * 0.33, ym - sh * 0.45),
               (cx + W * 0.33, ym + sh * 0.45), (cx - W * 0.33, ym + sh * 0.45)], fill=EDGE + (255,))
    # silver fill inset by the outline width
    for p in ([(cx - st + ol, y0), (cx + st - ol, y0), (cx + st - ol, y1), (cx - st + ol, y1)],):
        d.polygon(p, fill=SILVER + (255,))
    for y, half in ((y0, W * 0.24), (y1, W * 0.17)):
        q = serif(y, half); c = np.mean(q, 0)
        d.polygon([(x + (c[0] - x) * 0.07, yy + (c[1] - yy) * 0.35) for x, yy in q], fill=SILVER + (255,))
    d.rectangle([cx - W * 0.33 + ol, ym - sh * 0.45 + ol, cx + W * 0.33 - ol, ym + sh * 0.45 - ol], fill=SILVER + (255,))
    # skull
    r = W * 0.15; sy = ym - r * 0.25
    d.ellipse([cx - r - ol, sy - r - ol, cx + r + ol, sy + r + ol], fill=EDGE + (255,))
    d.rectangle([cx - r * 0.62 - ol, sy + r * 0.3, cx + r * 0.62 + ol, sy + r * 1.35 + ol], fill=EDGE + (255,))
    d.ellipse([cx - r, sy - r, cx + r, sy + r], fill=BONE + (255,))
    d.rectangle([cx - r * 0.62, sy + r * 0.3, cx + r * 0.62, sy + r * 1.35], fill=BONE + (255,))
    for sx in (-1, 1):
        ex = cx + sx * r * 0.42
        d.ellipse([ex - r * 0.3, sy - r * 0.05, ex + r * 0.3, sy + r * 0.55], fill=SOCKET + (255,))
    d.polygon([(cx, sy + r * 0.62), (cx - r * 0.14, sy + r * 0.92), (cx + r * 0.14, sy + r * 0.92)], fill=SOCKET + (255,))
    for k in (-2, -1, 0, 1, 2):                        # teeth gaps
        x = cx + k * r * 0.22
        d.line([(x, sy + r * 1.05), (x, sy + r * 1.35)], fill=SOCKET + (255,), width=max(1, ol // 2))
    return im.resize((w, h), Image.LANCZOS)


def main():
    os.makedirs(BK, exist_ok=True)
    bk, nbk = os.path.join(BK, os.path.basename(ATT)), os.path.join(BK, os.path.basename(NORM))
    for src, dst in ((ATT, bk), (NORM, nbk)):
        if not os.path.exists(dst):
            shutil.copy2(src, dst)
    img, hdr = texio.load(bk)
    nimg, nhdr = texio.load(nbk)
    img, nimg = [im.convert("RGBA").resize((im.width * UP, im.height * UP), Image.LANCZOS) for im in (img, nimg)]
    A, NA = np.array(img), np.array(nimg)
    for x0, y0, x1, y1 in FRONTS:
        reg = A[y0:y1, x0:x1]
        m, red, hole = heater_mask(reg[..., :3])
        reg[..., :3] = np.clip(inpaint(reg[..., :3], hole, m), 0, 255).astype(np.uint8)
        # the crosses are embossed in the normal map too: flatten them there (wider: the relief rim spreads)
        nh = hole.copy()
        for _ in range(3):
            nh = nh | (np.roll(nh, 1, 0) | np.roll(nh, -1, 0) | np.roll(nh, 1, 1) | np.roll(nh, -1, 1)) & m
        nreg = NA[y0:y1, x0:x1]
        nreg[..., :3] = np.clip(inpaint(nreg[..., :3], nh, m), 0, 255).astype(np.uint8)
        NA[y0:y1, x0:x1] = nreg
        ys, xs = np.nonzero(m)
        bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        sym = np.array(symbol(bx1 - bx0, by1 - by0)).astype(float)
        a = sym[..., 3:4] / 255.0 * m[by0:by1, bx0:bx1, None]
        sub = reg[by0:by1, bx0:bx1, :3].astype(float)
        reg[by0:by1, bx0:bx1, :3] = (sub * (1 - a) + sym[..., :3] * a).astype(np.uint8)
        A[y0:y1, x0:x1] = reg
    out, nout = Image.fromarray(A, "RGBA"), Image.fromarray(NA, "RGBA")
    if "--preview" in sys.argv:
        p = sys.argv[sys.argv.index("--preview") + 1]
        box, k = (0, 430 * UP, 270 * UP, 590 * UP), 4 // UP
        s = Image.new("RGB", (1080, 1280))
        s.paste(out.crop(box).resize((1080, 640), Image.NEAREST).convert("RGB"), (0, 0))
        s.paste(nout.crop(box).resize((1080, 640), Image.NEAREST).convert("RGB"), (0, 640))
        s.save(p); print("preview", p)
        return
    texio.save(ATT, out, hdr)
    texio.save(NORM, nout, nhdr)
    print("written", ATT, "+ normal")


if __name__ == "__main__":
    main()
