"""Part 5 of the 2026-11-14 request: the Warhammer Empire models the Commonwealth reworks dropped come back as Imperium
of Man units, and the Imperium gets every cannon type from the start (like the Commonwealth).
usage: python imperium_restore.py <SS6.3 mod dir> [--dry]
Backup: data/_backup_imperium_restore_2026-11-14 (paths mirror the mod dir)."""
import sys, os, re, shutil, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
from modeldb import parse, emit

SS = sys.argv[1]; DRY = "--dry" in sys.argv
SD = os.path.join(SS, "data"); P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_imperium_restore_2026-11-14")
MODELDB, EDU, EDB, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), \
    P("export_descr_buildings.txt"), P("text", "export_units.txt")
OLD_EDU = P("_backup_burgher_rework_2026-11-14", "data", "export_descr_unit.txt")   # Burgher units as they were
rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()
writes = {}
def wr(p, s, enc="latin-1"):
    writes[p] = (s, enc)

def block(text, ty):
    m = re.search(r'(?m)^type\s+%s[ \t]*\r?$' % re.escape(ty), text)
    assert m, ty
    n = re.compile(r'(?m)^type\s').search(text, m.end())
    lines = text[m.start():n.start() if n else len(text)].split("\n")
    while lines and (lines[-1].strip() == "" or lines[-1].lstrip().startswith(";")):
        lines.pop()
    return "\n".join(lines) + "\n"
def setline(b, key, value):
    pat = re.compile(r'(?m)^%s\b[^\r\n]*' % re.escape(key))
    assert pat.search(b), key
    return pat.sub(lambda _: f"{key:<17}{value}", b, count=1)

old = rd(OLD_EDU); edu = rd(EDU)
# new type, dictionary, display, source block (old EDU unless "cur:"), models (armour tiers), card source dict, Imperial template
O = "Swordsmen_of_Empire"
UNITS = [
 ("Ostland Swordsmen", "Ostland_Swordsmen", "Ostland Swordsmen", "Swordsmen of Empire", ["Swordsmen_of_Empire_ost"], "Swordsmen_of_Empire", "Imperial Swordsmen"),
 ("Ostland Veteran Swordsmen", "Ostland_Veteran_Swordsmen", "Ostland Veteran Swordsmen", "Swordsmen of Empire Hv", ["Swordsmen_of_Empire_ost_hv"], "Swordsmen_of_Empire_Hv", "Imperial Greatswords"),
 ("Ostland Halberdiers", "Ostland_Halberdiers", "Ostland Halberdiers", "Halberdmen", ["Halberdmen_ost"], "Halberdmen", "Imperial Halberdiers"),
 ("Ostland Veteran Halberdiers", "Ostland_Veteran_Halberdiers", "Ostland Veteran Halberdiers", "Halberdmen Hv", ["Halberdmen_ost_hv"], "Halberdmen_Hv", "Imperial State Halberdiers"),
 ("Ostland Heavy Spearmen", "Ostland_Heavy_Spearmen", "Ostland Heavy Spearmen", "Ostland spearman", ["Ostland_spearman", "Ostland_spearman_ug1"], "Ostland_spearman", "Imperial Spearmen"),
 ("Ostland Archers", "Ostland_Archers", "Ostland Archers", "Empire archers", ["Empire_archers_ost"], "Empire_archers", "Imperial Archers"),
 ("Ostland Handgunners", "Ostland_Handgunners", "Ostland Handgunners", "Handgunners", ["Handgunners_ost"], "Handgunners", "Imperial Handgunners"),
 ("Ostland Veteran Handgunners", "Ostland_Veteran_Handgunners", "Ostland Veteran Handgunners", "Handgunners Hv", ["Handgunners_ost_hv"], "Handgunners_Hv", "Imperial Ironsides"),
 ("Ostland Mounted Swordsmen", "Ostland_Mounted_Swordsmen", "Ostland Mounted Swordsmen", "Swordsmen of Empire mounted", ["Swordsmen_of_Empire_ug3_ost"], "Swordsmen_of_Empire_mounted", "Imperial Mounted Swordsmen"),
 ("Ostland Mounted Veterans", "Ostland_Mounted_Veterans", "Ostland Mounted Veterans", "Swordsmen of Empire mounted Hv", ["Swordsmen_of_Empire_ug3_ost_hv"], "Swordsmen_of_Empire_mounted_Hv", "Imperial Mounted Swordsmen"),
 ("Middenland Swordsmen", "Middenland_Swordsmen", "Middenland Swordsmen", "Swordsmen of Empire", ["Swordsmen_of_Empire_mid"], "Swordsmen_of_Empire_mid", "Imperial Swordsmen"),
 ("Middenland Halberdiers", "Middenland_Halberdiers", "Middenland Halberdiers", "Halberdmen", ["Halberdmen_mid"], "Halberdmen_mid", "Imperial Halberdiers"),
 ("Middenland Archers", "Middenland_Archers", "Middenland Archers", "Empire archers", ["Empire_archers_mid"], "Empire_archers_mid", "Imperial Archers"),
 ("Stirland Swordsmen", "Stirland_Swordsmen", "Stirland Swordsmen", "Swordsmen of Empire", ["Swordsmen_of_Empire_stir"], "Swordsmen_of_Empire_stir", "Imperial Swordsmen"),
 ("Stirland Halberdiers", "Stirland_Halberdiers", "Stirland Halberdiers", "Halberdmen", ["Halberdmen_stir"], "Halberdmen_stir", "Imperial Halberdiers"),
 ("Stirland Archers", "Stirland_Archers", "Stirland Archers", "Empire archers", ["Empire_archers_stir"], "Empire_archers_stir", "Imperial Archers"),
 ("Sigmarite Temple Swordsmen", "Sigmarite_Temple_Swordsmen", "Sigmarite Temple Swordsmen", "Swordsmen of Empire", ["Swordsmen_of_Empire_pap"], "Swordsmen_of_Empire_pap", "Imperial Swordsmen"),
 ("Sigmarite Temple Halberdiers", "Sigmarite_Temple_Halberdiers", "Sigmarite Temple Halberdiers", "Halberdmen", ["Halberdmen_pap"], "Halberdmen_pap", "Imperial Halberdiers"),
 ("Sigmarite Temple Archers", "Sigmarite_Temple_Archers", "Sigmarite Temple Archers", "Empire archers", ["Empire_archers_pap"], "Empire_archers_pap", "Imperial Archers"),
 ("Sigmarite Temple Handgunners", "Sigmarite_Temple_Handgunners", "Sigmarite Temple Handgunners", "Handgunners", ["Handgunners_pap"], "Handgunners_pap", "Imperial Handgunners"),
 ("Reiksguard Knights", "Reiksguard_Knights", "Reiksguard Knights", "Reiksguard", ["reiksguard"], "Reiksguard", "Imperial Knights"),
 ("Knights of Origo", "Knights_of_Origo_Imperial", "Knights of Origo", "Knights of origo", ["Knights_of_origo"], "Knights_of_origo", "Imperial Greatswords"),
 ("Kislev Winged Lancers", "Kislev_Winged_Lancers", "Kislev Winged Lancers", "Kislev Grifon legio", ["Kislev_Winged"], "Kislev_Grifon_legio", "Imperial Spear Knights"),
 # cannons: every type, available from the start next to Imperial Cannon
 ("Ostland Great Cannon", "Ostland_Great_Cannon", "Ostland Great Cannon", "Arnor Cannon", ["arnor_cannon_crew_ost"], "Arnor_Cannon", "Imperial Cannon"),
 ("Imperial Serpentine", "Imperial_Serpentine", "Imperial Serpentine", "cur:Arnor Serpentine", None, "Arnor_Serpentine", "Imperial Cannon"),
 ("Imperial Ribault", "Imperial_Ribault", "Imperial Ribault", "cur:Arnor Ribault", None, "Arnor_Ribault", "Imperial Cannon"),
 ("Imperial Rocket Battery", "Imperial_Rocket_Battery", "Imperial Rocket Battery", "cur:Arnor Rockets", None, "Arnor_Rockets", "Imperial Cannon"),
]
CANNON_LINES = ["Imperial Mortar"]   # existing Imperium unit with no recruitment line at all: goes next to Imperial Cannon too

used_models = set(); add = []; txt = []
for ty, dic, disp, src, models, card, tmpl in UNITS:
    assert not re.search(r'(?m)^type\s+%s\s*$' % re.escape(ty), edu), ("exists", ty)
    b = block(edu, src[4:]) if src.startswith("cur:") else block(old, src)
    b = re.sub(r'(?m)^type\b[^\r\n]*', f"type             {ty}", b, count=1)
    b = re.sub(r'(?m)^dictionary\b[^\r\n]*', f"dictionary       {dic}", b, count=1)
    b = re.sub(r'(?m)^(officer)\b[^\n]*\n', "", b)                       # Imperial units carry no officers
    b = setline(b, "ownership", "imperium")
    a = re.search(r'(?m)^(attributes\s+)([^;\r\n]*)', b)
    at = [x.strip() for x in a.group(2).split(",") if x.strip() and x.strip() not in ("mercenary_unit", "general_unit")]
    b = b[:a.start()] + a.group(1) + ", ".join(at) + b[a.end():]
    if models:
        chain = (models + [models[-1]] * 4)[:4]
        b = re.sub(r'(?m)^(soldier\s+)[^,\s]+', lambda m: m.group(1) + chain[0], b, count=1)
        base = int(re.search(r'(?m)^armour_ug_levels\s+(\d+)', b).group(1))
        b = setline(b, "armour_ug_levels", ", ".join(str(base + 3 * i) for i in range(4)))   # user rule: +3 per upgrade
        b = setline(b, "armour_ug_models", ", ".join(chain))
    for m in re.findall(r'(?m)^soldier\s+([^,\s]+)', b):
        used_models.add(m.lower())
    mm = re.search(r'(?m)^armour_ug_models\s+([^;\r\n]*)', b)
    if mm:
        used_models |= {x.strip().lower() for x in mm.group(1).split(",")}
    add.append(b.rstrip("\r\n"))
    txt += [f"{{{dic}}}{disp}", f"{{{dic}_descr}}{disp} of the Empire, marching under the banner of the Imperium of Man.",
            f"{{{dic}_descr_short}}{disp}."]
mk = re.search(r'(?m)^; ===== TEMPORARY', edu)
ins = mk.start() if mk else len(edu)
edu = edu[:ins].rstrip("\r\n") + "\r\n\r\n; ===== Imperium of Man: restored Empire units (imperium_restore.py, 2026-11-14) =====\r\n" + \
    "\r\n\r\n".join(add) + "\r\n\r\n" + edu[ins:]
wr(EDU, edu)
print("EDU: +%d Imperium units" % len(add))

# modeldb: give every model used an imperium texture row (copy of the commonwealth/merc one)
st = rd(MODELDB); count, (c0, c1), E = parse(st)
body = st; nfix = 0
for e in sorted(E, key=lambda e: -e['span'][0]):
    if e['name'].lower() not in used_models:
        continue
    if any(t[0] == "imperium" for t in e['tex']):
        continue
    src = next((t for t in e['tex'] if t[0] == "commonwealth"), next((t for t in e['tex'] if t[0] == "merc"), e['tex'][0]))
    e2 = {k: v for k, v in e.items() if k != 'span'}
    e2['tex'] = e['tex'] + [("imperium",) + tuple(src[1:])]
    if e['att']:
        sa = next((t for t in e['att'] if t[0] == "commonwealth"), next((t for t in e['att'] if t[0] == "merc"), e['att'][0]))
        e2['att'] = e['att'] + [("imperium",) + tuple(sa[1:])]
    s, t = e['span']
    body = body[:s] + emit(e2).rstrip("\r\n") + body[t:]
    nfix += 1
c2, _, E2 = parse(body)
assert c2 == count and len(E2) == len(E)
missing = used_models - {e['name'].lower() for e in E2}
assert not missing, missing
wr(MODELDB, body)
print("modeldb: imperium texture rows added to", nfix, "models")

# EDB: each new unit is recruited wherever its Imperial template is (same pool numbers and requirements)
edb = rd(EDB)
lines = edb.split("\n"); out = []; n_new = {}
templates = {}
for ty, dic, disp, src, models, card, tmpl in UNITS:
    templates.setdefault(tmpl, []).append(ty)
for c in CANNON_LINES:
    templates.setdefault("Imperial Cannon", []).append(c)
for ln in lines:
    out.append(ln)
    m = re.match(r'(\s*recruit_pool\s+)"([^"]+)"(.*)$', ln.rstrip("\r"))
    if m and m.group(2) in templates and "imperium" in m.group(3):
        for ty in templates[m.group(2)]:
            out.append(f'{m.group(1)}"{ty}"{m.group(3)}' + ("\r" if ln.endswith("\r") else ""))
            n_new[ty] = n_new.get(ty, 0) + 1
miss = [ty for v in templates.values() for ty in v if ty not in n_new]
assert not miss, ("no Imperial template line for", miss)
edb = "\n".join(out)
wr(EDB, edb)
print("EDB: new imperium lines", sum(n_new.values()), "for", len(n_new), "units")

# the Commonwealth school boons check the LAST n lines of each building level; make sure nothing moved
boon = rd(os.path.join(SS, "script", "ss63", "school_boon_data.nut"), "utf-8")
bad = 0
for mo in re.finditer(r'\{ chain = "(\w+)", level = (\d+), name = "(\w+)", units = (\[.*?\]) \}', boon):
    chain, lvl, name, units = mo.groups()
    U = re.findall(r'\["([^"]+)", [0-9.]+, [0-9.]+\]', units)
    bm = re.search(r'(?ms)^building\s+%s\b.*?^\s*%s\b[^\n]*\n\s*\{(.*?)\n\s*\}' % (chain, name), edb)
    if bm:
        cap = bm.group(1); cap = cap[cap.find('capability'):]
        if re.findall(r'recruit_pool\s+"([^"]+)"', cap)[-len(U):] != U:
            bad += 1; print("  boon/EDB mismatch:", chain, name)
assert bad == 0

# text
u = rd(TXT, "utf-16")
assert "{Ostland_Swordsmen}" not in u
wr(TXT, u.rstrip("\r\n") + "\n" + "\n".join(txt) + "\n", "utf-16")

# cards: the pre-rework cards (backups), else the live ones
def find_card(sub, name):
    pats = glob.glob(P("_backup_*", "**", "ui", sub, "*", name), recursive=True)
    pats = [p for p in pats if os.path.basename(p).lower() == name.lower()]
    if pats:
        return sorted(pats)[0]
    for fac in ("commonwealth", "mercs", "merc"):
        d = P("ui", sub, fac)
        if os.path.isdir(d):
            h = [f for f in os.listdir(d) if f.lower() == name.lower()]
            if h:
                return os.path.join(d, h[0])
cards = []
for ty, dic, disp, src, models, card, tmpl in UNITS:
    for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
        s = find_card(sub, pat % card)
        if s:
            cards.append((s, P("ui", sub, "imperium", pat % dic)))
        else:
            print("  WARN no card", sub, card)
print("cards:", len(cards))

if DRY:
    print("DRY RUN"); sys.exit()
os.makedirs(BK, exist_ok=True)
for p in writes:
    d = os.path.join(BK, os.path.relpath(p, SS))
    os.makedirs(os.path.dirname(d), exist_ok=True)
    if not os.path.exists(d):
        shutil.copy2(p, d)
for p, (s, enc) in writes.items():
    open(p, "w", encoding=enc, newline="").write(s)
for s, d in cards:
    shutil.copy2(s, d)
open(os.path.join(BK, "copied_files.txt"), "w").write("\n".join(os.path.relpath(d, SD) for _, d in cards))
print("installed; backup in", BK)
