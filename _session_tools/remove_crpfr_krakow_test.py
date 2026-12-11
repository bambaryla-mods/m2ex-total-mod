"""Remove the TEMPORARY CRPFR Krakow test units (install_crpfr_krakow.py): EDU section, CRP_ text lines, crpk_ models,
copied files and cards. Files still referenced by any remaining modeldb entry are kept (polonus_rework reused sprites).
usage: python remove_crpfr_krakow_test.py <SS6.3 mod dir> [--dry]"""
import sys, os, re, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
from modeldb import parse

SS = sys.argv[1]; DRY = "--dry" in sys.argv
SD = os.path.join(SS, "data"); P = lambda *a: os.path.join(SD, *a)
BK = P("_backup_remove_crpfr_test_2026-11-14")
MODELDB, EDU, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), P("text", "export_units.txt")
COPIED = P("_backup_crpfr_krakow_2026-11-14", "copied_files.txt")
rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()

# EDU: the temporary section is the last one in the file
edu = rd(EDU)
a = edu.index("; ===== TEMPORARY CRPFR Krakow test units")
assert "; =====" not in edu[a + 10:], "temporary section is not last"
edu2 = edu[:a].rstrip("\r\n") + "\r\n"
assert "crpk_" not in edu2 and not re.search(r'(?m)^type\s+CRP ', edu2)
print("EDU: removed", len(re.findall(r'(?m)^type\s+CRP ', edu)), "units")

# text
u = rd(TXT, "utf-16")
lines = u.split("\n")
keep = [l for l in lines if not l.lstrip("﻿").startswith("{CRP_")]
u2 = "\n".join(keep)
print("text: removed", len(lines) - len(keep), "lines")

# modeldb
st = rd(MODELDB)
count, (c0, c1), E = parse(st)
drop = [e for e in E if e['name'].lower().startswith("crpk_")]
body = st
for e in sorted(drop, key=lambda e: -e['span'][0]):
    s, t = e['span']
    while t < len(body) and body[t] in " \r\n\t":
        t += 1
    body = body[:s] + body[t:]
cnt = count - len(drop)
i = body.index(str(count), c0 - 5)
body = body[:i] + str(cnt) + body[i + len(str(count)):]
c2, _, E2 = parse(body)
assert c2 == cnt and len(E2) + 1 == c2 and not any(e['name'].lower().startswith("crpk_") for e in E2)
print(f"modeldb: -{len(drop)} crpk_ entries ({count} -> {cnt})")

# files: only those nothing else references
ref = set()
for e in E2:
    for p, _ in e['lods']:
        ref.add(p.lower())
    for _, x, y, z in e['tex']:
        ref |= {x.lower(), y.lower(), z.lower()}
    for _, x, y, _ in e['att']:
        ref |= {x.lower(), y.lower()}
def referenced(rel):
    r = rel.replace("\\", "/").lower()
    return r in ref or (r.endswith(".texture") and re.sub(r'_\d{3}\.texture$', '.spr', r) in ref)
copied = [l.strip() for l in open(COPIED).read().splitlines() if l.strip()]
gone, kept = [], []
for rel in copied:
    if not os.path.exists(P(rel)):
        continue
    (kept if referenced(rel) else gone).append(rel)
print(f"files: delete {len(gone)}, keep {len(kept)} still referenced")

if DRY:
    print("DRY RUN"); sys.exit()
os.makedirs(BK, exist_ok=True)
for p in (MODELDB, EDU, TXT):
    d = os.path.join(BK, os.path.basename(p))
    if not os.path.exists(d):
        shutil.copy2(p, d)
open(EDU, "w", encoding="latin-1", newline="").write(edu2)
open(TXT, "w", encoding="utf-16", newline="").write(u2)
open(MODELDB, "w", encoding="latin-1", newline="").write(body)
for rel in gone:
    os.remove(P(rel))
root = P("unit_models", "_Units", "crpfr_krakow")
for dp, dn, fs in sorted(os.walk(root), key=lambda x: -len(x[0])):
    if not os.listdir(dp):
        os.rmdir(dp)
print("removed; backup in", BK)
