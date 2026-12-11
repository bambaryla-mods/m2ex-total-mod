"""Commonwealth artillery: every sub-nation school gets its own full set (2026-11-16, user spec).
usage: python cw_artillery_sets.py <SS6.3/data> [--dry]      (re-runnable: always starts from the backup)

Schools: polonus, britonus, romanus, burgher, renaissance, native. Engines: cannon (basilisk), serpentine,
ribault (monster_ribault), rockets (rocket_launcher), mortar (empire_mortar); stats cloned from the old CW templates.
The five old units keep their type and take one school slot each (Empire Mortar = Polonus, Arnor Serpentine =
Britonus, Arnor Ribault + Arnor Rockets = Romanus, Arnor Cannon = Burgher); 25 new units fill the rest.

Crews ("proper crew models", one per school):
  * polonus     the CRPFR basilisk crew mesh (LN_Lmail_Hmail, has ramrod + cannon ball) in the Polish swordsmen's
                krakow texture - same armour type, same UV layout
  * burgher     the existing CRPFR basilisk crew in HRE colours (crp_basil0/1_hre)
  * romanus / britonus / renaissance / native: the school's basic swordsman mesh on the crew skeleton
                (MTW2_Crew_Basilisk); two shield groups become the crew rigging - the ramrod (left hand, bone 16) and
                the cannon ball (right hand, bone 12) transplanted from the CRPFR crew mesh, shifted per hand bone,
                art packed into a copy of the target's attachment sheet (texture rule) - other shields hidden.

Recruitment, each line gated on the province's school (hidden_resource school_<id>):
  * siege chain boon block (end of each level): serpentine, mortar, ribault, rockets from the first level,
    cannon from the second level on
  * the old ungated "Arnor Cannon" lines (siege + cannon chains) -> one line per school with that school's cannon;
    dropped at the first siege level (cannon opens at the second)
  * the old "Empire Mortar ... ESC_ISENGARD" cannon-foundry lines -> one line per school with its mortar
Also: school_boon_data.nut (lines + units), text, cards (template copies)."""
import sys, os, re, shutil, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh
from modeldb import parse, emit
import texio
from build_gunmen import coverage, islands, paste_norm, normal_of

SCHOOLS = ["polonus", "britonus", "romanus", "burgher", "renaissance", "native"]
ENGINES = ["serpentine", "mortar", "ribault", "rockets", "cannon"]          # boon-block order per school
TEMPLATE = {"cannon": "Arnor Cannon", "serpentine": "Arnor Serpentine", "ribault": "Arnor Ribault",
            "rockets": "Arnor Rockets", "mortar": "Empire Mortar"}
LABEL = {"cannon": "Cannon", "serpentine": "Serpentine", "ribault": "Ribault", "rockets": "Rocket Launcher",
         "mortar": "Mortar"}
BURGHER_LABEL = {"cannon": "Army Cannons", "serpentine": "Army Serpentines", "ribault": "Army Ribaults",
                 "rockets": "Army Rocket Launchers", "mortar": "Army Mortars"}
PREFIX = {"polonus": "Polonus", "britonus": "Britonus", "romanus": "Romanus", "renaissance": "Renaissance",
          "native": "Native"}
CREWED_BY = {"polonus": "Polonus gunners of the Pospolite", "britonus": "Britonus gunners",
             "romanus": "Romanus artillerymen", "burgher": "burgher gunners of the town arsenals",
             "renaissance": "Renaissance gunners trained in the western manner",
             "native": "gunners from the native peoples of the marches"}
DESC = {"cannon": "A heavy cannon that batters walls and ploughs through massed ranks.",
        "serpentine": "A long, light gun firing small shot with great accuracy over long range.",
        "ribault": "A cart of many small barrels fired together, devastating at close range.",
        "rockets": "A frame of fire-arrows launched together, terrifying and inaccurate.",
        "mortar": "A squat gun lobbing heavy shot in a high arc over walls and obstacles."}
OLD = {("polonus", "mortar"): "Empire Mortar", ("britonus", "serpentine"): "Arnor Serpentine",
       ("romanus", "ribault"): "Arnor Ribault", ("romanus", "rockets"): "Arnor Rockets",
       ("burgher", "cannon"): "Arnor Cannon"}
RENAME_OLD = {"Empire_Mortar": "Polonus Mortar"}       # display names brought in line (dictionary -> name)

# crew sources: school -> (modeldb entry of the swordsman, faction whose texture to take)
SWORDSMEN = {"romanus": ("dbm_roman_auxiliary_swordman", "commonwealth"),
             "britonus": ("medm_light_men_at_armn", "commonwealth"),
             "renaissance": ("eu_light_swordsmen_hre", "commonwealth"),
             "native": ("gondor_light_swordsmen", "commonwealth")}
CREW_SRC = "crp_basil1_hre"                         # CRPFR basilisk crew (ramrod0 + cannon ball0 groups)
POLONUS_TEX_FROM = "crp_csw0_krakow"                # Pospolite Ruszenie with Swords, krakow colours
CREW_MOUNT = dict(type="None", pskel="MTW2_Crew_Basilisk", sskel="", pri=["MTW2_Sword_Primary"], sec=[])
CUSTOM_REL = "unit_models/_Units/ss63_custom"
BURGHER_MODELS = ("crp_basil0_hre", "0, 3, 6, 9", "crp_basil0_hre, crp_basil1_hre, crp_basil1_hre, crp_basil1_hre")
FACS = ("commonwealth", "merc", "slave")

DATA = sys.argv[1]; DRY = "--dry" in sys.argv
P = lambda *a: os.path.join(DATA, *a)
N = lambda p: P(*p.split("/"))
BK = P("_backup_cw_artillery_2026-11-16")
SCRIPT = os.path.join(os.path.dirname(DATA.rstrip("/\\")), "script", "ss63")
MODELDB, EDU, EDB, TXT = (P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"),
                          P("export_descr_buildings.txt"), P("text", "export_units.txt"))
BOON = os.path.join(SCRIPT, "school_boon_data.nut")
FILES = (MODELDB, EDU, EDB, TXT, BOON)
report = []


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def wr(p, s, enc="latin-1"):
    if not DRY:
        open(p, "w", encoding=enc, newline="").write(s)


def unit_name(school, eng):
    if (school, eng) in OLD:
        return OLD[(school, eng)]
    return BURGHER_LABEL[eng] if school == "burgher" else f"{PREFIX[school]} {LABEL[eng]}"


def display(school, eng):
    return BURGHER_LABEL[eng] if school == "burgher" else f"{PREFIX[school]} {LABEL[eng]}"


def dict_of(typ):
    return "CWA_" + re.sub(r"[^A-Za-z0-9]+", "_", typ)


# ---------------------------------------------------------------- backup / restore
os.makedirs(BK, exist_ok=True)
for f in FILES:
    b = os.path.join(BK, os.path.basename(f))
    if not os.path.exists(b):
        shutil.copy2(f, b)
    if not DRY:
        shutil.copy2(b, f)

t = rd(MODELDB); count, (c0, c1), E = parse(t); D = {e['name'].lower(): e for e in E}


# ---------------------------------------------------------------- crews
def bone_centroids(m, skip_cats=("primaryactive", "secondaryactive", "shield", "ramrod", "cannon")):
    B, Pp = m.bone_idx(), m.positions()
    skip = {i for g in m.groups if g.cat.lower().startswith(skip_cats) for t in g.tris for i in t}
    out = {}
    for b in (12, 16):
        idx = [i for i in range(m.N) if B[i, 2] == b and i not in skip]
        assert len(idx) > 10, ("no body vertices on bone", b)
        out[b] = Pp[idx].mean(0)
    return out


def build_crew(school):
    entry, fac = SWORDSMEN[school]
    te = D[entry.lower()]; se = D[CREW_SRC.lower()]
    texd = {f: x for f, *x in te['tex']}; attd = {f: x for f, *x in te['att']}
    tex = texd.get(fac) or next(iter(texd.values())); att = attd.get(fac) or next(iter(attd.values()))
    tm = Mesh(N(te['lods'][0][0])); sm = Mesh(N(se['lods'][0][0]))
    assert tm.tobytes() == open(N(te['lods'][0][0]), 'rb').read()
    SUV = np.frombuffer(sm.array(0), '<f4').reshape(-1, 2)
    TUV = np.frombuffer(tm.array(0), '<f4').reshape(-1, 2).copy()
    SB = sm.bone_idx()
    sc, tc = bone_centroids(sm), bone_centroids(tm)
    delta = {b: (tc[b] - sc[b]).astype('<f4') for b in sc}
    rig = [g for g in sm.groups if g.cat in ("ramrod0", "cannon ball0")]
    assert len(rig) == 2
    moved = [tr for g in rig for tr in g.tris]
    need = sorted({i for tr in moved for i in tr})
    # source art: the crew attachment sheet (every rig triangle has u >= 0.5)
    assert (SUV[need, 0] >= 0.5).all()
    sdiff = texio.load(N(se['att'][0][1]))[0]; snorm = texio.load(N(se['att'][0][2]))[0]
    adiff, ahdr = texio.load(N(att[0])); anorm, anhdr = texio.load(N(att[1]))
    free = coverage(tm, TUV, 1, *adiff.size)
    W, H = sdiff.size
    rects = []
    for tr in moved:
        uv = SUV[list(tr)]
        x = (2 * uv[:, 0] - 1) * W; y = uv[:, 1] * H
        rects.append([x.min(), y.min(), x.max(), y.max(), set(tr)])
    PAD = 3; place = {}
    for r in sorted(islands(rects), key=lambda r: -(r[3] - r[1]) * (r[2] - r[0])):
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        TW, TH = adiff.size; spot = None
        for s in (1.0, 0.75, 0.6, 0.5):
            w, h = int(np.ceil((sx1 - sx0) * s * TW / W)), int(np.ceil((sy1 - sy0) * s * TH / H))
            for y in range(0, TH - h, 4):
                for x in range(TW - w - 1, -1, -4):
                    if free[y:y + h, x:x + w].all():
                        spot = (x, y, s, w, h); break
                if spot:
                    break
            if spot:
                break
        assert spot, (school, "no room for rig island")
        dx, dy, s, w, h = spot
        free[dy:dy + h, dx:dx + w] = False
        adiff.paste(sdiff.crop((sx0, sy0, sx1, sy1)).resize((w, h)), (dx, dy))
        paste_norm(snorm, (sx0, sy0, sx1, sy1), sdiff.size, anorm, (dx, dy), adiff.size, s * TW / W)
        for v in r[4]:
            place[v] = (sx0, sy0, sx1, sy1, dx, dy, w, h)
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        parts = sm.vertex_bytes(v)[:tm.narr]
        u, vv = np.frombuffer(parts[0], '<f4')
        sx0, sy0, sx1, sy1, dx, dy, w, h = place[v]
        px, py = (2 * u - 1) * W, vv * H
        TW, TH = adiff.size
        nx = dx + (px - sx0) / (sx1 - sx0) * w; ny = dy + (py - sy0) / (sy1 - sy0) * h
        parts[0] = np.array([0.5 + nx / (2 * TW), ny / TH], '<f4').tobytes()
        b = int(SB[v, 2])
        if b in delta:
            parts[2] = (np.frombuffer(parts[2], '<f4') + delta[b]).astype('<f4').tobytes()
        for i in range(tm.narr):
            arrays[i] += parts[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    shields = [g for g in tm.groups if g.cat.lower().startswith("shield") and g.cat.lower() != "shieldbelts"
               and not g.cat.lower().startswith("shieldpassive")]
    assert len(shields) >= 2, (school, "needs two shield groups for the rig")
    for g, src in zip(shields[:2], rig):
        g.cat, g.name = src.cat, src.name
        g.tris = [tuple(remap[i] for i in tr) for tr in src.tris]
    hidden = 0
    for g in shields[2:] + [g for g in tm.groups if g.cat.lower() == "shieldbelts"]:
        v0 = g.tris[0][0]; g.cat = "no" + g.cat; g.tris = [(v0, v0, v0)]; hidden += 1
    name = f"cw_crew_{school}"
    mesh_rel = f"{CUSTOM_REL}/{name}_lod0.mesh"
    attd_rel, attn_rel = f"{CUSTOM_REL}/{name}_att_diff.texture", f"{CUSTOM_REL}/{name}_att_norm.texture"
    if not DRY:
        tm.save(N(mesh_rel))
        r = Mesh(N(mesh_rel)); assert r.tobytes() == open(N(mesh_rel), 'rb').read()
        texio.save(N(attd_rel), adiff, ahdr); texio.save(N(attn_rel), anorm, anhdr)
    report.append(f"crew {name}: {entry} + ramrod/cannon ball ({len(need)} verts), {hidden} groups hidden, "
                  f"delta L {np.round(delta[16], 3)} R {np.round(delta[12], 3)}")
    return {'name': name, 'flag': te['flag'], 'lods': [(mesh_rel, 6400)],
            'tex': [(f,) + tuple(tex) for f in FACS], 'att': [(f, attd_rel, attn_rel, 0) for f in FACS],
            'mounts': [dict(CREW_MOUNT)], 'torch': te['torch']}


crews = {}
for school in SWORDSMEN:
    crews[school] = build_crew(school)
# polonus: the real crew mesh in the krakow swordsmen texture
se, ke = D[CREW_SRC.lower()], D[POLONUS_TEX_FROM.lower()]
ktex = next(x for f, *x in ke['tex'] if f == "commonwealth")
crews["polonus"] = {'name': "cw_crew_polonus", 'flag': se['flag'], 'lods': list(se['lods']),
                    'tex': [(f,) + tuple(ktex) for f in FACS],
                    'att': [(f,) + tuple(next(x for g, *x in se['att'] if g == "commonwealth")) for f in FACS],
                    'mounts': [{k: (list(v) if isinstance(v, list) else v) for k, v in se['mounts'][0].items()}],
                    'torch': se['torch']}
report.append("crew cw_crew_polonus: CRPFR basilisk crew mesh in the krakow swordsmen texture")
for c in crews.values():
    assert c['name'].lower() not in D, c['name']
body = t[:c0] + str(count + len(crews)) + t[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(c) for c in crews.values())
c2, _, E2 = parse(body)
assert c2 == count + len(crews) and len(E2) + 1 == c2
wr(MODELDB, body)

# ---------------------------------------------------------------- EDU
edu = rd(EDU); nl = "\r\n" if "\r\n" in edu else "\n"


def block(typ, src=None):
    m = re.search(rf"^type\s+{re.escape(typ)}\s*$.*?(?=^\s*$)", src or edu, re.M | re.S)
    return m


def set_crew(b, school):
    if school == "burgher":
        model, levels, models = BURGHER_MODELS
    else:
        model, levels, models = crews[school]['name'], "0", crews[school]['name']
    b = re.sub(r"^(soldier\s+)[^,\s]+", lambda x: x.group(1) + model, b, count=1, flags=re.M)
    b = re.sub(r"^(armour_ug_levels\s+).*$", lambda x: x.group(1) + levels, b, flags=re.M)
    b = re.sub(r"^(armour_ug_models\s+).*$", lambda x: x.group(1) + models, b, flags=re.M)
    return b


templates = {eng: block(typ).group(0) for eng, typ in TEMPLATE.items()}
for (school, eng), typ in OLD.items():          # the old units get their school's crew
    m = block(typ)
    edu = edu[:m.start()] + set_crew(m.group(0), school) + edu[m.end():]
new_units, blocks = [], []
for school in SCHOOLS:
    for eng in ENGINES:
        if (school, eng) in OLD:
            continue
        typ = unit_name(school, eng); dic = dict_of(typ)
        assert not block(typ), f"{typ} exists"
        b = "\n".join(l for l in templates[eng].replace("\r\n", "\n").split("\n") if not l.startswith(";"))
        b = re.sub(r"^type(\s+).*$", lambda x: f"type{x.group(1)}{typ}", b, count=1, flags=re.M)
        b = re.sub(r"^dictionary(\s+).*$", lambda x: f"dictionary{x.group(1)}{dic}", b, count=1, flags=re.M)
        b = set_crew(b, school)
        blocks.append(b.replace("\r\n", "\n").rstrip("\n").replace("\n", nl))
        new_units.append((school, eng, typ, dic))
edu = edu.rstrip("\r\n") + nl + nl + nl + (nl + nl).join(blocks) + nl + nl
wr(EDU, edu)
report.append(f"EDU: {len(new_units)} new artillery units, {len(OLD)} old ones re-crewed")

# ---------------------------------------------------------------- text
txt = rd(TXT, "utf-16")
for dic, name in RENAME_OLD.items():
    txt, n = re.subn(r"^\{" + dic + r"\}[^\r\n]*", "{%s}%s" % (dic, name), txt, flags=re.M)
    assert n == 1, dic
tl = []
for school, eng, typ, dic in new_units:
    tl += [f"{{{dic}}}{display(school, eng)}", f"{{{dic}_descr}}{DESC[eng]} Crewed by {CREWED_BY[school]}.",
           f"{{{dic}_descr_short}}{DESC[eng]}"]
wr(TXT, txt.rstrip("\r\n") + "\n" + "\n".join(tl) + "\n", "utf-16")

# ---------------------------------------------------------------- cards (template copies)
for school, eng, typ, dic in new_units:
    tdic = re.search(r"^dictionary\s+(\S+)", templates[eng], re.M).group(1).rstrip(";")
    for sub, pat, dst, dirs in (("units", f"#{tdic}.tga", f"#{dic}.tga", ("commonwealth", "mercs")),
                                ("unit_info", f"{tdic}_info.tga", f"{dic}_info.tga", ("commonwealth", "merc"))):
        src = next((c for c in [P("ui", sub, d, pat) for d in ("commonwealth", "mercs", "merc")] if os.path.exists(c)), None)
        assert src, (sub, pat)
        for d in dirs:
            if not DRY:
                os.makedirs(P("ui", sub, d), exist_ok=True); shutil.copy2(src, P("ui", sub, d, dst))

# ---------------------------------------------------------------- EDB
SCH_RES = {s: f"school_{s}" for s in SCHOOLS}
lines = rd(EDB).split("\n")
cr = "\r" if lines[0].endswith("\r") else ""
OLD_RE = re.compile(r'\s*recruit_pool\s+"(Empire Mortar|Arnor Serpentine|Arnor Ribault|Arnor Rockets|Arnor Cannon)"'
                    r'\s+5\s+1\s+5\s+(\d)\s+requires factions \{ commonwealth, \} and hidden_resource school_\w+\s*$')
GEN_CANNON = re.compile(r'(\s*)recruit_pool\s+"Arnor Cannon"\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+requires factions \{ commonwealth, \}\s*$')
GEN_MORTAR = re.compile(r'(\s*)recruit_pool\s+"Empire Mortar"\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+requires factions \{ commonwealth, \}'
                        r'\s+and event_counter (\w+) 1\s*$')
SIEGE_LEVELS = {"ballista_range": 0, "catapult_range": 1, "siege_works": 2,
                "c_ballista_range": 0, "c_catapult_range": 1, "c_siege_works": 2}
out, level, building, boon_lines = [], None, None, {}
i = 0
stats = {"gen_cannon": 0, "gen_cannon_dropped": 0, "gen_mortar": 0}
while i < len(lines):
    ln = lines[i]
    mb = re.match(r"\s*building\s+(\S+)", ln)
    if mb:
        building = mb.group(1)
    ml = re.match(r"\s*(\w+)\s+(city|castle)\b", ln)
    if ml:
        level = ml.group(1)
    if OLD_RE.match(ln.rstrip("\r")):
        run = []
        while i < len(lines) and OLD_RE.match(lines[i].rstrip("\r")):
            run.append(lines[i]); i += 1
        indent = re.match(r"(\s*)", run[0]).group(1)
        exp = OLD_RE.match(run[0].rstrip("\r")).group(2)
        lvl = SIEGE_LEVELS[level]
        units = []
        for school in SCHOOLS:
            for eng in ENGINES:
                if eng == "cannon" and lvl == 0:
                    continue
                u = unit_name(school, eng)
                units.append(u)
                out.append(f'{indent}recruit_pool "{u}"  5   1   5  {exp}  requires factions {{ commonwealth, }} '
                           f'and hidden_resource {SCH_RES[school]}{cr}')
        boon_lines[(building, level)] = units
        continue
    m = GEN_CANNON.match(ln.rstrip("\r"))
    if m:
        i += 1
        if level in SIEGE_LEVELS and SIEGE_LEVELS[level] == 0:
            stats["gen_cannon_dropped"] += 1
            continue
        ind, a, b, c, d = m.groups()
        for school in SCHOOLS:
            out.append(f'{ind}recruit_pool "{unit_name(school, "cannon")}"  {a}  {b}  {c}  {d}  requires factions '
                       f'{{ commonwealth, }} and hidden_resource {SCH_RES[school]}{cr}')
        stats["gen_cannon"] += 1
        continue
    m = GEN_MORTAR.match(ln.rstrip("\r"))
    if m:
        i += 1
        ind, a, b, c, d, ev = m.groups()
        for school in SCHOOLS:
            out.append(f'{ind}recruit_pool "{unit_name(school, "mortar")}"  {a}  {b}  {c}  {d}  requires factions '
                       f'{{ commonwealth, }} and event_counter {ev} 1 and hidden_resource {SCH_RES[school]}{cr}')
        stats["gen_mortar"] += 1
        continue
    out.append(ln); i += 1
assert len(boon_lines) == 6, boon_lines.keys()
left = [l for l in out if re.search(r'"(Arnor Cannon|Empire Mortar)".*requires factions \{ commonwealth, \}\s*\r?$', l)]
assert not left, left[:3]
wr(EDB, "\n".join(out))
report.append(f"EDB: boon blocks {len(boon_lines)}, generic cannon lines split {stats['gen_cannon']} "
              f"(dropped at level 1: {stats['gen_cannon_dropped']}), foundry mortar lines split {stats['gen_mortar']}")

# ---------------------------------------------------------------- school_boon_data.nut
nut = rd(BOON, "utf-8")
for (bld, lvl), units in boon_lines.items():
    lm = re.search(r'^(\s*\{ chain = "%s", level = \d+, name = "%s", units = )\[.*?\] \}' % (bld, lvl), nut, re.M)
    assert lm, (bld, lvl)
    new = lm.group(1) + "[" + ", ".join(f'["{u}", 1.0, 5.0]' for u in units) + "] }"
    nut = nut[:lm.start()] + new + nut[lm.end():]
um = re.search(r'^\s*\["Arnor Cannon"\] = \{[^\r\n]*\r?\n', nut, re.M)
ind = re.match(r"(\s*)", um.group(0)).group(1)
eol = "\r\n" if um.group(0).endswith("\r\n") else "\n"
add = ""
for school, eng, typ, dic in new_units:
    cost = re.search(r"^stat_cost\s+\d+,\s*(\d+)", templates[eng], re.M).group(1)
    add += f'{ind}["{typ}"] = {{ cats = ["gun"], excl = true, cost = {cost} }},{eol}'
nut = nut[:um.start()] + add + nut[um.start():]
wr(BOON, nut, "utf-8")

json.dump([u[2] for u in new_units], open(os.path.join(BK, "new_units.json"), "w"), indent=1)
print("\n".join(report))
print("new units:", ", ".join(u[2] for u in new_units))
print("DRY RUN" if DRY else "done")
