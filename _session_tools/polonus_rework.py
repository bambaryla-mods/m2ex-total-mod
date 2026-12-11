"""Polonus rework (user spec, 2026-11-14): Pospolite units re-skinned as CRPFR mixed units in the colours of the 10
Polish duchies, 3 new professional units (Burgher school + Polish/Lithuanian/Ruthenian/Ukrainian provinces), the two
Polonus bodyguard units deleted.
usage: python polonus_rework.py <SS6.3 mod dir> <CRPFR mod dir> [--dry]
Undo: copy everything in data/_backup_polonus_rework_2026-11-14 back (paths mirror the mod dir), delete
data/unit_models/_Units/crpfr_polonus and the files in that backup's copied_files.txt.
NOTE 2026-11-14: armour levels were spread to +3 per upgrade AFTER this ran (all 4 tiers written; Polonus Nobles top tier 18). After any re-run, re-apply that with _session_tools/apply_armour_spread.py."""
import sys, os, re, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
from modeldb import parse, emit, Reader

SS, CR = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
SD, CD = os.path.join(SS, "data"), os.path.join(CR, "data")
P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_polonus_rework_2026-11-14")
MODELDB, EDU, EDB, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), \
    P("export_descr_buildings.txt"), P("text", "export_units.txt")
STRAT = P("world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
SCR = os.path.join(SS, "script", "ss63")
BOON, BGDATA, TAGDATA = [os.path.join(SCR, f) for f in ("school_boon_data.nut", "bodyguard_data.nut", "legion_tag_data.nut")]
CREL = "unit_models/_Units/crpfr_polonus"
FACS = ("commonwealth", "merc", "slave")
# CRPFR faction slot -> duchy (same table as the halberds)
DUCHIES = {"poland": "krakow", "masovia": "masovia", "spain": "kujavia", "portugal": "poznan", "sicily": "kalisz",
           "venice": "silesia", "byzantium": "opole", "scotland": "czersk", "hungary": "pomerania", "kalmar_union": "szczecin"}
LANDS_RES = "polonus_lands"
LANDS_LEGIONS = ("Polonia", "Lituania", "Ruthenia")
LANDS_EXTRA = ("Kursk_Province",)      # realm "Ukraine" = Kiev, Pereyaslav, Chernigov (Ruthenia) + Kursk (Moscovia)
DELETE = ["Heavy Hussars bg", "Dismounted Armored Clergy bg"]
STRAT_GENERAL = "Kislev Grifon legio bg"

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()
writes = {}
def wr(p, s, enc="latin-1"):
    writes[p] = (s, enc)

# ================= CRPFR models, one per duchy =================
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

def cexists(rel):
    return os.path.exists(os.path.join(CD, rel))
def cfind(rel):
    """case-insensitive lookup of a CRPFR file (Windows paths in the modeldb vary in case) -> real rel or None"""
    return rel if cexists(rel) else None

files = {}
def remap(path):
    if not path:
        return path
    rel = path.replace("\\", "/")
    if not cexists(rel):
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

def duchy_models(src, short, swap=None):
    """one modeldb entry per duchy that has textures for this CRPFR model; returns the new names in DUCHIES order.
    swap: model ships only Krakow textures -> build the duchies from the same texture family (krakow -> duchy)."""
    e = crp_entry(src)
    for q in e['mounts']:
        for k in ('pskel', 'sskel'):
            assert not q[k] or q[k].lower() in skel_idx, ("skeleton missing", src, q[k])
    out = []
    for fac, duchy in DUCHIES.items():
        if swap:
            kt, ka = e['tex']['poland'], e['att']['poland']
            body = kt[1].replace("krakow", duchy)
            att_d, att_n = swap(duchy)
            if not (cexists(body) and cexists(att_d) and cexists(att_n)):
                raise SystemExit(f"missing texture for {src}/{duchy}: {body} {att_d}")
            t = (fac, body, kt[2], kt[3]); a = (fac, att_d, att_n, ka[3])
        else:
            if fac not in e['tex']:
                continue
            t = e['tex'][fac]; a = e['att'].get(fac) or e['att']['poland']
        name = f"crp_{short}_{duchy}"
        assert name not in have, ("already installed", name)
        new.append({'name': name, 'flag': e['flag'], 'lods': [(remap(p), d) for p, d in e['lods']],
                    'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
                    'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS],
                    'mounts': e['mounts'], 'torch': e['torch']})
        out.append(name)
    return out

ITAL = "unit_models/AttachmentSets/final italian_%s_%s.texture"
def italian(duchy):   # Cracovian Swordsmen gear sheet; Krakow uses its own krakow2 art, Masovia/Czersk have none
    key = {"krakow": "krakow2", "masovia": "krakow", "czersk": "krakow"}.get(duchy, duchy)
    return ITAL % (key, "diff"), ITAL % ("krakow" if key == "krakow2" else key, "norm")

M = {}
for i, src in enumerate(["cracovian_swordsmen", "cracovian_swordsmen_ug1", "cracovian_swordsmen_ug2", "cracovian_swordsmen_ug3"]):
    M[f"csw{i}"] = duchy_models(src, f"csw{i}", swap=italian)
for i, src in enumerate(["Archer_Militia", "Archer_Militia_ug1", "Archer_Militia_ug2"]):
    M[f"arch{i}"] = duchy_models(src, f"archmil{i}")
for i, src in enumerate(["Dismounted_Longbowmen", "Dismounted_Longbowmen_ug1", "Dismounted_Longbowmen_ug2"]):
    M[f"hvarch{i}"] = duchy_models(src, f"hvarch{i}")
for i, src in enumerate(["Mounted_Sergeants", "Mounted_Sergeants_ug1"]):
    M[f"msgt{i}"] = duchy_models(src, f"msgt{i}")
for k, src in (("arq0", "Arquebusiers"), ("arq1", "Arquebusiers_ug1"), ("hg0", "Hand_Gunners"), ("hg1", "Hand_Gunners_ug1"),
               ("mail1", "Mailed_Knights_ug1"), ("mail0", "Mailed_Knights"), ("feud0", "Feudal_Knights"),
               ("feud1", "Feudal_Knights_ug1"), ("miech1", "miechowici_ug1"), ("dobr1", "dobrzyn_brothers_ug1")):
    M[k] = duchy_models(src, k)
print("modeldb: +%d CRPFR duchy models; %d files" % (len(new), len(files)))

body = st[:c0] + str(count + len(new)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)

# ---- delete the two bodyguard units' models? no: their models are shared with other units; only the units go ----
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2
wr(MODELDB, body)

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
def mixed(blk, tiers):
    """soldier or soldiers{...} + officers + armour_ug_* -> soldiers { skeleton / default / armour N } (no officers)"""
    m = re.search(r'(?ms)^soldiers\s+([^\r\n]*)\r?\n\{.*?^\}[ \t]*\r?\n', blk)
    if m:
        nums = m.group(1).split(";")[0].strip()
    else:
        m = re.search(r'(?m)^soldier\s+[^,\s]+,\s*([^\r\n;]*)[^\n]*\n', blk)
        nums = m.group(1).strip()
    L = [f"soldiers         {nums}", "{", f"    skeleton  {tiers[0][0]}"]
    for i, t in enumerate(tiers):
        L += ["    default" if i == 0 else f"    armour {i}", "    {"] + [f"        {x}" for x in t] + ["    }"]
    L.append("}")
    blk = blk[:m.start()] + "\r\n".join(L) + "\r\n" + blk[m.end():]
    return re.sub(r'(?m)^(officer|armour_ug_levels|armour_ug_models)\b[^\n]*\n', "", blk)
orig = {}
def edit(ty, fn):
    global edu
    s, t, blk = block_span(edu, ty)
    orig[ty] = blk
    edu = edu[:s] + fn(blk) + edu[t:]

edit("Polish Swordsmen of Empire", lambda b: mixed(b, [M["csw0"], M["csw1"], M["csw2"], M["csw3"]]))
edit("Polish Empire archers", lambda b: mixed(b, [M["arch0"], M["arch1"], M["arch2"]]))
def mounted(b):
    b = mixed(b, [M["msgt0"], M["msgt1"]])
    b = setline(b, "stat_pri", "15, 6, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1")
    b = setline(b, "stat_pri_attr", "no")
    return setline(b, "stat_sec", "13, 2, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1")
edit("Polish Swordsmen of Empire mounted", mounted)
edit("Piechota", lambda b: mixed(b, [M["arq0"], M["arq1"], M["hg0"], M["hg1"]]))
print("EDU: 4 Pospolite units -> CRPFR duchy mixes")

for ty in DELETE:
    s, t, blk = block_span(edu, ty)
    edu = edu[:s] + edu[t:]
print("EDU: deleted", DELETE)

def clone(src_ty, ty, dic, fn):
    blk = orig.get(src_ty) or block_span(edu, src_ty)[2]
    blk = re.sub(r'(?m)^type\b[^\r\n]*', f"type             {ty}", blk, count=1)
    blk = re.sub(r'(?m)^dictionary\b[^\r\n]*', f"dictionary       {dic}", blk, count=1)
    return fn(blk)
def prof_inf(b):
    b = re.sub(r'(?m)^(soldier\s+)[^,\s]+', lambda m: m.group(1) + "pl_light_swordsmen", b, count=1)
    b = setline(b, "stat_pri", "33, 11, no, 0, 0, melee, melee_blade, piercing, sword, 30, 1")
    b = setline(b, "armour_ug_levels", "2, 3")
    return setline(b, "armour_ug_models", "pl_light_swordsmen, pl_dismounted_armats")
HEAVY_CAV = [M["mail0"], M["mail1"] + M["feud0"], M["feud1"], M["feud1"] + M["miech1"] + M["dobr1"]]
NEW = [  # type, dictionary, display, template (stats + recruitment source), block fn, CRPFR card
    ("Polonus Professional Infantry", "Polonus_Professional_Infantry", "Professional Polonus Infantry",
     "Dismounted Polish Nobles", prof_inf, "cracovian_noble_swordsmen"),
    ("Polonus Professional Archers", "Polonus_Professional_Archers", "Professional Polonus Archers",
     "Luchniki", lambda b: mixed(b, [M["hvarch0"], M["hvarch1"], M["hvarch2"]]), "polish_heavy_archers"),
    ("Polonus Professional Heavy Cavalry", "Polonus_Professional_Heavy_Cavalry", "Professional Polonus Heavy Cavalry",
     "Polish Knights", lambda b: mixed(b, HEAVY_CAV), "feudal_knights"),
]
add = []
for ty, dic, disp, tmpl, fn, card in NEW:
    assert not re.search(r'(?m)^type\s+%s\s*$' % re.escape(ty), edu), ("exists", ty)
    add.append(clone(tmpl, ty, dic, fn).rstrip("\r\n"))
mm = re.search(r'(?m)^; ===== TEMPORARY', edu)
ins = mm.start() if mm else len(edu)
edu = edu[:ins].rstrip("\r\n") + "\r\n\r\n; ===== Polonus professional units (polonus_rework.py, 2026-11-14) =====\r\n" + \
    "\r\n\r\n".join(add) + "\r\n\r\n" + edu[ins:]
wr(EDU, edu)
print("EDU: +3 professional units")

# ================= text =================
u = rd(TXT, "utf-16")
DESCR = {
    "Polonus_Professional_Infantry": "Paid swordsmen of the Polish lands, raised by the burgher towns and drilled in the Polonus manner. They stand where the levies would break.",
    "Polonus_Professional_Archers": "Professional archers of the duchies in mail and brigandine, hired by the towns of the Polish, Lithuanian and Ruthenian lands.",
    "Polonus_Professional_Heavy_Cavalry": "Mailed and feudal knights of all the Polish duchies, joined by the brethren of the Polish knightly orders, kept in pay by the towns.",
}
SHORT = {"Polonus_Professional_Infantry": "Professional Polonus swordsmen.",
         "Polonus_Professional_Archers": "Professional Polonus archers.",
         "Polonus_Professional_Heavy_Cavalry": "Professional Polonus lance cavalry."}
u = u.rstrip("\r\n") + "\n" + "\n".join(
    x for ty, dic, disp, *_ in NEW for x in (f"{{{dic}}}{disp}", f"{{{dic}_descr}}{DESCR[dic]}", f"{{{dic}_descr_short}}{SHORT[dic]}")) + "\n"
wr(TXT, u, "utf-16")

# ================= EDB + boon data =================
edb = rd(EDB)
hr = re.search(r'(?m)^hidden_resources[^\r\n]*', edb)
assert LANDS_RES not in hr.group(0).split()
assert len(hr.group(0).split()) <= 64, "hidden resource limit"
edb = edb[:hr.end()] + " " + LANDS_RES + edb[hr.end():]
out, ins_at, dropped = [], [], []
for ln in edb.split("\n"):
    m = re.match(r'(\s*recruit_pool\s+)"([^"]+)"(.*)$', ln.rstrip("\r"))
    if m and m.group(2) in DELETE:
        dropped.append(m.group(2)); continue
    out.append(ln)
    if m and "school_polonus" in m.group(3):
        for ty, dic, disp, tmpl, fn, card in NEW:
            if m.group(2) == tmpl:
                rest = m.group(3).replace("hidden_resource school_polonus",
                                          f"hidden_resource school_burgher and hidden_resource {LANDS_RES}")
                out.append(f'{m.group(1)}"{ty}"{rest}' + ("\r" if ln.endswith("\r") else ""))
                ins_at.append((tmpl, ty))
edb = "\n".join(out)
wr(EDB, edb)
from collections import Counter
print("EDB: deleted lines", dict(Counter(dropped)), "| new lines", dict(Counter(t for _, t in ins_at)))

boon = rd(BOON, "utf-8")
n_ins = n_del = 0
def fix_line(mo):
    global n_ins, n_del
    line = mo.group(0)
    for ty in DELETE:
        line, k = re.subn(r'\["%s", [0-9.]+, [0-9.]+\], ?' % re.escape(ty), "", line)
        n_del += k
        line, k = re.subn(r', ?\["%s", [0-9.]+, [0-9.]+\]' % re.escape(ty), "", line)
        n_del += k
    for ty, dic, disp, tmpl, fn, card in reversed(NEW):
        def rep(x):
            global n_ins
            n_ins += 1
            return x.group(0) + f', ["{ty}", {x.group(1)}, {x.group(2)}]'
        line = re.sub(r'\["%s", ([0-9.]+), ([0-9.]+)\]' % re.escape(tmpl), rep, line)
    return line
boon = re.sub(r'(?m)^\s*\{ chain = [^\n]*$', fix_line, boon)
for ty in DELETE:
    boon = re.sub(r'(?m)^    \["%s"\] = \{[^\n]*\n' % re.escape(ty), "", boon)
meta = "".join(f'    ["{ty}"] = ' + re.search(r'\["%s"\] = (\{[^}]*\})' % re.escape(tmpl), boon).group(1) + ",\n"
               for ty, dic, disp, tmpl, *_ in NEW)
mm = re.search(r'(?m)^    \["Polish Knights"\][^\n]*\n', boon)
boon = boon[:mm.end()] + meta + boon[mm.end():]
print(f"school_boon_data: +{n_ins} new entries, -{n_del} deleted entries")
wr(BOON, boon, "utf-8")

# check: per building level, the boon list must equal the last n EDB recruit lines (what school_boons.nut verifies)
bad = 0
for mo in re.finditer(r'\{ chain = "(\w+)", level = (\d+), name = "(\w+)", units = (\[.*?\]) \}', boon):
    chain, lvl, name, units = mo.groups()
    U = re.findall(r'\["([^"]+)", [0-9.]+, [0-9.]+\]', units)
    bm = re.search(r'(?ms)^building\s+%s\b.*?^\s*%s\b[^\n]*\n\s*\{(.*?)\n\s*\}' % (chain, name), edb)
    if not bm:
        continue
    cap = bm.group(1); cap = cap[cap.find('capability'):]
    lines = re.findall(r'recruit_pool\s+"([^"]+)"', cap)
    if lines[-len(U):] != U:
        bad += 1; print("  boon/EDB mismatch:", chain, name)
assert bad == 0

# ================= bodyguard window data =================
if os.path.exists(BGDATA):   # bodyguard_data.nut deleted 2026-11-29 (bodyguard_lines.py): skip this step
    bg = rd(BGDATA, "utf-8")
    for ty in DELETE:
        bg = re.sub(r',\s*"%s"' % re.escape(ty), "", bg)
        bg = re.sub(r'"%s",\s*' % re.escape(ty), "", bg)
    assert not any(ty in bg for ty in DELETE), "bodyguard_data still names a deleted unit"
    wr(BGDATA, bg, "utf-8")

# ================= descr_strat: the leader and heir start on another general unit =================
sd = rd(STRAT)
n_strat = 0
def strat_rep(mo):
    global n_strat
    n_strat += 1
    return mo.group(1) + STRAT_GENERAL + mo.group(2)
for ty in DELETE:
    sd = re.sub(r'(?m)^(unit\s+)%s(\s+exp)' % re.escape(ty), strat_rep, sd)
assert not any(re.search(r'(?m)^unit\s+%s\s' % re.escape(ty), sd) for ty in DELETE)
wr(STRAT, sd)
print("descr_strat: %d general unit(s) ->" % n_strat, STRAT_GENERAL)

# ================= province tags: legion_tags.nut serves several resources now =================
regs = rd(P("world", "maps", "base", "descr_regions.txt")).replace("\r", "").split("\n")
def legion_regions(legions):
    return [regs[i - 1].strip() for i, l in enumerate(regs) if l.strip().startswith("legion:")
            and l.split(":", 1)[1].strip() in legions]
polonica = legion_regions(("Polonia", "Lituania", "Ruthenia"))
lands = legion_regions(LANDS_LEGIONS) + list(LANDS_EXTRA)
assert len(polonica) == 24 and len(lands) == 25, (len(polonica), len(lands))
def tag(res, regions):
    return f'    {{ res = "{res}", regions = {{\n' + "".join(f'      ["{r}"] = true,\n' for r in regions) + "    } }\n"
wr(TAGDATA, "// GENERATED by _session_tools/polonus_rework.py: hidden resource -> provinces (descr_regions.txt legions).\n"
            "// legio_polonica: Polonia/Lituania/Ruthenia legions (Legio Polonica).\n"
            "// polonus_lands: the same + realm Ukraine's Kursk (Polonus professional units, Burgher school).\n"
            "return {\n  tags = [\n" + tag("legio_polonica", polonica) + tag(LANDS_RES, lands) + "  ]\n}\n", "utf-8")
NUT = os.path.join(SCR, "legion_tags.nut")
nut = rd(NUT, "utf-8")
if "DATA.tags" not in nut:
    nut = nut.replace("""function isDeclared() {
    if (declared != null)
        return declared
    declared = false
    let n = ::buildings.hiddenResourceCount()
    for (local i = 0; i < n; i++)
        if (::buildings.hiddenResourceName(i) == DATA.res)
            declared = true
    if (!declared)
        error($"ss63.legion_tags: hidden resource {DATA.res} is not declared in export_descr_buildings.txt\\n")
    return declared
}""", """function isDeclared() {
    if (declared != null)
        return declared
    let names = {}
    let n = ::buildings.hiddenResourceCount()
    for (local i = 0; i < n; i++)
        names[::buildings.hiddenResourceName(i)] <- true
    declared = true
    foreach (t in DATA.tags) {
        if (!(t.res in names)) {
            error($"ss63.legion_tags: hidden resource {t.res} is not declared in export_descr_buildings.txt\\n")
            declared = false
        }
    }
    return declared
}""")
    nut = nut.replace("""        let want = reg.name in DATA.regions
        if (reg.hasHiddenResource(DATA.res) != want)
            reg.setHiddenResource(DATA.res, want)""", """        foreach (t in DATA.tags) {
            let want = reg.name in t.regions
            if (reg.hasHiddenResource(t.res) != want)
                reg.setHiddenResource(t.res, want)
        }""")
    nut = nut.replace("// legion_tags.nut (CORE): hidden resource `legio_polonica` on every province of the Polonia, Lituania and Ruthenia\n"
                      "// legions (descr_regions `legion:`), so the Legio MMCXXXVII Polonica can be gated on it in export_descr_buildings.",
                      "// legion_tags.nut (CORE): script-set hidden resources by province (legion_tag_data.nut): `legio_polonica` (Legio\n"
                      "// MMCXXXVII Polonica) and `polonus_lands` (Polonus professional units), gated on in export_descr_buildings.")
    assert "DATA.tags" in nut and "DATA.res" not in nut
wr(NUT, nut, "utf-8")

# ================= cards =================
CARDS = {"Swordsmen_of_Empire_mid": "cracovian_swordsmen", "Empire_archers_mid": "archer_militia",
         "Swordsmen_of_Empire_mounted_mid": "mounted_sergeants", "Piechota": "arquebusiers"}
CARDS.update({dic: card for ty, dic, disp, tmpl, fn, card in NEW})
cards = []
for dst_dic, src_dic in CARDS.items():
    for sub, pat, facs in (("units", "#%s.tga", ("mercs", "commonwealth")), ("unit_info", "%s_info.tga", ("merc", "commonwealth"))):
        sdir = os.path.join(CD, "ui", sub, "poland")
        hit = [f for f in os.listdir(sdir) if f.lower() == (pat % src_dic).lower()]
        if not hit:
            print("  WARN no CRPFR", sub, src_dic); continue
        for fac in facs:
            dd = P("ui", sub, fac); name = pat % dst_dic
            ex = [f for f in os.listdir(dd) if f.lower() == name.lower()]
            cards.append((os.path.join(sdir, hit[0]), os.path.join(dd, ex[0] if ex else name)))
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
