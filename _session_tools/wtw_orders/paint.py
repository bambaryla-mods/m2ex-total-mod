"""Sheets: the sergeants' clothes (one 4096 x 2048 sheet per order, for the archer's and the crossbowman's body), the weapon
sheets, the barded horses, and the special units of the Tau and the Eagle Watch."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd

import lazarus_units as U
import order_footmen as O
from wtw_orders.common import (AH, AW, DIR, HELMET, LIB, ORDERS, SERGEANTS, STAGE, WARCRAFT, F, Mesh, bg, group, lib_entries, texio, uv)

POLISH = LIB / F.POLISH
W, H = F.W, F.H
LAZ = dict(cloth=F.LINEN, braid=F.GREEN, field=F.LINEN, emblem="lazarus", on_cape="lazarus", cape=F.LINEN, hem=F.GREEN, size=(.225, .36, .62), race="stormwind", paint=None)
LOOK = {**O.ORDERS, "lazarus": LAZ}
RAMP = {"teutonic": O.IRON, "tau": O.BRONZE, "eaglewatch": O.CRIMSON, "montesa": O.CRIMSON}


def dye(rgb, order, s0=.36):
    """blue paint -> the order's colour, shading kept; bluish steel goes grey"""
    if order == "lazarus":
        return F.blue_to_green(rgb, s0)
    h, s, v = F.hsv(rgb)
    blue = ((h > 185) & (h < 275)).astype(float)
    k = np.clip((s - s0) / .16, 0, 1) * np.clip((rgb.max(2) - rgb.min(2) - 18) / 16, 0, 1) * blue
    lum = rgb @ [.3, .59, .11]
    t = np.clip((.55 * lum + .45 * v * .62) / 255, 0, 1)
    new = np.stack([np.interp(t, [0, .12, .33, .6, 1], c) for c in zip(*RAMP[order])], 2)
    g = (blue * .85 * (1 - k))[..., None]
    k = k[..., None]
    return (rgb * (1 - g) + lum[..., None] * [1.02, 1., .97] * g) * (1 - k) + new * k


def save(name, rgb, alpha=None, head=None):
    STAGE.mkdir(exist_ok=True)
    a = np.full(rgb.shape[:2], 255.) if alpha is None else alpha
    if head is None:
        head = texio.load(LIB / WARCRAFT / "orders/teutonic_3_body.texture")[1]
    texio.save(STAGE / name, Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).round().astype("u1"), "RGBA"), head)


# ---------------------------------------------------------------- sergeants
ARCHER = LIB / WARCRAFT / "human/footarchern_lod0.mesh"
XBOWMAN = LIB / WARCRAFT / "human/human_crossbowsn_lod0.mesh"
SPOT = (1726, 16)                                                    # the other half of a two-sided breast (a helmet nobody wears)


def pieces(order):
    """the footmen's tabard of this order, without its emblem (that is set by place on the new body)"""
    if order == "lazarus":
        keep, F.stamp = F.stamp, lambda *a, **k: None
        try:
            return U.Footman()
        finally:
            F.stamp = keep
    keep, O.mark = O.mark, lambda *a, **k: (lambda *a, **k: None)
    try:
        rgb, _, _, worn, field = O.finished({**O.ORDERS[order], "twosided": False}, 3)
        return O.Pieces(rgb, worn, field)
    finally:
        O.mark = keep


def breast(k):
    """the front half of the breast on the sergeants' sheet, from the footmen's"""
    x0, y0, x1, y1 = O.BREAST
    px = lambda v, i, a, b: np.polyval(k[i], v / a) * b
    return [int(round(v)) for v in (px(x0, 0, W, W), px(y0, 1, H, H), px(x1, 0, W, W), px(y1, 1, H, H))]


def two_halves(m, box, shift, part="BODY1"):
    """the triangles of the wearer's left half of the breast read their own copy of it"""
    g = group(m, part)
    T = np.array(g.tris)
    raw, P = uv(m)[T].astype("f8"), np.array(m.positions(), "f8")[T]
    q = raw * [2 * W, H]
    inside = (q[..., 0].min(1) > box[0] - 3) & (q[..., 0].max(1) < box[2] + 3) & (q[..., 1].mean(1) < box[3])
    take = np.flatnonzero(inside & (P[..., 0].mean(1) > 0))
    assert len(take) > 20
    O.retile(m, g, take, raw[take] + np.array(shift) / [2 * W, H])


def body(order, kind):
    """the sergeants' body with this order's helmet and breast; kind: archer or xbow"""
    m = Mesh(str({"archer": ARCHER, "xbow": XBOWMAN}[kind]))
    if LOOK[order].get("twosided"):
        box = breast(fits()["robe"])
        two_halves(m, box, np.subtract(SPOT, box[:2]))
    return m


_F = {}


def fits():
    if not _F:
        man, m = U.Footman.__new__(U.Footman), Mesh(str(ARCHER))
        man.m = F.load(3)[2]
        man.uv = U.uvs(man.m)
        man.tri = {p: np.array(next(g for g in man.m.groups if g.cat == c).tris) for p, c in (("robe", "Body"), ("skirt", "TABARD"))}
        _F.update(robe=man.fit(m, "BODY1", 0, "robe"), skirt=man.fit(m, "tabard", 0, "skirt"))
    return _F


def sergeants(order):
    o, m = LOOK[order], Mesh(str(ARCHER))
    im, _ = texio.load(POLISH / "foot_archers_new_a_stormwind_range_low_body.texture")
    rgb = dye(np.array(im.convert("RGB")).astype(float), order)
    if order != "lazarus":                                           # the helmet, in the kingdom's paint turned to the order's
        own = np.array(texio.load(POLISH / f"foot_archers_new_a_{o['race']}_range_low_body.texture")[0].convert("RGB")).astype(float)
        q = uv(m)[np.unique(np.array(group(m, HELMET[order]).tris))] * [2 * im.width, im.height]
        (x0, y0), (x1, y1) = q.min(0).astype(int) - 3, q.max(0).astype(int) + 4
        rgb[y0:y1, x0:x1] = O.recolour(own, o)[y0:y1, x0:x1]
    rgb = np.array(Image.fromarray(np.clip(rgb, 0, 255).round().astype("u1")).resize((W, H), Image.LANCZOS)).astype(float)
    man, k = pieces(order), fits()
    for p in ("robe", "skirt"):
        man.put(rgb, k[p], p)
    box, size = breast(k["robe"]), o["size"][0]
    boxes = [box]
    if o.get("twosided"):
        x, y = SPOT
        w, h = box[2] - box[0], box[3] - box[1]
        rgb[y - 8:y, x:x + w] = rgb[box[1]:box[1] + 1, box[0]:box[2]]
        rgb[y:y + h, x - 8:x] = rgb[box[1]:box[3], box[0]:box[0] + 1]
        rgb[y:y + h, x:x + w] = rgb[box[1]:box[3], box[0]:box[2]]
        boxes.append([x, y, x + w, y + h])
    b = body(order, "archer")
    for x0, y0, x1, y1 in boxes:
        pos = F.places(b, "Body", np.array((0, 0, 1.)), (x0 - 4, max(y0 - 4, 0), x1 + 4, y1 + 4))
        sl = np.s_[max(y0 - 4, 0):y1 + 4, x0 - 4:x1 + 4]
        p = pos[sl]
        across = -p[..., 0] if o.get("twosided") else np.abs(p[..., 0])
        O.mark(o["emblem"])(rgb[sl], across / size, (F.CHEST["y"] - p[..., 1]) / size, (~np.isnan(p[..., 0])).astype(float), 1 / (size * W * .128 / .17))
    save(f"{order}_sergeant.texture", rgb)


# ---------------------------------------------------------------- weapons
def arms(order):
    from wtw_orders import meshes as X
    sheet = X.arms()
    a = np.array(sheet).astype(float)
    a[:AH // 2] = dye(a[:AH // 2], order, .3)
    sheet = Image.fromarray(np.clip(a, 0, 255).round().astype("u1"))
    if order in SERGEANTS:
        X.shield_art(sheet, order)
    save(f"{order}_arms.texture", np.array(sheet).astype(float))


# ---------------------------------------------------------------- the order's cloth in the Lazarite painters
class worn_as:
    """lazarus_units' painters (horse, own_cape) know the Lazarites' green and white only: run them in another order's look"""
    def __init__(self, order, cloth, hem, cape_size=None, emblem=None, turned=(), flip=1, shrink=1):
        self.cloth, self.hem, self.size, self.turned, self.flip, self.shrink, self.n = cloth, hem, cape_size, turned, flip, shrink, 0
        self.put = O.mark(emblem or LOOK[order]["on_cape"])

    def __enter__(self):
        self.keep = U.GREEN, F.linen, F.stamp, F.CAPE
        linen = F.linen

        def stamp(rgb, u, v, where, texel, *a, **k):
            if self.n in self.turned:                                # this piece lies on its side on the sheet
                u, v = v, -u
            self.n += 1
            self.put(rgb, self.flip * u / self.shrink, v / self.shrink, where, texel / self.shrink)
        U.GREEN = np.array(self.hem, float)
        F.linen = lambda rgb, mask, seed, colour=None: linen(rgb, mask, seed, self.cloth)
        F.stamp = stamp
        if self.size:
            F.CAPE = {**F.CAPE, "size": self.size}

    def __exit__(self, *a):
        U.GREEN, F.linen, F.stamp, F.CAPE = self.keep


HORSE = "mount_barded_horse_tgc"


def horse(order):
    """the barded warhorse in the order's cloth"""
    e = lib_entries()[HORSE]
    r = next(r for r in e["tex"] if r[0] == "stormwind")
    old = np.array(texio.load(LIB / r[1])[0].convert("RGB")).astype(float)
    if order == "lazarus":
        rgb = F.blue_to_green(old)
        U.horse(old.copy(), rgb)
    else:
        o = LOOK[order]
        rgb = dye(old, order)
        with worn_as(order, o["cloth"], o["braid"], emblem=o["emblem"], turned=(1,), shrink=.8 if order == "tau" else 1):
            U.horse(old.copy(), rgb)
    save(f"{order}_horse.texture", rgb)
    return r[2]
