"""Drop the officer models no unit uses (2026-11-18, user: "drop all the officer we didnt use / dont need anymore").
Officer families pruned: flag_* (build_officer_flags), bearer_* (unit_banners), banner_* (faction banners), the 1648
flag bearers / officer (y1648_flagger*, y1648_1648_officer, y1648_hussaria_general).
Kept although no EDU officer line names them:
  - the build templates (flag_<body>_poland: unit_banners reads them)
  - the texture sources of used bearers: bearer_<kind>_s_<flag> -> flag_<kind>_<flag>; bearer_<hh|lh|rv>[_s]_<flag> ->
    flag_knight_<flag> (+ flag_knightfit_<flag>), so a rerun of unit_banners.py still works
  - anything named anywhere else in data/ or script/ (not only EDU officer lines)
Files: under unit_models/_Units/ss63_flags and ss63_banners every file no remaining modeldb entry references is
deleted; files of dropped 1648 entries elsewhere go too when nothing references them.
Rerun after build_officer_flags.py / unit_banners.py (they rebuild everything).
usage: python prune_officers.py <SS6.3 mod dir> [--dry]      Backup: data/_backup_prune_officers_2026-11-18 (modeldb)"""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit

SS = sys.argv[1]
DRY = "--dry" in sys.argv
D = os.path.join(SS, "data")
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
EDU = os.path.join(D, "export_descr_unit.txt")
BK = os.path.join(D, "_backup_prune_officers_2026-11-18")
FAM = re.compile(r"^(flag_|bearer_|banner_|y1648_flagger|y1648_1648_officer$|y1648_hussaria_general$)")
GEN_DIRS = ["unit_models/_Units/ss63_flags", "unit_models/_Units/ss63_banners"]

st = open(MODELDB, encoding="latin-1", newline="").read()
count, (c0, c1), E = parse(st)
names = {e['name'].lower(): e for e in E}
edu = open(EDU, encoding="latin-1").read()
used = {x.lower() for x in re.findall(r"(?m)^officer\s+(\S+)", edu)}

keep = set(used)
keep |= {n for n in names if re.match(r"flag_\w+?_poland$", n)}
for n in used:
    m = re.match(r"bearer_(knight|hat|plate)_s_(.+)$", n)
    if m:
        keep.add(f"flag_{m.group(1)}_{m.group(2)}")
    m = re.match(r"bearer_(hh|lh|rv)_(?:s_)?(.+)$", n)
    if m:
        keep |= {f"flag_knight_{m.group(2)}", f"flag_knightfit_{m.group(2)}"}
    m = re.match(r"bearer_knight_rb?_(.+)$", n)          # random-flag sets (random_sets.py): their members' sheets
    if m:
        from random_sets import RANDOM
        keep |= {f"flag_knight_{f}" for f in RANDOM[m.group(1)]}
# any other mention outside the EDU officer lines and the modeldb
other = []
for root in (D, os.path.join(SS, "script")):
    for dp, dn, fn in os.walk(root):
        if "_backup" in dp or "unit_models" in dp:
            continue
        for f in fn:
            if f.endswith((".txt", ".nut", ".lua", ".xml")) and f != "export_descr_unit.txt" and not f.startswith("_backup"):
                other.append(os.path.join(dp, f))
cand = [n for n in names if FAM.match(n) and n not in keep]
text = "\n".join(open(p, encoding="latin-1", errors="ignore").read().lower() for p in other)
mentioned = {n for n in cand if re.search(r"(?<![\w])" + re.escape(n) + r"(?![\w])", text)}
drop = sorted(set(cand) - mentioned)
print(f"officer-family entries: {sum(1 for n in names if FAM.match(n))}, used by units: {len(used & set(names))}, "
      f"kept as templates/sources: {len(keep - used)}, mentioned elsewhere: {sorted(mentioned)}")
print(f"dropping {len(drop)} entries")

def files_of(e):
    fs = {p for p, _ in e['lods']}
    for t in e['tex']:
        fs |= {t[1], t[2], t[3]}
    for a in e['att']:
        fs |= {a[1], a[2]}
    return {f.replace("\\", "/").lower() for f in fs if f}

remaining = [e for e in E if e['name'].lower() not in set(drop)]
ref = set().union(*(files_of(e) for e in remaining))
dropped_files = set().union(*(files_of(names[n]) for n in drop)) if drop else set()

# files to delete: unreferenced files in the generated dirs + unreferenced files of the dropped entries
dele = set()
for g in GEN_DIRS:
    base = os.path.join(D, *g.split("/"))
    for dp, dn, fn in os.walk(base):
        for f in fn:
            rel = os.path.relpath(os.path.join(dp, f), D).replace("\\", "/").lower()
            if rel not in ref:
                dele.add(os.path.join(dp, f))
for rel in dropped_files - ref:
    p = os.path.join(D, *rel.split("/"))
    if os.path.exists(p):
        dele.add(p)
size = sum(os.path.getsize(p) for p in dele)
print(f"deleting {len(dele)} files, {size / 1e6:.0f} MB")

if DRY:
    print("DRY RUN"); sys.exit()
os.makedirs(BK, exist_ok=True)
if not os.path.exists(os.path.join(BK, "battle_models.modeldb")):
    shutil.copy2(MODELDB, BK)
for e in sorted([names[n] for n in drop], key=lambda e: e['span'][0], reverse=True):
    s, t = e['span']
    while t < len(st) and st[t] in " \r\n":
        t += 1
    st = st[:s] + st[t:]
count2, (c0, c1), E2 = parse(st)
st = st[:c0] + str(count - len(drop)) + st[c1:]
c3, _, E3 = parse(st)
assert c3 == len(E3) + 1 == len(E) + 1 - len(drop), (c3, len(E3))
open(MODELDB, "w", encoding="latin-1", newline="").write(st)
for p in {os.path.normcase(os.path.abspath(x)) for x in dele}:      # one path may be listed twice (case / slashes)
    if os.path.exists(p):
        os.remove(p)
for g in GEN_DIRS:                                    # empty folders
    for dp, dn, fn in sorted(os.walk(os.path.join(D, *g.split("/"))), key=lambda x: -len(x[0])):
        if not os.listdir(dp):
            os.rmdir(dp)
print("written")
