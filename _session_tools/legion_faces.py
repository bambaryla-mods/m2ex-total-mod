"""Legion faces (user 2026-12-23): the hastati- and principes-based Legion looks get each line's own head, sword and
arquebus from a donor model. POC first (one model), then all 72 (2 looks x 9 roles x 4 colours); watch, aux and
triarii added after (user 2026-12-23): 180 models.

  polonus  (blue):  head + sword + arquebus from d3_zholner_m
  britonus (green): head from d3_polretainer2_sw, sword from merc_cuirassiers ("cuirassiers")
  burgher  (grey):  head + sword from d3_avangard1550_p ("d3_avangard15505_p"), arquebus from d3_townwatch ("d3_townatch")
  romanus  (red):   head from dbm_roman_auxiliary_swordman

How:
  * All four lines' legion models share one mesh per look+role (legion_<look>_<role>_lod0.mesh) and differ by sheets, so
    every colour gets its own mesh: faces/legion_<look>_<role>_<colour>_lod0.mesh.
  * Donor pieces are packed once per colour and SHEETS group into a copy of legion_att_<colour>
    (faces/legion_att_<colour>_faces<suffix> + _norm), into texels none of the group's meshes still samples (old
    swords/guns freed). Donor texels are
    read by the UV rule; the copy keeps every original texel the other pieces use.
  * Heads: the legion's own neck stays (it was built for this body and meets the collar exactly): old head triangles
    below CUT (front under the chin, sides/back at the helmet rim). Each of the 4 `Heads` groups gets donor head
    variant k (+ eyes/moustache variants), scaled to the legion head's width at the nose, noses aligned; at the old
    neck's top edge it starts on the old neck surface and fades to its own shape over BLEND (neck_join); donor
    triangles wholly under the old neck's top edge are left out. Colour: the head skin is matched to the kept neck's skin at the join,
    fading up (neck_match), so the necks colour-match.
  * Sword: the sword pieces of the sidearm group (hand-bound pieces only) become the donor sword (hand-bound pieces of
    the donor group, moved by the right-hand difference), bound to the old sword's bone (donors use weapon01, some
    legion roles rhand: the legion's own animations must move it).
  * Arquebus (gun role): the held gun pieces of primaryactive0 become the donor gun; the copy slung on the back (in
    secondaryactive0) follows by the rigid transform held -> slung of the original gun.
  * Shield on the back (halberd, archer, xbow, gun): moved straight in until it almost touches the soldier (seat_shield).
  * Model entries keep their names; their mesh + attachment paths are replaced in place. State file legion_faces.json
    keeps the original entries, --remove writes only those back.
usage: python legion_faces.py [--only NAME ...] [--preview DIR] [--apply] | --remove"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
import numpy as np
from PIL import Image
from m2mesh import Mesh
from modeldb import parse, emit
import texio
from build_gunmen import coverage, islands, paste_norm, rhand_centroid
from build_officer_flags_lib import save_tc
from comments_models3 import write_vertex

SD = os.path.join(os.path.dirname(HERE), "data")
MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
STATE = os.path.join(HERE, "legion_faces.json")
BACKUP = os.path.join(SD, "_backup_legion_faces_2026-12-23")
SRC = "unit_models/_Units/ss63_legion"
DEST = SRC + "/faces"
LOOKS = ("hastati", "principes", "watch", "aux", "triarii", "praet", "urban", "early", "legion")
# skin = the look's ARMS (user 2026-12-23: the looks' hands and arms differ in tone). Looks with one arm tone share one
# att copy per colour: suffix -> looks (first look = where the tone is measured)
SHEETS = {"": ("hastati", "principes", "watch", "aux"), "_tri": ("triarii", "praet", "urban"),
          "_early": ("early", "legion")}
ROLES = ("spear", "halberd", "archer", "xbow", "inf", "gun", "mskirm", "lcav", "hcav")
COLOURS = ("blue", "green", "grey", "red")
# role -> group holding the sword (None: no sword), bones of the sword pieces in it
SWORD = {"inf": ("secondaryactive0", (12,)), "archer": ("secondaryactive0", (12,)), "xbow": ("secondaryactive0", (20,)),
         "gun": ("secondaryactive0", (20,)), "hcav": ("primaryactive0", (12,))}
GUN = {"gun": ("primaryactive0", "secondaryactive0")}   # held gun group, group with the gun slung on the back
# (weapon groups by category: their names differ per look - Pilum_01/spear_03/long_spear_05, gladius1/Head_02/Head_04)
ARM_CHAIN = range(9, 17)                         # clavicles to hands
HAND = (12, 20, 21)                             # rhand, weapon01, weapon
HEAD, EYES, MOUST = "\xe3\xee\xeb\xee\xe2\xe0", "\xe3\xeb\xe0\xe7", "\xf3\xf1\xfb"     # cp1251 golova / glaz / usy
LINES = {
    "blue": {"head": ("d3_zholner_m", [HEAD, EYES, MOUST]), "sword": ("d3_zholner_m", "secondaryactive0"),
             "gun": ("d3_zholner_m", "primaryactive0")},
    "green": {"head": ("d3_polretainer2_sw", ["head"]), "sword": ("merc_cuirassiers", "secondaryactive0")},
    "grey": {"head": ("d3_avangard1550_p", ["head"]), "sword": ("d3_avangard1550_p", "primaryactive0"),
             "gun": ("d3_townwatch", "primaryactive0"), "face_only": True},
    "red": {"head": ("dbm_roman_auxiliary_swordman", ["Head"])},
}
SCALES = (1.0, 0.8, 0.7, 0.6, 0.5)              # x (target sheet / donor sheet) texel density
PAD = 3


def P(rel):
    return os.path.normpath(os.path.join(SD, *rel.replace("\\", "/").split("/")))


def rd(p):
    return open(p, encoding="latin-1", newline="").read()


def entries():
    return {e["name"]: e for e in parse(rd(MDB))[2]}


def merc(e, key):
    return [x for x in e[key] if x[0] == "merc"][0]


def comps(tris):
    """connected pieces of a triangle list (shared vertex index), in first-seen order"""
    par = {}

    def f(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for a, b, c in tris:
        r = f(a); par[f(b)] = r; par[f(c)] = r
    out = {}
    for t in tris:
        out.setdefault(f(t[0]), []).append(t)
    return list(out.values())


def main_bone(m, tris):
    B = m.bone_idx()
    v = sorted({i for t in tris for i in t})
    return int(np.bincount(B[v, 2]).argmax())


def groups(m, cat):
    return [g for g in m.groups if g.cat == cat and len(g.tris) > 1]


def wgroup(m, cat):
    """the one weapon group of a category"""
    gs = groups(m, cat)
    assert len(gs) == 1, (cat, [g.name for g in gs])
    return gs[0]


# ------------------------------------------------------------------ donor pieces
class Donor:
    def __init__(self, E, name):
        e = E[name]
        self.name, self.m = name, Mesh(P(e["lods"][0][0]))
        self.UV = np.frombuffer(self.m.array(0), "<f4").reshape(-1, 2)
        self.sheets = [(texio.load(P(merc(e, "tex")[1]))[0].convert("RGBA"),
                        texio.load(P(merc(e, "tex")[2]))[0].convert("RGBA")),
                       (texio.load(P(merc(e, "att")[1]))[0].convert("RGBA"),
                        texio.load(P(merc(e, "att")[2]))[0].convert("RGBA"))]


def face_only(d, cat):
    """the Avangard head groups also hold a morion and hair: keep the face (the biggest piece) and the small pieces
    wholly in front of it (beard, moustache, eyes, brows), drop the rest (in memory only); sideburns (wholly at the
    side) stick out behind the legion's cheek guards, so they go too"""
    P_ = d.m.positions()
    for g in groups(d.m, cat):
        cs = comps(g.tris)
        big = max(cs, key=len)
        keep = []
        for c in cs:
            q = P_[np.unique(np.array(c).ravel())]
            if c is big or (q[:, 2].min() > 0.03 and q[:, 1].max() < 0.9 and np.ptp(q[:, 0]) < 0.2
                            and np.abs(q[:, 0]).min() < 0.05):
                keep += c
        g.tris = keep


def join_verts(m, tris):
    """vertices of a donor head group that join the legion neck: its big pieces (>= 25% of the group: the face, or the
    two mirrored halves of one), not the small ones (beard, moustache, eyes)"""
    return {i for c in comps(tris) if len(c) >= 0.25 * len(tris) for tr in c for i in tr}


def head_parts(d, cats):
    """6 head variants (early/legion have 6 heads): [tris] each = head k % n + every extra category's variant k % n"""
    lists = [groups(d.m, c) for c in cats]
    assert lists[0], (d.name, cats[0])
    return [[t for gl in lists if gl for t in gl[k % len(gl)].tris] for k in range(6)]


def hand_tris(d, cat):
    g = groups(d.m, cat)
    assert g, (d.name, cat)
    keep = [c for c in comps(g[0].tris) if main_bone(d.m, c) in HAND]
    assert keep, (d.name, cat, "no hand-bound piece")
    return [t for c in keep for t in c]


def nose_width(m, tris):
    P_ = m.positions()
    v = np.array(sorted({i for t in tris for i in t})); q = P_[v]
    mid = q[np.abs(q[:, 0]) < 0.012]
    nose = mid[np.argmax(mid[:, 2])]
    band = q[np.abs(q[:, 1] - nose[1]) < 0.03]
    return nose.astype(np.float64), float(np.ptp(band[:, 0]))


# ------------------------------------------------------------------ packing (once per colour)
class _Tris:
    """stand-in mesh for build_gunmen.coverage: one group holding the kept triangles"""
    def __init__(self, tris):
        g = type("G", (), {})(); g.tris = tris
        self.groups = [g]


def pack(colour, meshes, removed, donors_tris, att_e, head_keys=frozenset()):
    """donors_tris: [(Donor, tris)]; returns (diff, norm, hdr, nhdr, place {(donor, v): (u, v)}, pastes); a paste is
    flagged as head when its island holds a vertex of head_keys {(donor name, v)}"""
    ad, ah = texio.load(P(att_e[1])); an, nh = texio.load(P(att_e[2]))
    ad, an = ad.convert("RGBA"), an.convert("RGBA")
    W, H = ad.size
    free = np.ones((H, W), bool)
    for m in meshes:
        UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
        tris = [t for g in m.groups for t in g.tris if (id(m), t) not in removed]
        free &= coverage(_Tris(tris), UV, 1, W, H)
    rects = []
    for d, tris in donors_tris:
        for tr in tris:
            uv = d.UV[list(tr)]
            half = 1 if (uv[:, 0] >= 0.5).all() else 0
            assert half == 1 or (uv[:, 0] < 0.5).all(), (d.name, "triangle straddles u = 0.5")
            SW, SH = d.sheets[half][0].size
            x = (2 * uv[:, 0] - half) * SW
            rects.append([x.min(), (uv[:, 1] * SH).min(), x.max(), (uv[:, 1] * SH).max(),
                          {(d.name, half, v) for v in tr}])
    # islands per (donor, half): merge only within one source sheet
    by = {}
    for r in rects:
        k = next(iter(r[4]))[:2]
        by.setdefault(k, []).append(r)
    isl = []
    for k, rs in by.items():
        isl += [(k, r) for r in islands(rs)]
    isl.sort(key=lambda kr: -(kr[1][2] - kr[1][0]) * (kr[1][3] - kr[1][1]))
    D = {d.name: d for d, _ in donors_tris}
    place, pastes = {}, []
    for (dn, half), r in isl:
        d = D[dn]
        SW, SH = d.sheets[half][0].size
        dens = W / SW
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        spot = None
        for s0 in SCALES:
            s = s0 * dens
            w, h = max(1, round((sx1 - sx0) * s)), max(1, round((sy1 - sy0) * s))
            xy = next(((x, y) for y in range(0, H - h, 2) for x in range(0, W - w, 2)
                       if free[y:y + h, x:x + w].all()), None)
            if xy:
                spot = (xy[0], xy[1], s); break
        assert spot, f"{colour}: no room for a {sx1 - sx0}x{sy1 - sy0} island of {dn}"
        dx, dy, s = spot
        free[max(0, dy - 1):dy + h + 1, max(0, dx - 1):dx + w + 1] = False
        is_head = any((k[0], k[2]) in head_keys for k in r[4])
        pastes.append((d, half, (sx0, sy0, sx1, sy1), (dx, dy), s, is_head))
        for key in r[4]:
            v = key[2]
            u0, v0 = d.UV[v]
            px, py = (2 * u0 - half) * SW, v0 * SH
            place[(dn, v)] = (0.5 + (dx + (px - sx0) * s) / W / 2.0, (dy + (py - sy0) * s) / H)
    for d, half, box, pos, s, _ in pastes:
        piece = d.sheets[half][0].crop(box)
        piece = Image.merge("RGBA", [c.resize((max(1, round(piece.size[0] * s)), max(1, round(piece.size[1] * s))),
                                              Image.LANCZOS) for c in piece.split()])
        ad.paste(piece, pos)
        paste_norm(d.sheets[half][1], box, d.sheets[half][0].size, an, pos, ad.size, s)
    return ad, an, ah, nh, place, pastes


# ------------------------------------------------------------------ neck colour match
def skin_mask(a):
    """soft skin mask of an (h, w, 3+) float 0..1 array: warm, mid-saturated, not dark (eyes, hair, steel stay out)"""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a[..., :3].max(-1), a[..., :3].min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    m = (r >= g) & (g >= b * 0.85) & (r > 0.25) & (r - b > 0.06) & (sat > 0.12) & (sat < 0.8)
    if a.shape[-1] > 3:
        m &= a[..., 3] > 0.5
    return m


def body_mask(UV, tris, W, H):
    """(H, W) bool: body-sheet texels painted by the triangles (u < 0.5 ones)"""
    from PIL import ImageDraw
    im = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(im)
    for t in tris:
        uv = UV[list(t)]
        if (uv[:, 0] < 0.5).all():
            dr.polygon([(2 * u * W, v * H) for u, v in uv], fill=255)
    return np.asarray(im) > 0


def orig_entry(name):
    """the entry as it was before this tool (state file), else as it is: the tool always starts from the originals"""
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    return state.get(name) or entries()[name]


def body_sheet(colour, look):
    rel = merc(orig_entry(f"leg_{look}_inf_{colour}"), "tex")[1]
    return rel, np.asarray(texio.load(P(rel))[0].convert("RGB"), np.float64) / 255


def arm_skin(colour, look):
    """Lab skin tone of the look's forearms (Arms group, not the hands) on the colour's body sheet: the tone the
    faces and necks are matched to"""
    _, body = body_sheet(colour, look)
    m = Mesh(P(f"{SRC}/legion_{look}_inf_lod0.mesh"))
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    B = m.bone_idx()
    arms = [t for g in m.groups if g.cat == "Arms" and len(g.tris) > 1 for t in g.tris if B[t[0], 2] not in (12, 16)]
    sel = body_mask(UV, arms, body.shape[1], body.shape[0]) & skin_mask(body)
    assert sel.sum() > 1000, (colour, look, "no arm skin found")
    return skin_mean(rgb2lab(body[sel]))                     # Lab


def neck_proper(P0, tris):
    """the kept old neck triangles below the side cut (the neck itself, not the nape under the helmet)"""
    keep, _, _ = old_neck(P0, tris)
    top = _nose_y(P0, tris) + CUT[1]
    return [t for t in keep if P0[list(t), 1].max() < top]


def recolour_body(colour, looks, target):
    """{body sheet rel: recoloured image} for the looks: every head's texels (the old neck that stays) are shifted
    (in Lab) so that head's kept-neck skin mean becomes target, skin texels only, so each old neck takes the arm tone. Heads differ
    in tone (hastati head 4 is far lighter than head 1). Gains are worked out on the original sheet, applied once"""
    out = {}
    for look in looks:
        rel, body = body_sheet(colour, look)
        H, W = body.shape[:2]
        gmap = out.setdefault(rel, [body, np.zeros((H, W, 3))])[1]         # per texel Lab shift
        m = Mesh(P(f"{SRC}/legion_{look}_inf_lod0.mesh"))
        UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
        P0 = m.positions().astype(np.float64)
        skin = skin_mask(body)
        for g in groups(m, "Heads"):
            sel = body_mask(UV, neck_proper(P0, g.tris), W, H) & skin
            assert sel.sum() > 100, (colour, look, g.name, "no neck skin found")
            area = body_mask(UV, g.tris, W, H) & skin
            lab = rgb2lab(body[area])
            d = np.asarray(target) - skin_mean(rgb2lab(body[sel]))
            # one correction pass: re-measured the way a check would (skin mask of the shifted texels)
            nsel = body_mask(UV, neck_proper(P0, g.tris), W, H)
            shifted = body.copy(); shifted[area] = lab2rgb(lab + d)
            nsel &= skin_mask(shifted)
            d = d + (np.asarray(target) - skin_mean(rgb2lab(shifted[nsel])))
            gmap[area] = d
    res = {}
    for rel, (body, gmap) in out.items():
        a = lab2rgb(rgb2lab(body) + gmap)
        alpha = texio.load(P(rel))[0].convert("RGBA").getchannel("A")         # kept as it was
        img = Image.fromarray(np.round(a * 255).astype(np.uint8), "RGB").convert("RGBA")
        img.putalpha(alpha)
        res[rel] = img
    return res


_M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
_WP = np.array([0.95047, 1.0, 1.08883])


def rgb2lab(a):
    """(..., 3) sRGB 0..1 -> CIE Lab (D65)"""
    a = np.asarray(a, np.float64)
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    xyz = lin @ _M.T / _WP
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def skin_mean(lab):
    """robust Lab mean of skin samples: texels much darker than the typical one (hair, beard, stubble that passed the
    skin mask) are left out"""
    keep = lab[:, 0] >= np.median(lab[:, 0]) - 12
    return lab[keep].mean(0)


def lab2rgb(lab):
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * _WP
    lin = np.clip(xyz @ np.linalg.inv(_M).T, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


FACE_MATCH = 0.75       # share of the arm-tone shift the whole face takes (the rest stays the donor's own)


def neck_map(hd, cats, place, W, H, heads_fit, looks):
    """(H, W) array: the join weight (1 at the old neck's top edge and below, 0 from BLEND above it) of the head surface
    each att texel paints, NaN off the head islands (every variant rasterised, as placed on the looks' infantry); and
    an (H, W) bool of the front of the face (cheeks, nose, forehead: where the face tone is measured, not the hair)"""
    parts = head_parts(hd, cats)
    hm = np.full((H, W), np.nan)
    front = np.zeros((H, W), bool)
    for look in looks:
      tm = Mesh(P(f"{SRC}/legion_{look}_inf_lod0.mesh"))
      tnose, _ = nose_width(tm, groups(tm, "Heads")[0].tris)
      for k in range(len(groups(tm, "Heads"))):
        pos, wt, _, _ = head_positions(tm, hd, cats, parts, k, heads_fit)
        for tr in parts[k]:
            c = np.mean([pos[v] for v in tr], 0)
            is_front = c[2] > tnose[2] - 0.05 and abs(c[1] - tnose[1]) < 0.05 and abs(c[0]) < 0.06
            uv = np.array([place[(hd.name, v)] for v in tr])
            xs, ys = (2 * uv[:, 0] - 1) * W, uv[:, 1] * H
            yv = np.array([wt[v] for v in tr])
            x0, x1 = int(max(0, np.floor(xs.min()))), int(min(W - 1, np.ceil(xs.max())))
            y0, y1 = int(max(0, np.floor(ys.min()))), int(min(H - 1, np.ceil(ys.max())))
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-9:
                continue
            l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
            l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
            l2 = 1 - l0 - l1
            inside = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
            h = l0 * yv[0] + l1 * yv[1] + l2 * yv[2]
            sub = hm[y0:y1 + 1, x0:x1 + 1]
            sub[inside] = np.where(np.isnan(sub[inside]), h[inside], np.maximum(sub[inside], h[inside]))
            if is_front:
                front[y0:y1 + 1, x0:x1 + 1] |= inside & (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
    return hm, front


def neck_match(ad, hd, cats, place, neck, heads_fit, looks):
    """colour-match the new heads to the arm tone (= the recoloured old necks): skin texels of the head islands are
    multiplied by a gain that is exactly neck / (join skin mean) where the head meets the old neck (neck_map weight 1,
    per angle) and fades to FACE_MATCH x the neck / face shift above BLEND; detail kept (multiplicative)"""
    a = np.asarray(ad, np.float64) / 255
    H, W = a.shape[:2]
    nm, front = neck_map(hd, cats, place, W, H, heads_fit, looks)
    on = ~np.isnan(nm)
    skin = on & skin_mask(a)
    bottom = skin & (nm > 0.75)
    face = skin & (nm <= 0) & front
    assert bottom.sum() > 20 and face.sum() > 100, (bottom.sum(), face.sum())
    # a mean shift in Lab: keeps the face's contrast and saturation (a multiply clipped highlights of faces that
    # needed brightening, a per-channel gamma washed them out pink)
    lab = rgb2lab(a[..., :3])
    T = np.asarray(neck)                                   # arm tone, Lab
    d_bot = T - skin_mean(lab[bottom])
    d_top = (T - skin_mean(lab[face])) * FACE_MATCH
    w = np.clip(np.nan_to_num(nm, nan=0.0), 0, 1)
    w = w * w * (3 - 2 * w)
    d = d_top[None, None, :] * (1 - w[..., None]) + d_bot[None, None, :] * w[..., None]
    out = a.copy()
    m3 = np.repeat(skin[..., None], 3, -1)
    out[..., :3] = np.where(m3, lab2rgb(lab + d), a[..., :3])
    print(f"  neck Lab shift {np.round(d_bot, 1)} -> face {np.round(d_top, 1)} ({int(skin.sum())} skin texels)")
    return Image.fromarray(np.round(out * 255).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ per-model build
def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    dd = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1, 1, dd]) @ U.T
    return R, cb - R @ ca


def dec_n(b):
    a = np.frombuffer(b, np.uint8).reshape(-1, 4).astype(np.float64)
    return a[:, :3] / 255.0 * 2 - 1, a[:, 3]


def enc_n(n, w):
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    q = np.clip(np.round((n + 1) / 2 * 255), 0, 255)
    return np.concatenate([q, w[:, None]], 1).astype(np.uint8).tobytes()


def target_hand(m):
    """the legion's right hand: Arms vertices on rhand (bone 12). build_gunmen.rhand_centroid falls back to every
    non-weapon rhand vertex and caught a weapon-named group on watch/aux/triarii/praet: weapons sat 25-30 cm off"""
    B, P_ = m.bone_idx(), m.positions()
    v = np.unique(np.array([t for g in m.groups if g.cat == "Arms" and len(g.tris) > 1 for t in g.tris]).ravel())
    v = v[B[v, 2] == 12]
    assert len(v) > 20, "no right-hand arm vertices"
    return P_[v].mean(0)


def add_piece(tm, d, tris, place, xform, bone=None, rot=None, pos_of=None):
    """append donor triangles to tm (new vertices); xform maps (n,3) donor positions; returns remapped triangles"""
    need = sorted({i for t in tris for i in t})
    arrs = [bytearray() for _ in range(tm.narr)]
    for v in need:
        vb = d.m.vertex_bytes(v)
        vb[0] = np.array(place[(d.name, v)], "<f4").tobytes()
        if pos_of is not None:
            vb[2] = np.asarray(pos_of[v], "<f4").tobytes()
        else:
            p = np.frombuffer(vb[2], "<f4").astype(np.float64)[None]
            vb[2] = xform(p)[0].astype("<f4").tobytes()
        if bone is not None:
            bi = bytearray(vb[3]); bi[2] = bone; bi[0] = bone; bi[1] = bone; bi[3] = bone; vb[3] = bytes(bi)
            vb[1] = np.array([1.0, 0.0], "<f4").tobytes()
        if rot is not None:
            for k in (4, 5, 6):
                n, w = dec_n(vb[k]); vb[k] = enc_n((rot @ n.T).T, w)
        for i in range(tm.narr):
            arrs[i] += vb[i]
    first = tm.append_vertices([bytes(a) for a in arrs], len(need))
    rm = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    return [tuple(rm[i] for i in t) for t in tris]


def plan_removed(m, role):
    """{(id(m), tri)} of the pieces this build replaces (sword, held + slung gun); heads are body-sheet"""
    out = set()
    if role in SWORD:
        gname, bones = SWORD[role]
        g = wgroup(m, gname)
        for c in comps(g.tris):
            if main_bone(m, c) in bones:
                out |= {(id(m), t) for t in c}
    return out


CUT = (-0.068, -0.013, 0.047)   # the old neck stays below the head's nose height plus this: front (below the chin), sides (under the
                            # cheek guards), back (up under the helmet: the donor nape has hair stubble); old triangles
                            # wholly below the cut are kept
BLEND = 0.03            # above the old neck's top edge the new head fades from the old neck's surface to its own shape
INSET = 0.002           # under the old neck the new neck sits this much inside it (no z-fighting), 0 at the top edge
NECK_AXIS_Z = None      # neck axis z (x = 0); None = middle of the old neck


def _cut(ang):
    a = np.abs(((ang + 180) % 360) - 180)
    return np.interp(a, [25, 70, 130], CUT)


def _nose_y(P0, tris):
    """height of the head's nose tip (the cut is relative to it: early/legion heads sit 1.5 cm lower)"""
    v = np.unique(np.array(tris).ravel()); q = P0[v]
    mid = q[np.abs(q[:, 0]) < 0.012]
    return float(mid[np.argmax(mid[:, 2]), 1])


def _angle(p, zc):
    return np.degrees(np.arctan2(p[..., 0], p[..., 2] - zc))


def old_neck(old_P, old_tris):
    """(kept old neck triangles, neck axis z, (angles, top edge y)): the legion's own neck, built for this body, so it
    meets the collar exactly"""
    vo = np.unique(np.array(old_tris).ravel())
    ny = _nose_y(old_P, old_tris)
    oq = old_P[vo][old_P[vo, 1] < ny + CUT[1]]       # (axis from the neck proper)
    zc = NECK_AXIS_Z if NECK_AXIS_Z is not None else (oq[:, 2].min() + oq[:, 2].max()) / 2
    keep = [tr for tr in old_tris if all(old_P[i, 1] < ny + _cut(_angle(old_P[i], zc)) for i in tr)]
    kv = np.unique(np.array(keep).ravel())
    q = old_P[kv]
    a = _angle(q, zc)
    cs = np.arange(-180, 180, 10)
    top = np.array([q[np.abs(((a - c + 180) % 360) - 180) < 12, 1].max()
                    if (np.abs(((a - c + 180) % 360) - 180) < 12).any() else np.nan for c in cs])
    ok = ~np.isnan(top)
    top = np.interp(cs, cs[ok], top[ok], period=360)
    return keep, zc, (cs, top)


def neck_join(old_P, old_tris, new_pts):
    """(n,3) fitted new head positions -> (positions, neck weights, kept old triangles, top edge). Below the old neck's
    top edge the new neck lies just inside the old one (hidden); above it the new head starts ON the old neck surface
    (flush with the edge) and fades to its own shape over BLEND. Weight w: 1 at and below the edge, 0 from BLEND up"""
    V = old_P[np.array(old_tris)]
    keep, zc, (cs, top) = old_neck(old_P, old_tris)
    out = new_pts.copy()
    wts = np.zeros(len(new_pts))
    for i, (x, y, z) in enumerate(new_pts):
        yt = np.interp(_angle(new_pts[i], zc), cs, top, period=360)
        if y > yt + BLEND:
            continue
        u = np.clip((yt + BLEND - y) / BLEND, 0, 1)
        w = u * u * (3 - 2 * u)
        wts[i] = w
        d = np.array([x, 0, z - zc]); r = np.linalg.norm(d)
        if r < 1e-4:
            continue
        d /= r
        r_old = ray_hits(np.array([[0, y, zc]]), d[None], V)[0]
        if not np.isfinite(r_old):
            continue
        inset = INSET * np.clip((yt - y) / 0.01, 0, 1)
        tgt = np.array([0, y, zc]) + d * (r_old - inset)
        out[i] = new_pts[i] * (1 - w) + tgt * w
    return out, wts, keep, (zc, cs, top)


def ray_hits(O, Dir, V):
    """distance along each ray (rows of O, Dir) to the nearest triangle of V (t, 3, 3) ahead of it; inf = miss"""
    e1, e2 = V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]
    out = np.full(len(O), np.inf)
    for i, (o, d) in enumerate(zip(O, Dir)):
        h = np.cross(d, e2); a = (e1 * h).sum(1)
        ok = np.abs(a) > 1e-12
        f = np.where(ok, 1 / np.where(ok, a, 1), 0)
        s = o - V[:, 0]; u = f * (s * h).sum(1)
        q = np.cross(s, e1); v = f * (q @ d); tt = f * (e2 * q).sum(1)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1e-6)
        if hit.any():
            out[i] = tt[hit].min()
    return out


def head_positions(tm, hd, cats, parts, k, heads_fit):
    """({donor vertex: position}, {donor vertex: neck weight}, kept old neck triangles, donor triangles to draw) of
    head variant k on target mesh tm: nose/width fit, then the join onto tm's own neck (Heads group k)"""
    hg = groups(tm, "Heads")
    P0 = tm.positions().astype(np.float64)
    tnose, tw = nose_width(tm, hg[0].tris)
    dh = groups(hd.m, cats[0])
    jv = join_verts(hd.m, dh[k % len(dh)].tris)
    dnose, dw = nose_width(hd.m, [tr for tr in dh[k % len(dh)].tris if tr[0] in jv])     # the face's own width
    s = tw / dw * heads_fit.get("scale", 1.0)
    off = np.array(heads_fit.get("offset", (0, 0, 0)), np.float64)
    need = sorted({i for tr in parts[k] for i in tr})
    fitted = (hd.m.positions()[need].astype(np.float64) - dnose) * s + tnose + off
    pos, wts, keep, (zc, cs, top) = neck_join(P0, hg[k].tris, fitted)
    face = join_verts(hd.m, dh[k % len(dh)].tris)
    extra = np.array([i not in face for i in need])         # eyes, moustache, beard: never part of the neck join
    pos[extra], wts[extra] = fitted[extra], 0
    # nothing of the new head may show through the legion's helmet (moustache tips under the cheek guards): along a
    # level ray from the head axis, vertices past the helmet surface are pulled just inside it
    hel = [tr for g in tm.groups if g.cat in ("Helmet", "Helmets") and len(g.tris) > 1 for tr in g.tris]
    if hel:
        HV = P0[np.array(hel)]
        for i, p in enumerate(pos):
            d = np.array([p[0], 0, p[2] - zc]); r = np.linalg.norm(d)
            if r < 1e-4:
                continue
            h = ray_hits(np.array([[0, p[1], zc]]), (d / r)[None], HV)[0]
            if h < r + 0.001:
                pos[i] = np.array([0, p[1], zc]) + d / r * (h - 0.003)
    pos, wts = dict(zip(need, pos)), dict(zip(need, wts))
    # new neck triangles wholly under the old neck are hidden by it, but long flat ones (low-poly heads) cut through
    # the old neck's inward curve and show as streaks: left out
    draw = [tr for tr in parts[k] if not all(wts[i] >= 1 for i in tr)]
    return pos, wts, keep, draw


BACK_ROLES = ("halberd", "archer", "xbow", "gun")
SHIELD_GAP = {"body": 0.012, "arms": 0.005}        # metres left at the tightest spot


def depth(P0, tris, far, cell=0.01):
    """raster of the triangles seen along z, 1 cm cells: the largest z per cell (far) or the smallest; nan where empty"""
    lo, G = np.array([-1.5, -2.0]), np.full((400, 300), -np.inf)
    s = 1 if far else -1
    for t in tris:
        a, b, c = P0[list(t)]
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue
        q = np.stack([a, b, c])[:, :2]
        i, j = np.floor((q.min(0) - lo) / cell).astype(int), np.ceil((q.max(0) - lo) / cell).astype(int)
        X, Y = np.meshgrid(np.arange(i[0], j[0] + 1), np.arange(i[1], j[1] + 1))
        x, y = (X + .5) * cell + lo[0], (Y + .5) * cell + lo[1]
        u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
        v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
        ok = (u >= 0) & (v >= 0) & (u + v <= 1)
        np.maximum.at(G, (Y[ok], X[ok]), s * (u * a[2] + v * b[2] + (1 - u - v) * c[2])[ok])
    return np.where(np.isfinite(G), s * G, np.nan)


def seat_shield(m):
    """the shield on the back was set 1.5 cm behind the backmost vertex, measured on its rim, so it stood 4-11 cm clear at
    the tightest spot (user 2026-12-23: closer): move it straight in. Returns the distance"""
    P0, B = m.positions().astype(np.float64), m.bone_idx()
    is_shield = lambda g: g.cat.lower() == "shield"
    sh = [t for g in m.groups if is_shield(g) and len(g.tris) > 1 for t in g.tris] or \
         [t for c in comps(wgroup(m, "primaryactive0").tris) if main_bone(m, c) == 5 for t in c]
    rest = [t for g in m.groups if len(g.tris) > 1 and not is_shield(g) and "active" not in g.cat for t in g.tris]
    vs = sorted({i for t in sh for i in t})
    others = {i for g in m.groups for t in g.tris if len(g.tris) > 1 for i in t} - set(vs)
    assert len(sh) == 148 and set(B[vs, 2]) == {5}, len(sh)
    assert not {i for t in set(map(tuple, rest)) for i in t} & set(vs) and len(others) > 0
    inner, dz = depth(P0, sh, True), []
    for part, arm in (("body", False), ("arms", True)):
        gap = depth(P0, [t for t in rest if any(B[i, 2] in ARM_CHAIN for i in t) == arm], False) - inner
        dz.append(np.nanmin(gap) - SHIELD_GAP[part])
    dz = min(dz)
    assert 0 < dz < 0.12, dz
    for i in vs:
        write_vertex(m, i, 2, (P0[i] + [0, 0, dz]).astype("<f4").tobytes())
    m.rest = bytes(m.rest)
    return dz


def build_model(E, look, role, colour, line, D, place, heads_fit):
    src = Mesh(P(f"{SRC}/legion_{look}_{role}_lod0.mesh"))
    tm = Mesh(P(f"{SRC}/legion_{look}_{role}_lod0.mesh"))
    P0 = tm.positions().astype(np.float64)
    # heads
    hd = D[line["head"][0]]
    parts = head_parts(hd, line["head"][1])
    hg = groups(tm, "Heads")
    assert 1 <= len(hg) <= 6, (look, role, len(hg))
    for k, g in enumerate(hg):
        moved, _, keep, draw = head_positions(tm, hd, line["head"][1], parts, k, heads_fit)
        g.tris = keep + add_piece(tm, hd, draw, place, None, pos_of=moved)
    # sword
    if "sword" in line and role in SWORD:
        sd = D[line["sword"][0]]
        st = hand_tris(sd, line["sword"][1])
        gname, bones = SWORD[role]
        g = wgroup(tm, gname)
        keep = [t for c in comps(g.tris) if main_bone(tm, c) not in bones for t in c]
        tb = main_bone(tm, [t for t in g.tris if t not in set(keep)])     # the old sword's bone: the new one rides it
        delta = target_hand(tm).astype(np.float64) - rhand_centroid(sd.m).astype(np.float64)
        g.tris = keep + add_piece(tm, sd, st, place, lambda p: p + delta, bone=tb)
    # arquebus
    if "gun" in line and role in GUN:
        gd = D[line["gun"][0]]
        gt = hand_tris(gd, line["gun"][1])
        held_n, slung_n = GUN[role]
        hgp, sgp = wgroup(tm, held_n), wgroup(tm, slung_n)
        held = [c for c in comps(hgp.tris) if main_bone(tm, c) in HAND]
        slung = [c for c in comps(sgp.tris) if main_bone(tm, c) == 5 and len(c) in {len(h) for h in held}]
        # the slung copy = the held pieces in the same order (piece sizes match one to one)
        hs = [t for c in held for t in c]
        ss = [t for c in slung[:len(held)] for t in c]
        assert len(hs) == len(ss), (role, len(hs), len(ss))
        A = np.array([P0[i] for t in hs for i in t]); B = np.array([P0[i] for t in ss for i in t])
        R, tr = kabsch(A, B)
        assert np.abs((A @ R.T + tr) - B).max() < 0.01, "slung gun is not a rigid copy of the held gun"
        delta = target_hand(tm).astype(np.float64) - rhand_centroid(gd.m).astype(np.float64)
        hkeep = [t for c in comps(hgp.tris) if main_bone(tm, c) not in HAND for t in c]
        tb = main_bone(tm, hs)                                              # the old held gun's bone
        hgp.tris = hkeep + add_piece(tm, gd, gt, place, lambda p: p + delta, bone=tb)
        slung_set = {t for t in ss}
        skeep = [t for t in sgp.tris if t not in slung_set]
        sgp.tris = skeep + add_piece(tm, gd, gt, place, lambda p: (p + delta) @ R.T + tr, bone=5, rot=R)
    if role in BACK_ROLES:
        dz = seat_shield(tm)
        if colour == "blue":
            print(f"{look} {role}: back shield {dz * 100:.1f} cm closer")
    return tm


def removed_for(m, role, line):
    out = plan_removed(m, role) if "sword" in line else set()
    if "gun" in line and role in GUN:
        held_n, slung_n = GUN[role]
        hgp, sgp = wgroup(m, held_n), wgroup(m, slung_n)
        held = [c for c in comps(hgp.tris) if main_bone(m, c) in HAND]
        out |= {(id(m), t) for c in held for t in c}
        out |= {(id(m), t) for c in comps(sgp.tris) if main_bone(m, c) == 5 for t in c}
    return out


HEAD_FIT = {}            # colour -> {"scale": x, "offset": (dx, dy, dz)} on top of the nose/width fit


def build(only=None):
    E = entries()
    names = [(l, r, c) for l in LOOKS for r in ROLES for c in COLOURS]
    if only:
        names = [n for n in names if f"leg_{n[0]}_{n[1]}_{n[2]}" in only]
    out = {}
    for colour in sorted({c for _, _, c in names}):
        line = LINES[colour]
        D = {}
        for key in ("head", "sword", "gun"):
            if key in line and line[key][0] not in D:
                D[line[key][0]] = Donor(E, line[key][0])
        if line.get("face_only"):
            face_only(D[line["head"][0]], line["head"][1][0])
        # pieces packed for the colour
        dt = [(D[line["head"][0]], [t for p in head_parts(D[line["head"][0]], line["head"][1]) for t in p])]
        if "sword" in line:
            dt.append((D[line["sword"][0]], hand_tris(D[line["sword"][0]], line["sword"][1])))
        if "gun" in line:
            dt.append((D[line["gun"][0]], hand_tris(D[line["gun"][0]], line["gun"][1])))
        hd = D[line["head"][0]]
        head_keys = {(hd.name, v) for p in head_parts(hd, line["head"][1]) for tr in p for v in tr}
        for suf, looks in SHEETS.items():
            if not any(c == colour and l in looks for l, _, c in names):
                continue
            meshes, removed = [], set()
            for l in looks:
                for r in ROLES:
                    m = Mesh(P(f"{SRC}/legion_{l}_{r}_lod0.mesh"))
                    meshes.append(m); removed |= removed_for(m, r, line)
            att_e = merc(orig_entry(f"leg_{looks[0]}_inf_{colour}"), "att")
            ad, an, ah, nh, place, pastes = pack(colour, meshes, removed, dt, att_e, head_keys)
            tone = arm_skin(colour, looks[0])
            built = [l for l in looks if any(c == colour and x == l for x, _, c in names)]
            ad = neck_match(ad, hd, line["head"][1], place, tone, HEAD_FIT.get(colour, {}), built)
            bodies = {rel: (img, texio.load(P(rel))[1], f"{DEST}/{os.path.basename(rel)[:-8]}_faces.texture")
                      for rel, img in recolour_body(colour, built, tone).items()}
            rel_d = f"{DEST}/legion_att_{colour}_faces{suf}.texture"
            rel_n = f"{DEST}/legion_att_{colour}_faces{suf}_norm.texture"
            o = out[(colour, suf)] = {"att": (ad, an, ah, nh, rel_d, rel_n), "models": {}, "bodies": bodies}
            for l, r, c in names:
                if c == colour and l in looks:
                    tm = build_model(E, l, r, c, line, D, place, HEAD_FIT.get(colour, {}))
                    o["models"][f"leg_{l}_{r}_{c}"] = (tm, f"{DEST}/legion_{l}_{r}_{c}_lod0.mesh")
    return E, out


def write_files(out):
    for colour, o in out.items():
        ad, an, ah, nh, rel_d, rel_n = o["att"]
        os.makedirs(os.path.dirname(P(rel_d)), exist_ok=True)
        save_tc(P(rel_d), ad, ah); save_tc(P(rel_n), an, nh)
        for img, hdr, rel in o["bodies"].values():
            save_tc(P(rel), img, hdr)
        for name, (tm, rel) in o["models"].items():
            tm.save(P(rel))
            assert Mesh(P(rel)).tobytes() == open(P(rel), "rb").read()


def preview(out, d):
    import subprocess
    os.makedirs(d, exist_ok=True)
    E = entries()
    for colour, o in out.items():
        for name, (tm, rel) in o["models"].items():
            body = merc(E[name], "tex")[1]
            for w in ("primary", "secondary"):
                subprocess.run([sys.executable, os.path.join(HERE, "unit_models", "texpreview.py"), P(rel), P(body),
                                P(o["att"][4]), os.path.join(d, f"{name}_{w}.png"), w], check=True)


def apply(out):
    st = rd(MDB)
    count, _, Es = parse(st)
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    os.makedirs(BACKUP, exist_ok=True)
    bk = os.path.join(BACKUP, "battle_models.modeldb")
    if not os.path.exists(bk):
        shutil.copy2(MDB, bk)
    new = {}
    for colour, o in out.items():
        rel_d, rel_n = o["att"][4], o["att"][5]
        for name, (tm, rel) in o["models"].items():
            e = next(x for x in Es if x["name"] == name)
            if name not in state:
                state[name] = {k: v for k, v in e.items() if k != "span"}
            ne = {k: v for k, v in e.items() if k != "span"}
            ne["lods"] = [(rel, d) for _, d in e["lods"]]
            ne["att"] = [(f, rel_d, rel_n, z) for f, _, _, z in e["att"]]
            bm = {rel: b[2] for rel, b in o["bodies"].items()}
            orig_tex = [tuple(x) for x in state[name]["tex"]]
            ne["tex"] = [(f, bm.get(b, b), n, s) for f, b, n, s in orig_tex]
            assert all(x[1] != y[1] for x, y in zip(ne["tex"], orig_tex)), (name, "body sheet not recoloured")
            new[name] = ne
    for e in sorted([x for x in Es if x["name"] in new], key=lambda x: -x["span"][0]):
        s, t = e["span"]
        st = st[:s] + emit(new[e["name"]]).rstrip(" \r\n") + st[t:]
    c2, _, E2 = parse(st)
    assert c2 == count and len(E2) == len(Es)
    open(MDB, "w", encoding="latin-1", newline="").write(st)
    json.dump(state, open(STATE, "w"), indent=1)
    print("replaced", len(new), "entries")


def remove():
    state = json.load(open(STATE))
    st = rd(MDB)
    count, _, Es = parse(st)
    for e in sorted([x for x in Es if x["name"] in state], key=lambda x: -x["span"][0]):
        s, t = e["span"]
        old = state[e["name"]]
        old["lods"] = [tuple(x) for x in old["lods"]]; old["tex"] = [tuple(x) for x in old["tex"]]
        old["att"] = [tuple(x) for x in old["att"]]
        st = st[:s] + emit(old).rstrip(" \r\n") + st[t:]
    c2, _, E2 = parse(st)
    assert c2 == count and len(E2) == len(Es)
    open(MDB, "w", encoding="latin-1", newline="").write(st)
    os.remove(STATE)
    print("restored", len(state), "entries")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--remove" in a:
        remove(); sys.exit()
    only = None
    if "--only" in a:
        only = set(x for x in a[a.index("--only") + 1:] if not x.startswith("--"))
    E, out = build(only)
    write_files(out)
    if "--preview" in a:
        preview(out, a[a.index("--preview") + 1])
    if "--apply" in a:
        apply(out)
