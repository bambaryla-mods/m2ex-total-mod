"""Burgher rework (user spec, 2026-11-14): Burgher units re-skinned with CRPFR German units as HRE + Brandenburg
mixes (Order Cavalry: Teutonic Order), weapons changed where the spec changes the troop type, 4 units deleted.
usage: python burgher_rework.py <SS6.3 mod dir> <CRPFR mod dir> [--dry]
Undo: copy everything in data/_backup_burgher_rework_2026-11-14 back (paths mirror the mod dir), delete
data/unit_models/_Units/crpfr_burgher and the files in that backup's copied_files.txt."""
import sys, os, re, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
from modeldb import parse, emit, Reader

SS, CR = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
SD, CD = os.path.join(SS, "data"), os.path.join(CR, "data")
P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_burgher_rework_2026-11-14")
MODELDB, EDU, EDB, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), \
    P("export_descr_buildings.txt"), P("text", "export_units.txt")
STRAT = P("world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
SCR = os.path.join(SS, "script", "ss63")
BOON, BGDATA, UPG = [os.path.join(SCR, f) for f in ("school_boon_data.nut", "bodyguard_data.nut", "unit_upgrade_data.nut")]
CREL = "unit_models/_Units/crpfr_burgher"
FACS = ("commonwealth", "merc", "slave")
GERMAN = {"hre": "hre", "france": "brand"}          # CRPFR slot -> tag (france slot = Brandenburg)
DELETE = ["dismounted Reiksguard bg", "Kislev Grifon legio bg", "Halberdmen Hv", "Reiksguard bg"]
STRAT_SWAP = {"Kislev Grifon legio bg": "Kislev Grifon legio", "Reiksguard bg": "Reiksguard"}   # user: the non-bg units

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()
writes = {}
def wr(p, s, enc="latin-1"):
    writes[p] = (s, enc)

# ================= CRPFR models =================
ct = rd(os.path.join(CD, "unit_models", "battle_models.modeldb"))
def crp_entry(name):
    m = re.search(r'(?mi)^%d %s ?\r?\n' % (len(name), re.escape(name)), ct)   # FIRST definition (the game's)
    assert m, name
    r = Reader(ct); r.p = m.start()
    e = {'name': r.str(), 'flag': r.tok()}; n = r.int()
    e['lods'] = [(r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['tex'] = {x[0]: x for x in [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]}
    n = r.int(); e['att'] = {x[0]: x for x in [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]}
    n = r.int(); e['mounts'] = []
    for _ in range(n):
        q = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
        q['pri'] = [r.str() for _ in range(r.int())]; q['sec'] = [r.str() for _ in range(r.int())]
        e['mounts'].append(q)
    e['torch'] = [r.tok() for _ in range(7)]
    return e
files = {}
def remap(path):
    rel = path.replace("\\", "/")
    if not rel or not os.path.exists(os.path.join(CD, rel)):
        return rel
    if rel.lower().startswith("unit_sprites/"):
        dst = rel if not os.path.exists(P(rel)) else "unit_sprites/crpfr/" + rel.split("/", 1)[1]
    else:
        dst = f"{CREL}/{rel.split('/', 1)[1]}"
    files[rel] = dst
    return dst
st = rd(MODELDB)
count, (c0, c1), E = parse(st)
have = {e['name'].lower() for e in E}
skel_idx = rd(P("animations", "skeletons.idx")).lower()
new = []
def models(src, short, facs=GERMAN):
    e = crp_entry(src)
    for q in e['mounts']:
        for k in ('pskel', 'sskel'):
            assert not q[k] or q[k].lower() in skel_idx, ("skeleton missing", src, q[k])
    out = []
    for fac, tag in facs.items():
        t = e['tex'][fac]; a = e['att'].get(fac) or next(iter(e['att'].values()))
        name = f"crp_{short}_{tag}"
        assert name not in have, ("already installed", name)
        new.append({'name': name, 'flag': e['flag'], 'lods': [(remap(p), d) for p, d in e['lods']],
                    'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
                    'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS],
                    'mounts': e['mounts'], 'torch': e['torch']})
        out.append(name)
    return out

M = {}
for short, src in [("ils0", "imperial_light_swordsmen"), ("ils1", "imperial_light_swordsmen_ug1"),
                   ("sgsw0", "sergeants_swordsmen"), ("sgsw1", "sergeants_swordsmen_ug1"), ("sgsw2", "sergeants_swordsmen_ug2"),
                   ("spmil0", "Spear_Militia"), ("spmil1", "Spear_Militia_ug1"), ("spmil2", "Spear_Militia_ug2"), ("spmil3", "Spear_Militia_ug3"),
                   ("ahalb0", "armoured_halberdiers"), ("ahalb1", "armoured_halberdiers_ug1"),
                   ("dimpg0", "dismounted_imperial_guard"), ("dimpg1", "dismounted_imperial_guard_ug1"), ("gothsw", "gothic_swordsmen"),
                   ("impg0", "imperial_guard"), ("impg1", "imperial_guard_ug1"), ("gothkn", "Gothic_Knights"),
                   ("gfoot1", "german_footmen_ug1"), ("macei1", "mace_infantry_ug1"), ("macei2", "mace_infantry_ug2"), ("impmace", "imperial_macemen"),
                   ("parch0", "Peasant_Archers"), ("parch1", "Peasant_Archers_ug1"), ("parch2", "Peasant_Archers_ug2"), ("imparch", "imperial_archers"),
                   ("xmil0", "Crossbow_Militia"), ("xmil1", "Crossbow_Militia_ug1"), ("xmil2", "Crossbow_Militia_ug2"),
                   ("pavx0", "Pavise_Crossbowmen"), ("pavx1", "Pavise_Crossbowmen_ug1"), ("imphx", "imperial_heavy_crossbowmen"),
                   ("mxbow0", "Mounted_Crossbowmen"), ("mxbow1", "Mounted_Crossbowmen_ug1"),
                   ("reit0", "Reiters"), ("reit1", "Reiters_ug1")]:
    M[short] = models(src, short)
for short, src in [("ordcav0", "order_cavalry"), ("ordcav1", "order_cavalry_ug1"), ("ordcav2", "order_cavalry_ug2")]:
    M[short] = models(src, short, {"teutonic_order": "teut"})
for short, src in [("basil0", "NE_Basilisk_Crew"), ("basil1", "NE_Basilisk_Crew_ug1")]:
    M[short] = models(src, short, {"hre": "hre"})          # engine crew: one colour, no mixed block on an engine unit
body = st[:c0] + str(count + len(new)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2
wr(MODELDB, body)
print("modeldb: +%d CRPFR models; %d files" % (len(new), len(files)))

# ================= EDU =================
edu = rd(EDU)
def block_span(text, ty):
    m = re.search(r'(?m)^type\s+%s[ \t]*\r?$' % re.escape(ty), text)
    assert m, ty
    n = re.compile(r'(?m)^type\s').search(text, m.end())
    blk = text[m.start():n.start() if n else len(text)]
    lines = blk.split("\n")
    while lines and (lines[-1].strip() == "" or lines[-1].lstrip().startswith(";")):
        lines.pop()
    blk = "\n".join(lines) + "\n"
    return m.start(), m.start() + len(blk), blk
def setline(blk, key, value):
    pat = re.compile(r'(?m)^%s\b[^\r\n]*' % re.escape(key))
    assert pat.search(blk), key
    return pat.sub(lambda _: f"{key:<17}{value}", blk, count=1)
def attrs(blk, drop=(), add=()):
    m = re.search(r'(?m)^(attributes\s+)([^;\r\n]*)', blk)
    a = [x.strip() for x in m.group(2).split(",") if x.strip() and x.strip() not in drop]
    a += [x for x in add if x not in a]
    return blk[:m.start()] + m.group(1) + ", ".join(a) + blk[m.end():]
def mixed(blk, tiers):
    tiers = (tiers + [tiers[-1]] * 4)[:4]               # every unit gets 3 upgrades (M2EX universal gating)
    m = re.search(r'(?m)^soldier\s+[^,\s]+,\s*([^\r\n;]*)[^\n]*\n', blk)
    L = [f"soldiers         {m.group(1).strip()}", "{", f"    skeleton  {tiers[0][0]}"]
    for i, t in enumerate(tiers):
        L += ["    default" if i == 0 else f"    armour {i}", "    {"] + [f"        {x}" for x in t] + ["    }"]
    L.append("}")
    blk = blk[:m.start()] + "\r\n".join(L) + "\r\n" + blk[m.end():]
    return re.sub(r'(?m)^(officer|armour_ug_levels|armour_ug_models)\b[^\n]*\n', "", blk)
def single(blk, chain):
    """non-mixed: +3 armour per upgrade, all 4 tiers written (user rule 2026-11-14)"""
    chain = (chain + [chain[-1]] * 4)[:4]
    blk = re.sub(r'(?m)^(soldier\s+)[^,\s]+', lambda m: m.group(1) + chain[0], blk, count=1)
    base = int(re.search(r'(?m)^armour_ug_levels\s+(\d+)', blk).group(1))
    blk = setline(blk, "armour_ug_levels", ", ".join(str(base + 3 * i) for i in range(4)))
    return setline(blk, "armour_ug_models", ", ".join(chain))
def edit(ty, fn):
    global edu
    s, t, blk = block_span(edu, ty)
    edu = edu[:s] + fn(blk) + edu[t:]

edit("Swordsmen of Empire", lambda b: mixed(b, [M["ils0"], M["ils1"]]))
edit("Swordsmen of Empire Hv", lambda b: mixed(b, [M["sgsw0"], M["sgsw1"], M["sgsw2"]]))
def city_guard(b):                                       # halberds -> spear militia
    b = mixed(b, [M["spmil0"], M["spmil1"], M["spmil2"], M["spmil3"]])
    b = setline(b, "class", "spearmen")
    b = setline(b, "stat_pri", "7, 3, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1")
    return setline(b, "stat_pri_attr", "spear, spear_bonus_8")
edit("Halberdmen", city_guard)
def army_spears(b):                                      # spears -> armoured halberdiers
    b = mixed(b, [M["ahalb0"], M["ahalb1"]])
    b = setline(b, "class", "heavy")
    b = setline(b, "stat_pri", "13, 7, no, 0, 0, melee, melee_blade, piercing, axe, 25, 1")
    return setline(b, "stat_pri_attr", "ap, spear_bonus_4")
edit("Ostland spearman", army_spears)
edit("dismounted Reiksguard", lambda b: mixed(b, [M["dimpg0"], M["dimpg1"], M["dimpg1"], M["gothsw"]]))
edit("Reiksguard", lambda b: mixed(b, [M["impg0"], M["impg1"], M["impg1"], M["gothkn"]]))
def order_knights(b):
    b = single(b, [M["ordcav0"][0], M["ordcav1"][0], M["ordcav2"][0]])
    b = setline(b, "class", "heavy")
    return setline(b, "mount", "heavy horse")
edit("Kislev Grifon legio", order_knights)
def foot_order(b):
    b = mixed(b, [M["gfoot1"], M["macei1"], M["macei2"], M["impmace"]])
    b = setline(b, "stat_pri", "27, 4, no, 0, 0, melee, melee_blade, blunt, mace, 0, 1")
    return setline(b, "stat_pri_attr", "ap")
edit("Knights of origo", foot_order)
edit("Empire archers", lambda b: mixed(b, [M["parch0"], M["parch1"], M["parch2"], M["imparch"]]))
def keep_guard(b):                                       # handguns -> crossbows
    b = mixed(b, [M["xmil0"], M["xmil1"], M["xmil2"]])
    b = setline(b, "stat_pri", "7, 0, crossbow_bolt, 120, 25, missile, missile_mechanical, piercing, none, 0, 1")
    b = setline(b, "stat_pri_attr", "ap")
    return attrs(b, drop=("gunmen", "gunpowder_unit", "cannot_skirmish"))
edit("Handgunners", keep_guard)
def army_xbows(b):
    b = mixed(b, [M["pavx0"], M["pavx1"], M["imphx"]])
    b = setline(b, "stat_pri", "19, 11, steel_crossbow_bolt, 160, 25, missile, missile_mechanical, piercing, none, 0, 1")
    b = setline(b, "stat_pri_attr", "ap")
    return attrs(b, drop=("gunmen", "gunpowder_unit", "cannot_skirmish"))
edit("Handgunners Hv", army_xbows)
def mounted_xbows(b):
    b = mixed(b, [M["mxbow0"], M["mxbow1"]])
    b = setline(b, "class", "missile")
    b = setline(b, "stat_pri", "7, 1, crossbow_bolt, 120, 25, missile, missile_mechanical, piercing, none, 0, 1")
    b = setline(b, "stat_pri_attr", "ap")
    return setline(b, "stat_sec", "7, 6, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1")
edit("Swordsmen of Empire mounted", mounted_xbows)
def reiters(b):
    b = mixed(b, [M["reit0"], M["reit1"]])
    b = setline(b, "class", "missile")
    b = setline(b, "stat_pri", "20, 3, pistol_bullet, 45, 15, missile, missile_gunpowder, piercing, none, musket_shot_set, 0, 1")
    b = setline(b, "stat_pri_attr", "ap")
    b = setline(b, "stat_sec", "30, 9, no, 0, 0, melee, melee_blade, piercing, spear, 0, 1")
    return attrs(b, add=("gunpowder_unit",))
edit("Swordsmen of Empire mounted Hv", reiters)
edit("Arnor Cannon", lambda b: single(b, [M["basil0"][0], M["basil1"][0]]))
for ty in DELETE:
    s, t, blk = block_span(edu, ty)
    edu = edu[:s] + edu[t:]
wr(EDU, edu)
print("EDU: 14 Burgher units re-modelled; deleted", DELETE)

# ================= text =================
u = rd(TXT, "utf-16")
for key, name in (("Kislev_Grifon_legio", "The Knights of the Order"), ("Knights_of_origo", "The Foot Knights of the Order"),
                  ("Handgunners_Hv", "Army Crossbows"), ("Arnor_Cannon", "Polonorum Basilisk")):
    u, n = re.subn(r'(\{%s\})[^\r\n]*' % key, lambda m: m.group(1) + name, u, count=1)
    assert n == 1, key
wr(TXT, u, "utf-16")

# ================= EDB + boons (delete lines) =================
edb = rd(EDB)
out, dropped = [], []
for ln in edb.split("\n"):
    m = re.match(r'\s*recruit_pool\s+"([^"]+)"', ln)
    if m and m.group(1) in DELETE:
        dropped.append(m.group(1)); continue
    out.append(ln)
edb = "\n".join(out)
wr(EDB, edb)
boon = rd(BOON, "utf-8")
nd = 0
for ty in DELETE:
    for pat in (r'\["%s", [0-9.]+, [0-9.]+\], ?' % re.escape(ty), r', ?\["%s", [0-9.]+, [0-9.]+\]' % re.escape(ty)):
        boon, k = re.subn(pat, "", boon); nd += k
    boon = re.sub(r'(?m)^    \["%s"\] = \{[^\n]*\n' % re.escape(ty), "", boon)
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
wr(BOON, boon, "utf-8")
from collections import Counter
print("EDB: deleted lines", dict(Counter(dropped)), "| boon entries -%d" % nd)

# ================= bodyguard window, upgrade chains, descr_strat =================
if os.path.exists(BGDATA):   # bodyguard_data.nut deleted 2026-11-29 (bodyguard_lines.py): skip this step
    bg = rd(BGDATA, "utf-8")
    for ty in DELETE:
        bg = re.sub(r',\s*"%s"' % re.escape(ty), "", bg); bg = re.sub(r'"%s",\s*' % re.escape(ty), "", bg)
    assert not any(f'"{ty}"' in bg for ty in DELETE)
    wr(BGDATA, bg, "utf-8")
up = rd(UPG, "utf-8")
nxt = re.search(r'(?m)^\s*"Halberdmen Hv" : "([^"]+)"', up).group(1)
up = re.sub(r'(?m)^(\s*"[^"]+" : )"Halberdmen Hv"', lambda m: m.group(1) + f'"{nxt}"', up)   # X -> Halberdmen Hv -> Y  =>  X -> Y
up = re.sub(r'(?m)^\s*"Halberdmen Hv" : [^\n]*\n', "", up)
assert '"Halberdmen Hv"' not in up
wr(UPG, up, "utf-8")
sd = rd(STRAT)
ns = 0
for old, newu in STRAT_SWAP.items():
    sd, k = re.subn(r'(?m)^(unit\s+)%s(\s+exp)' % re.escape(old), lambda m: m.group(1) + newu + m.group(2), sd); ns += k
assert not any(re.search(r'(?m)^unit\s+%s\s' % re.escape(ty), sd) for ty in DELETE)
wr(STRAT, sd)
print("bodyguard_data cleaned; upgrade chain Halberdmen -> %s; descr_strat: %d general unit(s) -> non-bg" % (nxt, ns))

# ================= cards (CRPFR HRE) =================
cedu = rd(os.path.join(CD, "export_descr_unit.txt"))
def cdic(ty):
    return re.search(r'(?m)^type\s+%s\s*\r?\n(?:[^\n]*\n)*?dictionary\s+(\S+)' % re.escape(ty), cedu).group(1)
CARDS = {"Swordsmen_of_Empire": "Imperial Light Swordsmen", "Swordsmen_of_Empire_Hv": "Sergeant Swordsmen",
         "Halberdmen": "Spear Militia", "Ostland_spearman": "Armoured Halberdiers",
         "dismounted_Reiksguard": "Dismounted Imperial Guard", "Reiksguard": "Imperial Guard",
         "Kislev_Grifon_legio": "Order Cavalry", "Knights_of_origo": "Mace Infantry", "Empire_archers": "Peasant Archers",
         "Handgunners": "Crossbow Militia", "Handgunners_Hv": "Pavise Crossbowmen",
         "Swordsmen_of_Empire_mounted": "Mounted Crossbowmen", "Swordsmen_of_Empire_mounted_Hv": "Reiters",
         "Arnor_Cannon": "NE Basilisk"}
cards = []
for dst, srcty in CARDS.items():
    sdic = cdic(srcty)
    for sub, pat, facs in (("units", "#%s.tga", ("mercs", "commonwealth")), ("unit_info", "%s_info.tga", ("merc", "commonwealth"))):
        hit = None
        for fac in ("hre", "teutonic_order", "france", "mercs", "merc"):
            sdir = os.path.join(CD, "ui", sub, fac)
            if os.path.isdir(sdir):
                h = [f for f in os.listdir(sdir) if f.lower() == (pat % sdic).lower()]
                if h:
                    hit = os.path.join(sdir, h[0]); break
        if not hit:
            print("  WARN no card", sub, srcty); continue
        for fac in facs:
            dd = P("ui", sub, fac); name = pat % dst
            ex = [f for f in os.listdir(dd) if f.lower() == name.lower()]
            cards.append((hit, os.path.join(dd, ex[0] if ex else name)))
print("cards:", len(cards))

if DRY:
    print("DRY RUN"); sys.exit()
os.makedirs(BK, exist_ok=True)
for p in list(writes) + [c[1] for c in cards]:
    if os.path.exists(p):
        dst = os.path.join(BK, os.path.relpath(p, SS))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
for p, (s, enc) in writes.items():
    open(p, "w", encoding=enc, newline="").write(s)
copied = []
for s, d in files.items():
    src, dst = os.path.join(CD, s), P(d)
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); copied.append(d)
    if s.lower().endswith(".spr"):
        for i in range(10):
            tx = f"{src[:-4]}_{i:03d}.texture"
            if os.path.exists(tx):
                dd = os.path.join(os.path.dirname(dst), os.path.basename(tx))
                shutil.copy2(tx, dd); copied.append(os.path.relpath(dd, SD))
for s, d in cards:
    shutil.copy2(s, d); copied.append(os.path.relpath(d, SD))
open(os.path.join(BK, "copied_files.txt"), "w").write("\n".join(copied))
print("installed; files", len(copied), "; backup in", BK)
