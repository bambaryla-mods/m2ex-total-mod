"""Four more knightly orders made of the Warcraft footmen, in UnitLibrary/WTW (user 2026-12-13):
Lordaeron -> Teutonic Order, Scarlet (2) -> Montesa, Theramore -> Knights of the Tau (gold cloth), Stromgarde -> the Eagle Watch
(his own badge, order_footmen_info/eagle_watch.png; it replaced the Red Cross with Star the next day).

    python order_footmen.py            paint the sheets, add the units (safe to re-run)
    python order_footmen.py --remove   take them out again

The "Footmen Refit Warcraft" unit and its sheets are never changed. Cloth, cape and emblem work as in lazarus_footmen.py
(cloth areas are read off the Stormwind sheet: the kingdoms share the layout). The raised "L" and fist of the shields are
part of the mesh, so the new units wear copies of the bodies without them. The other kingdoms' helmets, shoulders and shields
(on the old bodies only hidden by see-through paint, often in exactly the same place) are taken out of the copies too.
"""
import copy
import re
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import lazarus_footmen as F
import lazarus_units as U
import modeldb as M
import texio
from lazarus_footmen import DATA, DB, EDU, HERE, HUMAN, H, LINEN, OLD, POLISH, TXT, W, bump, entry_span, mdb, rd, wr
from m2mesh import Mesh

OUT = "unit_models/_Units/warcraft/orders/"
PICS = HERE / "order_footmen_info"
BODIES = {1: "base", 2: "upg_2", 3: "upg_3", 4: "upg_4"}
C = lambda *k: np.array(k, float)
BLACK, RED, WHITE = C(20, 19, 21), C(168, 18, 20), C(228, 224, 212)
GOLD = C(186, 136, 30)
# ramps: colour at lightness 0, .12, .33, .6, 1
IRON = [(3, 3, 4), (15, 15, 17), (38, 38, 41), (84, 84, 88), (200, 200, 204)]
CRIMSON = [(8, 0, 1), (42, 3, 5), (104, 9, 13), (158, 30, 30), (236, 176, 166)]
BRONZE = [(6, 4, 2), (33, 25, 16), (82, 64, 42), (139, 114, 78), (226, 210, 176)]
ORDERS = {
    "teutonic": dict(
        unit="Footmen Teutonic", text="The Warcraft footmen of Lordaeron in the white and black of the Teutonic Order.",
        race="lordaeron", sheet3="footma1", shield="LORDAERONSHIELD", paint=(155, 265, .22, IRON), grey=True,
        cloth=LINEN, braid=BLACK, cape=C(34, 33, 36), hem=WHITE * .92, field=LINEN, emblem="teutonic", on_cape="teutonic_rim",
        size=(.215, .33, .62)),
    "montesa": dict(
        unit="Footmen Montesa", text="The Warcraft footmen of the Scarlet Crusade in the deep red of the Order of Montesa.",
        race="scarlet", sheet3="footma2", shield="SCARLETSHIELD", paint=(332, 22, .13, CRIMSON), grey=False,
        cloth=C(112, 12, 16), braid=C(176, 140, 52), cape=C(104, 10, 14), hem=C(176, 140, 52), field=LINEN,
        emblem="montesa_rim", on_cape="montesa_rim", on_shield="montesa", size=(.235, .37, .66)),
    "tau": dict(
        unit="Footmen Tau", text="The Warcraft footmen of Theramore as Knights of the Tau, the Order of Saint James of Altopascio.",
        race="theramore", sheet3="footma1", shield="KULSHIELD", paint=(38, 75, .38, BRONZE), grey=False,
        cloth=GOLD, braid=WHITE * .9, cape=GOLD, hem=WHITE * .9, field=GOLD,
        emblem="tau", on_cape="tau", size=(.2, .33, .3)),
    "eaglewatch": dict(
        unit="Footmen Eagle Watch", text="The Warcraft footmen of Stromgarde as the Eagle Watch: the white eagle on red.",
        race="stromgarde", sheet3="footma1", shield="STROMSHIELD", paint=None, grey=False,
        cloth=C(36, 34, 36), braid=C(158, 20, 20), cape=C(34, 32, 34), hem=C(150, 18, 18), field=C(36, 34, 36),
        emblem="eagle", on_cape="eagle", size=(.31, .52, .86), twosided=True),
}
FACE = np.s_[656:1062, 0:533]                                        # skin, eyes and brows stay as they are


# ---------------------------------------------------------------- emblems
N, PAD = 1024, 256


def canvas(draw):
    """draw(polygon, stroke) in emblem widths, y down, (0,0) the middle -> mask"""
    im = Image.new("L", (N + 2 * PAD,) * 2)
    d = ImageDraw.Draw(im)
    px = lambda q: [((x + .5) * N + PAD, (y + .5) * N + PAD) for x, y in q]

    def stroke(q, w):
        d.line(px(q), fill=255, width=int(w * N), joint="curve")
        for x, y in px((q[0], q[-1])):
            d.ellipse((x - w * N / 2, y - w * N / 2, x + w * N / 2, y + w * N / 2), fill=255)
    draw(lambda q: d.polygon(px(q), fill=255), stroke)
    return np.array(im) > 0


def turned(q, k):
    for _ in range(k):
        q = [(-y, x) for x, y in q]
    return q


def teutonic(poly, stroke):
    """black cross whose arms widen to the ends; the foot is longer"""
    for k, end in enumerate((.5, .46, .66, .46)):
        t = np.linspace(0, 1, 24)
        edge = [(.068 + .075 * a ** 2.2, -a * end) for a in t]
        poly(turned(edge + [(-x, y) for x, y in edge[::-1]], k))


def flory(poly, stroke):
    """the cross of Montesa (and Calatrava): every arm ends in a lily"""
    for k in range(4):
        poly(turned([(-.088, 0), (-.088, -.31), (.088, -.31), (.088, 0)], k))
        poly(turned([(-.14, -.262), (-.14, -.3), (.14, -.3), (.14, -.262)], k))
        poly(turned([(0, -.5), (.05, -.435), (.085, -.375), (.07, -.3), (-.07, -.3), (-.085, -.375), (-.05, -.435)], k))
        for s in (-1, 1):
            a = np.linspace(np.pi, 2.25 * np.pi, 20)
            stroke(turned([(s * (.135 - .0 + .062 * np.cos(b)), -.335 + .06 * np.sin(b)) for b in a], k), .05)


def plain(poly, stroke):
    for k in range(4):
        poly(turned([(-.038, .04), (-.038, -.33), (.038, -.33), (.038, .04)], k))


def tau(poly, stroke):
    """the T of Altopascio: flared arms, the foot ends in a point"""
    t = np.linspace(0, 1, 20)
    top = [(x, -.5 + .035 * np.cos(x / .46 * np.pi / 2)) for x in np.linspace(-.46, .46, 30)]
    poly(top + [(.46, -.2)] + [(.46 - .34 * a, -.2 - .1 * np.sin(a * np.pi / 2)) for a in t] +
         [(.085 + .035 * a ** 2, -.27 + .66 * a) for a in t] + [(0, .6)] +
         [(-.085 - .035 * a ** 2, -.27 + .66 * a) for a in t[::-1]] +
         [(-.46 + .34 * a, -.2 - .1 * np.sin(a * np.pi / 2)) for a in t[::-1]] + [(-.46, -.2)])


def lazarus(poly, stroke):
    poly([(a / 566 - .5, b / 566 - .5) for a, b in F.LAZ_PTS])
    poly([(-.045, 0), (0, -.045), (.045, 0), (0, .045)])


def eagle():
    """the badge of the Eagle Watch, redrawn sharp from the small picture: (red triangle, white eagle, grey shield rim)"""
    im = Image.open(PICS / "eagle_watch.png").convert("RGBA")
    k = N / im.width
    big = np.array(im.resize((N, round(im.height * k)), Image.BICUBIC)).astype(float)
    rgb, there = big[..., :3], big[..., 3] > 127
    near = np.stack([np.abs(rgb - c).sum(2) for c in (C(178, 18, 24), C(255, 255, 255), C(165, 168, 170))]).argmin(0)
    grey = nd.binary_opening((near == 2) & there, iterations=3)      # blends of white and red along an edge are no grey
    lab, n = nd.label(nd.binary_dilation(grey, iterations=3))
    grey &= lab == 1 + np.argmax(nd.sum(grey, lab, range(1, n + 1)))
    grey = nd.binary_closing(np.pad(grey, 9), iterations=6)[9:-9, 9:-9]
    white = (rgb[..., 1] > 136) & there & ~grey
    white = nd.gaussian_filter(nd.binary_opening(white, iterations=2).astype(float), 2) > .5
    f = Image.new("L", there.shape[::-1])
    ImageDraw.Draw(f).polygon([(0, 0), (N, 0), (N / 2, there.shape[0])], fill=255)
    there = np.array(f) > 0                                          # straight sides
    white &= nd.binary_erosion(there, iterations=8)
    out = []
    for m in (there, white, grey):
        a = np.zeros((N + 2 * PAD,) * 2, bool)
        y = PAD + int(.5 * N) - int(.44 * len(m))                    # the eagle's breast in the middle
        a[y:y + len(m), PAD:PAD + N] = m
        out.append(a)
    return out


def grown(mask, by):
    return nd.distance_transform_edt(~mask) <= by * N


def layers(name):
    if name.startswith("teutonic"):
        a = canvas(teutonic)
        return ([(grown(a, .045), WHITE, WHITE * .8)] if "rim" in name else []) + [(a, BLACK, BLACK * .4)]
    if name.startswith("montesa"):
        a = canvas(flory)
        return ([(grown(a, .032), WHITE, WHITE * .75)] if "rim" in name else []) + [(a, BLACK, BLACK * .4), (canvas(plain), C(186, 18, 22), C(120, 8, 12))]
    if name == "tau":                                                # white on gold needs its dark outline
        a = canvas(tau)
        return [(grown(a, .03), C(58, 38, 10), C(58, 38, 10)), (a, WHITE * 1.04, WHITE * .9)]
    if name == "lazarus":
        return [(canvas(lazarus), F.GREEN, F.EDGE)]
    red, white, grey = eagle()
    return [(red, C(180, 18, 24), C(110, 8, 14)), (white, WHITE * 1.04, WHITE * .9), (grey, C(120, 122, 126), C(120, 122, 126))]


_SDF = {}


def mark(name, rim=.011):
    """a stamp like lazarus_footmen.stamp, for any of the emblems"""
    if name not in _SDF:
        _SDF[name] = [((nd.distance_transform_edt(a) - nd.distance_transform_edt(~a)) / N, c, e) for a, c, e in layers(name)]

    def put(rgb, u, v, where, texel):
        lum = nd.gaussian_filter(rgb.mean(2), 2)
        near = (where > .9) & (np.abs(np.nan_to_num(u, nan=9)) < .8) & (np.abs(np.nan_to_num(v, nan=9)) < .8)
        shade = np.clip(lum / max(np.median(lum[near]), 1), .75, 1.1)[..., None]
        at = [np.clip((np.nan_to_num(k, nan=9) + .5) * N + PAD, 0, N + 2 * PAD - 1) for k in (v, u)]
        for sdf, colour, edge in _SDF[name]:
            d = nd.map_coordinates(sdf, at, order=1)
            out, inn = (np.clip(x / texel + .5, 0, 1) * where for x in (d, d - rim))
            rgb[:] = rgb * (1 - out[..., None]) + (edge * (1 - inn[..., None]) + colour * inn[..., None]) * shade * out[..., None]
    return put


# ---------------------------------------------------------------- colours
def recolour(rgb, o, face=None):
    """the kingdom's colour -> the order's, by hue; the painted light and shade stay"""
    h, s, v = F.hsv(rgb)
    lum = rgb @ [.3, .59, .11]
    out = rgb.copy()
    if o["paint"]:
        h0, h1, s0, ramp = o["paint"]
        hit = (h > h0) & (h < h1) if h0 < h1 else (h > h0) | (h < h1)
        k = np.clip((s - s0) / .12, 0, 1) * np.clip((rgb.max(2) - rgb.min(2) - 12) / 14, 0, 1) * hit
        t = np.clip((.55 * lum + .45 * v * .62) / 255, 0, 1)
        new = np.stack([np.interp(t, [0, .12, .33, .6, 1], c) for c in zip(*ramp)], 2)
        out = out * (1 - k[..., None]) + new * k[..., None]
        if o["grey"]:                                                # bluish glints in the steel
            b = (hit * (1 - k) * .85)[..., None]
            out = out * (1 - b) + lum[..., None] * [1.01, 1., .98] * b
    if face is not None:
        out[face] = rgb[face]
    return out


def sheet(o, key):
    im, head = texio.load(DATA / POLISH / f"{OLD}_{key}_a_{o['race']}_{o['sheet3'] if key == 3 else 'footman_low'}_body.texture")
    assert im.size == (W, H)
    return np.array(im).astype(float), head


def tile(m, cat):
    """top left texel of a shield's art"""
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    g = next(g for g in m.groups if g.cat == cat)
    return (uv[np.unique(np.array(g.tris))] * [2 * W, H]).min(0)


def heater(o):
    """the white field of the shield on the level 3 sheet: (mask relative to the tile's corner, middle column, rows)"""
    rgb, _ = sheet(o, 3)
    m = F.load(3)[2]
    ox, oy = tile(m, o["shield"]).round().astype(int)
    a = rgb[oy:oy + 520, ox:ox + 530, :3]
    _, s, v = F.hsv(a)
    if o["shield"] == "KULSHIELD":
        white = (s < .16) & (v > 120)
        white[:4] = white[:, :4] = white[-4:] = white[:, -4:] = False
    else:
        white = (s < .2) & (v > 165)
        if o["shield"] == "STROMSHIELD":                             # a greyer field, cut in two by the fist
            h = F.hsv(a)[0]
            fist = (s > .5) & ((h < 20) | (h > 340))
            white = ((s < .2) & (v > 120)) | nd.binary_dilation(fist, iterations=5)
        white[:, :195] = False                                       # left of it: the rim and the wood of the back
    lab, n = nd.label(nd.binary_opening(white, iterations=2))
    big = lab == 1 + np.argmax(nd.sum(white, lab, range(1, n + 1)))
    f = nd.binary_fill_holes(nd.binary_closing(np.pad(big, 12), iterations=9))[12:-12, 12:-12]
    return nd.binary_dilation(f, iterations=5) if o["shield"] == "STROMSHIELD" else f    # no pale line around the black


def shield(o, rgb, m, key):
    """plain field with the emblem; returns the field on the whole sheet"""
    f0 = heater(o)
    ox, oy = tile(m, o["shield"]).round().astype(int)
    f = np.zeros((H, W), bool)
    f[oy:oy + 520, ox:ox + 530] = f0
    sl = np.s_[oy:oy + 520, ox:ox + 530]
    part = rgb[sl]
    F.linen(part, f0, 21, o["field"])
    rim = nd.distance_transform_edt(f0)
    part[:] = part * (1 - .42 * np.exp(-rim / 7) * f0)[..., None]
    name, size = o.get("on_shield", o["emblem"]), o["size"][2]
    if o["shield"] == "KULSHIELD":                                   # half of it is on the sheet, lying askew: by position
        pos = F.places(m, o["shield"], np.array((0, 1., 0)))
        g = next(g for g in m.groups if g.cat == o["shield"])
        P = np.array(m.positions(), "f8")[np.unique(np.array(g.tris))]
        x0 = P[P[:, 2].argmin(), 0]
        mark(name)(rgb, (pos[..., 0] - x0) / size, (-.03 - pos[..., 2]) / size, f.astype(float), 1 / (size * 700))
    else:
        ys, xs = np.nonzero(f0)
        wide = np.ptp(xs) * size                                     # emblem width in texels
        yy, xx = np.mgrid[:520, :530]
        cy = ys.min() + np.ptp(ys) * .44
        mark(name)(part, (xx - (xs.min() + xs.max()) / 2) / wide, (yy - cy) / wide, f0.astype(float), 1 / wide)
    return f


def finished(o, key):
    """(art, alpha, head, mask of the robe, shield field) of one sheet"""
    src, head = sheet(o, key)
    blue, _, m = F.load(key)
    blue = blue[..., :3]
    rgb = recolour(src[..., :3], o, FACE)
    worn = None
    if key == 1:                                                     # plain breastplate: borrow the tabard of level 3
        (ax, bx), (ay, by) = F.body_fit(m)
        yy, xx = np.mgrid[0:int(.197 * H), 536:int(.2595 * W)]
        b3 = F.load(3)
        art = recolour(sheet(o, 3)[0][..., :3], o, FACE)
        mask = F.robe(b3[0][..., :3], art, b3[2], o["cloth"], o["braid"])
        at = [ay * yy + by, np.clip(ax * xx + bx, .1292 * W, .2555 * W)]
        k = nd.map_coordinates(mask, at, order=1)[..., None]
        sl = np.s_[yy[0, 0]:yy[-1, 0] + 1, xx[0, 0]:xx[0, -1] + 1]
        rgb[sl] = rgb[sl] * (1 - k) + np.dstack([nd.map_coordinates(art[..., c], at, order=1) for c in range(3)]) * k
    else:
        worn = F.robe(blue, rgb, m, o["cloth"], o["braid"])
        x0, y0, x1, y1 = F.CAPE_BOX
        F.CAPE["size"], keep = o["size"][1], F.CAPE["size"]
        rgb[y0:y1, x0:x1] = F.cape(blue, m, o["cape"], o["hem"], mark(o["on_cape"]))
        F.CAPE["size"] = keep
    size = o["size"][0]
    if o.get("twosided"):
        dx, dy = two_halves(m, key)
        x0, y0, x1, y1 = BREAST
        rgb[y0 + dy:y1 + dy, x0 + dx:x1 + dx] = rgb[y0:y1, x0:x1]
        src[y0 + dy:y1 + dy, x0 + dx:x1 + dx, 3] = 255
        pos = F.places(m, "Body", np.array((0, 0, 1.)), (BREAST[0] - 2, 0, int(.2565 * W), int(.197 * H)))
        more = F.places(m, "Body", np.array((0, 0, 1.)), (x0 + dx, y0 + dy, x1 + dx, y1 + dy))
        pos = np.where(np.isnan(pos), more, pos)
        across = -pos[..., 0]                                        # as seen from the front
    else:
        pos = F.places(m, "Body", np.array((0, 0, 1.)), (int(.1285 * W), 0, int(.2565 * W), int(.197 * H)))
        across = np.abs(pos[..., 0])
    mark(o["emblem"])(rgb, across / size, (F.CHEST["y"] - pos[..., 1]) / size,
                      (np.nan_to_num(pos[..., 2], nan=-1) > 0).astype(float), 1 / (size * W * .128 / .17))
    return rgb, src[..., 3], head, worn, shield(o, rgb, m, key)


# ---------------------------------------------------------------- meshes
def retile(m, g, take, uv):
    """triangles `take` (indices into g.tris) get the texture coordinates uv (n, 3, 2; raw); shared points are doubled"""
    T = np.array(g.tris)
    key = np.concatenate([T[take].reshape(-1, 1), np.round(uv.reshape(-1, 2) * 1e6)], 1).astype("i8")
    u, back = np.unique(key, axis=0, return_inverse=True)
    old = u[:, 0].astype(int)
    arr = [np.frombuffer(m.array(i), "u1").reshape(m.N, -1)[old].copy() for i in range(m.narr)]
    arr[0] = np.frombuffer((u[:, 1:] / 1e6).astype("<f4").tobytes(), "u1").reshape(len(u), -1)
    first = m.append_vertices([a.tobytes() for a in arr], len(u))
    T[take] = back.reshape(-1, 3) + first
    g.tris = [tuple(int(i) for i in t) for t in T]


BREAST = (527, 0, 794, 404)                                          # one half of it, used for both sides


def two_halves(m, key):
    """the wearer's right half of the breast gets its own place on the sheet (where the Stormwind helmet was), for an
    emblem that is not the same left and right; returns that place's shift in texels"""
    storm = F.load(key)[2]
    uv0 = np.frombuffer(storm.array(0), "<f4").reshape(-1, 2) * [2 * W, H]
    spot = uv0[np.unique(np.array(next(g for g in storm.groups if g.cat == "STORMHELM").tris))].min(0).round() + [20, 20]
    shift = spot - BREAST[:2]
    g = next(g for g in m.groups if g.cat == "Body")
    raw = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    T = np.array(g.tris)
    uv, P = raw[T].astype("f8"), np.array(m.positions(), "f8")[T]
    q = uv * [2 * W, H]
    c = q.mean(1)
    inside = (c[:, 0] > BREAST[0]) & (c[:, 0] < BREAST[2] - 3) & (c[:, 1] < BREAST[3]) & (q[..., 0].min(1) > BREAST[0] - 2) & (q[..., 0].max(1) < BREAST[2] + 2)
    take = np.flatnonzero(inside & (P[..., 0].mean(1) > 0))
    retile(m, g, take, uv[take] + shift / [2 * W, H])
    return shift.astype(int)


def own_parts(m, alpha):
    """drop the groups whose paint is see-through: another kingdom's gear"""
    h, w = alpha.shape
    uv = U.uvs(m) * [w, h]
    for g in m.groups:
        c = uv[np.array(g.tris)].mean(1).astype(int)
        if (alpha[np.clip(c[:, 1], 0, h - 1), np.clip(c[:, 0], 0, w - 1)] > 127).mean() < .02:
            g.tris = [(g.tris[0][0],) * 3]


def bodies(name, alphas):
    """copies of the four bodies without the raised letter and fist, with this order's parts only"""
    for k, n in BODIES.items():
        m = Mesh(str(DATA / HUMAN / f"refit_warcraft_footman_{n}_lod0.mesh"))
        P = np.array(m.positions(), "f8")
        for g in m.groups:
            if g.cat == "LORDSYMBOL":
                g.tris = [(g.tris[0][0],) * 3]
            if g.cat not in ("LORDAERONSHIELD", "SCARLETSHIELD", "STROMSHIELD"):
                continue
            T = np.array(g.tris)
            _, same = np.unique(P.round(4), axis=0, return_inverse=True)
            e = same.ravel()[T]
            n_ = e.max() + 1
            lab = connected_components(coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), (n_, n_)), False)[1][e[:, 0]]
            part, many = np.unique(lab, return_counts=True)
            emblem = [p for p, c in zip(part, many) if 100 < c and np.ptp(P[T[lab == p].ravel()][:, 2]) < .7]
            assert len(emblem) == 1, (n, g.cat, many)
            g.tris = [tuple(t) for t, p in zip(g.tris, lab) if p != emblem[0]]
        own_parts(m, alphas[1 if k < 3 else 3])
        if ORDERS[name].get("twosided"):
            two_halves(m, 1 if k < 3 else 3)
        m.save(str(DATA / OUT / f"{name}_{k}_lod0.mesh"))


# ---------------------------------------------------------------- banner carrier
class Pieces(U.Footman):
    def __init__(self, art, worn, field):
        blue = F.finished
        F.finished = lambda key: (art, None, None, worn, Image.fromarray((field * 255).astype("u1")))
        try:
            super().__init__()
        finally:
            F.finished = blue


SPARE = (812, 776)                                                   # room for a second half of the flag (Stromgarde only)
FLAG = (1354, 0, 1544, 756)                                          # the banner's left edge is the middle of the cloth
SIGILS = ("LORDsymbol", "LORDsymbol2", "STROMsigil", "SCARLETsymbol", "THERAsymbol")


def other_half(m, g, size):
    """move one half of the mirrored flag to SPARE; returns +1 if the half that stays is the right one seen from the front"""
    w, h = size
    raw = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    T = np.array(g.tris)
    uv, P = raw[T].astype("f8"), np.array(m.positions(), "f8")[T]
    q = uv * [2 * w, h]
    c = q.mean(1)
    inside = (c[:, 0] > FLAG[0]) & (c[:, 0] < FLAG[2]) & (c[:, 1] < FLAG[3])
    d = np.stack([q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]], 1)
    e = np.stack([P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]], 1)
    flat = inside & (np.abs(np.linalg.det(d)) > 1500)
    normal = np.cross(e[:, 0], e[:, 1])
    J = np.linalg.solve(d[flat], e[flat])                            # metres along the sheet's u and v
    axis = J[np.linalg.norm(J[:, 0], axis=1).argmax(), 0]
    axis /= np.linalg.norm(axis)
    down = np.median(J[:, 1], 0)
    side = P[inside].mean(1) @ axis
    middle = np.median(np.concatenate([P[inside].reshape(-1, 3)[q[inside].reshape(-1, 2)[:, 0] < FLAG[0] + 5] @ axis]))
    front = normal[flat][normal[flat][:, 2].argmax()]
    right = np.cross(front, -down)
    take = np.flatnonzero(inside)[side > middle]
    x, y = SPARE
    rect = [x, y, x + FLAG[2] - FLAG[0], y + FLAG[3]]
    for k in m.groups:                                               # nothing that is drawn may lie there
        if k is not g and not k.name.startswith(("KUL", "kul", "LORD", "lord")):
            z = raw[np.array(k.tris)].mean(1) * [2 * w, h]
            assert not ((z[:, 0] > rect[0]) & (z[:, 0] < rect[2]) & (z[:, 1] > rect[1]) & (z[:, 1] < rect[3])).any(), k.name
    retile(m, g, take, uv[take] + (np.array(SPARE) - FLAG[:2]) / [2 * w, h])
    return -1 if axis @ right > 0 else 1                             # what stays is the half against `axis`


def carrier(o, name, pieces):
    path = DATA / POLISH / f"human_banner_carrier_a_{o['race']}_flagman_body.texture"
    im, head = texio.load(path)
    src = np.array(im).astype(float)
    h, w = src.shape[:2]
    m = Mesh(str(DATA / HUMAN / "bannerman5_lod0.mesh"))
    rgb = recolour(src[..., :3], o, np.s_[488:784, 0:392])
    for part, first, piece in U.PIECES["human_banner_carrier"]:
        pieces.put(rgb, pieces.fit(m, part, first, piece), piece)
    uv = U.uvs(m) * [w, h]
    alpha = src[..., 3]
    for g in m.groups:                                               # the old kingdoms' letters, fist and anchor: not drawn
        if g.name in SIGILS:
            lo, hi = uv[np.unique(np.array(g.tris))].min(0), uv[np.unique(np.array(g.tris))].max(0)
            alpha[int(lo[1]):int(hi[1]) + 1, int(lo[0]):int(hi[0]) + 1] = 0
        if g.name == "LORDAERONsigil" and o["race"] == "lordaeron":  # the eagle on the pole: the Order's black one
            lo, hi = uv[np.unique(np.array(g.tris))].min(0).astype(int), uv[np.unique(np.array(g.tris))].max(0).astype(int)
            b = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
            rgb[b] = rgb[b] * .3 + 6
    x0, y0, x1, y1 = FLAG
    sl = np.s_[y0:y1, x0:x1]
    area = U.silhouette(m, "STORMbanner", (w, h))[sl]
    # Lordaeron's flag is plain white: the others' frame and folds are the same, but theirs carry patterns
    plain_flag = np.array(texio.load(DATA / POLISH / "human_banner_carrier_a_lordaeron_flagman_body.texture")[0]).astype(float)[sl][..., :3]
    _, s, v = F.hsv(plain_flag)
    lab, n = nd.label(nd.binary_opening((s < .16) & (v > 110) & area, iterations=2))
    cloth = lab == 1 + np.argmax(nd.sum(area, lab, range(1, n + 1)))
    cloth = nd.binary_fill_holes(nd.binary_closing(np.pad(cloth, 6, mode="edge"), iterations=4))[6:-6, 6:-6]
    cloth = nd.binary_dilation(cloth, iterations=2)
    folds = plain_flag.mean(2)
    light = np.clip((nd.gaussian_filter(folds, 2) / np.median(folds[cloth])) ** .8, .6, 1.08)[..., None]
    art = np.zeros((*cloth.shape, 3))
    F.linen(art, np.ones(cloth.shape, bool), 41, o["field"])
    a = np.clip(nd.gaussian_filter(cloth.astype(float), .8), 0, 1)[..., None]
    part = rgb[sl]
    part[:] = part * (1 - a) + art * light * a
    g = next(g for g in m.groups if g.name == "STORMbanner")
    P, r = np.array(m.positions(), "f8"), []
    for t in g.tris:
        q, p = uv[list(t)], P[list(t)]
        if q[:, 0].min() > x0 and q[:, 1].max() < 600:
            d = np.stack([q[1] - q[0], q[2] - q[0]])
            if abs(np.linalg.det(d)) > 1500:
                r.append(np.linalg.norm(np.linalg.inv(d) @ np.stack([p[1] - p[0], p[2] - p[0]]), axis=1))
    mu, mv = np.median(r, 0)
    size = 1.45 * 160 * mu
    yy, xx = np.mgrid[y0:y1, x0:x1]
    seen = alpha.copy()
    if o.get("twosided"):
        size *= 1.12
        n_side = other_half(m, g, (w, h))
        half = part.copy()
        bx, by = SPARE
        there = np.s_[by:by + y1 - y0, bx:bx + x1 - x0]
        mark(o["emblem"])(half, -n_side * (xx + .5 - 1357) * mu / size, (yy + .5 - 325) * mv / size, (area & cloth).astype(float), mu / size)
        rgb[there], alpha[there] = half, alpha[sl]
    else:
        n_side = 1
    mark(o.get("on_shield", o["emblem"]))(part, n_side * (xx + .5 - 1357) * mu / size, (yy + .5 - 325) * mv / size, (area & cloth).astype(float), mu / size)
    save(f"{name}_flagman.texture", rgb, alpha, head)
    flag_tris = g.tris                                               # its second half lies where others' gear was painted
    own_parts(m, seen)
    g.tris = flag_tris
    m.save(str(DATA / OUT / f"{name}_flagman_lod0.mesh"))


def save(name, rgb, alpha, head):
    texio.save(DATA / OUT / name, Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).round().astype("u1"), "RGBA"), head)


def move(a, box, shift, size):
    """copy a box (texels of a sheet of `size`) within the light map a, which may be smaller"""
    k = [a.shape[1] / size[0], a.shape[0] / size[1]]
    x0, y0, x1, y1 = (int(round(v * k[i % 2])) for i, v in enumerate(box))
    dx, dy = (int(round(v * f)) for v, f in zip(shift, k))
    a[y0 + dy:y1 + dy, x0 + dx:x1 + dx] = a[y0:y1, x0:x1].copy()


def build():
    (DATA / OUT).mkdir(parents=True, exist_ok=True)
    relief = {1: np.zeros((H, W), bool), 3: np.zeros((H, W), bool)}
    for name, o in ORDERS.items():
        alphas = {}
        for key in (1, 3):
            rgb, alpha, head, worn, field = finished(o, key)
            save(f"{name}_{key}_body.texture", rgb, alpha, head)
            relief[key] |= field
            alphas[key] = sheet(o, key)[0][..., 3]
        bodies(name, alphas)
        carrier(o, name, Pieces(rgb, worn, field))
        print("painted", o["unit"])
    for key, f in relief.items():                                    # the letters' relief goes out of the light map as well
        nm, nh = texio.load(DATA / POLISH / f"{OLD}_{key}_a_footman_body_normal_n.texture")
        a = np.array(nm)
        k = np.array(Image.fromarray((f * 255).astype("u1")).resize(nm.size, Image.BOX)) > 127
        a[nd.binary_erosion(k, iterations=2)] = np.median(a[int(.03 * nm.size[1]):int(.1 * nm.size[1]), int(.225 * nm.size[0]):int(.235 * nm.size[0])].reshape(-1, 4), 0)
        shift = two_halves(F.load(key)[2], key)                      # the light map of the second breast half
        move(a, BREAST, shift, (W, H))
        texio.save(DATA / OUT / f"orders_{key}_normal.texture", Image.fromarray(a, "RGBA"), nh)
    for name, o in ORDERS.items():
        if o.get("twosided"):
            nm, nh = texio.load(DATA / POLISH / "human_banner_carrier_a_footman_body_normal_n.texture")
            a = np.array(nm)
            move(a, FLAG, np.subtract(SPARE, FLAG[:2]), (2048, 2048))
            texio.save(DATA / OUT / f"{name}_flagman_normal.texture", Image.fromarray(a, "RGBA"), nh)


def models():
    """(new model, old model, mesh, body sheet, normal sheet or None)"""
    for name in ORDERS:
        for k in range(1, 5):
            key = 1 if k < 3 else 3
            yield f"footmen_{name}_{k}", f"{OLD}_{k}", f"{name}_{k}_lod0.mesh", f"{name}_{key}_body.texture", f"orders_{key}_normal.texture"
        yield f"{name}_banner_carrier", "human_banner_carrier", f"{name}_flagman_lod0.mesh", f"{name}_flagman.texture", f"{name}_flagman_normal.texture" if ORDERS[name].get("twosided") else None


def main(remove):
    db, edu, txt = rd(DB), rd(EDU), rd(TXT, "utf-16")
    for n, *_ in models():
        if re.search(rf"\n{len(n)} {n}\s", db):
            a, b = entry_span(db, n)
            db = bump(db[:a] + db[b:], -1)
    for o in ORDERS.values():
        edu = re.sub(rf"^type +{o['unit']}[ \t]*\r?\n.*?(?=^type |\Z)", "", edu, flags=re.S | re.M)
        txt = re.sub(rf"^\{{{o['unit'].replace(' ', '_')}(_descr|_descr_short)?\}}[^\r\n]*\r?\n", "", txt, flags=re.M)
    if not remove:
        build()
        E = {e["name"]: e for e in M.parse(db)[2]}
        add = ""
        for n, old, mesh, body, normal in models():
            e = copy.deepcopy(E[old])
            e["name"] = n
            for k in ("tex", "att"):                                 # every faction wears the order's look
                own = {r[1] for r in e[k] if "_body.texture" in r[1]}
                e[k] = [(r[0], OUT + body if r[1] in own else r[1], OUT + normal if normal and "normal" in r[2] else r[2], r[3]) for r in e[k]]
            e["lods"] = [(OUT + mesh, d) for _, d in e["lods"]]
            add += M.emit(e)
        _, b = entry_span(db, OLD + "_4")                            # behind a counted entry, never at the end of the file
        db = bump(db[:b] + add + db[b:], len(list(models())))
        block = re.search(r"^type +Footmen Refit Warcraft\r?\n.*?(?=^type |\Z)", edu, re.S | re.M).group(0)
        for name, o in ORDERS.items():
            d = o["unit"].replace(" ", "_")
            n = (block.replace("Footmen Refit Warcraft", o["unit"]).replace("Footmen_Refit_Warcraft", d)
                 .replace(OLD, f"footmen_{name}").replace("human_banner_carrier", f"{name}_banner_carrier"))
            edu = edu.rstrip("\r\n \t") + "\r\n\r\n" + n.rstrip() + "\r\n"
            txt += (f"{'' if txt.endswith(chr(10)) else chr(13) + chr(10)}{{{d}}}{o['unit']}\r\n"
                    f"{{{d}_descr}}{o['text']}\r\n{{{d}_descr_short}}Test look\r\n")
            for pic, old in (("card", "#{}.tga"), ("info", "{}_info.tga")):
                if (PICS / f"{d}_{pic}.tga").exists():
                    for c in list((DATA / "ui").rglob(old.format("Footmen_Refit_Warcraft"))):
                        shutil.copy2(PICS / f"{d}_{pic}.tga", c.with_name(old.format(d)))
    mdb.parse_text(db)                                               # must still read strictly before anything is written
    wr(DB, db)
    wr(EDU, edu)
    wr(TXT, txt, "utf-16")
    if remove:
        shutil.rmtree(DATA / OUT, ignore_errors=True)
        for o in ORDERS.values():
            d = o["unit"].replace(" ", "_")
            for c in [*(DATA / "ui").rglob(f"#{d}.tga"), *(DATA / "ui").rglob(f"{d}_info.tga")]:
                c.unlink()
    print("removed" if remove else "installed", ", ".join(o["unit"] for o in ORDERS.values()))


if __name__ == "__main__":
    main("--remove" in sys.argv)
