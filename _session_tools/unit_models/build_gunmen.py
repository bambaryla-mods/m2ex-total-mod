"""Generic "sword-and-shield infantry -> gunman with sword sidearm" builder (the Gondor Arquebusier recipe).
usage: python build_gunmen.py <mod>/data <out_dir> [name ...] [options]    (no names = every buildable target)
       python build_gunmen.py <mod>/data --list [--recipes FILE]          (what can be built, and why not)
       python build_gunmen.py <mod>/data --groups <data-relative .mesh>   (a model's groups: category, name, sheet)
options:
  --recipes FILE   JSON {"guns": {...}, "targets": {...}} merged over the built-in GUNS / TARGETS below
                   (a target is [source modeldb entry, faction, gun] or [entry, faction, gun, {opts}])
  --db FILE        an extra battle_models.modeldb to look names up in when the live one lacks them (repeatable),
                   e.g. a backup made before a model cleanup; the mesh and texture files must still exist
  --no-builtin     drop the built-in SS6.3 targets (the built-in guns stay available)
  --prefix PATH    where the written files will live under data/ (default unit_models/_Units/ss63_custom/);
                   the manifest's paths use it
A gun donor needs its mesh and group; body/att sheets and the mount come from the recipe when given, else from
the donor's modeldb entry. Only the sheets the gun's triangles actually sample are read.

Per target:
  * gun vertices are copied from the gun source mesh (whole gun group, incl. its hip-bound bits),
    hand/weapon-bound ones shifted by (target rhand centroid - source rhand centroid)
  * gun texture islands are read from the source sheet the UV rule says (u<0.5 body @2u, u>=0.5 att @2u-1)
    and packed 1:1 into texels NO original target triangle uses: copy of the target attachment sheet first,
    then a copy of the target body sheet. New UVs follow the rule. Original target UVs are never touched.
  * every primaryactive* group -> the gun; every shield group -> secondaryactive0 holding a sword variant;
    shieldbelts hidden. Group count unchanged.
Writes <out>/<model>_lod0.mesh, changed sheets as <model>_{att,body}_{diff,norm}.texture and <out>/manifest.json
(what install_gunmen.py needs for the modeldb entries)."""
import sys, os, re, json
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh
from modeldb import parse
import texio

GUNS = {
    # Ostland handgunner musket (the Gondor Arquebusiers gun)
    "musket": dict(model="Handgunners_mid", mesh="unit_models/_Units/warhammer/empire/model/Handgunners/Handgunners_lod0.mesh",
                   group="svet_prost_1",
                   body="unit_models/_Units/warhammer/empire/model/PROVINCES/textures/Light_ostland_infantry.texture",
                   att="unit_models/_Units/warhammer/empire/model/PROVINCES/attachmentsets/Att_ostland_infantry_diff.texture",
                   mount=dict(type="None", pskel="MTW2_Musket", sskel="MTW2_Non_Shield",
                              pri=["MTW2_Musket_Primary"], sec=["MTW2_Sword_Primary"])),
    # the short Polish bandolet. Its first donor (Pospolite Ruszenie's wybraniecka model) went in the 2026-12-05 model
    # cleanup; dale_bandolet, which this script built from it, carries the same gun (hip parts already dropped) and is
    # still in use, so it is the donor now (2026-12-11).
    "bandolet": dict(model="dale_bandolet", mesh="unit_models/_Units/ss63_custom/dale_bandolet_lod0.mesh", group="gun_1",
                     body="unit_models/_Units/EN_Lmail_Hmail/textures/swordsmen_dale.texture",
                     body_norm="unit_models/_Units/EN_Lmail_Hmail/textures/swordsmen_normal.texture",
                     att="unit_models/_Units/ss63_custom/dale_bandolet_att_diff.texture",
                     mount=dict(type="None", pskel="MTW2_Fast_Arquebus", sskel="MTW2_Non_Shield_Fast",
                                pri=["MTW2_Arquebus_Primary"], sec=["MTW2_Sword_Primary"])),
    # bandolet + a sword as sidearm, for targets without one (e.g. spearmen). Was wybraniecka's sabre with its
    # scabbard; now dale_bandolet's sword (2026-12-11, same reason as above).
    "bandolet_sabre": dict(model="dale_bandolet", mesh="unit_models/_Units/ss63_custom/dale_bandolet_lod0.mesh", group="gun_1",
                           sec_group="sword_secondary_1",
                           body="unit_models/_Units/EN_Lmail_Hmail/textures/swordsmen_dale.texture",
                           body_norm="unit_models/_Units/EN_Lmail_Hmail/textures/swordsmen_normal.texture",
                           att="unit_models/_Units/ss63_custom/dale_bandolet_att_diff.texture",
                           mount=dict(type="None", pskel="MTW2_Fast_Arquebus", sskel="MTW2_Non_Shield_Fast",
                                      pri=["MTW2_Arquebus_Primary"], sec=["MTW2_Sword_Primary"])),
    # Greystokes Riflemen: rifle in hand (primary) + the same rifle with bayonet used as a pike (secondary).
    # Textures and mount are taken from the source modeldb entry when body/att/mount are not given.
    "rifle": dict(model="Privateer_infantry", mesh="unit_models/_Units/RN_Light_Lmail/Privateer_Inf_lod0.mesh",
                  group="musket01", sec_group="musket02"),
    # Svartalf/Commonwealth Thunderers: primary = handgun in hand + axe on hip, secondary = axe in hand + gun on back
    "thunderer": dict(model="thunderers", mesh="unit_models/_units/dwarf/thunder/thunder_lod0.mesh",
                      group="Dwarf_handgun_1", sec_group="Light_Axe_1"),
}

TARGETS = {  # new model name: (source modeldb entry, faction whose textures to use, gun)
    "arnor_infantry_arquebus":  ("arnor_infantry", "arnor", "musket"),
    "dol_amroth_arquebus":      ("dol_amroth_men", "gondor", "musket"),
    "rohan_bandolet":           ("rohan_swordsmen", "rohan", "bandolet", {"gun_hip": False}),
    "dale_bandolet":            ("swordsmen", "dale", "bandolet", {"gun_hip": False}),
    "eriador_bandolet":         ("merchant_militia", "eriador", "bandolet", {"gun_hip": False}),
    # batch 3 (2026-11-09)
    "mordor_uruks_arquebus":    ("mordor_uruks", "uruks", "musket"),           # tint tried, user preferred original
    "uruk_hai_rifle":           ("Heavy_uruk_sword", "yrch", "rifle", {"cats": {"Sword": "pri", "Shield": "shield"}, "tint": "dark"}),
    "goblin_bandolet":          ("goblin_orcs", "goblins", "bandolet", {"tint": "dark"}),
    "rhudaur_bandolet":         ("Rhudaur_sWords", "ondonti", "bandolet", {"tint": "dark"}),      # Ondonti Sword Host, men
    "heavy_orcs_bandolet":      ("heavy_orcs", "ondonti", "bandolet", {"tint": "dark"}),          # Ondonti Sword Host, orcs
    "erynnor_rifle":            ("galadhrim_heavy_spearmen", "silvan", "rifle", {"tint": "gold"}),
    "eldar_rifle":              ("elf_spear", "eldar", "rifle", {"tint": "gold"}),
    "lorien_bandolet":          ("lorien_spear", "galadhrim", "bandolet_sabre", {"tint": "gold"}),
    "thorn_rifle":              ("dorwin_maa217", "thorns", "rifle"),
    "angmarim_arquebus":        ("angmar_infantry", "dominion", "musket", {"tint": "dark"}),
    "adunaim_rifle":            ("castamir", "adunaim", "rifle", {"hide": ["shield_belts"]}),   # Adunaim Armsmen
    # Romanus rework (2026-11-14), DBM Roman models (imported as dbm_* entries): pilum/bow -> arquebus, own gladius kept
    "rom_ferrata_arquebus":     ("dbm_legionary_ferrata6", "commonwealth", "musket"),                 # Arquebus Maniple tier 1
    "rom_aux_archer_arquebus":  ("dbm_roman_auxiliary_archer", "commonwealth", "musket", {"hide": ["quiver"]}),  # Handgun Auxilia
    "rom_sagittarius_arquebus": ("dbm_roman_sagittarius", "commonwealth", "musket", {"hide": ["quiver"]}),       # Handgun Auxilia ug
    # Support Handgunners (2026-11-15): MEDM English crossbowmen (imported as medm_* by britonus_handgunners.py),
    # crossbow -> musket, own dagger/sword kept; pavises, kite shields, bolt quivers and slung crossbows hidden
    "bh_militia_gun":           ("medm_crossbow_militia", "commonwealth", "musket"),
    "bh_militia_ug1_gun":       ("medm_crossbow_militia_ug1", "commonwealth", "musket"),
    "bh_sergeant_gun":          ("medm_koj_sergeant_crossbowmen", "commonwealth", "musket"),
    "bh_sergeant2_gun":         ("medm_koj_sergeant_crossbowmen2", "commonwealth", "musket"),
    "bh_pavise_gun":            ("medm_pavise_crossbowmen", "commonwealth", "musket"),
    "bh_pavise_ug1_gun":        ("medm_pavise_crossbowmen_ug1", "commonwealth", "musket"),
    "bh_armoured_gun":          ("medm_koj_armoured_sergeants_crossbowmen", "commonwealth", "musket",
                                 {"hide": ["cb quiver_41", "shieldpassive0"], "sec_drop_bones": [5]}),
    "bh_armoured2_gun":         ("medm_koj_armoured_sergeants_crossbowme2", "commonwealth", "musket",
                                 {"hide": ["cb quiver_41", "shieldpassive0"], "sec_drop_bones": [5]}),
    # removed after testing - user: "look ridiculous" (LOTR dwarf body on the bigger Warhammer dwarf skeleton):
    # "iron_thunderer":         ("dwarven_crossbowmen", "gondor", "thunderer", {"hide": ["cb quiver_41"]}),
    # replaced after testing at the user's request: uruk_hai_arquebus -> uruk_hai_rifle, thorn_arquebus -> thorn_rifle,
    # lorien_rifle -> lorien_bandolet
}
# opts: gun_hip=False drops the gun group's pelvis-bound triangles (the first bandolet donor carried a scabbard there;
#       guns with drop_hip=True default to that). cats: non-standard category -> role ("pri", "sec", "shield").
#       hide: group names or categories to hide (one degenerate triangle, category renamed).
#       extra_into: target group that receives the gun's G['extra'] donor groups (quiver etc.), appended triangles.

WEAPON_CATS = ("primaryactive", "secondaryactive", "shield", "ramrod")


def tint(img, mode):
    """recolour a pasted weapon island (diffuse only, alpha kept): "dark" = blackened orc iron and wood,
    "gold" = lighter, warm elven gilding. None = unchanged."""
    if not mode:
        return img
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    rgb = a[..., :3] / 255.0
    lum = (rgb @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    if mode == "dark":
        out = (0.45 * rgb + 0.55 * lum) * 0.55            # desaturate and darken
    elif mode == "gold":
        gold = np.array([1.0, 0.80, 0.42], np.float32)
        out = 0.45 * rgb + 0.55 * np.clip(lum * 1.35, 0, 1) * gold   # warm, brighter
        out = np.clip(out * 1.1, 0, 1)
    else:
        raise ValueError(mode)
    a[..., :3] = np.clip(out, 0, 1) * 255
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def norm_path(data, p):
    return os.path.join(data, *p.split("/"))


def normal_of(diff_path):
    for a, b in (("_diff.texture", "_norm.texture"), (".texture", "_normal.texture"), (".texture", "_norm.texture")):
        if diff_path.endswith(a):
            c = diff_path[: -len(a)] + b
            if os.path.exists(c):
                return c
    raise FileNotFoundError("normal map for " + diff_path)


def rhand_centroid(m):
    """right-hand-bound vertices of the Hands group(s); else of any non-weapon group"""
    B, P = m.bone_idx(), m.positions()
    hands = {i for g in m.groups if g.cat.lower().startswith("hand") for t in g.tris for i in t}
    h = [i for i in hands if B[i, 2] == 12]
    if len(h) > 20:
        return P[h].mean(0)
    skip = {i for g in m.groups if g.cat.lower().startswith(WEAPON_CATS) for t in g.tris for i in t}
    h = [i for i in range(m.N) if B[i, 2] == 12 and i not in skip]
    assert len(h) > 20, "no right-hand vertices"
    return P[h].mean(0)


def lhand_centroid(m):
    """the left-hand twin of rhand_centroid: left-hand-bound vertices that belong to no weapon"""
    B, P = m.bone_idx(), m.positions()
    skip = {i for g in m.groups if g.cat.lower().startswith(WEAPON_CATS) for t in g.tris for i in t}
    h = [i for i in range(m.N) if B[i, 2] == 16 and i not in skip]
    assert len(h) > 20, "no left-hand vertices"
    return P[h].mean(0)


def bone_names(m):
    """the mesh's own bone list: vertex bone numbers are positions in it (a bow body has bowoffset, bowstring and sling
    at 20-22, where the others have weapon01 ...)"""
    return [n.decode() for n in re.findall(rb"bone_[A-Za-z0-9_]+", m.rest[m.arr_offs[-1] + 4 + m.strides[-1] * m.N:])]


# a target without these bones holds the piece in the hand: the bow in the left, the nocked arrow in the right
# (rigid_bows.py's cure; the string does not draw)
HELD_IN = {"bone_bowoffset": "bone_lhand", "bone_bowstring": "bone_lhand", "bone_sling": "bone_rhand"}


def bone_map(sm, tm):
    """source bone number -> (target bone number, True when the bone was missing and a hand stands in for it)"""
    S, T = bone_names(sm), bone_names(tm); out = {}
    for i, n in enumerate(S):
        if n in T:
            out[i] = (T.index(n), False)
        elif HELD_IN.get(n) in T:
            out[i] = (T.index(HELD_IN[n]), True)
    return out


def coverage(m, UV, half, W, H):
    """texels of one sheet (half 0 = body, 1 = att) that original triangles sample, dilated 6 px"""
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for g in m.groups:
        for t in g.tris:
            uv = UV[list(t)]
            if half == 1 and (uv[:, 0] >= 0.5).all():
                d.polygon([((2 * u - 1) * W, v * H) for u, v in uv], fill=255, outline=255)
            elif half == 0 and (uv[:, 0] < 0.5).all():
                d.polygon([(2 * u * W, v * H) for u, v in uv], fill=255, outline=255)
    cov = np.array(im) > 0; grow = cov.copy()
    for dy in range(-6, 7, 2):
        for dx in range(-6, 7, 2):
            grow |= np.roll(np.roll(cov, dy, 0), dx, 1)
    return ~grow


def islands(rects):
    """merge [x0,y0,x1,y1,{verts}] rectangles that touch (2 px) until stable"""
    isl = [list(r) for r in rects]; merged = True
    while merged:
        merged = False; out = []
        while isl:
            r = isl.pop(); i = 0
            while i < len(isl):
                q = isl[i]
                if not (q[0] > r[2] + 2 or q[2] < r[0] - 2 or q[1] > r[3] + 2 or q[3] < r[1] - 2):
                    r = [min(r[0], q[0]), min(r[1], q[1]), max(r[2], q[2]), max(r[3], q[3]), r[4] | q[4]]
                    isl.pop(i); merged = True
                else:
                    i += 1
            out.append(r)
        isl = out
    return isl


def paste_norm(src, sbox, src_ref, dst, dpos, dst_ref, s=1.0):
    """paste the normal-map region matching diffuse box sbox (src_ref size) at diffuse pos dpos (dst_ref size),
    scaled by s like the diffuse island"""
    fx, fy = src.size[0] / src_ref[0], src.size[1] / src_ref[1]
    gx, gy = dst.size[0] / dst_ref[0], dst.size[1] / dst_ref[1]
    crop = src.crop((round(sbox[0] * fx), round(sbox[1] * fy), round(sbox[2] * fx), round(sbox[3] * fy)))
    w, h = round((sbox[2] - sbox[0]) * s * gx), round((sbox[3] - sbox[1]) * s * gy)
    # per channel: Pillow's RGBA resize premultiplies, and relief maps keep alpha 0 -> black normals (2026-12-23)
    crop = Image.merge(crop.mode, [c.resize((max(1, w), max(1, h))) for c in crop.split()])
    dst.paste(crop, (round(dpos[0] * gx), round(dpos[1] * gy)))


def _axis(m, tris):
    P = m.positions().astype(np.float64)
    vs = sorted({i for t in tris for i in t})
    c = P[vs].mean(0)
    return c, np.linalg.svd(P[vs] - c, full_matrices=False)[2][0]


def grip_shift(tm, sm, gun_tris, cap=0.08):
    """opts 'grip' (knightly orders 2026-11-29, user: "red cross sergeant spearmen need the spear a bit back"): the hand
    centroids line up, but a fist holds its weapon off-centre and each body's fist differs (the Red Cross mounted
    knights' lance sits 5 cm from where an infantry spear passes its own hand). Shift the new weapon, across its axis
    only, so its shaft passes the target's hand where the target's own weapon did. Zero when the target has no primary
    weapon parallel to the new one (|cos| < 0.9) or the shift would exceed `cap`."""
    own = [g for g in tm.groups if g.cat.lower().startswith("primaryactive") and len(g.tris) > 1]
    if not own:
        return np.zeros(3, '<f4')
    tc, td = _axis(tm, own[0].tris)
    sc, sd = _axis(sm, gun_tris)
    if abs(td @ sd) < 0.9:
        return np.zeros(3, '<f4')
    # each weapon's own line, nearest point to its own hand (a tilted axis projected against the other weapon's axis
    # mixes in the centroid's 1 m along the shaft - the first cut moved the Red Cross spear only half way)
    near = lambda c, d, h: (c - h) - ((c - h) @ d) * d
    shift = near(tc, td, rhand_centroid(tm)) - near(sc, sd, rhand_centroid(sm))
    shift = shift - (shift @ sd) * sd                    # across the new weapon only
    return (shift if np.linalg.norm(shift) <= cap else np.zeros(3)).astype('<f4')


class BuildError(Exception):
    """a recipe that cannot be built as things stand (missing model entry, file or group): the message says why"""


def load_db(data, extra=()):
    """modeldb names -> entry: the live battle_models.modeldb first, then each extra file for names it lacks"""
    E = {}
    for path in [norm_path(data, "unit_models/battle_models.modeldb")] + list(extra):
        t = open(path, encoding="latin-1", newline="").read()
        for e in parse(t)[2]:
            E.setdefault(e['name'], e)
    return E


def target_sheets(te, fac):
    """(body diffuse, body normal, sprite), (att diffuse, att normal) of a source entry for one faction; the entry's
    first faction when it has no lines for `fac`"""
    texd = {f: (a, b, s) for f, a, b, s in te['tex']}; attd = {f: (a, b) for f, a, b, _ in te['att']}
    return texd.get(fac) or next(iter(texd.values())), attd.get(fac) or next(iter(attd.values()))


def check(data, E, name):
    """why `name` cannot be built, or None. Cheap: names and files only, no mesh is read."""
    if name not in TARGETS:
        return f"no target named {name!r} (see --list)"
    src_entry, fac, gun_key, *rest = TARGETS[name]
    if gun_key not in GUNS:
        return f"unknown gun {gun_key!r}"
    G = GUNS[gun_key]
    if src_entry not in E:
        return f"source model {src_entry!r} is not in the modeldb"
    if not os.path.exists(norm_path(data, E[src_entry]['lods'][0][0])):
        return f"source mesh missing: {E[src_entry]['lods'][0][0]}"
    for p in [*target_sheets(E[src_entry], fac)[0][:2], *target_sheets(E[src_entry], fac)[1]]:
        if not os.path.exists(norm_path(data, p)):
            return f"source texture missing: {p}"
    if not os.path.exists(norm_path(data, G['mesh'])):
        return f"gun donor mesh missing: {G['mesh']}"
    if not (G.get('body') and G.get('att') and G.get('mount')) and G.get('model') not in E:
        return f"gun donor {G.get('model')!r} is not in the modeldb (give body, att and mount in the recipe instead)"
    return None


def build(data, out, name, E=None, prefix="unit_models/_Units/ss63_custom/"):
    E = E if E is not None else load_db(data)
    why = check(data, E, name)
    if why:
        raise BuildError(f"{name}: {why}")
    src_entry, fac, gun_key, *rest = TARGETS[name]
    opts = rest[0] if rest else {}
    G = GUNS[gun_key]
    te = E[src_entry]
    tex, att = target_sheets(te, fac)
    ge = E.get(G.get('model'))                                    # only needed for what the recipe leaves out
    mount = G.get('mount') or {k: (list(v) if isinstance(v, list) else v) for k, v in ge['mounts'][0].items()}

    tm = Mesh(norm_path(data, te['lods'][0][0])); sm = Mesh(norm_path(data, G['mesh']))
    for key in ('group', 'sec_group'):
        if G.get(key) and not any(g.name == G[key] for g in sm.groups):
            raise BuildError(f"{name}: gun donor {G['mesh']} has no group {G[key]!r} "
                             f"(it has: {', '.join(g.name for g in sm.groups)})")
    assert sm.narr == 7 and tm.narr in (5, 7)                 # 5-array targets just drop tangent/binormal
    SB = sm.bone_idx(); SUV = np.frombuffer(sm.array(0), '<f4').reshape(-1, 2)
    TUV = np.frombuffer(tm.array(0), '<f4').reshape(-1, 2).copy()
    delta = (rhand_centroid(tm) - rhand_centroid(sm)).astype('<f4')
    # opts wscale (horde split 2026-12-11, skinks): the hand-held weapon is scaled about the source right hand first
    wscale = float(opts.get("wscale", 1.0)); src_hand = rhand_centroid(sm).astype('<f4')

    gun = [g for g in sm.groups if g.name == G['group']][0]
    if not opts.get("gun_hip", not G.get('drop_hip', False)):
        gun.tris = [tr for tr in gun.tris if not all(SB[i, 2] == 0 for i in tr)]
    sec_src = [g for g in sm.groups if g.name == G['sec_group']][0] if G.get('sec_group') else None
    if opts.get("grip"):
        delta = (delta + grip_shift(tm, sm, gun.tris)).astype('<f4')
    # opts extra_into (2026-12-07, Outremer archers): the donor's G['extra'] groups (e.g. a quiver) are appended to this
    # always-drawn target group (one variant only, e.g. 'hands2'), so every man carries them; no group is added
    extra_src = [g for g in sm.groups if g.name in G.get('extra', [])] if opts.get("extra_into") else []
    extra_src_tris = [tr for g in extra_src for tr in g.tris]
    moved = gun.tris + (sec_src.tris if sec_src else []) + extra_src_tris
    need = sorted({i for tr in moved for i in tr})

    # source sheets (diffuse + normal), indexed by half: 0 body, 1 att. Only the halves the moved triangles sample
    # are read (2026-12-11: the musket's art is all on its attachment sheet, and its body normal map is gone).
    halves = {int(SUV[tr[0], 0] >= 0.5) for tr in moved}
    S = {}
    for half, key in ((0, 'body'), (1, 'att')):
        if half not in halves:
            continue
        if G.get(key):
            d, n = norm_path(data, G[key]), None
        else:
            fb = (ge['tex'][0][1:3] if half == 0 else ge['att'][0][1:3])
            d, n = norm_path(data, fb[0]), norm_path(data, fb[1])
        if G.get(key + '_norm'):                  # explicit normal map (2026-11-23: shared sheets like LN_peasant_normal)
            n = norm_path(data, G[key + '_norm'])
        try:
            S[half] = (texio.load(d)[0], texio.load(n or normal_of(d))[0])
        except FileNotFoundError as e:
            raise BuildError(f"{name}: gun donor {key} sheet: {e}")
    # target sheets: copies we may write into
    T = {}
    for half, (dpath, npath) in ((0, tex[:2]), (1, att)):
        dimg, hdr = texio.load(norm_path(data, dpath)); nimg, nhdr = texio.load(norm_path(data, npath))
        T[half] = dict(diff=dimg, norm=nimg, hdr=hdr, nhdr=nhdr, src=(dpath, npath), used=False,
                       free=coverage(tm, TUV, half, *dimg.size))

    # islands per source half, in source diffuse pixels
    rects = {0: [], 1: []}
    for tr in moved:
        uv = SUV[list(tr)]
        half = int(uv[0, 0] >= 0.5)
        assert ((uv[:, 0] >= 0.5) == bool(half)).all(), "gun triangle straddles u=0.5"
        W, H = S[half][0].size
        x = (2 * uv[:, 0] - half) * W; y = uv[:, 1] * H
        rects[half].append([x.min(), y.min(), x.max(), y.max(), set(tr)])
    PAD = 3; place = {}
    todo = [(h, r) for h in (0, 1) for r in islands(rects[h])]
    for sh, r in sorted(todo, key=lambda hr: -(hr[1][3] - hr[1][1]) * (hr[1][2] - hr[1][0])):
        sdiff, snorm = S[sh]
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        spot = None
        for s in (1.0, 0.75, 0.6, 0.5):               # full size first; shrink the island only if nothing fits
            w, h = int(np.ceil((sx1 - sx0) * s)), int(np.ceil((sy1 - sy0) * s))
            for th in (1, 0):                          # attachment copy first, then body copy
                free = T[th]['free']; TW, TH = T[th]['diff'].size
                if w >= TW or h >= TH:
                    continue
                for y in range(0, TH - h, 4):
                    for x in range(TW - w - 1, -1, -4):
                        if free[y:y + h, x:x + w].all():
                            spot = (th, x, y); break
                    if spot:
                        break
                if spot:
                    break
            if spot:
                break
        assert spot, (name, "no room for gun island even at 50%", sx1 - sx0, sy1 - sy0)
        th, dx, dy = spot; tt = T[th]; tt['used'] = True
        tt['free'][dy:dy + h, dx:dx + w] = False
        piece = sdiff.crop((sx0, sy0, sx1, sy1))
        piece = tint(piece.resize((w, h), Image.LANCZOS) if s != 1.0 else piece, opts.get("tint"))
        tt['diff'].paste(piece, (dx, dy))
        paste_norm(snorm, (sx0, sy0, sx1, sy1), sdiff.size, tt['norm'], (dx, dy), tt['diff'].size, s)
        if s != 1.0:
            print(f"  {name}: island {sx1 - sx0}x{sy1 - sy0} packed at {int(s * 100)}%")
        for v in r[4]:
            place[v] = (sh, sx0, sy0, th, dx, dy, s)

    BM = bone_map(sm, tm); SW8 = np.frombuffer(sm.array(1), '<f4').reshape(-1, 2)
    # a bow: every left-hand part of it moves with the target's left hand
    bow = any(BM.get(int(b), (0, False)) == (16, True) for b in SB[need, 2])
    ldelta, lsrc = ((lhand_centroid(tm) - lhand_centroid(sm)).astype('<f4'), lhand_centroid(sm)) if bow else (None, None)
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        parts = sm.vertex_bytes(v)[:tm.narr]
        u, vv = np.frombuffer(parts[0], '<f4')
        sh, sx0, sy0, th, dx, dy, s = place[v]
        SW, SH = S[sh][0].size; TW, TH = T[th]['diff'].size
        px, py = (2 * u - sh) * SW, vv * SH
        nu = (th + (dx + (px - sx0) * s) / TW) / 2.0
        parts[0] = np.array([nu, (dy + (py - sy0) * s) / TH], '<f4').tobytes()
        main, second = int(SB[v, 2]), int(SB[v, 1]); two = SW8[v, 0] < 1 and second != 255
        for b in (main, second) if two else (main,):
            if b not in BM:
                raise BuildError(f"{name}: bone {bone_names(sm)[b]} of the gun donor is not in the target's bone list")
        held = BM[main][1] or (two and BM[second][1])
        main = BM[main][0]
        if held or main != SB[v, 2] or (two and BM[second][0] != second):
            ids = bytearray(parts[3]); ids[2] = main; ids[1] = 0 if held else BM[second][0] if two else second
            parts[3] = bytes(ids)
            if held:                                          # a stand-in hand holds the piece alone, rigid
                parts[1] = np.array([1, 0], '<f4').tobytes()
        if bow and main == 16:
            pos = np.frombuffer(parts[2], '<f4')
            parts[2] = ((pos - lsrc) * wscale + lsrc + ldelta).astype('<f4').tobytes()
        elif main in (12, 20) or SB[v, 1] == 12:
            pos = np.frombuffer(parts[2], '<f4')
            if wscale != 1.0:
                pos = (pos - src_hand) * wscale + src_hand
            parts[2] = (pos + delta).astype('<f4').tobytes()
        for i in range(tm.narr):
            arrays[i] += parts[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    gun_tris = [tuple(remap[i] for i in tr) for tr in gun.tris]
    sec_tris = [tuple(remap[i] for i in tr) for tr in sec_src.tris] if sec_src else None
    if extra_src_tris:
        into = [g for g in tm.groups if g.name == opts["extra_into"]]
        assert len(into) == 1, (name, "extra_into must name exactly one target group", opts["extra_into"])
        into[0].tris = into[0].tris + [tuple(remap[i] for i in tr) for tr in extra_src_tris]

    # roles of the target's groups
    cats, hide = opts.get("cats", {}), set(opts.get("hide", []))

    def role(g):
        c = g.cat.lower()
        if g.name in hide or g.cat in hide:
            return "hide"
        if g.cat in cats:
            return cats[g.cat]
        if c.startswith("primaryactive"):
            return "pri"
        if c.startswith("secondaryactive"):
            return "sec"
        if c == "shieldbelts":
            return "hide"
        if c.startswith("shield") and not c.startswith("shieldpassive"):
            return "shield"
        return None

    R = {}
    for g in tm.groups:
        R.setdefault(role(g), []).append(g)
    prim, secs, shields = R.get("pri", []), R.get("sec", []), R.get("shield", [])
    assert prim, (name, "no primary weapon group")

    def hide_group(g):
        g.cat = "no" + g.cat; v0 = g.tris[0][0]; g.tris = [(v0, v0, v0)]

    sidearm = None                               # (keep_shields path: did the build end with a sidearm?)
    if opts.get("keep_shields"):                 # spear-and-shield (2026-11-22): new primary only, shields stay
        slots, spare, sec_variants = [], [], None
        if opts.get("prim_to_sec"):              # lance cavalry (2026-11-22): the last N swords stay as the sidearm
            k = opts["prim_to_sec"]
            for i, g in enumerate(prim[-k:]):
                g.cat, g.name = "secondaryactive0", f"secondary_{i + 1}"
            secs, prim = prim[-k:], prim[:-k]
        elif opts.get("sidearm") and sec_tris is not None and not secs:
            # riders built on a foot body (knightly orders 2026-11-29, user: "can't we give them a sidearm?"): the
            # source's sword goes into half of the primary variants (each man draws one primary AND one secondary
            # variant), else into half of the shield variants (every man still draws one of the rest); no new groups
            pool = prim if len(prim) >= 2 else (shields if len(shields) >= 2 else [])
            k = len(pool) // 2
            hidden = [g for g in tm.groups if g.cat.lower().startswith("no") and g.cat[2:].lower().startswith("shield")]
            if not k and hidden:
                # (round 4: a body whose own slung shields were hidden for a held one - Hospitaller sergeants - has
                # no spare variant; the hidden shield groups come back as the sword variants, no group is added)
                pool, k = hidden, len(hidden)
            for i, g in enumerate(pool[len(pool) - k:]):
                g.cat, g.name = "secondaryactive0", f"secondary_{i + 1}"
                g.tris = sec_tris
            secs = pool[len(pool) - k:] if k else []
            if pool is prim:
                prim = prim[:len(prim) - k]
            elif pool is shields and k:
                shields = shields[:len(shields) - k]
        sidearm = bool(secs)
        secs = secs or [None]                    # (satisfies the check below; no group is touched)
    elif sec_tris is not None:                   # source brings its own secondary (bayonet rifle, axe + slung gun)
        slots, spare = (secs, shields) if secs else (shields, [])
        sec_variants = [sec_tris]
    elif secs:                                   # target already has a sidearm: keep it, drop shields
        slots, spare, sec_variants = [], shields, None
    else:                                        # sword-and-shield recipe: the sword moves into the shield groups
        slots, spare = shields, []
        sec_variants = [g.tris for g in prim]
    assert slots or secs, (name, "nowhere to put the secondary weapon")
    for k, g in enumerate(prim):
        g.cat, g.name = "primaryactive0", f"gun_{k + 1}"; g.tris = gun_tris
    for k, g in enumerate(slots):
        g.cat, g.name = "secondaryactive0", f"secondary_{k + 1}"; g.tris = sec_variants[k % len(sec_variants)]
    for g in spare + R.get("hide", []):
        hide_group(g)
    if opts.get("sec_drop_bones") and secs and sec_tris is None:   # kept sidearm groups that also hold the slung
        TB = tm.bone_idx(); drop = set(opts["sec_drop_bones"])   # primary weapon (bound to the back bone)
        for g in secs:
            keep = [tr for tr in g.tris if not all(int(TB[i, 2]) in drop for i in tr)]
            print(f"  {name}: {g.name} drops {len(g.tris) - len(keep)} slung-weapon triangles")
            g.tris = keep

    os.makedirs(out, exist_ok=True)
    mesh_out = os.path.join(out, f"{name}_lod0.mesh"); tm.save(mesh_out)
    r = Mesh(mesh_out); assert r.tobytes() == open(mesh_out, 'rb').read()
    assert max(max(tr) for g in r.groups for tr in g.tris) < r.N

    textures = {}
    for th, key in ((0, 'body'), (1, 'att')):
        tt = T[th]
        if tt['used']:
            dn, nn = f"{name}_{key}_diff.texture", f"{name}_{key}_norm.texture"
            texio.save(os.path.join(out, dn), tt['diff'], tt['hdr'])
            texio.save(os.path.join(out, nn), tt['norm'], tt['nhdr'])
            textures[key] = [prefix + dn, prefix + nn]
        else:
            textures[key] = list(tt['src'])
    print(f"{name}: from {src_entry} ({fac}) + {gun_key}; +{len(need)} verts, {len(todo)} islands -> "
          f"{'+'.join(k for k in ('body', 'att') if textures[k][0].startswith(prefix))}; "
          f"{len(prim)} gun groups, {len(slots) or len(secs)} secondary groups, {len(spare) + len(R.get('hide', []))} hidden;"
          f" delta {np.round(delta, 3)}")
    return dict(name=name, src_entry=src_entry, gun=gun_key, sidearm=sidearm, mesh=prefix + os.path.basename(mesh_out),
                body=textures['body'], att=textures['att'], sprite=tex[2], mount=mount)


def load_recipes(path):
    """merge a JSON recipe file over GUNS / TARGETS (targets as lists: entry, faction, gun[, opts])"""
    r = json.load(open(path, encoding="utf-8"))
    GUNS.update(r.get("guns", {}))
    TARGETS.update({k: tuple(v) for k, v in r.get("targets", {}).items()})


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data", help="the mod's data folder")
    ap.add_argument("out", nargs="?", help="folder for the built files and manifest.json")
    ap.add_argument("names", nargs="*", help="targets to build (none = every buildable one)")
    ap.add_argument("--list", action="store_true", help="list the targets and whether each can be built")
    ap.add_argument("--groups", metavar="MESH", help="print the groups of a data-relative .mesh (to find a gun group)")
    ap.add_argument("--recipes", help="JSON file with extra guns and targets")
    ap.add_argument("--no-builtin", action="store_true", help="drop the built-in SS6.3 targets (keep the guns)")
    ap.add_argument("--db", action="append", default=[], help="extra modeldb to look names up in")
    ap.add_argument("--prefix", default="unit_models/_Units/ss63_custom/", help="data-relative folder of the output")
    a = ap.parse_args(argv)
    if a.no_builtin:
        TARGETS.clear()
    if a.recipes:
        load_recipes(a.recipes)
    if a.groups:
        m = Mesh(norm_path(a.data, a.groups))
        UV = np.frombuffer(m.array(0), '<f4').reshape(-1, 2)
        for g in m.groups:
            us = UV[[i for tr in g.tris for i in tr], 0] if len(g.tris) > 1 else np.zeros(0)
            sheet = '-' if not len(us) else 'att' if (us >= 0.5).all() else 'body' if (us < 0.5).all() else 'both'
            print(f"{g.cat:22} {g.name:32} {len(g.tris):6} tris  {sheet}")
        return 0
    E = load_db(a.data, a.db)
    if a.list:
        for n in TARGETS:
            why = check(a.data, E, n)
            print(f"{'ok  ' if why is None else 'NO  '}{n:28} {TARGETS[n][2]:15} {why or 'from ' + TARGETS[n][0]}")
        return 0
    if not a.out:
        ap.error("give an output folder (or --list)")
    prefix = a.prefix if a.prefix.endswith("/") else a.prefix + "/"
    if a.names:
        names = a.names
    else:                                        # everything buildable; say what is skipped
        names = []
        for n in TARGETS:
            why = check(a.data, E, n)
            if why:
                print(f"skip {n}: {why}")
            else:
                names.append(n)
    man, failed = [], 0
    for n in names:
        try:
            man.append(build(a.data, a.out, n, E, prefix))
        except BuildError as e:
            print(f"FAILED {e}"); failed += 1
    if man:
        json.dump(man, open(os.path.join(a.out, "manifest.json"), "w"), indent=1)
    print(f"built {len(man)}, failed {failed}" + (f"; manifest: {os.path.join(a.out, 'manifest.json')}" if man else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
