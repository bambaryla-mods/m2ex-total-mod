"""Visual fingerprint of a unit card's ART: Commonwealth/order cards carry a background tint and a weapon badge, so
two cards with the same picture but different badges (Lazarite Bowmen / Arquebusiers / Crossbowmen, 2026-12-05)
are not byte-equal. Here: subtract the flat tint (card_weapon_icons.untint), blank the badge box, composite on
black, shrink to 24x32 -> float vector. Same art -> distance ~0, different art -> large."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "unit_models"))
import card_weapon_icons as cw  # noqa: E402

SIZE = (24, 32)


def fingerprint(path):
    im = Image.open(path).convert("RGBA")
    t = cw.tint_of(im)
    if t:
        im = cw.untint(im, t)
    W, H = im.size
    s, x, y = cw.badge_box(W, H)
    a = np.array(im)
    pad = max(2, s // 8)
    a[max(0, y - pad):y + s + pad, max(0, x - pad):x + s + pad] = 0     # badge (or the same spot on unbadged cards)
    a = a.astype(np.float32) / 255.0
    rgb = a[..., :3] * a[..., 3:4]                                      # on black
    small = Image.fromarray((rgb * 255).astype(np.uint8), "RGB").resize(SIZE, Image.BILINEAR)
    return np.asarray(small, dtype=np.float32).ravel() / 255.0


def dist(a, b):
    return float(np.abs(a - b).mean())
