"""Two self-drawn officer flags (2026-11-17, school standard bearers):
  spqr    - Roman vexillum: crimson field, gold SPQR inside a gold laurel wreath (Romanus school, roman signifer)
  britain - the Union Flag, 3:5, drawn to the official construction (Britonus school, the 1648 hat bearer)
Written to flag_sources/officers/<key>.png; officer_flags_compose.py then treats them like the fetched flags."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flag_sources", "officers")
S = 4


def spqr():
    W, H = 1080, 720
    im = Image.new("RGB", (W * S, H * S), (150, 18, 26)); d = ImageDraw.Draw(im)
    gold, dark = (222, 178, 62), (110, 70, 20)
    cx, cy, R = W * S / 2, H * S / 2, H * S * 0.38
    # laurel: two branches from the foot round both sides, open at the top
    for side in (-1, 1):
        for t in np.linspace(0.06, 0.84, 12):
            ang = np.pi / 2 + side * t * np.pi * 0.95
            x, y = cx + R * np.cos(ang) * 1.55, cy + R * np.sin(ang)
            for off in (-1, 1):
                L = H * S * 0.05
                leaf = Image.new("L", (int(L * 3), int(L * 3)), 0)
                ImageDraw.Draw(leaf).ellipse((L * 1.5 - L, L * 1.5 - L * 0.4, L * 1.5 + L, L * 1.5 + L * 0.4), fill=255)
                tang = ang + side * np.pi / 2
                leaf = leaf.rotate(-np.degrees(tang + off * 0.55 * side), resample=Image.BICUBIC)
                ox, oy = x + off * L * 0.5 * np.cos(ang), y + off * L * 0.5 * np.sin(ang)
                im.paste(dark, (int(ox - leaf.width / 2) + 6, int(oy - leaf.height / 2) + 6), leaf)
                im.paste(gold, (int(ox - leaf.width / 2), int(oy - leaf.height / 2)), leaf)
    font = ImageFont.truetype("C:/Windows/Fonts/BOOKOSB.TTF", int(H * S * 0.24))
    bb = d.textbbox((0, 0), "SPQR", font=font)
    tx, ty = cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]
    d.text((tx + 10, ty + 10), "SPQR", font=font, fill=dark)
    d.text((tx, ty), "SPQR", font=font, fill=gold)
    return im.resize((W, H), Image.LANCZOS)


def union_flag():
    """Union Flag 3:5 (the land-flag proportion), built on the 30 x 60 construction grid stretched to 30 x 50"""
    H = 720; W = 1200
    s = W * S / 60.0                      # grid unit along x on the 60-wide construction, then stretched
    im = Image.new("RGB", (60 * 40, 30 * 40), (1, 33, 105)); d = ImageDraw.Draw(im)
    u = 40
    white, red = (255, 255, 255), (200, 16, 46)
    Wg, Hg = 60 * u, 30 * u
    # St Andrew: white saltire, 6 units wide (perpendicular half-width 3)
    import math
    def band(x0, y0, x1, y1, half, col):
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); nx, ny = -dy / L * half, dx / L * half
        d.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], fill=col)
    band(0, 0, Wg, Hg, 3 * u, white); band(0, Hg, Wg, 0, 3 * u, white)
    # St Patrick: red saltire 2 wide, counterchanged (offset to the side away from the hoist-top, clockwise)
    cxg, cyg = Wg / 2, Hg / 2
    def red_arm(x1, y1, sign):
        dx, dy = x1 - cxg, y1 - cyg; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
        o0, o1 = 0, 2 * u * sign
        d.polygon([(cxg + nx * o0, cyg + ny * o0), (x1 + nx * o0, y1 + ny * o0), (x1 + nx * o1, y1 + ny * o1), (cxg + nx * o1, cyg + ny * o1)], fill=red)
    for (x1, y1), sg in (((0, 0), -1), ((Wg, 0), -1), ((Wg, Hg), -1), ((0, Hg), -1)):
        red_arm(x1, y1, sg)
    # St George: white cross 10 wide, red cross 6 wide
    d.rectangle((cxg - 5 * u, 0, cxg + 5 * u, Hg), fill=white); d.rectangle((0, cyg - 5 * u, Wg, cyg + 5 * u), fill=white)
    d.rectangle((cxg - 3 * u, 0, cxg + 3 * u, Hg), fill=red); d.rectangle((0, cyg - 3 * u, Wg, cyg + 3 * u), fill=red)
    # the counterchange: in the upper hoist the broad white lies ABOVE the red (drawn the other way round, so flip)
    return im.transpose(Image.FLIP_TOP_BOTTOM).resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    spqr().save(os.path.join(OUT, "spqr.png")); union_flag().save(os.path.join(OUT, "britain.png"))
    print("written spqr.png, britain.png")
