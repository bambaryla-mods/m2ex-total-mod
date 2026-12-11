"""2026-11-16: the user dropped the 12 named-regiment flag bearers (y1648_flagger_reg_*) that install_1648.py put on
Europa / Renaissance units. Removes the officer lines (European Guard gets im_empire_standard_bearer_heavy back), the
12 modeldb entries, and the files only those entries used.
usage: python remove_1648_regiment_flags.py <SS6.3 mod dir> [--dry]
Backup of modeldb + EDU: data/_backup_remove_reg_flags_2026-11-16."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse

SS = sys.argv[1]
DRY = "--dry" in sys.argv
P = lambda *a: os.path.join(SS, "data", *a)
MODELDB, EDU = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt")
BK = P("_backup_remove_reg_flags_2026-11-16")
rd = lambda p: open(p, encoding="latin-1", newline="").read()

# ---------- EDU ----------
edu = rd(EDU)
edu2, n_guard = re.subn(r'(?m)^(officer\s+)y1648_flagger_reg_breuner\b', r'\1im_empire_standard_bearer_heavy', edu)
edu2, n_off = re.subn(r'(?m)^officer\s+y1648_flagger_reg_\w+[ \t]*\r?\n', '', edu2)
assert n_guard == 1 and n_off == 11, (n_guard, n_off)
assert "y1648_flagger_reg_" not in edu2
print("EDU: European Guard standard bearer restored, 11 officer lines removed")

# ---------- modeldb ----------
st = rd(MODELDB)
count, (c0, c1), E = parse(st)
drop = [e for e in E if e['name'].lower().startswith("y1648_flagger_reg_")]
keep = [e for e in E if e not in drop]
assert len(drop) == 12, len(drop)
paths = lambda es: {p.replace("\\", "/").lower() for e in es for p in [l[0] for l in e['lods']] + [x for t in e['tex'] for x in t[1:3]] + [x for a in e['att'] for x in a[1:3]] if p}
orphan = sorted(paths(drop) - paths(keep))
body = st
for e in sorted(drop, key=lambda e: e['span'][0], reverse=True):
    s, t = e['span']
    while t < len(body) and body[t] in " \r\n":
        t += 1
    body = body[:s] + body[t:]
body = body[:c0] + str(count - len(drop)) + body[c1:]
c2, _, E2 = parse(body)
assert c2 == count - len(drop) and len(E2) + 1 == c2 and not any(e['name'].startswith("y1648_flagger_reg_") for e in E2)
print("modeldb:", count, "->", c2, "| orphaned files:", len(orphan))
for p in orphan:
    print("   ", p)

if DRY:
    print("DRY RUN"); sys.exit(0)
os.makedirs(BK, exist_ok=True)
for f in (MODELDB, EDU):
    shutil.copy2(f, os.path.join(BK, os.path.basename(f)))
open(EDU, "w", encoding="latin-1", newline="").write(edu2)
open(MODELDB, "w", encoding="latin-1", newline="").write(body)
for p in orphan:
    fp = P(*p.split("/"))
    if os.path.exists(fp) and "/_units/y1648/" in "/" + p:
        os.remove(fp)
print("removed")
