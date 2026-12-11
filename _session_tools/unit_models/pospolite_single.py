"""Pospolite Ruszenie units: from MIXED (10 duchy models per level, same mesh, only the textures differ) to ONE model per
level carrying several duchy liveries (2026-11-17, user: "do swordsmen first, you pick the duchies, neutral hose").
Why: a mixed unit can't carry officers (re-tested on the current M2EX) - a single-model unit can carry the school
standard bearer.
How, per armour level:
  - body and attachment atlases 2048 = four duchies' 1024 sheets, one per quadrant (q0 top-left, q1 top-right,
    q2 bottom-left, q3 bottom-right); normals tiled 2x2 (the same normal map for every duchy)
  - mesh (every LOD): all UVs moved into q0; the k-th group of a "variant" category draws a copy of its vertices with
    UVs in quadrant ASSIGN[cat][k] (the engine picks one group per category per soldier, so the unit shows a spread)
  - hose (Legs) neutral: in q0 the texels where the duchies' hose differ become one plain wool colour
  - EDU: soldiers block -> soldier <model0>, armour_ug_levels 0, 3, 6, 9, armour_ug_models <model0..3>, and the
    school bearer as the officer
usage: python pospolite_single.py <SS6.3 mod dir> <unit key>     (units in UNITS; rerunnable)
Backup: data/_backup_pospolite_single_2026-11-17/ (EDU + modeldb, first run)"""
import sys, os, re, shutil, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
import texio
from build_officer_flags_lib import save_tc, rs
from modeldb import parse, emit
from m2mesh import Mesh

SS, KEY = sys.argv[1], sys.argv[2]
D = os.path.join(SS, "data")
P = lambda rel: os.path.join(D, *rel.split("/"))
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
EDU = os.path.join(D, "export_descr_unit.txt")
BK = os.path.join(D, "_backup_pospolite_single_2026-11-17")
OUTREL = "unit_models/_Units/ss63_pospolite"
ALL_DUCHIES = ["krakow", "masovia", "kujavia", "poznan", "kalisz", "silesia", "opole", "czersk", "pomerania", "szczecin"]
UNITS = {
    # unit type: model name pattern per level, quadrant duchies (q0..q3), per-category quadrant of the k-th group
    "swords": {"type": "Polish Swordsmen of Empire", "model": "crp_csw{lvl}_{d}", "levels": 4,
               "duchies": ["krakow", "kujavia", "silesia", "masovia"],      # red, blue, yellow tunics; white shields too
               # the legs read the TUNIC cloth at the thigh, so they go to q3 (no tunic reads it) and q3's leg cloth
               # becomes plain wool: every soldier has neutral hose whatever his tunic
               "assign": {"Body": [0, 1, 2], "shield0": [0, 1, 2, 3, 0], "Legs": [3]}, "neutral": "Legs", "neutral_q": 3,
               "officer": "flag_knight_rzeczpospolita", "name": "pospolite_swords{lvl}"},
    # 2026-11-17 (user: "do the halberds and bows and bandolety"): the colour also sits on the sleeves (Arms), which
    # spread over the same three duchies as the tunics; hose to q3 wool as on the swords
    "halberds": {"type": "Polish Halberdmen", "model": ["crp_halb_{d}", "crp_halb_{d}_ug1", "crp_halb_{d}_ug2", "crp_halb_{d}_ug3"],
                 "levels": 4, "duchies": ["krakow", "kujavia", "silesia", "masovia"],
                 "assign": {"Body": [0, 1, 2], "Arms": [0, 1, 2], "Legs": [3]}, "neutral": "Legs", "neutral_q": 3,
                 # level 3 is plate: its livery IS the parti-coloured hose, so there the hose keep their colours
                 "level_assign": {3: {"Body": [0, 1, 2], "Arms": [0, 1, 2], "Legs": [0, 1, 2]}}, "no_neutral": {3},
                 "officer": "flag_knight_rzeczpospolita", "name": "pospolite_halberds{lvl}"},
    "bows": {"type": "Polish Empire archers", "model": "crp_archmil{lvl}_{d}", "levels": 3,
             "duchies": ["krakow", "kujavia", "silesia", "masovia"],
             "assign": {"Body": [0, 1, 2], "Arms": [0, 1, 2], "Legs": [3]}, "neutral": "Legs", "neutral_q": 3,
             "officer": "flag_knight_rzeczpospolita", "name": "pospolite_bows{lvl}"},
    # 2026-11-17 (user: "do the fixes you proposed"): the last two Pospolite mixes
    # Mounted: the colour is on the sleeves (level 0), the tunics (level 1) and the shields; the legs carry none
    "mounted": {"type": "Polish Swordsmen of Empire mounted", "model": "crp_msgt{lvl}_{d}", "levels": 2,
                "duchies": ["krakow", "kujavia", "silesia", "masovia"],
                "assign": {"Body": [0, 1, 2], "Arms": [0, 1, 2], "shield0": [0, 1, 2, 3]}, "neutral": "Legs", "no_neutral": {0, 1},
                "officer": "flag_knight_rzeczpospolita", "name": "pospolite_mounted{lvl}"},
    # Bandolet Infantry (Piechota): tunics carry the colour; level 2 is the plate hand-gunner whose livery is the hose
    "piechota": {"type": "Piechota", "model": ["crp_arq0_{d}", "crp_arq1_{d}", "crp_hg0_{d}", "crp_hg1_{d}"], "levels": 4,
                 "duchies": ["krakow", "kujavia", "silesia", "masovia"],
                 "assign": {"Body": [0, 1, 2], "Arms": [0, 1, 2], "Helmet": [0, 1, 2], "Legs": [3]}, "neutral": "Legs", "neutral_q": 3,
                 "level_assign": {2: {"Body": [0, 1, 2], "Arms": [0, 1, 2], "Helmet": [0, 1, 2], "Legs": [0, 1, 2]}}, "no_neutral": {2},
                 "officer": "flag_knight_rzeczpospolita", "name": "pospolite_piechota{lvl}"},
    # mixed with ONE model per level: just a normal unit (soldier + armour_ug_models), no texture work
    "bandolety": {"type": "Polish Handgunners", "plain": True, "officer": "flag_knight_rzeczpospolita"},
}


def mname(lvl, d):
    m = cfg["model"]
    return (m[lvl] if isinstance(m, list) else m).format(lvl=lvl, d=d)
WOOL = np.array([112, 100, 84], np.float32)          # plain undyed wool hose (at mid brightness)
cfg = UNITS[KEY]
os.makedirs(BK, exist_ok=True)
for f in (EDU, MODELDB):
    if not os.path.exists(os.path.join(BK, os.path.basename(f))):
        shutil.copy2(f, BK)
_, _, E = parse(open(MODELDB, encoding="latin-1", newline="").read())
ent = {e['name'].lower(): e for e in E}
if cfg.get("plain"):
    edu = open(EDU, encoding="latin-1", newline="").read()
    parts = re.split(r"(?m)^(?=type\s)", edu)
    for k, b in enumerate(parts):
        m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
        if not m or m.group(1) != cfg["type"]:
            continue
        nl = "\r\n" if "\r\n" in b else "\n"
        blk = re.search(r"(?m)^soldiers\s+([^\r\n]+)\r?\n\{(.*?)^\}\r?\n", b, re.S)
        assert blk, "already converted?"
        lv = [x.split() for _, x in re.findall(r"(default|armour \d+)\s*\{([^}]*)\}", blk.group(2))]
        assert all(len(x) == 1 for x in lv), lv
        models = [x[0] for x in lv]
        b = b[:blk.start()] + f"soldier          {models[0]}, {blk.group(1).strip()}{nl}" + b[blk.end():]
        b = re.sub(r"(?m)^(officer|armour_ug_levels|armour_ug_models)\s[^\r\n]*\r?\n", "", b)
        b = re.sub(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda mm: mm.group(1) + f"officer          {cfg['officer']}{nl}", b, count=1)
        b = re.sub(r"(?m)^(ownership\s)", f"armour_ug_levels {', '.join(str(3 * i) for i in range(len(models)))}{nl}"
                   f"armour_ug_models {', '.join(models)}{nl}" + r"\1", b, count=1)
        parts[k] = b
        print("EDU:", cfg["type"], "-> single", models, "+ officer", cfg["officer"])
    open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
    sys.exit()

merc = lambda e, k, i=1: [t[i] for t in e[k] if t[0].strip() == "merc"][0]
QOFF = [(0, 0), (1, 0), (0, 1), (1, 1)]


def quad_uv(uv, q):
    """uv (N,2) -> the same texel inside quadrant q of the 2x2 atlas, for either sheet half"""
    qx, qy = QOFF[q]
    out = uv.copy()
    body = uv[:, 0] < 0.5
    out[body, 0] = uv[body, 0] / 2 + qx * 0.25
    out[~body, 0] = 0.5 + (uv[~body, 0] - 0.5) / 2 + qx * 0.25
    out[:, 1] = uv[:, 1] / 2 + qy * 0.5
    return out


def atlas(paths):
    tiles = [texio.load(P(p)) for p in paths]
    hdr = tiles[0][1]
    a = Image.new("RGBA", (2048, 2048))
    for q, (im, _) in enumerate(tiles):
        a.paste(rs(im.convert("RGBA"), (1024, 1024)), (QOFF[q][0] * 1024, QOFF[q][1] * 1024))
    return a, hdr


def convert_mesh(src, dst):
    m = Mesh(src)
    N = m.N
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2).copy()
    # every vertex into q0 (in place)
    rest = bytearray(m.rest); a0 = m.arr_offs[0] + 4
    rest[a0:a0 + 8 * N] = quad_uv(uv, 0).astype("<f4").tobytes()
    m.rest = bytes(rest)
    # the variant groups that read another quadrant: their own copies of their vertices
    plan = []
    for cat, qs in ASSIGN_NOW.items():
        gs = [g for g in m.groups if g.cat == cat]
        for k, g in enumerate(gs):
            q = qs[k % len(qs)]
            if q:
                plan.append((g, q))
    arrays = [bytearray() for _ in range(m.narr)]; remaps = []; count = 0
    for g, q in plan:
        vs = sorted({i for t in g.tris for i in t})
        nuv = quad_uv(uv[vs], q).astype("<f4")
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
            g.tris = [tuple(first + remap[i] for i in t) for t in g.tris]
    assert m.N < 65536
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    m.save(dst)
    r = Mesh(dst); assert max(max(t) for g in r.groups for t in g.tris) < r.N
    return len(plan), count


def neutral_hose(body_atlas, lvl, mesh_src):
    """q0 of the body atlas: the hose (Legs groups' texels, not shared with a tunic) retinted to one undyed wool, the
    light and shade kept. The duchies' hose differ only by a muted tint; a level whose legs are the same for every
    duchy (plate legs) is left alone."""
    m = Mesh(mesh_src); uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    legs = Image.new("L", (1024, 1024), 0); body = Image.new("L", (1024, 1024), 0)
    dl, db = ImageDraw.Draw(legs), ImageDraw.Draw(body)
    for g in m.groups:
        d = dl if g.cat == cfg["neutral"] else db if g.cat == "Body" else None
        if d is None:
            continue
        for t in g.tris:
            q = uv[list(t)]
            if (q[:, 0] < .5).all():
                d.polygon([(2 * u * 1024, v * 1024) for u, v in q], fill=255)
    hose = ndimage.binary_dilation(np.asarray(legs) > 0, iterations=1)       # q3: no tunic reads it
    ims = [np.asarray(rs(texio.load(P(merc(ent[mname(lvl, d)], "tex")))[0].convert("RGBA"), (1024, 1024)))[..., :3].astype(np.float32)
           for d in ALL_DUCHIES if mname(lvl, d) in ent]
    varies = np.stack(ims).std(0).mean(2) > 4          # the dyed cloth; plate legs are the same for every duchy
    hose &= ndimage.binary_closing(varies, iterations=2)
    if hose.sum() < 50:
        return body_atlas, 0
    a = np.asarray(body_atlas).astype(np.float32)
    qx, qy = QOFF[cfg.get("neutral_q", 0)]
    q0 = a[qy * 1024:(qy + 1) * 1024, qx * 1024:(qx + 1) * 1024, :3]
    lum = ndimage.gaussian_filter(q0.mean(2), 2.5)                          # the duchy pattern softened out
    wool = np.clip(lum[..., None] * (WOOL / WOOL.mean()), 0, 255)
    soft = ndimage.gaussian_filter(hose.astype(np.float32), 0.8)[..., None]
    q0[:] = q0 * (1 - soft) + wool * soft
    a[qy * 1024:(qy + 1) * 1024, qx * 1024:(qx + 1) * 1024, :3] = q0
    return Image.fromarray(a.astype(np.uint8), "RGBA"), int(hose.sum())


new = []
for lvl in range(cfg["levels"]):
    srcs = [ent[mname(lvl, d)] for d in cfg["duchies"]]
    e0 = srcs[0]
    name = cfg["name"].format(lvl=lvl)
    out = f"{OUTREL}/{name}"
    ASSIGN_NOW = cfg.get("level_assign", {}).get(lvl, cfg["assign"])
    bd, bh = atlas([merc(e, "tex") for e in srcs])
    bd, nh = (bd, 0) if lvl in cfg.get("no_neutral", ()) else neutral_hose(bd, lvl, P(e0['lods'][0][0]))
    save_tc(P(f"{out}_body.texture"), bd, bh)
    bn, bnh = atlas([merc(e0, "tex", 2)] * 4); save_tc(P(f"{out}_body_normal.texture"), bn, bnh)
    ad, ah = atlas([merc(e, "att") for e in srcs]); save_tc(P(f"{out}_att.texture"), ad, ah)
    an, anh = atlas([merc(e0, "att", 2)] * 4); save_tc(P(f"{out}_att_normal.texture"), an, anh)
    lods = []
    for k, (lp, dist) in enumerate(e0['lods']):
        dst = f"{out}_lod{k}.mesh"
        g, v = convert_mesh(P(lp), P(dst))
        lods.append((dst, dist))
    print(f"level {lvl}: {name} - {len(lods)} LODs, variant groups moved {g} (+{v} verts on lod{len(lods) - 1}), hose texels {nh}")
    sprite = merc(e0, "tex", 3)
    facs = [t[0] for t in e0['tex']]
    new.append({'name': name, 'flag': e0['flag'], 'lods': lods,
                'tex': [(f, f"{out}_body.texture", f"{out}_body_normal.texture", sprite) for f in facs],
                'att': [(f, f"{out}_att.texture", f"{out}_att_normal.texture", 0) for f in facs],
                'mounts': [dict(m) for m in e0['mounts']], 'torch': e0['torch']})

# modeldb: replace earlier entries of these names, append
st = open(MODELDB, encoding="latin-1", newline="").read()
count, (c0, c1), E = parse(st)
names = {n['name'] for n in new}
old = [e for e in E if e['name'] in names]
for e in sorted(old, key=lambda e: e['span'][0], reverse=True):
    s0, t0 = e['span']
    while t0 < len(st) and st[t0] in " \r\n":
        t0 += 1
    st = st[:s0] + st[t0:]
count, (c0, c1), E = parse(st)
st = st[:c0] + str(count - len(old) + len(new)) + st[c1:]
if not st.endswith("\r\n"):
    st += " \r\n"
st += "".join(emit(n) for n in new)
c2, _, E2 = parse(st)
assert c2 == len(E2) + 1
open(MODELDB, "w", encoding="latin-1", newline="").write(st)

# EDU
edu = open(EDU, encoding="latin-1", newline="").read()
parts = re.split(r"(?m)^(?=type\s)", edu)
for k, b in enumerate(parts):
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not m or m.group(1) != cfg["type"]:
        continue
    nl = "\r\n" if "\r\n" in b else "\n"
    blk = re.search(r"(?m)^soldiers\s+([^\r\n]+)\r?\n\{.*?^\}\r?\n", b, re.S)
    if blk:
        b = b[:blk.start()] + f"soldier          {new[0]['name']}, {blk.group(1).strip()}{nl}" + b[blk.end():]
    else:
        b = re.sub(r"(?m)^soldier\s+\w+", f"soldier          {new[0]['name']}", b, count=1)
    b = re.sub(r"(?m)^(officer|armour_ug_levels|armour_ug_models)\s[^\r\n]*\r?\n", "", b)
    b = re.sub(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda mm: mm.group(1) + f"officer          {cfg['officer']}{nl}", b, count=1)
    lv = ", ".join(str(3 * i) for i in range(cfg["levels"]))
    b = re.sub(r"(?m)^(ownership\s)", f"armour_ug_levels {lv}{nl}armour_ug_models {', '.join(n['name'] for n in new)}{nl}" + r"\1", b, count=1)
    parts[k] = b
    print("EDU:", m.group(1), "->", new[0]['name'], "+ officer", cfg["officer"])
open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
