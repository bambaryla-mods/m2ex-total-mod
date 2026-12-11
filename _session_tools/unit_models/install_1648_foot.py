"""2026-11-17 (user): more 1648 models for two Commonwealth units.
  Cossack Musketeers : armour levels = y1648_minsker, y1648_minsker, y1648_kosacken, y1648_kosacken
                       (1648 'Cossack musketeers', model kosacken)
  Piechota (Polish Bandolet Infantry): levels = Regiment of Foot musketeers without helmets (musketiere_r, hats),
                       Regiment of Foot "Franken" (red coats only), the same again, Regiment of Foot musketeers with
                       helmets (musketiere, morions). Replaces the pospolite_piechota0..3 single models (left in modeldb).
"Franken" = 1648 soeldner_reg_vohenstein_M. Its three Body groups wear brown / red / yellow coats; the copy here points
the brown and yellow groups at the red group's triangles, so every soldier wears red (each soldier still picks one of
the 3 Body groups, all now identical).
All skeletons (MTW2_Musket, MTW2_Non_Shield_Fast, MTW2_2H_Axe) already exist in SS6.3.
usage: python install_1648_foot.py <SS6.3 mod dir> <1648 mod dir> [--dry]
Undo: copy modeldb + EDU back from data/_backup_1648_foot_2026-11-17."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit, Reader
from m2mesh import Mesh

SS, YM = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
SD, YD = os.path.join(SS, "data"), os.path.join(YM, "data")
BK = os.path.join(SD, "_backup_1648_foot_2026-11-17")
CREL = "unit_models/_Units/y1648"
P = lambda *a: os.path.join(SD, *a)
MODELDB, EDU = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt")
FACS = ("commonwealth", "europa", "slave", "merc")

# new SS6.3 model name -> 1648 model name
MODELS = {"y1648_kosacken": "kosacken", "y1648_musketiere": "musketiere", "y1648_musketiere_r": "musketiere_r",
          "y1648_franken_red": "soeldner_reg_vohenstein_M"}
FRANKEN_RED = ("Padded_body_02", ["Padded_body_01", "Padded_body_03"])   # red group, groups that copy it
UNITS = {"Cossack Musketeers": ["y1648_minsker", "y1648_minsker", "y1648_kosacken", "y1648_kosacken"],
         "Piechota": ["y1648_musketiere_r", "y1648_franken_red", "y1648_franken_red", "y1648_musketiere"]}

rd = lambda p: open(p, encoding="latin-1", newline="").read()

yt = rd(os.path.join(YD, "unit_models", "battle_models.modeldb"))
def entry_at(pos):
    r = Reader(yt); r.p = pos
    e = {'name': r.str(), 'flag': r.tok()}; n = r.int()
    e['lods'] = [(r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['tex'] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
    n = r.int(); e['att'] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['mounts'] = []
    for _ in range(n):
        m = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
        m['pri'] = [r.str() for _ in range(r.int())]; m['sec'] = [r.str() for _ in range(r.int())]
        e['mounts'].append(m)
    e['torch'] = [r.tok() for _ in range(7)]
    return e
def y_entry(name):   # FIRST definition = the one the game uses
    for m in re.finditer(r'(?mi)^%d %s ?\r?\n' % (len(name), re.escape(name)), yt):
        e = entry_at(m.start())
        if e['lods'] and e['lods'][0][0].lower().endswith('.mesh'):
            return e
    raise SystemExit("no 1648 modeldb entry: " + name)

files = {}   # 1648 rel path -> SS6.3 rel path
def remap(path):
    rel = path.replace("\\", "/")
    sub = rel.split("/", 1)[1] if rel.lower().startswith("unit_models/") else rel
    files[rel] = f"{CREL}/{sub}"
    return files[rel]

st = rd(MODELDB)
count, (c0, c1), SE = parse(st)
have = {e['name'].lower() for e in SE}
skel_idx = rd(P("animations", "skeletons.idx")).lower()
new, franken_mesh = [], None
for nn, yn in MODELS.items():
    assert nn not in have, "already installed: " + nn
    e = y_entry(yn)
    pick = lambda lst: next((x for x in lst if x[0].strip() == 'poland'), lst[0])
    t, a = pick(e['tex']), pick(e['att'])
    lods = []
    for p, d in e['lods']:
        if nn == "y1648_franken_red":
            franken_mesh = (p.replace("\\", "/"), f"{CREL}/_Units/soeldner/Soeldner_Regiment_M_red_lod0.mesh")
            lods.append((franken_mesh[1], d))
        else:
            lods.append((remap(p), d))
    for m in e['mounts']:
        for s in [m['pskel'], m['sskel']] + m['pri'] + m['sec']:
            assert not s or s.lower() in skel_idx, ("skeleton missing in SS6.3", yn, s)
    new.append({'name': nn, 'flag': e['flag'] if re.fullmatch(r'\d+', e['flag']) else '1', 'lods': lods,
                'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
                'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS],
                'mounts': [dict(m) for m in e['mounts']], 'torch': e['torch']})
    print(f"modeldb {nn:20} <- {yn} ({t[0]} texture, {len(lods)} LOD)")
missing = [p for p in files if not os.path.exists(os.path.join(YD, p))]
assert not missing, missing
body = st[:c0] + str(count + len(new)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2, (c2, len(E2))

# Franken: every Body group wears the red coat
m = Mesh(os.path.join(YD, franken_mesh[0]))
assert m.tobytes() == open(os.path.join(YD, franken_mesh[0]), 'rb').read()
red = next(g for g in m.groups if g.name == FRANKEN_RED[0])
for g in m.groups:
    if g.name in FRANKEN_RED[1]:
        assert len(g.tris) == len(red.tris), g.name
        g.tris = list(red.tris)
print("Franken body groups now red:", [g.name for g in m.groups if g.cat == "Body"])

# EDU
edu = rd(EDU)
for ty, models in UNITS.items():
    mm = re.search(r'(?ms)^type\s+%s[ \t]*\r?\n.*?(?=^type\s|\Z)' % re.escape(ty), edu)
    assert mm, ty
    b = mm.group(0)
    assert not re.search(r'(?m)^soldiers\b', b), ("mixed", ty)
    b, n1 = re.subn(r'(?m)^(soldier\s+)[^,\r\n]+', lambda x: x.group(1) + models[0], b, count=1)
    b, n2 = re.subn(r'(?m)^armour_ug_levels[^\r\n]*', "armour_ug_levels 0, 3, 6, 9", b, count=1)
    b, n3 = re.subn(r'(?m)^armour_ug_models[^\r\n]*', "armour_ug_models " + ", ".join(models), b, count=1)
    assert n1 == n2 == n3 == 1, ty
    edu = edu[:mm.start()] + b + edu[mm.end():]
    print(f"EDU {ty}: {models}")

if DRY:
    print("DRY RUN"); sys.exit()
os.makedirs(BK, exist_ok=True)
for f in (MODELDB, EDU):
    dst = os.path.join(BK, os.path.basename(f))
    if not os.path.exists(dst):
        shutil.copy2(f, dst)
open(MODELDB, "w", encoding="latin-1", newline="").write(body)
open(EDU, "w", encoding="latin-1", newline="").write(edu)
os.makedirs(os.path.dirname(P(franken_mesh[1])), exist_ok=True)
m.save(P(franken_mesh[1]))
n = 0
for src, dst in files.items():
    if not os.path.exists(P(dst)):
        os.makedirs(os.path.dirname(P(dst)), exist_ok=True); shutil.copy2(os.path.join(YD, src), P(dst)); n += 1
print("files copied:", n, "of", len(files), "(others already there)")
print("installed")
