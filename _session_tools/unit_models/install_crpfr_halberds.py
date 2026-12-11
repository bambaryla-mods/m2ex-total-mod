"""Make 'Polish Halberdmen' (Pospolite Ruszenie with Halberds) a mixed unit of CRPFR's Halberd Militia
in the colours of the Polish duchies, one model per duchy at every armour tier.
usage: python install_crpfr_halberds.py <SS6.3 mod dir> <CRPFR mod dir> [--dry]
Undo: restore battle_models.modeldb + export_descr_unit.txt from data/_backup_crpfr_halberds_2026-11-14,
delete data/unit_models/_Units/crpfr_halberds and the copied unit_sprites/*halberd_militia* files listed in the backup dir.
NOTE 2026-11-14: armour levels were spread to +3 per upgrade AFTER this ran (all 4 tiers written; Polonus Nobles top tier 18). After any re-run, re-apply that with _session_tools/apply_armour_spread.py."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit, Reader

SS, CR = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
SD, CD = os.path.join(SS, "data"), os.path.join(CR, "data")
BK = os.path.join(SD, "_backup_crpfr_halberds_2026-11-14")
CREL = "unit_models/_Units/crpfr_halberds"
P = lambda *a: os.path.join(SD, *a)
MODELDB, EDU = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt")
UNIT = "Polish Halberdmen"
# CRPFR faction slot -> Polish duchy whose colours it carries
DUCHIES = {"poland": "krakow", "masovia": "masovia", "spain": "kujavia", "portugal": "poznan",
           "sicily": "kalisz", "venice": "silesia", "byzantium": "opole", "scotland": "czersk",
           "hungary": "pomerania", "kalmar_union": "szczecin"}
TIERS = ["Halberd_Militia", "Halberd_Militia_ug1", "Halberd_Militia_ug2", "Halberd_Militia_ug3"]
FACS = ("commonwealth", "slave", "merc")

rd = lambda p: open(p, encoding="latin-1", newline="").read()
def wr(p, s):
    if not DRY:
        open(p, "w", encoding="latin-1", newline="").write(s)

ct = rd(os.path.join(CD, "unit_models", "battle_models.modeldb"))
def crp_entry(name):
    m = re.search(r'(?mi)^%d %s ?\r?\n' % (len(name), re.escape(name)), ct)
    r = Reader(ct); r.p = m.start()
    e = {'name': r.str(), 'flag': r.tok()}; n = r.int()
    e['lods'] = [(r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['tex'] = {x[0]: x for x in [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]}
    n = r.int(); e['att'] = {x[0]: x for x in [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]}
    n = r.int(); e['mounts'] = []
    for _ in range(n):
        mm = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
        mm['pri'] = [r.str() for _ in range(r.int())]; mm['sec'] = [r.str() for _ in range(r.int())]
        e['mounts'].append(mm)
    e['torch'] = [r.tok() for _ in range(7)]
    return e

files = {}  # CRPFR rel -> SS rel
def remap(p):
    rel = p.replace("\\", "/")
    if rel.lower().startswith("unit_sprites/"):
        dst = rel
    else:
        dst = f"{CREL}/{rel.split('/', 1)[1]}"
    files[rel] = dst
    return dst

st = rd(MODELDB)
count, (c0, c1), SE = parse(st)
have = {e['name'].lower() for e in SE}
new, groups = [], []
for ti, tier in enumerate(TIERS):
    e = crp_entry(tier)
    sfx = "" if ti == 0 else f"_ug{ti}"
    g = []
    for fac, duchy in DUCHIES.items():
        name = f"crp_halb_{duchy}{sfx}"
        assert name not in have, "already installed: " + name
        t, a = e['tex'][fac], e['att'][fac]
        new.append({'name': name, 'flag': e['flag'], 'lods': [(remap(p), d) for p, d in e['lods']],
                    'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
                    'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS],
                    'mounts': e['mounts'], 'torch': e['torch']})
        g.append(name)
    groups.append(g)

missing = [p for p in files if not os.path.exists(os.path.join(CD, p))]
for p in missing:
    print("  WARN missing in CRPFR:", p)
clobber = [d for s, d in files.items() if os.path.exists(P(d)) and s not in missing]
assert not clobber, ("would overwrite SS6.3 files", clobber[:5])

body = st[:c0] + str(count + len(new)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2

# ---------- EDU: replace the soldiers block ----------
edu = rd(EDU)
nl = "\r\n" if "\r\n" in edu else "\n"
tm = re.search(r'(?m)^type\s+%s[ \t]*$' % re.escape(UNIT), edu)
assert tm, "unit not found"
nxt = re.compile(r'(?m)^type\s').search(edu, tm.end())
s0 = re.compile(r'(?m)^soldiers\s').search(edu, tm.end())
assert s0 and (not nxt or s0.start() < nxt.start()), "soldiers block not found"
s1 = re.compile(r'(?m)^\}[ \t]*\r?\n').search(edu, s0.end())
class M:  # span of the old soldiers block
    def start(self, _): return s0.start()
    def end(self, _): return s1.end()
m = M()
head = edu[s0.start():edu.index("\n", s0.start())].rstrip("\r")
lines = [head, "{", f"    skeleton  {groups[0][0]}"]
for i, g in enumerate(groups):
    lines += ["    default" if i == 0 else f"    armour {i}", "    {"] + [f"        {x}" for x in g] + ["    }"]
lines.append("}")
edu2 = edu[:m.start(1)] + nl.join(lines) + nl + edu[m.end(1):]
print(nl.join(lines))

# ---------- write ----------
if not DRY:
    os.makedirs(BK, exist_ok=True)
    for f in (MODELDB, EDU):
        d = os.path.join(BK, os.path.basename(f))
        if not os.path.exists(d):
            shutil.copy2(f, d)
    copied = []
    for s, d in files.items():
        src = os.path.join(CD, s)
        if not os.path.exists(src):
            continue
        os.makedirs(os.path.dirname(P(d)), exist_ok=True); shutil.copy2(src, P(d)); copied.append(d)
        if s.lower().endswith(".spr"):
            for i in range(10):
                tx = f"{src[:-4]}_{i:03d}.texture"
                if os.path.exists(tx):
                    dd = os.path.join(os.path.dirname(d), os.path.basename(tx))
                    assert not os.path.exists(P(dd)), dd
                    shutil.copy2(tx, P(dd)); copied.append(dd)
    open(os.path.join(BK, "copied_files.txt"), "w").write("\n".join(copied))
    print("files copied:", len(copied))
wr(MODELDB, body); wr(EDU, edu2)
print("modeldb +%d entries" % len(new))
print("DRY RUN" if DRY else "installed")
