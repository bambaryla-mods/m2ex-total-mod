"""Chieftain's Guard (me_guard_of_the_hand) moved to Dunland on 2026-12-06, but Yrch armies in running campaigns still
hold it: Yrch units of a type Yrch didn't own, with officers (eriador_captain*) that had no yrch texture. Suspected in
the 2026-12-06 17:29 battle crash (HeroAbilityManager::EnsureAbilitiesBuilt).
Fix: put yrch back in ownership (recruitment stays Dunland-only: the EDB lines say factions { dunland, }) and give
every model the unit uses a yrch texture/attachment line copied from its dunland one (else merc, else first).
usage: python chieftains_guard_yrch.py <SS6.3/data> [--apply]"""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit

DATA = sys.argv[1]; APPLY = "--apply" in sys.argv
UNIT, FAC = "me_guard_of_the_hand", "yrch"
EDU = os.path.join(DATA, "export_descr_unit.txt")
MODELDB = os.path.join(DATA, "unit_models", "battle_models.modeldb")

edu = open(EDU, "rb").read()
m = re.search(rb"\ntype\s+" + UNIT.encode() + rb"\s*\r?\n(.*?)(?=\ntype\s)", edu, re.S)
blk = m.group(1)
own = re.search(rb"^(ownership[ \t]+)([^;\r\n]*?)([ \t]*\r?)$", blk, re.M)
facs = [x.strip() for x in own.group(2).decode().split(",") if x.strip()]
new_edu = edu
if FAC not in facs:
    facs.insert(facs.index("slave") if "slave" in facs else len(facs), FAC)
    a = m.start(1) + own.start(2); b = m.start(1) + own.end(2)
    new_edu = edu[:a] + ", ".join(facs).encode() + edu[b:]
print("ownership:", ", ".join(facs))

models = re.findall(rb"^soldier[ \t]+([^,\s]+)", blk, re.M) + re.findall(rb"^officer[ \t]+(\S+)", blk, re.M)
ug = re.search(rb"^armour_ug_models[ \t]+([^;\r\n]+)", blk, re.M)
if ug:
    models += [x.strip() for x in ug.group(1).split(b",")]
models = list(dict.fromkeys(x.decode().lower() for x in models))

t = open(MODELDB, encoding="latin-1", newline="").read()
count, _, E = parse(t)
D = {e["name"].lower(): e for e in E}
edits = []
for name in models:
    e = D.get(name)
    if e is None:
        print(f"  {name}: NOT IN MODELDB"); continue
    if FAC in {x[0] for x in e["tex"]}:
        print(f"  {name}: has {FAC}"); continue
    pick = lambda L: next((x for x in L if x[0] == "dunland"), next((x for x in L if x[0] == "merc"), L[0] if L else None))
    tex, att = pick(e["tex"]), pick(e["att"])
    e["tex"].append((FAC,) + tuple(tex[1:]))
    if att is not None and FAC not in {x[0] for x in e["att"]}:
        e["att"].append((FAC,) + tuple(att[1:]))
    edits.append(e)
    print(f"  {name}: + {FAC} (copy of {tex[0]})")

out = t
for e in sorted(edits, key=lambda e: -e["span"][0]):
    a, b = e["span"]
    out = out[:a] + emit(e) + out[b:]
c2, _, E2 = parse(out)
assert c2 == count and len(E2) == len(E)
for e in edits:
    assert FAC in {x[0] for x in next(x for x in E2 if x["name"] == e["name"])["tex"]}

if APPLY:
    if new_edu != edu:
        open(EDU, "wb").write(new_edu)
    if edits:
        bk = MODELDB + ".bak_cgyrch_2026-12-06"
        if not os.path.exists(bk):
            shutil.copy2(MODELDB, bk)
        open(MODELDB, "w", encoding="latin-1", newline="").write(out)
    print("written")
else:
    print("dry run; --apply to write")
