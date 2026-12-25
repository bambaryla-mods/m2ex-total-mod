"""Weapon sheet and meshes. A vertex with u >= .5 reads the attachment sheet, so every transplanted weapon and the sergeants'
shields live on one sheet per order (`<order>_arms.texture`): the same weapons, the shield fronts painted for the order."""
import shutil

import numpy as np
from PIL import Image

from wtw_orders.common import (AH, AW, HELMET, HERE, LIB, ORDERS, SERGEANTS, SHIELDS, SS, STAGE, WARCRAFT, F, Mesh, bg, bones, empty,
                               group, lib_entries, texio, uv)

HUMAN = LIB / WARCRAFT / "human"
ORD = LIB / WARCRAFT / "orders"
LAZ = LIB / WARCRAFT / "lazarus"
# weapon -> (mesh, groups, sheet owner: (library model, row) or files, scale of the art)
HALB = SS / "unit_models/_Units/orders/LN_Lmail_Hmail/order_halberdiers_lod0.mesh"
WEAPONS = {
    "spear": ("human_sergeants_arm_upg_4", ["SPEAR1"]),
    "rspear": ("human_cavalry_upg_4", ["SPEAR1"]),
    "lance": ("human_knights_new", ["LANCE1"]),
    "gun": ("stormwind_marines_green", ["gun"]),
    "xbow": ("human_crossbowsn", ["xbow"]),
    "twoh1": ("stormwind_vanguard2", ["SWORD1"]),
    "twoh2": ("stormwind_vanguard2", ["SWORD4"]),
    "halb1": ("SS", ["halberd primary_44"]),
    "halb2": ("SS", ["halberd primary_45"]),
    "halbs1": ("SS", ["halberd secondary_46"]),
    "halbs2": ("SS", ["halberd secondary_47"]),
}
BODY_CATS = ("body", "armored", "hands")


def hand(m, bone="bone_rhand"):
    """middle of the fist itself, without what it holds"""
    B, P = m.bone_idx(), np.array(m.positions(), "f8")
    v = np.unique([i for g in m.groups if g.cat.lower() in BODY_CATS for t in g.tris for i in t])
    v = v[B[v, 2] == bones(m).index(bone)]
    assert len(v) > 8
    return P[v].mean(0)


class Weapon:
    """a cut-out piece: vertices, triangles, its art and where that lies on the weapon sheet"""
    def __init__(self, m, groups, sheets):
        tris = np.array([t for g in groups for t in group(m, g).tris])
        self.v, t = np.unique(tris, return_inverse=True)
        self.tris, self.bones = t.reshape(-1, 3), bones(m)
        self.arr = [np.frombuffer(m.array(i), "u1").reshape(m.N, -1)[self.v].copy() for i in range(m.narr)]
        u = uv(m)[self.v].astype("f8")
        half = int(u[:, 0].mean() >= .5)
        assert ((u[:, 0] >= .5) == bool(half)).all(), groups
        self.img = sheets[half]
        self.px = np.stack([(2 * u[:, 0] - half) * self.img.width, u[:, 1] * self.img.height], 1)
        self.hand = hand(m)
        rect = [[*self.px[k].min(0), *self.px[k].max(0), set(int(i) for i in k)] for k in self.tris]
        self.isl = bg.islands(rect)


def sheets_of(e, row="stormwind"):
    pick = lambda k: next((r for r in e[k] if r[0] == row), e[k][0])[1]
    return [texio.load(LIB / pick(k))[0].convert("RGB") for k in ("tex", "att")]


_W = {}


def weapons():
    if _W:
        return _W
    E, ss = lib_entries(), {e["name"].lower(): e for e in bg.parse((SS / "unit_models/battle_models.modeldb").read_text("latin-1"))[2]}
    H = HALB if HALB.exists() else HERE / "halberd_donor.mesh"
    for k, (model, groups) in WEAPONS.items():
        if model == "SS":
            m, sh = Mesh(str(H)), halberd_sheet(ss)
        else:
            e = E[model]
            m, sh = Mesh(str(LIB / e["lods"][0][0])), sheets_of(e)
        _W[k] = Weapon(m, groups, sh)
    return _W


def halberd_sheet(ss):
    """the halberd comes from the old Teutonic halberdiers, whose model goes: mesh and sheet are kept beside this tool"""
    keep = HERE / "halberd_donor.png"
    if not keep.exists():
        e = ss["om_teutonic_halb_0"]
        shutil.copy2(HALB, HERE / "halberd_donor.mesh")
        texio.load(SS / e["att"][0][1])[0].convert("RGB").save(keep)
    im = Image.open(keep)
    return [im, im]


# ---------------------------------------------------------------- the weapon sheet
PAD = 5


def layout():
    """{(weapon, island number): (x, y, scale)} in the top half; same art used twice is packed once"""
    todo, out, same = [], {}, {}
    for k, w in weapons().items():
        for n, r in enumerate(w.isl):
            x0, y0, x1, y1 = np.floor(r[0]) - PAD, np.floor(r[1]) - PAD, np.ceil(r[2]) + PAD, np.ceil(r[3]) + PAD
            key = (id(w.img) if k[:4] != "halb" else 0, x0, y0, x1, y1)
            if key in same:
                same[key].append((k, n))
                continue
            same[key] = [(k, n)]
            todo.append((int(y1 - y0), int(x1 - x0), key))
    for s in (1., .85, .7, .6, .5, .4):
        x = y = shelf = 0
        spot = {}
        for h, w, key in sorted(todo, key=lambda q: q[:2], reverse=True):
            h, w = int(np.ceil(h * s)), int(np.ceil(w * s))
            if x + w > AW:
                x, y, shelf = 0, y + shelf, 0
            spot[key] = (x, y)
            x, shelf = x + w, max(shelf, h)
        if y + shelf <= AH // 2 and max(w for _, w, _ in todo) * s <= AW:
            break
    else:
        raise AssertionError("the weapons do not fit")
    for key, users in same.items():
        for u in users:
            out[u] = (*spot[key], s)
    print(f"weapon sheet: {len(todo)} pieces at {s:.0%}")
    return out


_L = {}


def arms():
    """the weapons half of the sheet (top), the same for every order"""
    if not _L:
        _L.update(layout())
    sheet = Image.new("RGB", (AW, AH), (70, 66, 62))
    for (k, n), (x, y, s) in _L.items():
        w = weapons()[k]
        r = w.isl[n]
        box = (int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD, int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD)
        big = Image.fromarray(np.pad(np.array(w.img), ((64, 64), (64, 64), (0, 0)), mode="edge"))
        c = big.crop(tuple(v + 64 for v in box))
        sheet.paste(c.resize((int(np.ceil(c.width * s)), int(np.ceil(c.height * s))), Image.LANCZOS), (x, y))
    return sheet


def placed(k):
    """the weapon's texture coordinates on the weapon sheet (raw, u >= .5)"""
    if not _L:
        _L.update(layout())
    w = weapons()[k]
    out = np.zeros((len(w.v), 2))
    for n, r in enumerate(w.isl):
        x, y, s = _L[k, n]
        i = np.array(sorted(r[4]))
        out[i] = (w.px[i] - [np.floor(r[0]) - PAD, np.floor(r[1]) - PAD]) * s + [x, y]
    return np.stack([.5 + out[:, 0] / (2 * AW), out[:, 1] / AH], 1)


def give(m, k, shift=(0, 0, 0), follow=True):
    """append weapon k to the mesh; returns its triangles. follow: moved by the difference between the two fists"""
    w = weapons()[k]
    arr = [a.copy() for a in w.arr]
    arr[0] = np.frombuffer(placed(k).astype("<f4").tobytes(), "u1").reshape(len(w.v), -1)
    p = np.frombuffer(arr[2].tobytes(), "<f4").reshape(-1, 3).astype("f8")
    p = p + (hand(m) - w.hand if follow else 0) + np.array(shift)
    arr[2] = np.frombuffer(p.astype("<f4").tobytes(), "u1").reshape(len(w.v), -1)
    assert w.bones == bones(m), (k, "other bone list")
    first = m.append_vertices([a.tobytes() for a in arr[:m.narr]], len(w.v))
    return [tuple(int(i) + first for i in t) for t in w.tris]


# ---------------------------------------------------------------- the sergeants' shields
SHIELD_AT = AH // 2                                                  # the fronts: the bottom half of the weapon sheet
WOOD = (0, 0, 200, 0)                                                # (backs and rims: filled in by shield_art)


def shield_parts():
    """[(tris, arrays)] of the three militia shields with coordinates on the weapon sheet; fronts at (0, 1024), backs squeezed
    out of wood.texture onto the free strip beside them"""
    m = Mesh(str(SHIELDS / "order_shields.mesh"))
    out = []
    for g in (g for g in m.groups if g.cat == "Shield"):
        v, t = np.unique(np.array(g.tris), return_inverse=True)
        out.append((g.name, v, t.reshape(-1, 3), [np.frombuffer(m.array(i), "u1").reshape(m.N, -1)[v].copy() for i in range(m.narr)], uv(m)[v].astype("f8")))
    return m, out


def wood_boxes():
    """pieces of wood.texture the backs and rims use -> their place right of the fronts"""
    im = texio.load(SHIELDS / "wood.texture")[0].convert("RGB")
    rect = []
    for _, v, t, _, u in shield_parts()[1]:
        att = u[:, 0] >= .5
        px = np.stack([(2 * u[:, 0] - 1) * im.width, u[:, 1] * im.height], 1)
        rect += [[*px[k].min(0), *px[k].max(0), set()] for k in t if att[k].all()]
    isl = sorted(bg.islands(rect), key=lambda r: r[1] - r[3])
    return im, isl


_SB = {}


def shield_layout():
    if _SB:
        return _SB
    im, isl = wood_boxes()
    fx = front_width()
    x, y, shelf = fx, SHIELD_AT, 0
    boxes = []
    for r in isl:
        b = [int(np.floor(r[0])) - 4, int(np.floor(r[1])) - 4, int(np.ceil(r[2])) + 4, int(np.ceil(r[3])) + 4]
        w, h = b[2] - b[0], b[3] - b[1]
        if x + w > AW:
            x, y, shelf = fx, y + shelf, 0
        boxes.append((b, (x, y)))
        x, shelf = x + w, max(shelf, h)
        assert x <= AW and y + shelf <= AH, "the shield backs do not fit"
    _SB.update(im=im, boxes=boxes)
    return _SB


def front_width():
    """the painted fronts' right edge on their own 2048 x 1024 sheets"""
    return int(max((2 * u[u[:, 0] < .5, 0] * 2048).max() for *_, u in shield_parts()[1])) + 10


def shield_art(sheet, order):
    sheet.paste(texio.load(SHIELDS / f"{order}.texture")[0].convert("RGB").crop((0, 0, front_width(), 1024)), (0, SHIELD_AT))
    L = shield_layout()
    for b, at in L["boxes"]:
        sheet.paste(L["im"].crop(tuple(b)), at)
    return sheet


def shields(m, shift):
    """the three shields on the sergeants' arm: [triangles]"""
    _, parts = shield_parts()
    L, out = shield_layout(), []
    for name, v, t, arr, u in parts:
        new = np.zeros_like(u)
        f = u[:, 0] < .5
        new[f] = np.stack([2 * u[f, 0] * 2048, u[f, 1] * 1024 + SHIELD_AT], 1)
        px = np.stack([(2 * u[:, 0] - 1) * L["im"].width, u[:, 1] * L["im"].height], 1)
        for i in np.flatnonzero(~f):
            b, at = next((b, at) for b, at in L["boxes"] if b[0] <= px[i, 0] <= b[2] and b[1] <= px[i, 1] <= b[3])
            new[i] = px[i] - b[:2] + at
        arr = [a.copy() for a in arr]
        arr[0] = np.frombuffer(np.stack([.5 + new[:, 0] / (2 * AW), new[:, 1] / AH], 1).astype("<f4").tobytes(), "u1").reshape(len(v), -1)
        p = np.frombuffer(arr[2].tobytes(), "<f4").reshape(-1, 3) + np.array(shift, "<f4")
        arr[2] = np.frombuffer(p.astype("<f4").tobytes(), "u1").reshape(len(v), -1)
        # rigid on the forearm: the militia's had empty second weights
        b = arr[3].copy()
        b[:, 2], b[:, 1] = bones(m).index("bone_lelbow"), 0
        arr[3], arr[1] = b, np.frombuffer(np.tile(np.array([1, 0], "<f4"), len(v)).tobytes(), "u1").reshape(len(v), -1)
        first = m.append_vertices([a.tobytes() for a in arr[:m.narr]], len(v))
        out.append([tuple(int(i) + first for i in k) for k in t])
    return out


# ---------------------------------------------------------------- units
SHIELD_SHIFT = (0, 0, 0)


def keep_only(m, names):
    """every other always-drawn part goes; returns the freed groups"""
    free = []
    for g in m.groups:
        if g.name not in names:
            empty(g)
            free.append(g)
    return free


def use(g, cat, name, tris):
    g.cat, g.name, g.tris = cat, name, list(tris)


def sergeant(order, slot):
    """slot: bow, sxbow, sword, spear, gun, lcav"""
    from wtw_orders import paint
    kind = "archer" if slot in ("bow", "spear", "lcav") else "xbow"
    m = paint.body(order, kind)
    swords = [list(group(m, n).tris) for n in ("SWORD", "SWORD2")]
    main = list(group(m, "bow" if kind == "archer" else "xbow").tris)
    keep = {"BODY1", "tabard", HELMET[order]}
    free = keep_only(m, keep)
    P, S2 = "primaryactive0", "secondaryactive0"
    if slot in ("bow", "sxbow"):
        use(free.pop(), P, "primary_1", main)
        for i, s in enumerate(swords):
            use(free.pop(), S2, f"secondary_{i + 1}", s)
    elif slot == "sword":
        for i, s in enumerate(swords):
            use(free.pop(), P, f"primary_{i + 1}", s)
    elif slot == "spear":
        use(free.pop(), P, "primary_1", give(m, "spear"))
    else:
        use(free.pop(), P, "primary_1", give(m, "gun" if slot == "gun" else "rspear"))
        for i, s in enumerate(swords[:1 if slot == "lcav" else 2]):
            use(free.pop(), S2, f"secondary_{i + 1}", s)
    if slot in ("sword", "spear", "lcav"):
        for i, t in enumerate(shields(m, SHIELD_SHIFT)):
            use(free.pop(), "shield0", f"shield_{i + 1}", t)
    for i, g in enumerate(free):
        empty(g, f"no{i}")
    return m
