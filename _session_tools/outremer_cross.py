"""Outremer light units (2026-12-07): the Jerusalem cross on the KoJ sergeant kite shields.
usage: python outremer_cross.py <out.texture> [preview.png]
Reads the KoJ kite sheet (9koj_kite_shields_diff_1), repaints the six kite-shield faces (the shield groups of
koj_sergeant_men_at_arms, category 'Att') as a white field with the gold Jerusalem cross (cross potent + four crosslets),
keeping the original rim and the sheet's scratch detail. Each face lies on the sheet with its top to the RIGHT (+x)."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
from m2mesh import Mesh
import texio

SD = os.path.abspath(os.path.join(HERE, "..", "data"))
SRC = os.path.join(SD, "unit_models/_Units/protectorates/koj/textures/9koj_kite_shields_diff_1.texture")
MESH = os.path.join(SD, "unit_models/_Units/protectorates/koj/koj_sergeant_men_at_arms_lod0.mesh")
# the six shield faces on the 2048 sheet (x0, y0, x1, y1), read off the UV overlay
FACES = [(65, 195, 256, 287), (258, 195, 446, 287), (65, 290, 256, 382), (258, 290, 446, 382),
         (65, 385, 256, 478), (258, 385, 446, 478)]
WHITE = np.array([236, 233, 222], float)
GOLD = (214, 168, 48)
EDGE = (92, 62, 18)
RIM = np.array([70, 58, 44], float)   # dark leather edge
BORDER, BORDER_W = GOLD, 0.06               # shield bordure colour, band width as a share of the shield width
EMBLEM = 0.23                           # arm reach as a share of the shield width (first version: .33 x .56; .28 before 'a bit smaller')


def face_mask(size):
    """pixels the shield triangles cover (UV rule: att half), as a bool array"""
    m = Mesh(MESH); UV = np.frombuffer(m.array(0), '<f4').reshape(-1, 2)
    W, H = size
    img = Image.new("L", size, 0); d = ImageDraw.Draw(img)
    for g in m.groups:
        if g.cat != "Att" or len(g.tris) <= 1:
            continue
        for tr in g.tris:
            if UV[tr[0], 0] < 0.5:
                continue
            d.polygon([((2 * UV[i, 0] - 1) * W, UV[i, 1] * H) for i in tr], fill=255)
    return np.array(img) > 0


def cross_layer(w, h, ss=8, across=0.5):
    """RGBA of the Jerusalem cross for a face w x h (sheet orientation: shield top = +x). Drawn upright in a
    (h x w) local frame (shield width across, length down), then rotated so the top points right."""
    W, L = h * ss, w * ss                         # local: W across the shield, L along it (top at y=0)
    im = Image.new("RGBA", (W, L), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # user 2026-12-07: smaller (the full-size cross looked crunchy), it need not fill the shield; no dark outline.
    # Proportions from one arm reach R (equal arms): arm/crossbar half-thickness .2R, crossbar half-length .38R,
    # crosslets centred at .52R diagonally, half-size .18R - clear gaps between every part at any texture size.
    R = W * EMBLEM
    cx, cy = W * across, L * 0.33                 # centre: on the shield centreline (across), toward the wide top
    t = 0.2 * R
    ax = ay = R
    bar = 0.38 * R

    def rect(x0, y0, x1, y1):
        d.rectangle([x0, y0, x1, y1], fill=GOLD)

    def cross(x, y, rx, ry, th, potent):
        rect(x - th, y - ry, x + th, y + ry)
        rect(x - rx, y - th, x + rx, y + th)
        if potent:
            for sx, sy, hor in ((0, -ry, True), (0, ry, True), (-rx, 0, False), (rx, 0, False)):
                if hor:
                    rect(x - bar, y + sy - th, x + bar, y + sy + th)
                else:
                    rect(x + sx - th, y - bar, x + sx + th, y + bar)
        # repaint the centre without inner outlines
        d.rectangle([x - th + ss, y - ry + ss, x + th - ss, y + ry - ss], fill=GOLD)
        d.rectangle([x - rx + ss, y - th + ss, x + rx - ss, y + th - ss], fill=GOLD)

    cross(cx, cy, ax, ay, t, True)
    s, st = 0.18 * R, 0.07 * R                    # the four crosslets
    for qx in (-1, 1):
        for qy in (-1, 1):
            cross(cx + qx * 0.52 * R, cy + qy * 0.52 * R, s, s, st, False)
    im = im.rotate(-90, expand=True)              # local top (y=0) -> +x on the sheet (PIL: positive = CCW)
    return im.resize((w, h), Image.LANCZOS)


def build():
    img, hdr = texio.load(SRC)
    return paint(img), hdr


def paint(img):
    """the cross on the six faces of any copy of the KoJ kite sheet (2048 layout; packed weapon islands elsewhere stay)"""
    assert img.size == (2048, 2048), img.size
    rgba = img.convert("RGBA"); A = np.array(rgba).astype(float)
    mask = face_mask(rgba.size)
    # keep the dark rim: erode the face mask by a few pixels
    inner = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9))) > 0
    rx0, ry0, rx1, ry1 = FACES[-1]
    # scratch detail from the ORIGINAL sheet, so repainting an already-crossed copy shows no old cross
    rl = np.array(texio.load(SRC)[0].convert("RGB")).astype(float)[ry0:ry1, rx0:rx1].mean(axis=2)
    rb = np.array(Image.fromarray(rl.astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(float)
    ref_detail = np.clip(1.0 + (rl - rb) / 255.0 * 0.9, 0.8, 1.12).astype(np.float32)
    for x0, y0, x1, y1 in FACES:
        reg = inner[y0:y1, x0:x1]
        src = A[y0:y1, x0:x1, :3]
        # scratches only, taken from the plain red shield (last face) for all six, so no old design shows through
        detail = np.array(Image.fromarray(ref_detail).resize((x1 - x0, y1 - y0), Image.BILINEAR)).astype(float)
        rim = mask[y0:y1, x0:x1] & ~reg
        field = WHITE[None, None, :] * detail[..., None]
        cl = np.array(cross_layer(x1 - x0, y1 - y0)).astype(float)
        a = cl[..., 3:4] / 255.0
        paint = field * (1 - a) + cl[..., :3] * detail[..., None] * a
        out = src.copy(); out[reg] = paint[reg]
        out[rim] = (RIM[None, None, :] * detail[..., None])[rim]     # one rim colour (the old rims were per design)
        A[y0:y1, x0:x1, :3] = np.clip(out, 0, 255)
    return Image.fromarray(A.astype(np.uint8), "RGBA").convert(img.mode)


if __name__ == "__main__":
    out = sys.argv[1]
    im, hdr = build()
    texio.save(out, im, hdr)
    if len(sys.argv) > 2:
        im.crop((0, 180, 460, 480)).convert("RGB").resize((920, 600)).save(sys.argv[2])
    print("wrote", out)
