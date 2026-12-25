"""The special units and the banner carriers.
Lazarites: Stormwind's Marines, Vanguard and Royal Guard (already green and white in the library), and Stormwind's Knights as
the mounted knights' best armour. Tau: Knights of Tyr, Paladins of the Silver Hand. Eagle Watch: the Paladins."""
import shutil

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import lazarus_units as U
import order_footmen as O
from wtw_orders import paint as P
from wtw_orders.common import DIR, LIB, ORDERS, STAGE, WARCRAFT, F, Mesh, empty, group, lib_entries, texio, uv
from wtw_orders.knights import STORM, ride_cape
from wtw_orders.meshes import keep_only
from wtw_orders.models import SHIELD, SWORD, entry, row


def of(name, faction=None):
    """(entry, its texture row, its attachment row)"""
    e = lib_entries()[name]
    pick = lambda k: next((r for r in e[k] if r[0] == faction), e[k][0])
    return e, pick("tex"), pick("att")


def read(rel):
    im, head = texio.load(LIB / rel)
    a = np.array(im.convert("RGBA")).astype(float)
    return a[..., :3], a[..., 3], head


def cape(order, old, rgb, alpha, m, part, flying=False, size=None):
    o = P.LOOK[order]
    with P.worn_as(order, o["cape"], o["hem"], size or o["size"][1], flip=-1 if o.get("twosided") else 1):
        U.own_cape(old, rgb, alpha, m, part, flying)


def field(a):
    """the shield's face inside its gold frame, the raised emblem filled in"""
    _, s, v = F.hsv(a)
    plain = nd.binary_opening((s < .3) & (v > 60), iterations=2)
    lab, n = nd.label(plain)
    h, w = plain.shape
    mid = lab[int(h * .3):int(h * .7), int(w * .3):int(w * .7)]
    f = lab == np.bincount(mid[mid > 0]).argmax()
    return nd.binary_fill_holes(nd.binary_closing(np.pad(f, 12), iterations=8))[12:-12, 12:-12]


def tyr():
    """white and gold already: the Tau's gold cape and shield with the white T"""
    e, t, a = of("knights_of_tyr", "lordaeron")
    m = Mesh(str(LIB / e["lods"][0][0]))
    out = STAGE / "tau_tyr.mesh"
    group(m, "shield").cat, group(m, "Cloak01").cat = "shield0", "Cloak"
    m.save(str(out))
    ride_cape(out)
    m = Mesh(str(out))
    old, alpha, head = read(t[1])
    rgb = P.dye(old, "tau", .3)
    cape("tau", old, rgb, alpha, m, "Cloak01")
    P.save("tau_tyr_body.texture", rgb, alpha, head)
    rgb, alpha, head = read(a[1])
    q = uv(m)[np.unique(np.array(group(m, "shield").tris))] * [4096, 2048] - [2048, 0]
    (x0, y0), (x1, y1) = q.min(0).astype(int) - 2, q.max(0).astype(int) + 3
    part = rgb[y0:y1, x0:x1]
    f = field(part)
    light = np.clip(nd.gaussian_filter(part.mean(2), 25) / np.median(part.mean(2)[f]), .6, 1.15)[..., None]
    F.linen(part, f, 21, O.GOLD)
    rim = nd.distance_transform_edt(f)
    k = nd.gaussian_filter(f.astype(float), .8)[..., None]
    part[:] = part * (1 - k) + part * light * (1 - .42 * np.exp(-rim / 7))[..., None] * k
    ys, xs = np.nonzero(f)
    wide = np.ptp(xs) * .62
    yy, xx = np.mgrid[:y1 - y0, :x1 - x0]
    O.mark("tau")(part, (xx - (xs.min() + xs.max()) / 2) / wide, (yy - ys.min() - np.ptp(ys) * .42) / wide, f.astype(float), 1 / wide)
    P.save("tau_tyr_arms.texture", rgb, alpha, head)
    shutil.copy2(LIB / t[2], STAGE / "tau_tyr_body_n.texture")
    nm, nh = texio.load(LIB / a[2])                                  # the raised emblem's relief goes as well
    n = np.array(nm)
    s = n.shape[0] / 2048
    g = np.array(Image.fromarray(f).resize((int((x1 - x0) * s), int((y1 - y0) * s))))
    g = nd.binary_erosion(g, iterations=3)
    sub = n[int(y0 * s):int(y0 * s) + g.shape[0], int(x0 * s):int(x0 * s) + g.shape[1]]
    sub[g] = np.median(n.reshape(-1, 4), 0)
    texio.save(STAGE / "tau_tyr_arms_n.texture", Image.fromarray(n, "RGBA"), nh)


def silver_hand():
    e, t, _ = of("silver_hands", "lordaeron")
    m = Mesh(str(LIB / e["lods"][0][0]))
    m.save(str(STAGE / "tau_silverhand.mesh"))
    old, alpha, head = read(t[1])
    rgb = old.copy()
    h, s, v = F.hsv(old)
    cloth = np.zeros(h.shape, bool)
    cloth[:540, 670:1350] = cloth[1350:1680, 2030:2320] = True       # the second body's tabard: pale green and lilac -> linen
    c = nd.gaussian_filter((cloth & (h > 95) & (h < 280) & (v > 60)).astype(float), 1)[..., None]
    lum = old.max(2)[..., None] / 225
    rgb = rgb * (1 - c) + F.LINEN * np.clip(lum, 0, 1.08) * c
    for part in ("CLOAK2", "CLOAK3"):
        cape("tau", old, rgb, alpha, m, part)
    P.save("tau_silverhand.texture", rgb, alpha, head)
    shutil.copy2(LIB / t[2], STAGE / "tau_silverhand_n.texture")


def paladins():
    """Stormwind's paladins in the black tabard of the Eagle Watch: all wear one of the two tabard bodies, and the sheet of
    the third body holds the other half of their breasts (the eagle is not the same left and right)"""
    o = P.LOOK["eaglewatch"]
    e, t, _ = of("dismounted_paladinsnew", "stormwind")
    m = Mesh(str(LIB / e["lods"][0][0]))
    old, alpha, head = read(t[1])
    rgb = P.dye(old, "eaglewatch", .3)
    h, s, v = F.hsv(old)
    gem = nd.gaussian_filter(((h > 160) & (h <= 190) & (s > .35) & (v > 90)).astype(float), 1)[..., None]
    rgb = rgb * (1 - gem) + np.array([190., 20, 22]) * (old.max(2)[..., None] / 190) * gem
    man, boxes, spots = P.pieces("eaglewatch"), [], [(2950, 24), (3400, 24)]
    for part, spot in zip(("BODY2", "BODY4"), spots):
        k = man.fit(m, part, 24, "robe")
        man.put(rgb, k, "robe")
        man.put(rgb, man.fit(m, part, 0, "skirt"), "skirt")
        x0, y0, x1, y1 = box = P.breast(k)
        assert x1 - x0 < 430 and y1 - y0 < 900
        P.two_halves(m, box, np.subtract(spot, box[:2]), part)
        x, y = spot
        rgb[y - 8:y + y1 - y0 + 8, x - 8:x + x1 - x0 + 8] = np.pad(rgb[y0:y1, x0:x1], ((8, 8), (8, 8), (0, 0)), mode="edge")
        alpha[y - 8:y + y1 - y0 + 8, x - 8:x + x1 - x0 + 8] = 255
        boxes.append((part, [box, [x, y, x + x1 - x0, y + y1 - y0]]))
    for n in ("BODY1", "BODY3"):
        empty(group(m, n), "nobody")
    size = o["size"][0]
    for part, bs in boxes:
        for x0, y0, x1, y1 in bs:
            b = (x0 - 4, max(y0 - 4, 0), x1 + 4, y1 + 4)
            sl = np.s_[b[1]:b[3], b[0]:b[2]]
            p = F.places(m, "armored", np.array((0, 0, 1.)), b, name=part)[sl]
            O.mark(o["emblem"])(rgb[sl], -p[..., 0] / size, (F.CHEST["y"] - p[..., 1]) / size, (~np.isnan(p[..., 0])).astype(float),
                                1 / (size * 2000))
    cape("eaglewatch", old, rgb, alpha, m, "CLOAK2")
    m.save(str(STAGE / "eaglewatch_paladins.mesh"))
    P.save("eaglewatch_paladins.texture", rgb, alpha, head)
    shutil.copy2(LIB / t[2], STAGE / "eaglewatch_paladins_n.texture")


GREEN = {"marines": "stormwind_marines_green", "vanguard": "vanguard_lazarus", "vanguard_2": "vanguard_lazarus_officer",
         "royalguard": "royal_guard_lazarus"}


def lazarites():
    for k, n in GREEN.items():
        e, t, a = of(n, "stormwind")
        shutil.copy2(LIB / e["lods"][0][0], STAGE / f"lazarus_{k}.mesh")
        if k == "vanguard_2":                                        # the same sheets as the other Vanguard
            continue
        shutil.copy2(LIB / t[1], STAGE / f"lazarus_{k}.texture")
        shutil.copy2(LIB / t[2], STAGE / f"lazarus_{k}_n.texture")
        if a[1] != t[1]:
            shutil.copy2(LIB / a[1], STAGE / f"lazarus_{k}_arms.texture")
            shutil.copy2(LIB / a[2], STAGE / f"lazarus_{k}_arms_n.texture")


def carriers():
    for o in ORDERS:
        e, t, _ = of(f"{o}_banner_carrier", "stormwind")
        m = Mesh(str(LIB / e["lods"][0][0]))
        _, alpha, _ = read(t[1])
        if o == "lazarus":
            keep_only(m, STORM)
        else:
            O.own_parts(m, alpha)
        m.save(str(STAGE / f"{o}_banner.mesh"))
        shutil.copy2(LIB / t[1], STAGE / f"{o}_banner.texture")
        shutil.copy2(LIB / t[2], STAGE / ("eaglewatch_banner_n.texture" if o == "eaglewatch" else "lazarus_banner_n.texture" if o == "lazarus" else "banner_n.texture"))


FOOT = row("None", "MTW2_Swordsman", [SWORD, SHIELD])
MACE = row("None", "warhammer_swordmaster", ["MTW2_Mace_Primary"])
ROWS = {
    "lazarus_marines": row("None", "MTW2_Musket", ["MTW2_Musket_Primary"], "MTW2_Non_Shield", [SWORD]),
    "lazarus_vanguard": MACE, "tau_silverhand": MACE, "eaglewatch_paladins": MACE,
    "lazarus_royalguard": row("None", "warhammer_halberd_primary", [SWORD], "warhammer_halberd_secondary", [SWORD]),
    "tau_tyr": row("Horse", "MTW2_HR_Lance", ["MTW2_HR_Lance_Primary", SHIELD], "MTW2_HR_Sword", [SWORD, SHIELD]),
}


def entries():
    out = []
    for k, r in ROWS.items():
        body = f"{k}_body" if k == "tau_tyr" else k
        att = [f"{k}_arms.texture", f"{k}_arms_n.texture"] if k in ("tau_tyr", "lazarus_marines") else []
        out.append(entry(f"wo_{k}", f"{k}.mesh", f"{body}.texture", f"{body}_n.texture", r, *att))
    out.append(entry("wo_lazarus_vanguard_2", "lazarus_vanguard_2.mesh", "lazarus_vanguard.texture", "lazarus_vanguard_n.texture", MACE))
    for o in ORDERS:
        n = f"{o}_banner_n.texture" if o in ("eaglewatch", "lazarus") else "banner_n.texture"
        ride = row("Horse", "MTW2_HR_Sword", [SWORD, SHIELD], "MTW2_HR_Sword", [SWORD, SHIELD])
        out.append(entry(f"wo_{o}_banner", f"{o}_banner.mesh", f"{o}_banner.texture", n, [FOOT, ride]))
    return out


def build():
    tyr()
    silver_hand()
    paladins()
    lazarites()
    carriers()
