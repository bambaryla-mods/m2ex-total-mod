"""Britonus rework (user spec, 2026-11-14): Britonus support units re-skinned with MEDM_1185 English models,
Infantry Militia kitbashed to swords, the native gun units moved to Britonus school + native region.
usage: python britonus_rework.py <SS6.3 mod dir> <MEDM_1185 mod dir> [--dry]
Undo: copy everything in data/_backup_britonus_rework_2026-11-14 back (paths mirror the mod dir).
NOTE 2026-11-14: armour levels were spread to +3 per upgrade AFTER this ran (all 4 tiers written; Polonus Nobles top tier 18). After any re-run, re-apply that with _session_tools/apply_armour_spread.py."""
import sys, os, re, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
from modeldb import parse, emit, Reader
from m2mesh import Mesh

SS, MD = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
SD, DD = os.path.join(SS, "data"), os.path.join(MD, "data")
P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_britonus_rework_2026-11-14")
MODELDB, EDU, EDB, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), \
    P("export_descr_buildings.txt"), P("text", "export_units.txt")
MERC = P("world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt")
MERCDATA = os.path.join(SS, "script", "ss63", "merc_pool_data.nut")
CREL = "unit_models/_Units/medm_britonus"
FACS = ("commonwealth", "merc", "slave")
SRC_FAC = "england"
PFX = "medm_"
KITBASH = "light_men_at_armn"   # Infantry Militia: axe/mace variants -> its own longswords
MODELS = ["Peasant_Archers", "Longbowmen", "Prussian_Archers", "Hobilars", "mounted_sergeatnw", "nspear_milit16",
          "Sergeant_Spearmen", "armored_sergeant9", KITBASH, "sergeant_infantr26", "armored_swordsmen_ugp",
          "dismounted_mailed_knights9", "Dismounted_Feudal_Knight9"]
m_ = lambda n: PFX + n.lower()
GUN_UNITS = ["Dunedain Arquebusier Company", "Northmen Bandolets", "Elven Rifle Company", "Thunderers"]

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()
writes = {}
def wr(p, s, enc="latin-1"):
    writes[p] = (s, enc)

# ================= MEDM models =================
mt = rd(os.path.join(DD, "unit_models", "battle_models.modeldb"))
def medm_entry(name):
    m = re.search(r'(?mi)^%d %s ?\r?\n' % (len(name), re.escape(name)), mt)  # FIRST definition = the one the game uses
    assert m, name
    r = Reader(mt); r.p = m.start()
    e = {'name': r.str(), 'flag': r.tok()}; n = r.int()
    e['lods'] = [(r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['tex'] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
    n = r.int(); e['att'] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['mounts'] = []
    for _ in range(n):
        q = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
        q['pri'] = [r.str() for _ in range(r.int())]; q['sec'] = [r.str() for _ in range(r.int())]
        e['mounts'].append(q)
    e['torch'] = [r.tok() for _ in range(7)]
    return e

files = {}  # MEDM rel -> SS rel
def remap(path):
    if not path:
        return path
    rel = path.replace("\\", "/")
    if not os.path.exists(os.path.join(DD, rel)):
        return rel  # served from the base game's packs
    if rel.lower().startswith("unit_sprites/"):
        dst = rel if not os.path.exists(P(rel)) else "unit_sprites/medm/" + rel.split("/", 1)[1]
    else:
        dst = f"{CREL}/{rel.split('/', 1)[1]}"
    files[rel] = dst
    return dst

st = rd(MODELDB)
count, (c0, c1), E = parse(st)
have = {e['name'].lower() for e in E}
skel_idx = rd(P("animations", "skeletons.idx")).lower()
new = []
for n in MODELS:
    assert m_(n) not in have, ("already installed", m_(n))
    e = medm_entry(n)
    t = next(x for x in e['tex'] if x[0] == SRC_FAC)
    a = next((x for x in e['att'] if x[0] == SRC_FAC), e['att'][0] if e['att'] else None)
    for q in e['mounts']:
        for k in ('pskel', 'sskel'):
            assert not q[k] or q[k].lower() in skel_idx, ("skeleton missing", n, q[k])
    lods = [(remap(p), d) for p, d in e['lods']]
    if n == KITBASH:   # built by unit_models/kitbash_militia.py: first-def mesh + the second def's longswords
        kb_rel = f"{CREL}/kitbash/{KITBASH}_swords_lod0.mesh"
        lods = [(kb_rel, d) for _, d in e['lods']][:1]
    new.append({'name': m_(n), 'flag': e['flag'] if re.fullmatch(r'\d+', e['flag']) else '1', 'lods': lods,
                'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
                'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS] if a else [],
                'mounts': e['mounts'], 'torch': e['torch']})
body = st[:c0] + str(count + len(new)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2
wr(MODELDB, body)
print(f"modeldb: +{len(new)} MEDM English models ({KITBASH} kitbashed to swords); files: {len(files)}")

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
def soldier_model(blk, model):
    return re.sub(r'(?m)^(soldier\s+)[^,\s]+', lambda m: m.group(1) + model, blk, count=1)
def models(blk, levels, ms):
    blk = soldier_model(blk, ms[0])
    blk = setline(blk, "armour_ug_levels", ", ".join(map(str, levels)))
    return setline(blk, "armour_ug_models", ", ".join(ms))
def edit(ty, fn):
    global edu
    s, t, blk = block_span(edu, ty)
    edu = edu[:s] + fn(blk) + edu[t:]

edit("British Empire archers", lambda b: models(b, [1, 2, 3], [m_("Peasant_Archers"), m_("Longbowmen"), m_("Prussian_Archers")]))
def cav(b):
    b = models(b, [0, 1], [m_("Hobilars"), m_("mounted_sergeatnw")])
    b = setline(b, "stat_pri", "14, 6, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1")
    b = setline(b, "stat_pri_attr", "no")
    b = setline(b, "stat_sec", "14, 1, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1")
    return setline(b, "stat_sec_attr", "no")
edit("British Swordsmen of Empire mounted", cav)
def spear(b):
    b = models(b, [2, 3, 4], [m_("nspear_milit16"), m_("Sergeant_Spearmen"), m_("armored_sergeant9")])
    b = setline(b, "class", "spearmen")
    b = setline(b, "stat_pri", "9, 2, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1")
    return setline(b, "stat_pri_attr", "spear, light_spear, spear_bonus_4")
edit("British Halberdmen", spear)
edit("British Swordsmen of Empire", lambda b: models(b, [0, 1, 2], [m_(KITBASH), m_("sergeant_infantr26"), m_("armored_swordsmen_ugp")]))
def knights(b):
    b = models(b, [4, 5], [m_("dismounted_mailed_knights9"), m_("Dismounted_Feudal_Knight9")])
    return setline(b, "stat_pri_armour", "15, 18, 5, metal")      # they carry kite shields now
edit("Greystokes Cuirassers", knights)
wr(EDU, edu)
print("EDU: 5 Britonus units re-modelled")

# ================= text =================
u = rd(TXT, "utf-16")
for key, old, newname in (("Halberdmen_stir", None, "Support Spearmen"), ("Greystokes_Cuirassers", None, "Britonus Foot Knights")):
    u, n = re.subn(r'(\{%s\})[^\r\n]*' % key, lambda m: m.group(1) + newname, u, count=1)
    assert n == 1, key
wr(TXT, u, "utf-16")
print("text: Support Halberdiers -> Support Spearmen, Foot Cuirassiers -> Britonus Foot Knights")

# ================= EDB: gun units -> Britonus school + native region =================
edb = rd(EDB)
out, nchg = [], 0
for ln in edb.split("\n"):
    m = re.match(r'(\s*recruit_pool\s+)"([^"]+)"(.*)$', ln)
    if m and m.group(2) in GUN_UNITS and "commonwealth" in m.group(3) and "school_native" in m.group(3):
        rest = m.group(3).replace("not hidden_resource school_native", "hidden_resource school_britonus")
        rest = rest.replace("hidden_resource school_native", "hidden_resource school_britonus")
        assert "school_native" not in rest
        ln = m.group(1) + f'"{m.group(2)}"' + rest
        nchg += 1
    out.append(ln)
edb = "\n".join(out)
wr(EDB, edb)
print("EDB: gun unit recruit lines moved to school_britonus:", nchg)

# ================= mercenaries: switch the gun units off =================
mc = rd(MERC)
mc, nm = re.subn(r'(?m)^(\tunit (?:Dunedain Arquebusier Company|Northmen Bandolets|Elven Rifle Company)\s+exp \d+ cost \d+ )'
                 r'replenish [0-9.]+ - [0-9.]+ max \d+ initial \d+([^\r\n]*)',
                 lambda m: m.group(1) + "replenish 0.00 - 0.00 max 1 initial 0" + m.group(2) +
                 " (off: Britonus school only, 2026-11-14)", mc)
wr(MERC, mc)
md = rd(MERCDATA, "utf-8")
lines = md.split("\n")
keep = [l for l in lines if 'unit = "Thunderers"' not in l]
wr(MERCDATA, "\n".join(keep), "utf-8")
print(f"mercs: {nm} mixed-gun pool entries switched off; {len(lines) - len(keep)} Thunderers switch-on rows removed")

# ================= cards =================
CARDS = {"Empire_archers_stir": "peasant_archers", "Swordsmen_of_Empire_mounted_stir": "hobilars",
         "Halberdmen_stir": "Spear_Militia", "Swordsmen_of_Empire_stir": "swordsmen_militia",
         "Greystokes_Cuirassers": "Dismounted_Knights"}
cards = []
for dst_dic, src_dic in CARDS.items():
    for sub, pat, facs in (("units", "#%s.tga", ("mercs", "commonwealth")), ("unit_info", "%s_info.tga", ("merc", "commonwealth"))):
        sdir = os.path.join(DD, "ui", sub, SRC_FAC)
        hit = [f for f in os.listdir(sdir) if f.lower() == (pat % src_dic).lower()]
        if not hit:
            print("  WARN no MEDM", sub, src_dic); continue
        for fac in facs:
            dd = P("ui", sub, fac); name = pat % dst_dic
            ex = [f for f in os.listdir(dd) if f.lower() == name.lower()]
            if ex or fac == "commonwealth":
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
    src, dst = os.path.join(DD, s), P(d)
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); copied.append(d)
    if s.lower().endswith(".spr"):
        for i in range(10):
            tx = f"{src[:-4]}_{i:03d}.texture"
            if os.path.exists(tx):
                dd = os.path.join(os.path.dirname(dst), os.path.basename(tx))
                shutil.copy2(tx, dd); copied.append(os.path.relpath(dd, SD))
from kitbash_militia import build as build_militia
build_militia(DD, P(*kb_rel.split("/")))
copied.append(kb_rel)
for s, d in cards:
    shutil.copy2(s, d); copied.append(os.path.relpath(d, SD))
open(os.path.join(BK, "copied_files.txt"), "w").write("\n".join(copied))
print("installed; files", len(copied), "; backup in", BK)
