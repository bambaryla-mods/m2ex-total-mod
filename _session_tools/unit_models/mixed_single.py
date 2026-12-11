"""The last MIXED school units -> single-model units, so they can carry the school standard bearer (2026-11-17, user:
"fix them all and for heavy cavalry just spread the models across upgrades").
Two kinds of level:
  livery : several models of ONE mesh that differ only in their textures (Burgher HRE/Brandenburg pairs, the
           Professional Polonus city arms). One new model per level:
             - body / attachment atlases: the liveries' sheets as tiles of a grid, at the sources' own resolution
               (2 liveries = 1 column x 2 rows, 4 = 2x2); with --tile N each tile is resampled to N first (fallback if
               the engine dislikes big or non-square sheets); normal maps = the first livery's normal tiled the same way
               (capped at 2048, UVs are normalised so their size is free)
             - mesh (every LOD): all UVs into tile 0; in every category whose texels differ between the liveries, the
               k-th group draws its own copy of its vertices with UVs in tile k % n (the engine picks one group per
               category per soldier, so the unit shows the liveries side by side). One-group categories stay on tile 0.
  single : one existing model per level (the unit's different models spread across the upgrade levels; no new files)
EDU: soldiers block -> soldier <level 0 model>, armour_ug_levels 0, 3, 6, 9 (as many as levels),
armour_ug_models ..., officer = the school bearer (school = hidden_resource school_<x> on the EDB recruit lines).
usage: python mixed_single.py <SS6.3 mod dir> <EDU type | all> [--tile N] [--dry]
Backup: data/_backup_mixed_single_2026-11-17/ (EDU + modeldb, first run)"""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import texio
from build_officer_flags_lib import save_tc, rs
from modeldb import parse, emit
from m2mesh import Mesh

SS, WHICH = sys.argv[1], sys.argv[2]
TILE = int(sys.argv[sys.argv.index("--tile") + 1]) if "--tile" in sys.argv else None
DRY = "--dry" in sys.argv
D = os.path.join(SS, "data")
_P = lambda rel: os.path.join(D, *rel.replace("\\", "/").split("/"))
# vanilla sheets the engine reads from its packs (e.g. AttachmentSets/Final Kite_*) are not on disk in SS6.3; read
# them from a sibling mod that has them unpacked (2026-11-18, European units). Only for READING sources.
FALLBACK_MODS = ["CRPFR", "MEDM_1185"]
def P(rel):
    p = _P(rel)
    if os.path.exists(p) or rel.replace("\\", "/").startswith(OUTREL):
        return p
    for m in FALLBACK_MODS:
        q = os.path.join(os.path.dirname(os.path.abspath(SS)), m, "data", *rel.replace("\\", "/").split("/"))
        if os.path.exists(q):
            return q
    return p
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
EDU = os.path.join(D, "export_descr_unit.txt")
BK = os.path.join(D, "_backup_mixed_single_2026-11-17")
OUTREL = "unit_models/_Units/ss63_single"
BEARER = {"romanus": "flag_roman_spqr", "burgher": "flag_hat_lubeck", "polonus": "flag_knight_rzeczpospolita",
          "britonus": "flag_hat_britain"}
CITIES = ["krakow", "masovia", "kujavia", "poznan"]
L = lambda pat, xs=CITIES: [pat.format(c) for c in xs]
# None = take the levels from the EDU soldiers block as they are (each level = its liveries)
UNITS = {
    # Burgher school: HRE + Brandenburg liveries of one mesh per level
    "Swordsmen of Empire Hv": ("army_swords", None),
    "Handgunners Hv": ("army_crossbows", None),
    "Swordsmen of Empire mounted Hv": ("army_horses", None),
    "Swordsmen of Empire": ("hold_guard", None),
    "Handgunners": ("keep_guard", None),
    "Swordsmen of Empire mounted": ("mounted_hold_guard", None),
    "Halberdmen": ("city_guard", None),
    "Empire archers": ("wall_guard", None),
    "Knights of origo": ("order_foot", None),
    "Ostland spearman": ("army_spears", None),
    # Professional Polonus: 8 / 10 city arms per level -> 4 cities per level
    "Polonus Professional Archers": ("prof_archers", [L("crp_hvarch0_{}"), L("crp_hvarch1_{}"), L("crp_hvarch2_{}")]),
    # heavy cavalry (user: spread the models across upgrades): mail -> mail ug1 -> plate -> Dobrzyn brothers (the
    # Dobrzyn/Miechowici models are the same for every city). feud0 and Miechowici are left out (4 levels max).
    "Polonus Professional Heavy Cavalry": ("prof_cavalry", [L("crp_mail0_{}"), L("crp_mail1_{}"), L("crp_feud1_{}"),
                                                            ["crp_dobr1_krakow"]]),
    # different meshes: one model per level
    "Veteran Legions": ("", [["dbm_legionary_germanica1"], ["dbm_legionary_minervia"], ["dbm_legionary_italica_ug1"]]),
    "British Handgunners": ("", [["bh_militia_gun"], ["bh_sergeant2_gun"], ["bh_pavise_gun"], ["bh_armoured2_gun"]]),
    "Elven Rifle Company": ("", [["eldar_rifle"], ["erynnor_rifle"]]),
    "Dunedain Arquebusier Company": ("", [["arnor_infantry_arquebus"], ["gondor_infantry_arquebus"], ["dol_amroth_arquebus"]]),
    "Northmen Bandolets": ("", [["eriador_bandolet"], ["dale_bandolet"], ["rohan_bandolet"]]),
    "Northmen Legionnaires": ("", [["dbm_legionary_gallica3_pl"], ["dbm_legionary_gallica3_pl"], ["dbm_legionary_rapax_pl"],
                                   ["dbm_legionary_rapax_pl"]]),
    "Dunedain Legionnaires": ("", [["dbm_legionary_fulminata_cw"], ["dbm_roman_pretorian_cw"]]),
    # Imperium (2026-11-18, user: "can we unmix them? they're similarly only mixing colours in most cases"): the 6 units
    # that mix ONE model in regional liveries; >4 liveries -> the 4 most different. Officers: banner_imperium
    # (+ the Count's Champion on infantry)
    "Imperial Ironsides": ("imp_ironsides", None),
    "Imperial Wolf Knights": ("imp_wolf_knights", None),
    "Imperial Spear Knights": ("imp_spear_knights", None),
    "Imperial Pistoliers": ("imp_pistoliers", None),
    "Imperial Outriders": ("imp_outriders", None),
    "Imperial Mounted Swordsmen": ("imp_mounted_swordsmen", None),
}
# 2026-11-18 (user: "for swordsmen, spearmen, handgunners, crossbowmen - drop the model that is already used in the
# other unit and keep only the unique one"): the regiment mesh each keeps. Crossbowmen: neither is used elsewhere,
# Nordland kept (a regional regiment, like the other three)
KEEP_MESH = {"Imperial Swordsmen": "talabecland_sword", "Imperial Spearmen": "empire_pikemen",
             "Imperial Handgunners": "hochland_handgunners", "Imperial Crossbowmen": "nordland_crossbowman"}
UNITS.update({"Imperial Swordsmen": ("imp_swordsmen", None), "Imperial Spearmen": ("imp_spearmen", None),
              "Imperial Handgunners": ("imp_handgunners", None), "Imperial Crossbowmen": ("imp_crossbowmen", None)})
# 2026-11-18 (user): State Halberdiers drop the Death's Head regiment, Company before the upgrade, Averland as the
# upgrades; Pikemen = the clothed Marienburg Guard before the upgrade, the full-plate Tilean pikemen after; Doublehanders
# drop the Free Company ("freelancer") model and keep Ulric's (base + ug1) - those also become Middenland Swordsmen's
# armour upgrades (imperium_extras.py)
LEVEL_MESH = {"Imperial State Halberdiers": [(0, "company_o"), (0, "averland_halberd_lod"), (1, "averland_halberd_ug1")],
              "Imperial Pikemen": [(0, "marienburg_guard"), (0, "tilean_pikes"), (0, "tilean_pikes")],
              "Imperial Doublehanders": [(0, "ulric_swo_lod"), (1, "ulric_swo_ug1"), (1, "ulric_swo_ug1")]}
UNITS.update({"Imperial State Halberdiers": ("imp_state_halberdiers", None), "Imperial Pikemen": ("imp_pikemen", None),
              "Imperial Doublehanders": ("imp_doublehanders", None)})
IMPERIUM = {k for k in UNITS if k.startswith("Imperial ")}
# Europa (2026-11-18, user: "consider if they can be unmixed so they can get a standard"; my picks approved): each
# European unit keeps ONE model family (model NAME = <family>[_ugN]_<livery>), up to 4 liveries; officer banner_europa
KEEP_MODEL = {
    "European Cavalry Retainers": "eu_armats", "European Feudal Knights": "eu_feudal_knights",
    "European Mailed Knights": "eu_demi_lancers", "European Mounted Sergeants": "eu_mounted_sergeants",
    "European Horse Archers": "eu_lithuanian_cavalry", "European Mounted Crossbowmen": "eu_mounted_crossbowmen",
    "European Pistoliers": "eu_reiters", "European Mounted Arquebusiers": "eu_mounted_arquebusiers",
    "European Spear Militia": "eu_spear_militia", "European Spearmen": "eu_pavise_spearmen",
    "European Pikemen": "eu_pikemen", "European Landsknecht Pikemen": "landschneckt_pikemen",
    "European Halberdiers": "eu_voulgier", "European Men-at-Arms": "eu_dismounted_mailed_knights",
    "European Dismounted Knights": "eu_dismounted_feudal_knights", "European Foot Knights": "eu_dismounted_armats",
    "European Axemen": "eu_norse_axemen", "European Two-Handed Swordsmen": "eu_zweihander",
    "European Sword Militia": "eu_light_swordsmen", "European Levy Archers": "eu_peasant_archers",
    "European Archers": "eu_prussian_archers", "European Longbowmen": "eu_dismounted_longbowmen",
    "European Crossbowmen": "eu_crossbowmen", "European Pavise Crossbowmen": "eu_pavise_crossbowmen",
    "European Arquebusiers": "eu_arquebusiers", "European Late Arquebusiers": "eu_latin_handgunners",
    "European Skirmishers": "eu_almughavars"}
EUROPA = set(KEEP_MODEL)
UNITS.update({k: ("eu1_" + v[3:], None) for k, v in KEEP_MODEL.items()})

edb = open(os.path.join(D, "export_descr_buildings.txt"), encoding="latin-1").read()
school = {}
for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource\s+school_(\w+)', edb):
    if m.group(2) in BEARER:
        school.setdefault(m.group(1), set()).add(m.group(2))
if not DRY:
    os.makedirs(BK, exist_ok=True)
    for f in (EDU, MODELDB):
        if not os.path.exists(os.path.join(BK, os.path.basename(f))):
            shutil.copy2(f, BK)
_, _, E = parse(open(MODELDB, encoding="latin-1", newline="").read())
ent = {e['name'].lower(): e for e in E}


def fac(e, k, i=1):
    rows = [t for t in e[k] if t[0].strip() == "merc"] or e[k]
    return rows[0][i]


def grid(n):
    return {1: (1, 1), 2: (1, 2), 3: (2, 2), 4: (2, 2)}[n]


def tile_uv(uv, t, C, R):
    """uv (N,2) -> the same texel inside tile t (row-major) of a C x R atlas, for either sheet half"""
    c, r = t % C, t // C
    out = uv.copy()
    body = uv[:, 0] < 0.5
    out[body, 0] = uv[body, 0] / C + c * (0.5 / C)
    out[~body, 0] = 0.5 + (uv[~body, 0] - 0.5) / C + c * (0.5 / C)
    out[:, 1] = uv[:, 1] / R + r / R
    return out


def atlas(paths, C, R, cap=None):
    ims = [texio.load(P(p)) for p in paths]
    w = max(im.size[0] for im, _ in ims)
    if TILE and cap is None:
        w = TILE
    if cap:
        w = min(w, cap // max(C, R))
    a = Image.new("RGBA", (w * C, w * R))
    for t in range(C * R):
        im = ims[t % len(ims)][0]
        a.paste(rs(im.convert("RGBA"), (w, w)), ((t % C) * w, (t // C) * w))
    return a, ims[0][1]


def varying_cats(models, mesh_path):
    """categories whose groups' texels differ between the liveries (any group > 10%), with > 1 group"""
    S = 512
    sheets = {k: np.stack([np.asarray(rs(texio.load(P(fac(e, k)))[0].convert("RGB"), (S, S))).astype(np.float32)
                           for e in models]).std(0).mean(2) > 6 for k in ("tex", "att")}
    m = Mesh(P(mesh_path))
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    frac = {}
    for g in m.groups:
        mb, ma = Image.new("L", (S, S)), Image.new("L", (S, S))
        db, da = ImageDraw.Draw(mb), ImageDraw.Draw(ma)
        for t in g.tris:
            q = uv[list(t)]
            if (q[:, 0] < .5).all():
                db.polygon([(2 * u * S, v * S) for u, v in q], fill=255)
            elif (q[:, 0] >= .5).all():
                da.polygon([((2 * u - 1) * S, v * S) for u, v in q], fill=255)
        mb, ma = np.asarray(mb) > 0, np.asarray(ma) > 0
        area = mb.sum() + ma.sum()
        f = ((mb & sheets["tex"]).sum() + (ma & sheets["att"]).sum()) / area if area else 0
        frac.setdefault(g.cat, []).append(f)
    return {c for c, fs in frac.items() if len(fs) > 1 and max(fs) > 0.10}, frac


def convert_mesh(src, dst, cats, n, C, R):
    m = Mesh(src)
    N = m.N
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2).copy()
    rest = bytearray(m.rest); a0 = m.arr_offs[0] + 4
    rest[a0:a0 + 8 * N] = tile_uv(uv, 0, C, R).astype("<f4").tobytes()
    m.rest = bytes(rest)
    plan = []
    for cat in cats:
        for k, g in enumerate([g for g in m.groups if g.cat == cat]):
            if k % n:
                plan.append((g, k % n))
    arrays = [bytearray() for _ in range(m.narr)]; remaps = []; count = 0
    for g, t in plan:
        vs = sorted({i for tri in g.tris for i in tri})
        nuv = tile_uv(uv[vs], t, C, R).astype("<f4")
        remap = {}
        for j, v in enumerate(vs):
            parts = m.vertex_bytes(v)
            parts[0] = nuv[j].tobytes()
            for i in range(m.narr):
                arrays[i] += parts[i]
            remap[v] = count; count += 1
        remaps.append((g, remap))
    if count:
        first = m.append_vertices([bytes(x) for x in arrays], count)
        for g, remap in remaps:
            g.tris = [tuple(first + remap[i] for i in tri) for tri in g.tris]
    assert m.N < 65536
    if not DRY:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        m.save(dst)
        r = Mesh(dst); assert max(max(t) for g in r.groups for t in g.tris) < r.N
    return len(plan), count


def pick_distinct(names, k):
    """the k liveries whose body sheets differ most (greedy farthest point on 64x64 thumbnails)"""
    th = {x: np.asarray(rs(texio.load(P(fac(ent[x.lower()], "tex")))[0].convert("RGB"), (64, 64))).astype(np.float32)
          for x in names}
    mean = np.mean(list(th.values()), axis=0)
    chosen = [max(names, key=lambda x: np.abs(th[x] - mean).mean())]
    while len(chosen) < k:
        chosen.append(max((x for x in names if x not in chosen), key=lambda x: min(np.abs(th[x] - th[c]).mean() for c in chosen)))
    return chosen


def build_livery(names, out_name):
    models = [ent[x.lower()] for x in names]
    e0 = models[0]
    assert len({e['lods'][0][0].lower() for e in models}) == 1, names
    n = len(models); C, R = grid(n)
    cats, frac = varying_cats(models, e0['lods'][0][0])
    out = f"{OUTREL}/{out_name}"
    if not DRY:
        bd, bh = atlas([fac(e, "tex") for e in models], C, R); save_tc(P(f"{out}_body.texture"), bd, bh)
        ad, ah = atlas([fac(e, "att") for e in models], C, R); save_tc(P(f"{out}_att.texture"), ad, ah)
        bn, bnh = atlas([fac(e0, "tex", 2)], C, R, cap=2048); save_tc(P(f"{out}_body_normal.texture"), bn, bnh)
        an, anh = atlas([fac(e0, "att", 2)], C, R, cap=2048); save_tc(P(f"{out}_att_normal.texture"), an, anh)
    lods = []
    for k, (lp, dist) in enumerate(e0['lods']):
        dst = f"{out}_lod{k}.mesh"
        g, v = convert_mesh(P(lp), P(dst), cats, n, C, R)
        lods.append((dst, dist))
    print(f"    {out_name}: {n} liveries ({', '.join(x.rsplit('_', 1)[-1] for x in names)}), grid {C}x{R}, "
          f"spread {sorted(cats)}, groups moved {g} on lod{len(lods) - 1}")
    facs = [t[0] for t in e0['tex']]
    return {'name': out_name, 'flag': e0['flag'], 'lods': lods,
            'tex': [(f, f"{out}_body.texture", f"{out}_body_normal.texture", fac(e0, "tex", 3)) for f in facs],
            'att': [(f, f"{out}_att.texture", f"{out}_att_normal.texture", 0) for f in facs],
            'mounts': [dict(m) for m in e0['mounts']], 'torch': e0['torch']}


edu = open(EDU, encoding="latin-1", newline="").read()
parts = re.split(r"(?m)^(?=type\s)", edu)
todo = list(UNITS) if WHICH == "all" else [WHICH]
new_entries = []
for k, b in enumerate(parts):
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not m or m.group(1) not in todo:
        continue
    ty = m.group(1); slug, levels = UNITS[ty]
    blk = re.search(r"(?m)^soldiers\s+([^\r\n]+)\r?\n\{(.*?)^\}\r?\n", b, re.S)
    if not blk:
        print(f"{ty}: not mixed (done already?)"); continue
    if levels is None:
        levels = [x.split() for _, x in re.findall(r"(default|armour \d+)\s*\{([^}]*)\}", blk.group(2))]
    if ty in LEVEL_MESH:       # new levels picked by (old block level, mesh basename substring)
        old = levels
        levels = [[x for x in old[li] if sub in os.path.basename(ent[x.lower()]['lods'][0][0]).lower()] for li, sub in LEVEL_MESH[ty]]
        assert all(levels), (ty, levels)
        print(f"  levels from: {LEVEL_MESH[ty]}")
    if ty in KEEP_MESH:        # only the models of this mesh (the regiment not used by any other unit)
        levels = [[x for x in ms if KEEP_MESH[ty] in os.path.basename(ent[x.lower()]['lods'][0][0]).lower()] for ms in levels]
        assert all(levels), (ty, "no model of", KEEP_MESH[ty])
        print(f"  kept only the {KEEP_MESH[ty]} models")
    if ty in KEEP_MODEL:       # only the models of this family, by model name
        fam = re.compile(re.escape(KEEP_MODEL[ty]) + r"((_ug\d)?_[a-z_]+)?$", re.I)
        def usable(x):     # some MEDM-imported liveries point at files that exist nowhere (broken models): skip them
            e = ent.get(x.lower())
            if e is None:
                return False
            files = [lp for lp, _ in e['lods']] + [fac(e, "tex"), fac(e, "att")]
            bad = [f for f in files if not os.path.exists(P(f))]
            if bad:
                print(f"  skipped {x}: missing {bad[0]}")
            return not bad
        levels = [list(dict.fromkeys(x for x in ms if fam.match(x) and usable(x))) for ms in levels]
        assert levels[0], (ty, "no model of", KEEP_MODEL[ty], levels)
        for i in range(1, len(levels)):      # an upgrade level with no usable model keeps the one below
            if not levels[i]:
                levels[i] = levels[i - 1]; print(f"  level {i}: none usable, reuses level {i - 1}")
        print(f"  kept only the {KEEP_MODEL[ty]} models")
    if ty in EUROPA:
        officers, tag = ["banner_europa"], "europa"
    elif ty in IMPERIUM:
        officers = ["banner_imperium"] + (["im_empire_counts_champion"] if re.search(r"(?m)^category\s+infantry", b) else [])
        tag = "imperium"
    else:
        sch = school.get(ty, set())
        assert len(sch) == 1, (ty, sch)
        officers = [BEARER[next(iter(sch))]]
        tag = next(iter(sch))
    # more than 4 liveries of one mesh: keep the 4 most different-looking (same regional suffixes on every level)
    suffix = lambda x: x.rsplit("_", 1)[-1].lower()
    if any(len(ms) > 4 for ms in levels):
        keep = None
        for i, ms in enumerate(levels):
            if len(ms) <= 4:
                continue
            if keep is None:
                keep = [suffix(x) for x in pick_distinct(ms, 4)]
                print(f"  liveries kept: {keep} of {[suffix(x) for x in ms]}")
            sel = list({suffix(x): x for x in reversed([x for x in ms if suffix(x) in keep])}.values())[::-1]   # one per livery
            levels[i] = sel if len(sel) >= 2 else pick_distinct(ms, 4)
    officer = " + ".join(officers)
    print(f"{ty} [{tag}] {len(levels)} levels")
    built, names = {}, []
    for lvl, ms in enumerate(levels):
        if len(ms) == 1:
            assert ms[0].lower() in ent, ms[0]
            names.append(ms[0]); continue
        key = tuple(ms)
        if key not in built:
            e = build_livery(ms, f"{slug}{lvl}")
            new_entries.append(e); built[key] = e['name']
        names.append(built[key])
    nl = "\r\n" if "\r\n" in b else "\n"
    b = b[:blk.start()] + f"soldier          {names[0]}, {blk.group(1).strip()}{nl}" + b[blk.end():]
    b = re.sub(r"(?m)^(officer|armour_ug_levels|armour_ug_models)\s[^\r\n]*\r?\n", "", b)
    b = re.sub(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda mm: mm.group(1) + "".join(f"officer          {o}{nl}" for o in officers), b, count=1)
    b, n_own = re.subn(r"(?m)^(ownership\s)", f"armour_ug_levels {', '.join(str(3 * i) for i in range(len(names)))}{nl}"
                       f"armour_ug_models {', '.join(names)}{nl}" + r"\1", b, count=1)
    assert n_own == 1, ty
    parts[k] = b
    print(f"  EDU -> {names} + officer {officer}")

if DRY:
    print("DRY RUN"); sys.exit()
st = open(MODELDB, encoding="latin-1", newline="").read()
count, (c0, c1), E = parse(st)
names_new = {n['name'] for n in new_entries}
old = [e for e in E if e['name'] in names_new]
for e in sorted(old, key=lambda e: e['span'][0], reverse=True):
    s0, t0 = e['span']
    while t0 < len(st) and st[t0] in " \r\n":
        t0 += 1
    st = st[:s0] + st[t0:]
count, (c0, c1), E = parse(st)
st = st[:c0] + str(count - len(old) + len(new_entries)) + st[c1:]   # header still counts the removed ones
if not st.endswith("\r\n"):
    st += " \r\n"
st += "".join(emit(n) for n in new_entries)
c2, _, E2 = parse(st)
assert c2 == len(E2) + 1
open(MODELDB, "w", encoding="latin-1", newline="").write(st)
open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
print("modeldb +", len(new_entries), "entries; EDU written")
