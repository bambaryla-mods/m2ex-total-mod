"""Legion lines, assets (docs/features/2026-12-02-legion-lines.md): from europe_ancient's Roman looks build
  * 4 attachment sheets (red / green / blue / grey, 2x upscaled) with the external weapons (halberd, crossbow, arquebus,
    axe) packed into free space at the same spot on all four, and the shield emblems (green: Welsh dragon, blue: Polish
    eagle black/white, grey: Hospitaller cross; red kept) + one shared attachment normal map;
  * body textures per look x colour (grey = rebel texture, or the red one with the red cloth turned grey-brown);
  * 81 meshes = 9 looks x 9 roles (legion scutum on every foot role, Legionary Cavalry shield on riders).
Everything goes to STAGE; legion_lines.py installs. usage: python legion_assets.py [look role ...] (default all)"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
GAME = os.path.dirname(os.path.dirname(SS))
LIB = os.path.join(GAME, "UnitLibrary", "europe_ancient", "data")
TKIT = os.path.join(os.path.dirname(SS), "Medieval2-GUI-Toolkit")
STAGE = os.path.join(HERE, "_stage_legion")
REL = "unit_models/_Units/ss63_legion"
EMB = os.path.join(HERE, "unit_models", "flag_sources", "legion")
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build"), TKIT]
import m2mesh  # noqa: E402
import guns_mesh  # noqa: E402
import texio  # noqa: E402
import guns_models  # noqa: E402
import build_gunmen as bg  # noqa: E402
from modeldb import parse  # noqa: E402
from regional_batch import shields as S  # noqa: E402
from comments_models3 import to_back, shield_parts, hide, write_vertex  # noqa: E402

LOOKS = {"watch": "roman_town_watch", "aux": "roman_auxilia_spearmen", "triarii": "roman_triarii",
         "hastati": "roman_hastati", "principes": "roman_principes", "early": "roman_early_legion",
         "legion": "roman_legion", "praet": "roman_praetorian_guard", "urban": "roman_urban_cohort"}
COLOURS = {"red": "france", "green": "hre", "blue": "spain", "grey": "slave"}
ROLES = ["spear", "halberd", "archer", "xbow", "inf", "gun", "mskirm", "lcav", "hcav"]
CAV = {"mskirm", "lcav", "hcav"}
BACK = {"halberd", "archer", "xbow", "gun"}
SWAP_SHIELD = {"archer", "xbow", "gun"}         # shield on the back while shooting, on the arm with the sidearm
# internal donors (europe_ancient, same attachment sheet = UVs stay)
SPEAR = ("roman_triarii", "primaryactive0")
PILUM = ("roman_hastati", "primaryactive0")
GLADIUS = ("roman_hastati", "secondaryactive0")
BOW = ("roman_archers", "primaryactive0")
SCUTUM = ("roman_legion", "Shield")
CAVSHIELD = ("roman_legion_cavalry", "Shield")
# external donors (SS6.3 modeldb entry, group name) -> packed into the sheets
EXT = {"halberd": ("ren_crpf_order_halberdiers", "halberd primary_44"),
       "halberd2": ("ren_crpf_order_halberdiers", "halberd secondary_46"),
       "xbow": ("medm_crossbow_militia", "crossbow_26"),
       "gun": ("Handgunners_mid", "svet_prost_1"),
       "axe": ("Dismounted_Polish_Noble", None),          # None = its primaryactive0 group
       "quiver": ("lib:roman_archers", "Equipment")}      # body-sheet art -> packed too
MOUNTS = {
    "spear": {"type": "None", "pskel": "MTW2_Spear", "sskel": "", "pri": ["MTW2_Spear_primary", "fs_test_shield"], "sec": []},
    "halberd": {"type": "None", "pskel": "MTW2_Halberd_Primary", "sskel": "MTW2_Halberd_Secondary", "pri": ["MTW2_Pike_primary"], "sec": ["MTW2_Pike_primary"]},
    "archer": {"type": "None", "pskel": "MTW2_Bowman", "sskel": "MTW2_Non_Shield", "pri": ["MTW2_Bowman_Primary"], "sec": ["MTW2_Sword_Primary"]},
    "xbow": {"type": "None", "pskel": "MTW2_Fast_Crossbow", "sskel": "MTW2_Non_Shield_Fast", "pri": ["MTW2_Crossbow_Primary"], "sec": ["MTW2_Mace_Primary"]},
    "inf": {"type": "None", "pskel": "MTW2_Fast_Javelin", "sskel": "MTW2_Swordsman", "pri": ["MTW2_Javelin_primary", "fs_test_shield"], "sec": ["MTW2_Sword_Primary", "fs_test_shield"]},
    "gun": {"type": "None", "pskel": "MTW2_Musket", "sskel": "MTW2_Non_Shield", "pri": ["MTW2_Musket_Primary"], "sec": ["MTW2_Mace_Primary"]},
    "mskirm": {"type": "Horse", "pskel": "MTW2_HR_Javelin", "sskel": "MTW2_HR_Spear", "pri": ["MTW2_HR_Javelin_Primary", "fs_test_shield"], "sec": ["MTW2_HR_spear_Primary", "fs_test_shield"]},
    "lcav": {"type": "Horse", "pskel": "MTW2_HR_Spear", "sskel": "", "pri": ["MTW2_HR_spear_Primary", "fs_test_shield"], "sec": []},
    "hcav": {"type": "Horse", "pskel": "MTW2_HR_Sword", "sskel": "", "pri": ["MTW2_Sword_Primary", "fs_test_shield"], "sec": []},
}
SHEET = 2048
notes = []


def lib_entries():
    from unittransfer import modeldb as tmdb
    from pathlib import Path
    db = tmdb.parse_text(Path(LIB, "unit_models", "battle_models.modeldb").read_text(encoding=tmdb.ENCODING))
    return db.by_name()


def load(path):
    try:
        m = m2mesh.Mesh(path)
    except AssertionError:
        m = guns_mesh.Mesh(path)
    assert m.tobytes() == open(path, "rb").read(), path
    return m


def libp(rel):
    return os.path.join(LIB, *rel.replace("\\", "/").split("/"))


def ssp(rel):
    return os.path.join(D, *rel.replace("\\", "/").split("/"))


class Lib:
    def __init__(self):
        self.E = lib_entries()
        self.meshes = {}

    def mesh(self, name):
        if name not in self.meshes:
            self.meshes[name] = libp(self.E[name].lods[0][0])
        return load(self.meshes[name])

    def row(self, name, colour, att=False):
        rows = self.E[name].attach_textures if att else self.E[name].main_textures
        f = COLOURS[colour]
        return next((r for r in rows if r.faction == f), None)


def group(m, cat):
    return next(g for g in m.groups if g.cat == cat)


# ---------------------------------------------------------------- textures
def free_mask(L):
    free = np.ones((SHEET, SHEET), bool)
    for n in list(LOOKS.values()) + [BOW[0], CAVSHIELD[0]]:
        m = L.mesh(n)
        UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
        free &= bg.coverage(m, UV, 1, SHEET, SHEET)
    return free


def pack_external(L, free):
    """-> {key: {donor vertex: (u, v)}}, [(source diffuse crop, normal src, box, dest pos, scale)] for pasting"""
    t = open(ssp("unit_models/battle_models.modeldb"), "rb").read().decode("latin-1")
    E = {e["name"].lower(): e for e in parse(t)[2]}
    uvs, pastes, groups = {}, [], {}
    for key, (ent, gname) in EXT.items():
        if ent.startswith("lib:"):
            n = ent[4:]
            sm = L.mesh(n)
            tr, ar = L.row(n, "red"), L.row(n, "red", att=True)
            sheets = {0: (libp(tr.texture), libp(tr.normal)), 1: (libp(ar.texture), libp(ar.normal))}
            g = next(g for g in sm.groups if g.cat == gname)
        else:
            e = E[ent.lower()]
            sm = load(ssp(e["lods"][0][0]))
            sheets = {0: (ssp(e["tex"][0][1]), ssp(e["tex"][0][2])), 1: (ssp(e["att"][0][1]), ssp(e["att"][0][2]))}
            g = next(g for g in sm.groups if (g.name == gname if gname else g.cat == "primaryactive0"))
        groups[key] = (sheets, sm, g)
    PAD = 3
    for key, (sheets, sm, g) in groups.items():
        SUV = np.frombuffer(sm.array(0), "<f4").reshape(-1, 2)
        imgs = {}
        rects = {0: [], 1: []}
        for tr in g.tris:
            uv = SUV[list(tr)]
            half = int(uv[0, 0] >= 0.5)
            assert ((uv[:, 0] >= 0.5) == bool(half)).all(), (key, "straddles")
            if half not in imgs:
                imgs[half] = (texio.load(sheets[half][0])[0], texio.load(sheets[half][1])[0])
            W, H = imgs[half][0].size
            x, y = (2 * uv[:, 0] - half) * W, uv[:, 1] * H
            rects[half].append([x.min(), y.min(), x.max(), y.max(), set(tr)])
        place = {}
        for half in (0, 1):
            for r in sorted(bg.islands(rects[half]), key=lambda r: -(r[2] - r[0]) * (r[3] - r[1])):
                sd, sn = imgs[half]
                sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
                sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
                spot = None
                for s in (1.0, 0.75, 0.6, 0.5):
                    w, h = int(np.ceil((sx1 - sx0) * s)), int(np.ceil((sy1 - sy0) * s))
                    spot = next(((x, y) for y in range(0, SHEET - h, 4) for x in range(SHEET - w - 1, -1, -4)
                                 if free[y:y + h, x:x + w].all()), None)
                    if spot:
                        break
                assert spot, (key, "no room")
                dx, dy = spot
                free[dy:dy + h, dx:dx + w] = False
                pastes.append((sd, sn, (sx0, sy0, sx1, sy1), (dx, dy), (w, h), s))
                for v in r[4]:
                    px, py = (2 * SUV[v, 0] - half) * sd.size[0], SUV[v, 1] * sd.size[1]
                    place[v] = (0.5 + (dx + (px - sx0) * s) / SHEET / 2.0, (dy + (py - sy0) * s) / SHEET)
                notes.append(f"  pack {key}: island {sx1 - sx0}x{sy1 - sy0} at {dx},{dy} x{s}")
        uvs[key] = place
    return uvs, pastes, groups


def recolour_grey(img):
    """red cloth -> the rebel set's beige-grey linen (strongly red pixels only; skin is less saturated)"""
    hsv = np.array(img.convert("RGB").convert("HSV")).astype(np.float32)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    m = ((h < 14) | (h > 340)) & (s > 0.5) & (v > 0.12)
    out = hsv.copy()
    out[..., 0] = np.where(m, 30 * 255 / 360, hsv[..., 0])
    out[..., 1] = np.where(m, 0.22 * 255, hsv[..., 1])
    out[..., 2] = np.where(m, np.clip(v * 1.45 + 0.08, 0, 1) * 255, hsv[..., 2])
    res = Image.fromarray(out.astype(np.uint8), "HSV").convert("RGB")
    if img.mode == "RGBA":
        res.putalpha(img.getchannel("A"))
    return res, float(m.mean())


# ------------------------------------------------ emblems
def emblem(colour):
    """RGBA emblem (upright) or None (red keeps its art)"""
    if colour == "green":                       # Welsh dragon, line art -> red body with dark outline
        src = Image.open(os.path.join(EMB, "welsh_dragon.png")).convert("LA")
        L_, A_ = np.array(src.getchannel("L")), np.array(src.getchannel("A"))
        a = (A_ > 60) & (L_ < 128)                              # the dark lines (the sheet's ground is opaque white)
        lines = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
        la = np.array(lines) > 0
        outside = Image.fromarray(np.where(la, 0, 255).astype(np.uint8))
        from PIL import ImageOps
        outside = ImageOps.expand(outside, border=2, fill=255)         # a free border to start the fill
        ImageDraw.floodfill(outside, (0, 0), 128)
        o = np.array(outside)[2:-2, 2:-2]
        inside = (o == 255)
        rgba = np.zeros(la.shape + (4,), np.uint8)
        rgba[inside] = (200, 24, 30, 255)
        rgba[la] = (60, 8, 8, 255)
        im = Image.fromarray(rgba, "RGBA")
    elif colour == "blue":                      # Polish Land Forces eagle only, black/white
        src = Image.open(os.path.join(EMB, "polish_land_forces.png")).convert("RGBA")
        arr = np.array(src).astype(int)
        red = (arr[..., 0] > 150) & (arr[..., 1] < 90) & (arr[..., 2] < 110)
        eagle = (arr[..., 3] > 128) & ~red
        eagle[:, int(arr.shape[1] * 0.58):] = False             # the eagle sits in the hoist half
        ys, xs = np.nonzero(eagle)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        g = src.convert("L").crop(box)
        g = Image.eval(g, lambda v: 255 if v > 150 else (0 if v < 90 else v))
        mask = Image.fromarray((eagle[box[1]:box[3], box[0]:box[2]] * 255).astype(np.uint8))
        im = Image.merge("RGBA", (g, g, g, mask))
    elif colour == "grey":                      # Hospitaller cross: the white cross only
        src = Image.open(os.path.join(EMB, "hospitaller_cross.png")).convert("L")
        a = np.array(src) > 128
        rgba = np.zeros(a.shape + (4,), np.uint8)
        rgba[a] = (238, 238, 232, 255)
        im = Image.fromarray(rgba, "RGBA")
    else:
        return None
    bb = im.getchannel("A").getbbox()
    return im.crop(bb)


def face_island(L, model, cat, sheet_size):
    """(box in sheet px, art-up direction in UV px) of the shield's painted face: the biggest island of the group"""
    m = L.mesh(model)
    g = group(m, cat)
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    P = m.positions().astype(np.float64)
    isl = S._islands([tuple(t) for t in g.tris])

    def area(tris):
        return sum(abs(np.cross(*(UV[list(t)][1:] - UV[list(t)][0]))) for t in tris)
    face = max(isl, key=area)
    vs = sorted({i for t in face for i in t})
    u = UV[vs]
    W = sheet_size
    box = (int((2 * u[:, 0].min() - 1) * W), int(u[:, 1].min() * W), int(np.ceil((2 * u[:, 0].max() - 1) * W)),
           int(np.ceil(u[:, 1].max() * W)))
    # least squares: 3D position ~ A * (px, py, 1); art up for arm shields = +z (forward in the rest pose)
    X = np.c_[(2 * u[:, 0] - 1) * W, u[:, 1] * W, np.ones(len(vs))]
    A, *_ = np.linalg.lstsq(X, P[vs], rcond=None)
    J = A[:2].T                          # d(3D)/d(px, py)
    d, *_ = np.linalg.lstsq(J, np.array([0.0, 0.0, 1.0]), rcond=None)   # UV direction that moves most along +z
    d = d / (np.linalg.norm(d) + 1e-9)
    d = np.array([np.sign(d[0]), 0.0]) if abs(d[0]) > abs(d[1]) else np.array([0.0, np.sign(d[1])])   # snap to an axis
    return box, d, face, UV


def paint_face(sheet, box, up, tris, UV, emb, frac, zone=60):
    """clear the old design to the field colour (normalised convolution of the field pixels), then lay the emblem,
    upright along 'up', inside the face polygon only"""
    W = sheet.size[0]
    x0, y0, x1, y1 = box
    reg = np.array(sheet.crop(box).convert("RGB")).astype(np.float32)
    orig = reg.copy()
    mask_img = Image.new("L", (x1 - x0, y1 - y0), 0)
    dr = ImageDraw.Draw(mask_img)
    for t in tris:
        dr.polygon([((2 * UV[i, 0] - 1) * W - x0, UV[i, 1] * W - y0) for i in t], fill=255)
    face = np.array(mask_img.filter(ImageFilter.MinFilter(5))) > 0
    hsv = np.array(Image.fromarray(reg.astype(np.uint8)).convert("HSV")).astype(np.float32)
    sat, val = hsv[..., 1], hsv[..., 2]
    ref = np.median(hsv[face], 0)
    near = np.abs(reg - np.median(reg[face], 0)).sum(-1) < 85
    if ref[1] > 70:                             # coloured field: same hue, similar saturation/brightness, near in RGB
        field = face & near & (np.abs(((hsv[..., 0] - ref[0] + 128) % 256) - 128) < 18) & (sat > ref[1] * 0.55) & (val > ref[2] * 0.45)
    else:                                       # grey field: pixels near the median colour
        field = face & near
    notf = np.array(Image.fromarray(((face & ~field) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    field = face & ~notf                        # the old design's anti-aliased edges go too
    k = max(9, int(min(reg.shape[:2]) * 0.08)) | 1
    num = np.stack([np.array(Image.fromarray((reg[..., c] * field).astype(np.uint8)).filter(ImageFilter.BoxBlur(k))).astype(np.float32)
                    for c in range(3)], -1)
    den = np.array(Image.fromarray((field * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(k))).astype(np.float32)[..., None] / 255
    fill = np.where(den > 0.02, num / np.maximum(den, 1e-3), np.median(reg[face], 0))
    out = np.where((face & ~field)[..., None], fill, reg)
    # emblem, rotated so its top points along 'up' (image y grows downward)
    ang = np.degrees(np.arctan2(up[0], -up[1]))
    e = emb.rotate(-ang, expand=True, resample=Image.BICUBIC)
    side = frac * min(x1 - x0, y1 - y0)
    sc = side / max(e.size)
    e = e.resize((max(1, int(e.size[0] * sc)), max(1, int(e.size[1] * sc))), Image.LANCZOS)
    ys, xs = np.nonzero(face)
    cx, cy = xs.mean(), ys.mean()
    lay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    lay.paste(e, (int(cx - e.size[0] / 2), int(cy - e.size[1] / 2)), e)
    la = np.array(lay).astype(np.float32)
    lum = out @ np.array([0.299, 0.587, 0.114], np.float32)
    shade = np.clip(lum / max(1.0, float(np.median(lum[face]))), 0.6, 1.3)[..., None]
    a = (la[..., 3:] / 255) * face[..., None]
    out = out * (1 - a) + np.clip(la[..., :3] * shade, 0, 255) * a
    # the gold rim of the original shields stays (user 2026-12-02): a band along the face's edge keeps its old pixels
    full = np.array(mask_img) > 0

    def eroded(px):
        im = Image.fromarray((full * 255).astype(np.uint8))
        for _ in range(max(1, round(px * W / 2048 / 4))):
            im = im.filter(ImageFilter.MinFilter(9))
        return np.array(im) > 0
    ohsv = np.array(Image.fromarray(orig.astype(np.uint8)).convert("HSV")).astype(np.float32)
    gold = (ohsv[..., 0] > 14) & (ohsv[..., 0] < 46) & (ohsv[..., 1] > 70) & (ohsv[..., 2] > 60)
    rim = full & ((~eroded(10)) | (~eroded(zone) & gold))    # a thin band always, plus the gold within the edge zone
    out[rim] = orig[rim]
    sheet.paste(Image.fromarray(out.astype(np.uint8), "RGB").convert(sheet.mode), (x0, y0))


def build_sheets(L):
    free = free_mask(L)
    uvs, pastes, groups = pack_external(L, free)
    from build_officer_flags_lib import rs
    out = {}
    nrow = L.row("roman_legion", "red", att=True)
    nimg, nhdr = texio.load(libp(nrow.normal))
    nimg = rs(nimg, (SHEET, SHEET))
    for sd, sn, box, pos, size, s in pastes:
        bg.paste_norm(sn, box, sd.size, nimg, pos, (SHEET, SHEET), s)
    out["norm"] = (nimg, nhdr)
    for colour in COLOURS:
        row = L.row("roman_legion", colour, att=True) or L.row("roman_town_watch", colour, att=True)
        img, hdr = texio.load(libp(row.texture))
        img = rs(img, (SHEET, SHEET))
        for sd, sn, box, pos, size, s in pastes:
            piece = sd.crop(box)
            img.paste(piece.resize(size, Image.LANCZOS) if s != 1.0 else piece, pos)
        emb = emblem(colour)
        if emb is not None:
            for model, cat, frac, zone in ((SCUTUM[0], SCUTUM[1], 0.78, 60), (CAVSHIELD[0], CAVSHIELD[1], 0.62, 18)):
                box, up, tris, UV = face_island(L, model, cat, SHEET)
                paint_face(img, box, up, tris, UV, emb, frac, zone)
                notes.append(f"  {colour}: emblem on {model} face {box} up {np.round(up, 2)}")
        out[colour] = (img, hdr)
    return out, uvs, groups


def build_bodies(L):
    """(look, colour) -> (stage file name, normal rel): copies, or generated grey"""
    out = {}
    for look, ent in LOOKS.items():
        for colour in COLOURS:
            row = L.row(ent, colour)
            if row is not None:
                out[(look, colour)] = ("copy", libp(row.texture), row.normal)
                continue
            red = L.row(ent, "red")
            img, hdr = texio.load(libp(red.texture))
            g, frac = recolour_grey(img)
            out[(look, colour)] = ("gen", (g, hdr), red.normal)
            notes.append(f"  grey body for {look}: {frac:.1%} texels recoloured")
    return out


# ------------------------------------------------ meshes
def graft(tm, sm, tris, uvmap=None, shift=True, rh_t=None):
    """append source triangles' vertices to tm -> remapped tris"""
    SB = np.asarray(sm.bone_idx())
    need = sorted({i for t in tris for i in t})
    # rh_t: the target hand measured BEFORE any weapon swap. Measured later, the orphaned vertices of a replaced weapon
    # count as "right hand" and drag the graft toward them (2026-12-06: sidearms 0.3 m in front of the hand on
    # the watch/aux/triarii/praet looks, fixed in place by legion_grip_fix.py)
    rh = bg.rhand_centroid(tm) if rh_t is None else rh_t
    delta = (rh - bg.rhand_centroid(sm)).astype("<f4") if shift else np.zeros(3, "<f4")
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        parts = sm.vertex_bytes(v)[:tm.narr]
        if uvmap is not None:
            parts[0] = np.array(uvmap[v], "<f4").tobytes()
        if SB[v, 2] in (12, 20) or SB[v, 1] == 12:
            parts[2] = (np.frombuffer(parts[2], "<f4") + delta).astype("<f4").tobytes()
        for i in range(tm.narr):
            arrays[i] += parts[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    rm = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    return [tuple(rm[i] for i in t) for t in tris]


def build_mesh(L, look, role, ext_uvs, ext_groups):
    tm = L.mesh(LOOKS[look])
    rh_t = bg.rhand_centroid(tm)
    cats = [g.cat for g in tm.groups]
    pri = [g for g in tm.groups if g.cat.startswith("primaryactive")]
    sec = [g for g in tm.groups if g.cat.startswith("secondaryactive")]
    shields = [g for g in tm.groups if g.cat.lower() == "shield"]
    assert pri and len(shields) == 1, (look, cats)

    def internal(src):
        sm = L.mesh(src[0])
        return graft(tm, sm, group(sm, src[1]).tris, rh_t=rh_t)

    def external(key):
        e, sm, g = ext_groups[key]
        return graft(tm, sm, g.tris, uvmap=ext_uvs[key], rh_t=rh_t)

    def sidearm_group():
        if sec:
            return sec[0]
        heads = [g for g in tm.groups if g.cat.lower() == "heads"]
        assert len(heads) >= 2, (look, "no spare head variant for a sidearm")
        g = heads[-1]
        g.cat = "secondaryactive0"
        notes.append(f"    {look}/{role}: head variant -> sidearm group")
        return g

    # shield: the legion scutum on foot, the Legionary Cavalry's own on riders
    has_scutum = shields[0].cat == "Shield" and len(shields[0].tris) == 148
    if role in CAV:
        shields[0].tris = internal(CAVSHIELD)
    elif not has_scutum:
        shields[0].tris = internal(SCUTUM)
    # weapons
    want_pri, want_sec = {
        "spear": (SPEAR, None), "halberd": ("halberd", "halberd2"), "archer": (BOW, GLADIUS), "xbow": ("xbow", "axe"),
        "inf": (PILUM, GLADIUS), "gun": ("gun", "axe"), "mskirm": (PILUM, SPEAR), "lcav": (SPEAR, None),
        "hcav": (GLADIUS, None)}[role]

    def make(w):
        return external(w) if isinstance(w, str) else internal(w)
    ptris = make(want_pri)
    for k, g in enumerate(pri):
        if k == 0:
            g.tris = ptris
        else:
            hide(g)
    if want_sec is None:
        for g in sec:
            hide(g)
    else:
        stris = make(want_sec)
        sg = sidearm_group()
        sg.tris = stris
        for g in sec[1:]:
            hide(g)
    if role == "archer":                        # quiver on the belt
        q = external("quiver")
        belts = [g for g in tm.groups if g.cat.lower() == "belt"] or [g for g in tm.groups if g.cat.lower() == "body"]
        for g in belts:
            g.tris = list(g.tris) + q
    if role in SWAP_SHIELD:
        # Dale Elite Longbowmen's trick (user 2026-12-02): the engine shows only the ACTIVE weapon group, so
        # primary = weapon in hand + shield on the back, secondary = sidearm + shield on the arm + primary slung
        held = internal(SCUTUM)
        slung = sling(tm, make(want_pri))
        shield_g = shields[0]
        to_back(tm, f"{look}/{role}", long_up=True)
        pri[0].tris = list(pri[0].tris) + list(shield_g.tris)
        hide(shield_g)
        sg = next(g for g in tm.groups if g.cat == "secondaryactive0")
        sg.tris = list(sg.tris) + held + slung
    elif role in BACK:
        to_back(tm, f"{look}/{role}", long_up=True)
    return tm


def sling(tm, tris):
    """the primary weapon's (already appended) vertices re-posed diagonally across the back, bound to the chest.
    Only the weapon itself (hand/weapon-bound parts): hip kit in the same group (the arquebus's powder pouches,
    pelvis-bound) is dropped, or the rigid move carries it along and holds the gun off the back (user 2026-12-02)"""
    P = tm.positions().astype(np.float64)
    B = np.asarray(tm.bone_idx())
    W = np.frombuffer(tm.array(1), "<f4").reshape(-1, 2)
    wb = (12, 16, 20, 21, 22, 23)
    tris = [t for t in tris if all(B[i, 2] in wb for i in t)]
    vs = sorted({i for t in tris for i in t})
    others = sorted({i for g in tm.groups for t in g.tris for i in t} - set(vs))
    chest = [i for i in others if B[i, 2] == 5 and W[i, 0] > 0.99 and abs(P[i, 0]) < 0.2]
    back_v = min(chest, key=lambda i: P[i, 2])
    body = [i for i in others if B[i, 2] in (4, 5) and abs(P[i, 0]) < 0.15]
    zb = min(P[i, 2] for i in body)
    shoulder = max(P[i, 1] for i in chest)
    S_ = P[vs]
    c = S_.mean(0)
    _, _, vt = np.linalg.svd(S_ - c, full_matrices=False)
    d = np.array([0.55, -0.83, 0.0])                 # diagonal across the back
    ez = np.array([0.0, 0.0, 1.0])
    ey = d / np.linalg.norm(d)
    ex = np.cross(ey, ez)
    M = np.stack([vt[1], vt[0], vt[2]])              # source: middle -> x, long -> y, thin -> z
    R = np.stack([ex, ey, ez]).T @ M                 # long axis -> diagonal
    if np.linalg.det(R) < 0:
        M[0] = -M[0]
        R = np.stack([ex, ey, ez]).T @ M
    out = (S_ - c) @ R.T
    out += np.array([0.0, shoulder - 0.35, 0.0]) - np.array([0.0, 0.0, 0.0])
    out[:, 2] += (zb - 0.01) - out[:, 2].max()
    fixed = {k: tm.vertex_bytes(back_v)[k] for k in (1, 3, 4, 5, 6) if k < tm.narr}
    for k, v in enumerate(vs):
        write_vertex(tm, v, 2, out[k].astype("<f4").tobytes())
        for idx, b in fixed.items():
            write_vertex(tm, v, idx, b)
    tm.rest = bytes(tm.rest)
    return tris


def main(only=None):
    os.makedirs(STAGE, exist_ok=True)
    if not hasattr(texio, "_orig_save"):
        texio._orig_save = texio.save
    texio.save = guns_models._save_tex
    L = Lib()
    manifest = {"sheets": {}, "bodies": {}, "meshes": {}}
    sheets, ext_uvs, ext_groups = build_sheets(L)
    from build_officer_flags_lib import rs
    for k, (img, hdr) in sheets.items():
        fn = f"legion_att_{k}.texture"
        # saved at the bodies' 1024: the engine resamples a bigger attachment half to the diffuse size anyway (log 2026-12-02)
        texio.save(os.path.join(STAGE, fn), rs(img, (1024, 1024)), hdr)
        manifest["sheets"][k] = fn
    for (look, colour), (kind, data, normal) in build_bodies(L).items():
        if kind == "copy":
            manifest["bodies"][f"{look}|{colour}"] = {"lib": data.replace(LIB + os.sep, ""), "normal": normal}
        else:
            fn = f"legion_body_{look}_{colour}.texture"
            texio.save(os.path.join(STAGE, fn), *data)
            manifest["bodies"][f"{look}|{colour}"] = {"stage": fn, "normal": normal}
    for look in LOOKS:
        for role in ROLES:
            if only and (look, role) not in only:
                continue
            m = build_mesh(L, look, role, ext_uvs, ext_groups)
            fn = f"legion_{look}_{role}_lod0.mesh"
            open(os.path.join(STAGE, fn), "wb").write(m.tobytes())
            manifest["meshes"][f"{look}|{role}"] = fn
    json.dump(manifest, open(os.path.join(STAGE, "manifest.json"), "w"), indent=1)
    print("\n".join(notes))
    print(f"staged: {len(manifest['sheets'])} sheets, {len(manifest['bodies'])} bodies, {len(manifest['meshes'])} meshes -> {STAGE}")


if __name__ == "__main__":
    args = sys.argv[1:]
    main({tuple(a.split("/")) for a in args} or None)
