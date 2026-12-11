"""Dismounted Polish Nobles: CRPFR's Dismounted Greater Poland Nobles (Poznan colours) as the armour-level-18 model.
usage: python add_gp_nobles.py <SS6.3 mod dir> <CRPFR mod dir> [--dry]
Undo: restore the 2 files from data/_backup_gp_nobles_2026-11-14 and delete unit_models/_Units/crpfr_gp_nobles."""
import sys, os, re, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
from modeldb import parse, emit, Reader

SS, CR = sys.argv[1], sys.argv[2]; DRY = "--dry" in sys.argv
SD, CD = os.path.join(SS, "data"), os.path.join(CR, "data")
P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_gp_nobles_2026-11-14")
MODELDB, EDU = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt")
CREL = "unit_models/_Units/crpfr_gp_nobles"
SRC, SRC_FAC, NAME = "dismounted_greater_poland_nobles", "portugal", "crp_gp_nobles"   # portugal slot = Poznan
UNIT, LEVEL = "Dismounted Polish Nobles", 18
rd = lambda p: open(p, encoding="latin-1", newline="").read()

ct = rd(os.path.join(CD, "unit_models", "battle_models.modeldb"))
m = re.search(r'(?mi)^%d %s ?\r?\n' % (len(SRC), re.escape(SRC)), ct)       # first definition
r = Reader(ct); r.p = m.start()
e = {'name': r.str(), 'flag': r.tok()}; n = r.int()
e['lods'] = [(r.str(), r.int()) for _ in range(n)]
n = r.int(); tex = {x[0]: x for x in [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]}
n = r.int(); att = {x[0]: x for x in [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]}
n = r.int(); mounts = []
for _ in range(n):
    q = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
    q['pri'] = [r.str() for _ in range(r.int())]; q['sec'] = [r.str() for _ in range(r.int())]
    mounts.append(q)
torch = [r.tok() for _ in range(7)]
files = {}
def remap(p):
    rel = p.replace("\\", "/")
    if not os.path.exists(os.path.join(CD, rel)):
        return rel
    dst = rel if rel.lower().startswith("unit_sprites/") and not os.path.exists(P(rel)) else \
        ("unit_sprites/crpfr/" + rel.split("/", 1)[1] if rel.lower().startswith("unit_sprites/") else f"{CREL}/{rel.split('/', 1)[1]}")
    files[rel] = dst
    return dst
t, a = tex[SRC_FAC], att.get(SRC_FAC) or next(iter(att.values()))
skel = rd(P("animations", "skeletons.idx")).lower()
assert all(not q[k] or q[k].lower() in skel for q in mounts for k in ('pskel', 'sskel'))
entry = {'name': NAME, 'flag': e['flag'], 'lods': [(remap(p), d) for p, d in e['lods']],
         'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in ("commonwealth", "merc", "slave")],
         'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in ("commonwealth", "merc", "slave")],
         'mounts': mounts, 'torch': torch}
st = rd(MODELDB)
count, (c0, c1), E = parse(st)
assert NAME not in {x['name'].lower() for x in E}
body = st[:c0] + str(count + 1) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += emit(entry)
c2, _, E2 = parse(body); assert c2 == count + 1 and len(E2) + 1 == c2

edu = rd(EDU)
mt = re.search(r'(?m)^type\s+%s[ \t]*\r?$' % re.escape(UNIT), edu)
nx = re.compile(r'(?m)^type\s').search(edu, mt.end())
blk = edu[mt.start():nx.start()]
lv = re.search(r'(?m)^(armour_ug_levels\s+)([^;\r\n]*)', blk)
md = re.search(r'(?m)^(armour_ug_models\s+)([^;\r\n]*)', blk)
levels = [x.strip() for x in lv.group(2).split(",")]; models = [x.strip() for x in md.group(2).split(",")]
assert len(levels) == len(models) and NAME not in models and int(levels[-1]) < LEVEL
blk2 = blk.replace(lv.group(0), lv.group(1) + ", ".join(levels + [str(LEVEL)]), 1)
blk2 = blk2.replace(md.group(0), md.group(1) + ", ".join(models + [NAME]), 1)
edu2 = edu[:mt.start()] + blk2 + edu[nx.start():]
print("levels", levels, "->", levels + [str(LEVEL)], "| files", len(files))
if DRY:
    print("DRY RUN"); sys.exit()
os.makedirs(BK, exist_ok=True)
for p in (MODELDB, EDU):
    d = os.path.join(BK, os.path.basename(p))
    if not os.path.exists(d):
        shutil.copy2(p, d)
open(MODELDB, "w", encoding="latin-1", newline="").write(body)
open(EDU, "w", encoding="latin-1", newline="").write(edu2)
for s, d in files.items():
    os.makedirs(os.path.dirname(P(d)), exist_ok=True); shutil.copy2(os.path.join(CD, s), P(d))
    if s.lower().endswith(".spr"):
        for i in range(10):
            tx = os.path.join(CD, s[:-4] + f"_{i:03d}.texture")
            if os.path.exists(tx):
                shutil.copy2(tx, os.path.join(os.path.dirname(P(d)), os.path.basename(tx)))
print("installed")
