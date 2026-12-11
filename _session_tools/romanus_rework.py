"""Romanus rework (user spec, 2026-11-14): Romanus units re-skinned with DBM Roman models, 4 new gated units,
the rest of the temporary DBM import thrown away.
usage: python romanus_rework.py <SS6.3 mod dir> <DBM mod dir> <gun stage dir> [--dry]
  <gun stage dir> = output of: build_gunmen.py data <dir> rom_ferrata_arquebus rom_aux_archer_arquebus rom_sagittarius_arquebus
Undo: copy everything in data/_backup_romanus_rework_2026-11-14 back (paths mirror data/ and script/).
NOTE 2026-11-14: armour levels were spread to +3 per upgrade AFTER this ran (all 4 tiers written; Polonus Nobles top tier 18). After any re-run, re-apply that with _session_tools/apply_armour_spread.py."""
import sys, os, re, json, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
from modeldb import parse, emit

SS, DBM, STAGE = sys.argv[1], sys.argv[2], sys.argv[3]
DRY = "--dry" in sys.argv
SD, DD = os.path.join(SS, "data"), os.path.join(DBM, "data")
P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_romanus_rework_2026-11-14")
MODELDB, EDU, EDB, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), \
    P("export_descr_buildings.txt"), P("text", "export_units.txt")
BOON = os.path.join(SS, "script", "ss63", "school_boon_data.nut")
MAIN = os.path.join(SS, "script", "main.nut")
TAGDATA = os.path.join(SS, "script", "ss63", "legion_tag_data.nut")
CUSTOM = "unit_models/_Units/ss63_custom"
FACS = ("commonwealth", "merc", "slave")
RES = "legio_polonica"
POLONICA_LEGIONS = ("Polonia", "Lituania", "Ruthenia")

d = lambda n: "dbm_" + n.lower()
KEEP = [d(x) for x in ("Legionary_Augusta3", "Legionary_Gemina10", "Legionary_Primigenia", "Legionary_Germanica1",
                       "Legionary_Minervia", "Legionary_Italica_ug1", "Roman_Auxiliary_Swordman", "Roman_Auxiliary_Archer",
                       "Roman_Sagittarius", "Roman_Auxiliary_Cavalry", "Roman_Pretorian_Cavalry", "Roman_Auxiliary_Spearman",
                       "Legionary_Gallica3", "Legionary_Rapax", "Legionary_Fulminata", "Roman_Pretorian",
                       "Legionary_Alaudae", "Extraordinarii_Clients_Horse", "Roman_Equites")]
GUNS = ["rom_ferrata_arquebus", "rom_aux_archer_arquebus", "rom_sagittarius_arquebus"]

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()
writes = {}  # path -> (text, enc)
def wr(p, s, enc="latin-1"):
    writes[p] = (s, enc)

# ================= modeldb =================
st = rd(MODELDB)
count, (c0, c1), E = parse(st)
names = [e['name'].lower() for e in E]
assert not any(n in names for n in GUNS), "already reworked?"
for k in KEEP:
    assert k in names, ("missing kept DBM model", k)
drop = [e for e in E if e['name'].lower().startswith("dbm_") and e['name'].lower() not in KEEP]
body = st
for e in sorted(drop, key=lambda e: -e['span'][0]):
    s, t = e['span']
    while t < len(body) and body[t] in " \r\n\t":
        t += 1
    body = body[:s] + body[t:]
Ek = {e['name'].lower(): e for e in E}
# Equites tier 1 (Extraordinarii) throws javelins in DBM; the unit is a lance unit now -> spear skeleton like tier 2
ex = Ek[d("Extraordinarii_Clients_Horse")]
s, t = ex['span']
fixed = dict({k: v for k, v in ex.items() if k != 'span'})
fixed['mounts'] = [dict(Ek[d("Roman_Equites")]['mounts'][0])]
old_txt = st[s:t]
new_txt = emit(fixed).rstrip("\r\n")
assert old_txt in body
body = body.replace(old_txt, new_txt, 1)
# gun models
man = {m['name']: m for m in json.load(open(os.path.join(STAGE, "manifest.json")))}
new = []
for g in GUNS:
    m = man[g]; src = Ek[m['src_entry']]
    new.append({'name': g, 'flag': src['flag'], 'lods': [(m['mesh'], src['lods'][0][1])],
                'tex': [(f, m['body'][0], m['body'][1], m['sprite']) for f in FACS],
                'att': [(f, m['att'][0], m['att'][1], 0) for f in FACS],
                'mounts': [m['mount']], 'torch': src['torch']})
cnt = count - len(drop) + len(new)
c0b = body.index(str(count), c0 - 5)
body = body[:c0b] + str(cnt) + body[c0b + len(str(count)):]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body)
assert c2 == cnt and len(E2) + 1 == c2, (c2, len(E2))
assert {e['name'].lower() for e in E2 if e['name'].lower().startswith("dbm_")} == set(KEEP)
wr(MODELDB, body)
print(f"modeldb: -{len(drop)} DBM entries, +{len(new)} gun models, Extraordinarii -> spear skeleton; count {count} -> {cnt}")
kept_files = set()
for e in E2:
    if e['name'].lower() in KEEP or e['name'] in GUNS:
        for p, _ in e['lods']:
            kept_files.add(p.lower())
        for _, a, b, sp in e['tex']:
            kept_files |= {a.lower(), b.lower(), sp.lower()}
        for _, a, b, _ in e['att']:
            kept_files |= {a.lower(), b.lower()}

# ================= EDU =================
edu = rd(EDU)
nl = "\r\n"
a = edu.index("; ===== TEMPORARY DBM Roman test units")
b = edu.find("; ===== TEMPORARY CRPFR", a)
edu = edu[:a] + (edu[b:] if b >= 0 else "")
print("EDU: DBM test section removed")

def block_span(text, ty):
    m = re.search(r'(?m)^type\s+%s[ \t]*\r?$' % re.escape(ty), text)
    assert m, ty
    n = re.compile(r'(?m)^type\s').search(text, m.end())
    e_ = n.start() if n else len(text)
    # keep trailing comment/blank lines with the next unit
    blk = text[m.start():e_]
    lines = blk.split("\n")
    while lines and (lines[-1].strip() == "" or lines[-1].lstrip().startswith(";")):
        lines.pop()
    blk = "\n".join(lines) + "\n"
    return m.start(), m.start() + len(blk), blk

def setline(blk, key, value, after=None):
    """replace `key ...` line (first), or insert after line `after` if absent"""
    pat = re.compile(r'(?m)^%s\b[^\r\n]*' % re.escape(key))
    if pat.search(blk):
        return pat.sub(lambda _: f"{key:<17}{value}", blk, count=1)
    assert after, (key, "absent")
    m = re.compile(r'(?m)^%s\b[^\r\n]*\r?\n' % re.escape(after)).search(blk)
    return blk[:m.end()] + f"{key:<17}{value}\r\n" + blk[m.end():]

def soldier_model(blk, model):
    return re.sub(r'(?m)^(soldier\s+)[^,\s]+', lambda m: m.group(1) + model, blk, count=1)

def mixed(blk, tiers):
    """soldier + officers + armour_ug_* -> soldiers { skeleton / default / armour N } block (no officers allowed)"""
    m = re.search(r'(?m)^soldier\s+[^,\s]+,\s*([^\r\n;]*)', blk)
    nums = m.group(1).strip()
    L = [f"soldiers         {nums}", "{", f"    skeleton  {tiers[0][0]}"]
    for i, t in enumerate(tiers):
        L += ["    default" if i == 0 else f"    armour {i}", "    {"] + [f"        {x}" for x in t] + ["    }"]
    L.append("}")
    blk = blk[:m.start()] + "\r\n".join(L) + blk[m.end():]
    blk = re.sub(r'(?m)^(officer|armour_ug_levels|armour_ug_models)\b[^\n]*\n', "", blk)
    return blk

orig = {}
def edit(ty, fn):
    global edu
    s, t, blk = block_span(edu, ty)
    orig[ty] = blk
    edu = edu[:s] + fn(blk) + edu[t:]

A3, G10, PRI = d("Legionary_Augusta3"), d("Legionary_Gemina10"), d("Legionary_Primigenia")
def praetorian(blk):
    blk = soldier_model(blk, A3)
    blk = setline(blk, "armour_ug_levels", "3, 4, 5")
    return setline(blk, "armour_ug_models", f"{A3}, {G10}, {PRI}")
edit("Pretorian Guard", praetorian)
edit("Pretorian Guard bg", praetorian)

def hastati(blk):
    blk = setline(blk, "armour_ug_levels", "2, 3, 4, 5")
    return setline(blk, "armour_ug_models", "roman_legionary_i, roman_legionary_ii, roman_legionary_iii, roman_medieval_urban")
edit("Roman legion", hastati)

PRINCEPS_MIX = [d("Legionary_Germanica1"), d("Legionary_Minervia"), d("Legionary_Italica_ug1")]
edit("Veteran Legions", lambda blk: mixed(blk, [PRINCEPS_MIX, PRINCEPS_MIX]))

def inf_aux(blk):
    blk = soldier_model(blk, d("Roman_Auxiliary_Swordman"))
    return setline(blk, "armour_ug_models", d("Roman_Auxiliary_Swordman"))
edit("Roman Swordsmen of Empire", inf_aux)

def arch_aux(blk):
    blk = soldier_model(blk, d("Roman_Auxiliary_Archer"))
    blk = setline(blk, "armour_ug_levels", "1, 2")
    return setline(blk, "armour_ug_models", f"{d('Roman_Auxiliary_Archer')}, {d('Roman_Sagittarius')}")
edit("Roman Empire archers", arch_aux)

def cav_aux(blk):
    blk = soldier_model(blk, d("Roman_Auxiliary_Cavalry"))
    blk = setline(blk, "stat_pri", "13, 6, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1")
    blk = setline(blk, "stat_pri_attr", "no")
    blk = setline(blk, "stat_sec", "13, 2, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1")
    blk = setline(blk, "stat_sec_attr", "no")
    blk = setline(blk, "armour_ug_levels", "0, 1")
    return setline(blk, "armour_ug_models", f"{d('Roman_Auxiliary_Cavalry')}, {d('Roman_Pretorian_Cavalry')}")
edit("Roman Swordsmen of Empire mounted", cav_aux)

def gun_aux(blk):
    blk = soldier_model(blk, "rom_aux_archer_arquebus")
    return setline(blk, "armour_ug_models", "rom_aux_archer_arquebus, rom_aux_archer_arquebus, "
                                            "rom_sagittarius_arquebus, rom_sagittarius_arquebus")
edit("Roman Handgunners", gun_aux)

def spear_aux(blk):
    sp = d("Roman_Auxiliary_Spearman")
    blk = soldier_model(blk, sp)
    blk = setline(blk, "class", "spearmen")
    blk = setline(blk, "stat_pri", "8, 2, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1")
    blk = setline(blk, "stat_pri_attr", "spear, light_spear, spear_bonus_4")
    return setline(blk, "armour_ug_models", f"{sp}, {sp}")
edit("Roman Halberdmen", spear_aux)

def arq_man(blk):
    blk = soldier_model(blk, "rom_ferrata_arquebus")
    return setline(blk, "armour_ug_models", "rom_ferrata_arquebus, roman_medieval_arquebusiers")
edit("Roman Arquebusiers", arq_man)
print("EDU: 10 Romanus units re-modelled")

# ---- new units ----
def clone(src_ty, ty, dic, fn):
    blk = orig.get(src_ty) or block_span(edu, src_ty)[2]
    blk = re.sub(r'(?m)^type\b[^\r\n]*', f"type             {ty}", blk, count=1)
    blk = re.sub(r'(?m)^dictionary\b[^\r\n]*', f"dictionary       {dic}", blk, count=1)
    return fn(blk)
NEW = [  # type, dictionary, display, template, block fn, DBM card dict, recruit source, extra requirement, boon cats
    ("Northmen Legionnaires", "Northmen_Legionnaires", "Northmen Legionnaires", "Roman legion",
     lambda b: mixed(b, [[d("Legionary_Gallica3"), d("Legionary_Rapax")]] * 4),
     "Legionary_Gallica3", "Roman legion", "hidden_resource lore_northmen"),
    ("Dunedain Legionnaires", "Dunedain_Legionnaires", "Dunedain Legionnaires", "Veteran Legions",
     lambda b: mixed(b, [[d("Legionary_Fulminata"), d("Roman_Pretorian")]] * 2),
     "Legionary_Fulminata", "Veteran Legions", "hidden_resource lore_dunedain"),
    ("Legio Polonica", "Legio_Polonica", "Legio MMCXXXVII Polonica", "Veteran Legions",
     lambda b: setline(soldier_model(b, d("Legionary_Alaudae")), "armour_ug_models",
                       f"{d('Legionary_Alaudae')}, {d('Legionary_Alaudae')}"),
     "Legionary_Alaudae", "Veteran Legions", f"hidden_resource {RES}"),
    ("Romanus Equites", "Romanus_Equites", "Equites", "Roman Medieval Praetorian Cavalry",
     lambda b: equites(b), "Roman_Equites", "Roman Medieval Praetorian Cavalry", "hidden_resource lore_northmen"),
]
def equites(blk):
    blk = soldier_model(blk, d("Extraordinarii_Clients_Horse"))
    blk = re.sub(r'(?m)^(category\s+cavalry)[^\r\n]*', r'\1', blk, count=1)
    blk = setline(blk, "class", "heavy")
    blk = re.sub(r',\s*cantabrian_circle', "", blk)
    blk = setline(blk, "stat_pri", "21, 12, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1")
    blk = setline(blk, "stat_pri_attr", "no")
    return setline(blk, "armour_ug_models", f"{d('Extraordinarii_Clients_Horse')}, {d('Roman_Equites')}")
add = []
for ty, dic, disp, tmpl, fn, *_ in NEW:
    assert not re.search(r'(?m)^type\s+%s\s*$' % re.escape(ty), edu), ("exists", ty)
    add.append(clone(tmpl, ty, dic, fn).rstrip("\r\n"))
m = re.search(r'(?m)^; ===== TEMPORARY', edu)
ins = m.start() if m else len(edu)
edu = edu[:ins].rstrip("\r\n") + nl + nl + "; ===== Romanus school units (romanus_rework.py, 2026-11-14) =====" + nl + \
    (nl + nl).join(add) + nl + nl + edu[ins:]
wr(EDU, edu)
print("EDU: +4 units:", ", ".join(x[0] for x in NEW))

# ================= text =================
u = rd(TXT, "utf-16")
u = "\n".join(l for l in u.split("\n") if not l.lstrip("﻿").startswith("{DBM_"))
u = re.sub(r'(\{Halberdmen_pap\})Halberd Auxilia', r'\1Spear Auxilia', u)
DESCR = {
    "Northmen_Legionnaires": "Northmen raised in the Roman manner in the provinces of the North: drilled cohorts with pilum and gladius who fight like the hastati of the line.",
    "Dunedain_Legionnaires": "Dunedain who took the Roman school to heart, armed and drilled as veteran legionaries. They hold the line like the princeps.",
    "Legio_Polonica": "The legion raised in the Polish, Lithuanian and Ruthenian lands under the Roman school. Veteran legionaries, the pride of the Commonwealth's Roman tradition.",
    "Romanus_Equites": "Roman-schooled horsemen of the northern provinces. They charge with the lance and finish the fight with the sword.",
}
SHORT = {"Northmen_Legionnaires": "Line legionaries of the North.", "Dunedain_Legionnaires": "Veteran Dunedain legionaries.",
         "Legio_Polonica": "Veteran legion of the Commonwealth's eastern lands.", "Romanus_Equites": "Roman lance cavalry."}
u = u.rstrip("\r\n") + "\n" + "\n".join(
    x for ty, dic, disp, *_ in NEW for x in (f"{{{dic}}}{disp}", f"{{{dic}_descr}}{DESCR[dic]}", f"{{{dic}_descr_short}}{SHORT[dic]}")) + "\n"
wr(TXT, u, "utf-16")
print("text: DBM lines removed, Halberd Auxilia -> Spear Auxilia, +12 lines")

# ================= EDB + boon data =================
edb = rd(EDB)
hr = re.search(r'(?m)^hidden_resources[^\r\n]*', edb)
assert RES not in hr.group(0).split()
edb = edb[:hr.end()] + " " + RES + edb[hr.end():]
assert len(edb[:hr.end() + len(RES) + 1].splitlines()[-1].split()) - 1 <= 64, "too many hidden resources"
out, ins_at = [], []  # ins_at: (source unit, new unit) per inserted line, in file order
for ln in edb.split("\n"):
    out.append(ln)
    m = re.match(r'(\s*recruit_pool\s+)"([^"]+)"(.*)$', ln.rstrip("\r"))
    if m and "school_romanus" in m.group(3):
        for ty, dic, disp, tmpl, fn, card, rsrc, req in NEW:
            if m.group(2) == rsrc:
                out.append(f'{m.group(1)}"{ty}"{m.group(3)} and {req}' + ("\r" if ln.endswith("\r") else ""))
                ins_at.append((rsrc, ty))
edb = "\n".join(out)
wr(EDB, edb)
from collections import Counter
print("EDB: legio_polonica declared; recruit lines added:", dict(Counter(t for _, t in ins_at)))

boon = rd(BOON, "utf-8")
n_boon = 0
def boon_line(mm):
    global n_boon
    line = mm.group(0)
    for ty, dic, disp, tmpl, fn, card, rsrc, req in reversed(NEW):  # each insert goes right after the source
        pat = re.compile(r'\["%s", ([0-9.]+), ([0-9.]+)\]' % re.escape(rsrc))
        def rep(x):
            global n_boon
            n_boon += 1
            return x.group(0) + f', ["{ty}", {x.group(1)}, {x.group(2)}]'
        line = pat.sub(rep, line)
    return line
boon = re.sub(r'(?m)^\s*\{ chain = [^\n]*$', boon_line, boon)
assert n_boon == len(ins_at), ("boon lines out of step with EDB", n_boon, len(ins_at))
cost = {"Roman legion": 675, "Veteran Legions": 3000, "Roman Medieval Praetorian Cavalry": 3000}
srcmeta = {ty: re.search(r'\["%s"\] = (\{[^}]*\})' % re.escape(ty), boon).group(1) for ty in cost}
meta = "".join(f'    ["{ty}"] = {srcmeta[rsrc]},\n' for ty, dic, disp, tmpl, fn, card, rsrc, req in NEW)
m = re.search(r'(?m)^    \["Veteran Legions"\][^\n]*\n', boon)
boon = boon[:m.end()] + meta + boon[m.end():]
wr(BOON, boon, "utf-8")
print("school_boon_data: +%d level entries, +4 units" % n_boon)

# ================= legion tag data + main.nut =================
regs = rd(P("world", "maps", "base", "descr_regions.txt")).replace("\r", "").split("\n")
tagged = [regs[i - 1].strip() for i, l in enumerate(regs) if l.strip().startswith("legion:")
          and l.split(":", 1)[1].strip() in POLONICA_LEGIONS]
assert len(tagged) == 24, len(tagged)
if "tags" not in rd(TAGDATA, "utf-8"):  # legion_tag_data is owned by polonus_rework.py since 2026-11-14
  wr(TAGDATA, "// GENERATED by _session_tools/romanus_rework.py: provinces of the "
            + "/".join(POLONICA_LEGIONS) + " legions (descr_regions.txt).\nreturn {\n"
            + f'  res = "{RES}"\n  regions = {{\n' + "".join(f'    ["{r}"] = true,\n' for r in tagged) + "  }\n}\n", "utf-8")
mn = rd(MAIN, "utf-8")
if '"ss63.legion_tags"' not in mn:
    mn = mn.replace('"ss63.schools", ', '"ss63.legion_tags", "ss63.schools", ', 1)
    assert '"ss63.legion_tags"' in mn
wr(MAIN, mn, "utf-8")
print("legion_tags: %d provinces" % len(tagged))

# ================= write (backup first) =================
cards = []  # (src, dst)
def card_src(dic):
    for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
        for fac in ("mercs", "merc", "romani", "slave"):
            s = os.path.join(DD, "ui", sub, fac, pat % dic)
            if os.path.exists(s):
                yield sub, s
                break
RECARD = {"Pretorian_Guard": "Legionary_Augusta3", "Pretorian_Guard_bg": "Legionary_Augusta3",
          "Veteran_Legions": "Legionary_Germanica1", "Swordsmen_of_Empire_pap": "Roman_Auxiliary_Swordman",
          "Empire_archers_pap": "Roman_Auxiliary_Archer", "Swordsmen_of_Empire_mounted_pap": "Roman_Auxiliary_Cavalry",
          "Halberdmen_pap": "Roman_Auxiliary_Spearman"}
RECARD.update({dic: card for ty, dic, disp, tmpl, fn, card, *_ in NEW})
for dst_dic, src_dic in RECARD.items():
    for sub, s in card_src(src_dic):
        for fac in (("mercs", "commonwealth") if sub == "units" else ("merc", "commonwealth")):
            name = ("#%s.tga" if sub == "units" else "%s_info.tga") % dst_dic
            # existing files may differ in case (halberdmen_pap_info.tga)
            dd = P("ui", sub, fac)
            hit = [f for f in os.listdir(dd) if f.lower() == name.lower()]
            cards.append((s, os.path.join(dd, hit[0] if hit else name)))
print("cards:", len(cards), "files")

junk = [os.path.join(P("ui", sub, "commonwealth"), f) for sub in ("units", "unit_info")
        for f in os.listdir(P("ui", sub, "commonwealth")) if f.startswith(("#DBM_", "DBM_"))]
for root in (P("unit_models", "_Units", "dbm_romans"), P("unit_sprites", "Romans")):
    for dp, _, fs in os.walk(root):
        for f in fs:
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, SD).replace("\\", "/").lower()
            if rel in kept_files:
                continue
            if rel.endswith(".texture") and re.sub(r'_\d{3}\.texture$', '.spr', rel) in kept_files:
                continue  # sprite sheet of a kept .spr
            junk.append(full)
print("unused DBM files to delete:", len(junk))

if DRY:
    print("DRY RUN")
    sys.exit()
os.makedirs(BK, exist_ok=True)
for p in list(writes) + [c[1] for c in cards]:
    if os.path.exists(p):
        rel = os.path.relpath(p, SS)
        dst = os.path.join(BK, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
for p, (s, enc) in writes.items():
    open(p, "w", encoding=enc, newline="").write(s)
for f in GUNS:
    for suf in ("_lod0.mesh", "_att_diff.texture", "_att_norm.texture", "_body_diff.texture", "_body_norm.texture"):
        s = os.path.join(STAGE, f + suf)
        if os.path.exists(s):
            dst = P(*CUSTOM.split("/"), f + suf)
            assert not os.path.exists(dst), dst
            shutil.copy2(s, dst)
for s, dst in cards:
    shutil.copy2(s, dst)
for f in junk:
    os.remove(f)
for root in (P("unit_models", "_Units", "dbm_romans"), P("unit_sprites", "Romans")):
    for dp, dn, fs in sorted(os.walk(root), key=lambda x: -len(x[0])):
        if not os.listdir(dp):
            os.rmdir(dp)
print("installed; backup in", BK)
