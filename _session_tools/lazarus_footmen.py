"""Warcraft footmen dressed as Knights of Saint Lazarus: a test look in UnitLibrary/WTW (user 2026-12-13, "an experiment").

    python lazarus_footmen.py            paint the sheets, add the unit "Footmen Lazarus" (safe to re-run)
    python lazarus_footmen.py --remove   take the unit and its files out again

Starts from the Stormwind sheets of "Footmen Refit Warcraft" (never changed): blue -> Lazarus green, the tabard becomes
white linen with the green cross on the breast, the lion on the shield makes way for the cross on white.
The crosses are placed by the 3D position of every texel, so it does not matter how the art is mirrored or turned.
"""
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "unit_models")]
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage as nd  # noqa: E402

import texio  # noqa: E402
from lazarus_mail import LAZ_PTS, weave  # noqa: E402
from m2mesh import Mesh  # noqa: E402
from wtw_refit_install import DB, DATA, EDU, TXT, bump, entry_span, mdb, rd, wr  # noqa: E402

HUMAN, POLISH, OUT = ("unit_models/_Units/warcraft/" + d for d in ("human/", "polish/", "lazarus/"))
OLD, NEW = "footmen_refit_warcraft", "footmen_lazarus"
TYPE, DIC = "Footmen Lazarus", "Footmen_Lazarus"
# sheet layout -> (colour sheet, normal sheet, mesh that shows every part of it)
LAYOUT = {1: ("stormwind_footman_low", "upg_2"), 3: ("stormwind_footma1", "upg_4")}
GREEN, EDGE, LINEN = np.array((22, 108, 38.)), np.array((10, 62, 20.)), np.array((226, 222, 210.))
W, H = 4096, 2048
CHEST = dict(y=.335, size=.225)                                  # cross on the breast: height of its middle, width
SHIELD = dict(x=-.68, z=-.01, size=.285)                       # the shield lies flat in x/z, its point toward -z
CAPE = dict(y=.1, size=.36, hem=.026)                            # cross on the back; metres
CAPE_BOX = (1066, 4, 1514, 934)                                  # the cape on the level 3 sheet, a few texels of margin
FIELD = [(312, 120), (322, 405), (648, 660), (735, 622), (826, 540), (700, 425), (400, 190)]   # /1000 of 520 texels
LION = [(0, 185), (110, 184), (180, 172), (235, 190), (235, 380), (215, 430), (170, 500), (0, 526)]     # /700 of 524 texels


def places(m, cat, front, box=None, size=None, name=None):
    """position of every texel covered by the triangles of `cat` that face `front`"""
    W, H = size or (globals()["W"], globals()["H"])
    P = np.array(m.positions(), "f8")
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2) * [2 * W, H]
    pos = np.full((H, W, 3), np.nan, "f4")
    for g in m.groups:
        if g.cat != cat or (name and g.name != name):
            continue
        for t in g.tris:
            a, p = uv[list(t)].astype("f8"), P[list(t)]
            if np.cross(p[1] - p[0], p[2] - p[0]) @ front <= 0:
                continue
            if box and not (box[0] < a[:, 0].mean() < box[2] and box[1] < a[:, 1].mean() < box[3]):
                continue
            x0, y0 = np.maximum(np.floor(a.min(0)).astype(int) - 2, 0)
            x1, y1 = np.ceil(a.max(0)).astype(int) + 3
            yy, xx = np.mgrid[y0:min(y1, H), x0:min(x1, W)]
            T = np.array([a[0] - a[2], a[1] - a[2]]).T
            if abs(np.linalg.det(T)) < 1e-6:
                continue
            l = np.einsum("ij,jhw->ihw", np.linalg.inv(T), np.stack([xx + .5 - a[2, 0], yy + .5 - a[2, 1]]))
            l = np.stack([l[0], l[1], 1 - l[0] - l[1]])
            sub = pos[y0:min(y1, H), x0:min(x1, W)]
            q = np.einsum("khw,kc->hwc", l, p)
            tight = l.min(0) > -1e-6
            sub[tight] = q[tight]
            loose = (l.min(0) > -.04) & np.isnan(sub[..., 0])        # a little past the edge, for the seam
            sub[loose] = q[loose]
    return pos


def cross_sdf(n=1024, pad=256):
    """signed distance (in cross widths, + inside) to the Lazarus cross, on a grid wider than the cross"""
    im = Image.new("L", (n + 2 * pad,) * 2)
    ImageDraw.Draw(im).polygon([(x / 566 * n + pad, y / 566 * n + pad) for x, y in LAZ_PTS], fill=255)
    c, k = n / 2 + pad, .045 * n                                     # the four arms meet, not only touch
    ImageDraw.Draw(im).polygon([(c - k, c), (c, c - k), (c + k, c), (c, c + k)], fill=255)
    a = np.array(im) > 0
    return (nd.distance_transform_edt(a) - nd.distance_transform_edt(~a)) / n, n, pad


def stamp(rgb, u, v, where, texel, colour=GREEN, edge=EDGE, rim=.011):
    """cross centred on (0,0); u, v in cross widths; texel = cross widths per texel"""
    sdf, n, pad = cross_sdf()
    c = [np.clip((np.nan_to_num(k, nan=9) + .5) * n + pad, 0, n + 2 * pad - 1) for k in (v, u)]
    d = nd.map_coordinates(sdf, c, order=1)
    out, inn = (np.clip(x / texel + .5, 0, 1) * where for x in (d, d - rim))
    shade = np.clip(nd.gaussian_filter(rgb.mean(2), 2) / LINEN.mean(), .75, 1.08)[..., None]
    rgb[:] = rgb * (1 - out[..., None]) + (edge * (1 - inn[..., None]) + colour * inn[..., None]) * shade * out[..., None]
    return out


def hsv(rgb):
    mx, mn = rgb.max(2), rgb.min(2)
    d = np.maximum(mx - mn, 1e-6)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, d / np.maximum(mx, 1), mx


def blue_to_green(rgb, s0=.36, muted=False):
    """s0 = saturation where paint starts; bluish steel below it turns plain grey.
    muted: the green is only as strong as the blue was (painted steel), not full heraldic green"""
    h, s, v = hsv(rgb)
    blue = ((h > 185) & (h < 275)).astype(float)
    k = np.clip((s - s0) / .16, 0, 1) * np.clip((rgb.max(2) - rgb.min(2) - 18) / 16, 0, 1) * blue
    steel = (blue * .85 * (1 - k))[..., None]                        # blue glints in the plate and the mail: plain steel
    lum = rgb @ [.3, .59, .11]
    t = np.clip((.55 * lum + .45 * v * .62) / 255, 0, 1)             # dark cloth stays dark, the painted lights stay light
    ramp = np.stack([np.interp(t, [0, .12, .33, .6, 1], c) for c in ((2, 8, 24, 96, 215), (10, 44, 112, 190, 245), (4, 16, 42, 112, 220))], 2)
    k = k[..., None]
    if muted:
        own = np.clip(s / .95, .4, 1)[..., None] ** 1.2
        ramp = ramp * own + (ramp @ [.3, .59, .11])[..., None] * [.94, 1.02, .97] * (1 - own)
    grey = lum[..., None] * [1.02, 1.0, .97]
    return (rgb * (1 - steel) + grey * steel) * (1 - k) + ramp * k


def linen(rgb, mask, seed, colour=None):
    """white cloth with the broad folds and a fine weave"""
    tone = 1 + nd.gaussian_filter(np.random.default_rng(seed).standard_normal(mask.shape), 26) * 1.1
    a = nd.gaussian_filter(mask.astype(float), .8)[..., None]
    new = (LINEN if colour is None else colour) * (tone * (1 + (weave(mask.shape, seed) - 1) * .6))[..., None]
    rgb[:] = rgb * (1 - a) + np.clip(new, 0, 246) * a


def robe_areas(old, m):
    """(slice, cloth, braid) of the breast and of the skirt panel, read off the navy and gold of the Stormwind sheet"""
    h, s, v = hsv(old)
    navy = (h > 215) & (h < 260) & (s > .6) & (v > 60) & (v < 175)
    gold = (h > 22) & (h < 62) & (s > .45)
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2) * [2 * W, H]
    t = uv[np.unique(np.array(next(g for g in m.groups if g.cat == "TABARD").tris))]
    # 529: the column left of it belongs to the inside of the arms, white there shows as a line along the elbow
    boxes = [(529, 0, int(.2565 * W), int(.197 * H)), (*(t.min(0) - 4).astype(int), *(t.max(0) + 5).astype(int))]
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        sl = np.s_[y0:y1, x0:x1]
        flat = nd.binary_opening(nd.gaussian_filter(navy[sl].astype(float), 1.5) > .5, iterations=3)
        lab, n = nd.label(flat)
        cloth = np.isin(lab, [k for k in range(1, n + 1) if (lab == k).sum() > 4000])
        if i == 0:
            f = Image.new("L", (W, H))
            ImageDraw.Draw(f).polygon([(int(.128 * W) + a * .749, b * .749) for a, b in LION], fill=255)
            cloth |= np.array(f)[sl] > 0
        braid = nd.binary_dilation(cloth, iterations=16) & gold[sl] & ~cloth
        braid = nd.binary_closing(np.pad(braid, 9), iterations=4)[9:-9, 9:-9] & ~nd.binary_erosion(cloth, iterations=3)
        yield sl, nd.binary_dilation(cloth, iterations=4) & ~braid, braid


def robe(old, rgb, m, linen_colour=None, braid_colour=None):
    """navy cloth -> linen, gold braid -> green; returns what it covered"""
    covered = np.zeros((H, W))
    for i, (sl, cloth, braid) in enumerate(robe_areas(old, m)):
        b, c = (nd.gaussian_filter(k.astype(float), 1.3) for k in (braid, cloth))
        b = np.clip((b - .25) * 2, 0, 1)
        part = rgb[sl]
        linen(part, cloth, 7 + i, linen_colour)
        tone = np.clip(nd.gaussian_filter(old[sl].max(2), 2) / 190, .75, 1.15)[..., None]
        part[:] = part * (1 - b[..., None]) + (GREEN if braid_colour is None else braid_colour) * tone * b[..., None]
        covered[sl] = np.maximum(np.clip(c * 2 - .5, 0, 1), b)
    return covered


def cape(old, m, colour=None, hem=None, mark=None):
    """white cape, green hem and collar, the cross on the back (or other colours and another `mark`): art of CAPE_BOX"""
    x0, y0, x1, y1 = CAPE_BOX
    sl = np.s_[y0:y1, x0:x1]
    pos = places(m, "CLOAK", np.array((0, 0, -1.)))[sl]
    f = Image.new("L", (x1 - x0, y1 - y0))
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2) * [2 * W, H] - [x0, y0]
    P = np.array(m.positions(), "f8")
    tris = [t for g in m.groups if g.cat == "CLOAK" for t in g.tris]
    for t in tris:
        if np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]])[2] < 0:    # the outside only: the neck hole stays open
            ImageDraw.Draw(f).polygon([tuple(k) for k in uv[list(t)]], fill=255)
    sheet = nd.binary_closing(np.pad(np.array(f) > 0, 4), iterations=2)[4:-4, 4:-4]
    rgb = np.zeros((*sheet.shape, 3)) + (GREEN if hem is None else hem)                        # hem, collar and everything around the cloth
    inner = nd.distance_transform_edt(sheet, sampling=(1 / 476, 1 / 796)) - CAPE["hem"]     # texels per metre, down / across
    k = np.clip(inner * 600 + .5, 0, 1)[..., None]
    cloth = np.zeros_like(rgb)
    linen(cloth, np.ones(sheet.shape, bool), 33, colour)
    folds = nd.gaussian_filter(old[sl].mean(2), 5)                   # the painted folds of the old cape
    rgb = (rgb * (1 - k) + cloth * k) * np.clip((folds / folds[sheet].mean()) ** .45, .8, 1.1)[..., None] * (1 - .1 * k)
    (mark or stamp)(rgb, pos[..., 0] / CAPE["size"], (CAPE["y"] - pos[..., 1]) / CAPE["size"], k[..., 0], 1 / (CAPE["size"] * 600))
    return np.clip(rgb, 0, 246)


def load(key):
    colour, mesh = LAYOUT[key]
    im, head = texio.load(DATA / POLISH / f"{OLD}_{key}_a_{colour}_body.texture")
    assert im.size == (W, H)
    return np.array(im).astype(float), head, Mesh(str(DATA / HUMAN / f"refit_warcraft_footman_{mesh}_lod0.mesh"))


def robe_of_3():
    src, _, m = load(3)
    art = src[..., :3].copy()
    return art, robe(src[..., :3], art, m)


def body_fit(m):
    """texel of the level 1 sheet -> texel of the level 3 sheet (the body is the same mesh, its art moved a little)"""
    def corners(k):
        uv = np.frombuffer(k.array(0), "<f4").reshape(-1, 2) * [2 * W, H]
        return uv[np.array(next(g for g in k.groups if g.cat == "Body").tris).ravel()]
    a, b = corners(m), corners(load(3)[2])
    fit = [np.polyfit(a[:, i], b[:, i], 1) for i in (0, 1)]
    off = max(np.abs(np.polyval(fit[i], a[:, i]) - b[:, i]).max() for i in (0, 1))
    assert off < 3, f"bodies differ by {off:.1f} texels"
    return fit


def finished(key):
    """(art, alpha, head, mask of the robe, polygon of the shield field) of one sheet"""
    src, head, m = load(key)
    worn = None
    old, alpha = src[..., :3], src[..., 3]
    rgb = blue_to_green(old)
    # --- the robe: breast + back (both halves are mirrored), and the skirt panel
    if key == 1:                                                     # plain breastplate: borrow the tabard of level 3
        (ax, bx), (ay, by) = body_fit(m)
        yy, xx = np.mgrid[0:int(.197 * H), 536:int(.2595 * W)]
        art, mask = robe_of_3()
        at = [ay * yy + by, np.clip(ax * xx + bx, .1292 * W, .2555 * W)]   # the seams of breast and back are cloth too
        k = nd.map_coordinates(mask, at, order=1)[..., None]
        sl = np.s_[yy[0, 0]:yy[-1, 0] + 1, xx[0, 0]:xx[0, -1] + 1]
        rgb[sl] = rgb[sl] * (1 - k) + np.dstack([nd.map_coordinates(art[..., c], at, order=1) for c in range(3)]) * k
    else:
        worn = robe(old, rgb, m)
        rgb[CAPE_BOX[1]:CAPE_BOX[3], CAPE_BOX[0]:CAPE_BOX[2]] = cape(old, m)
    pos = places(m, "Body", np.array((0, 0, 1.)),
                 (int(.1285 * W), 0, int(.2565 * W), int(.197 * H)))
    texel = 1 / (CHEST["size"] * W * .128 / .17)
    x, y = np.abs(pos[..., 0]), pos[..., 1]
    stamp(rgb, x / CHEST["size"], (CHEST["y"] - y) / CHEST["size"], np.nan_to_num(pos[..., 2], nan=-1) > 0, texel)

    # --- the shield: white field, green cross
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    g = next(g for g in m.groups if g.cat == "SHIELDSTORM")
    ox, oy = (uv[np.unique(np.array(g.tris))] * [2 * W, H]).min(0).astype(int)
    f = Image.new("L", (W, H))
    ImageDraw.Draw(f).polygon([(ox + a * .52, oy + b * .52) for a, b in FIELD], fill=255)
    field = np.array(f) > 0
    sl = np.s_[oy:oy + 520, ox:ox + 520]
    part, fld = rgb[sl], field[sl]
    linen(part, fld, 21)
    rim = nd.distance_transform_edt(fld)                             # painted shadow under the ring, as the old art had
    part[:] = part * (1 - .38 * np.exp(-rim / 7) * fld)[..., None]
    pos = places(m, "SHIELDSTORM", np.array((0, 1., 0)))
    q = [np.abs(pos[..., 0] - SHIELD["x"]) / SHIELD["size"], (SHIELD["z"] - pos[..., 2]) / SHIELD["size"]]
    stamp(rgb, q[0], q[1], field.astype(float), 1 / (SHIELD["size"] * 700))

    return rgb, alpha, head, worn, f


def paint(key):
    rgb, alpha, head, _, f = finished(key)
    out = np.dstack([np.clip(rgb, 0, 255), alpha]).round().astype("u1")
    (DATA / OUT).mkdir(parents=True, exist_ok=True)
    texio.save(DATA / OUT / f"{NEW}_{key}_body.texture", Image.fromarray(out, "RGBA"), head)
    # the lion's relief goes out of the normal map as well
    nm, nh = texio.load(DATA / POLISH / f"{OLD}_{key}_a_footman_body_normal_n.texture")
    a = np.array(nm)
    small = np.array(f.resize(nm.size, Image.BOX)) > 127
    small = nd.binary_erosion(small, iterations=2)
    a[small] = np.median(a[int(.03 * nm.size[1]):int(.1 * nm.size[1]), int(.225 * nm.size[0]):int(.235 * nm.size[0])].reshape(-1, 4), 0)
    texio.save(DATA / OUT / f"{NEW}_{key}_normal.texture", Image.fromarray(a, "RGBA"), nh)


def main(remove):
    db, edu, txt = rd(DB), rd(EDU), rd(TXT, "utf-16")
    nl = "\r\n" if "\r\n" in edu else "\n"
    for k in range(1, 5):
        n = f"{NEW}_{k}"
        if f"\n{len(n)} {n}" in db:
            a, b = entry_span(db, n)
            db = bump(db[:a] + db[b:], -1)
    edu = re.sub(rf"type +{TYPE}\r?\n.*?(?=^type |\Z)", "", edu, flags=re.S | re.M)
    txt = re.sub(rf"^\{{{DIC}(_descr|_descr_short)?\}}[^\r\n]*\r?\n", "", txt, flags=re.M)
    if not remove:
        for k in LAYOUT:
            paint(k)
        block = re.search(r"^type +Footmen Refit Warcraft\r?\n.*?(?=^type |\Z)", edu, re.S | re.M).group(0)
        new = block.replace("Footmen Refit Warcraft", TYPE).replace("Footmen_Refit_Warcraft", DIC).replace(OLD, NEW)
        if " lazarus_banner_carrier " in db:                         # lazarus_units.py was run: their own banner
            new = new.replace("human_banner_carrier", "lazarus_banner_carrier")
        edu = edu.rstrip() + nl * 2 + new.rstrip() + nl
        a, b = entry_span(db, f"{OLD}_4")                            # behind a counted entry, never at the end of the file
        add = ""
        for k in range(1, 5):
            i, j = entry_span(db, f"{OLD}_{k}")
            e = db[i:j].replace(f"{len(OLD) + 2} {OLD}_{k}", f"{len(NEW) + 2} {NEW}_{k}", 1)
            lay = 1 if k < 3 else 3
            for pat, to in ((r"\S+_body\.texture", "body"), (r"\S+_normal_n\.texture", "normal")):
                p = f"{OUT}{NEW}_{lay}_{to}.texture"
                e, hits = re.subn(rf"(?<!\S)\d+ {pat}", f"{len(p)} {p}", e)
                assert hits, (k, pat)
            add += e
        db = bump(db[:b] + add + db[b:], 4)
        txt += (f"{'' if txt.endswith(chr(10)) else chr(13) + chr(10)}{{{DIC}}}{TYPE}\r\n"
                f"{{{DIC}_descr}}The Warcraft footmen in the white and green of the Order of Saint Lazarus.\r\n"
                f"{{{DIC}_descr_short}}Test look\r\n")
        for pic, old, new in (("card.tga", "#Footmen_Refit_Warcraft.tga", f"#{DIC}.tga"),
                              ("info.tga", "Footmen_Refit_Warcraft_info.tga", f"{DIC}_info.tga")):
            for c in list((DATA / "ui").rglob(old)):
                shutil.copy2(HERE / "lazarus_footmen_info" / pic, c.with_name(new))
    mdb.parse_text(db)                                               # must still read strictly before anything is written
    wr(DB, db)
    wr(EDU, edu)
    wr(TXT, txt, "utf-16")
    if remove:
        shutil.rmtree(DATA / OUT, ignore_errors=True)
        for c in [*(DATA / "ui").rglob(f"#{DIC}.tga"), *(DATA / "ui").rglob(f"{DIC}_info.tga")]:
            c.unlink()
    print("removed" if remove else "installed", TYPE)


if __name__ == "__main__":
    main("--remove" in sys.argv)
