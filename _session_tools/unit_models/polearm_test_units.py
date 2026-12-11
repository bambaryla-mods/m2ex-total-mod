"""TEMPORARY (plan Task 4 step 4, 2026-11-23): two Commonwealth custom-battle units to look at the spear -> halberd / pike
conversion in game. Copies of "British Halberdmen" (Support Spearmen, model medm_nspear_milit16).
usage: python polearm_test_units.py            install (backup in data/_backup_polearm_test_2026-11-23)
       python polearm_test_units.py --remove   restore the backup and delete the test files"""
import os, sys, re, shutil, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from modeldb import parse, emit

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
BK = os.path.join(SD, "_backup_polearm_test_2026-11-23")
CUSTOM = os.path.join(SD, "unit_models", "_Units", "ss63_custom")
FILES = {"modeldb": os.path.join(SD, "unit_models", "battle_models.modeldb"), "edu": os.path.join(SD, "export_descr_unit.txt"),
         "text": os.path.join(SD, "text", "export_units.txt")}
TESTS = [("halberd", "TEST Halberd Conversion", "TEST_Halberd_Conversion"), ("pike", "TEST Pike Conversion", "TEST_Pike_Conversion")]
STAGE = os.path.join(SD, "_backup_polearm_test_2026-11-23", "stage")

if "--remove" in sys.argv:
    # DONE 2026-11-24. Never again: this restores WHOLE-FILE backups from before Tasks 6-14 and rolled all of them back
    # once (recovered via retire_renaissance backup + recover_prot_models.py).
    sys.exit("test units already removed 2026-11-24; refusing to restore the 2026-11-23 whole-file backups")
    for k, p in FILES.items():
        shutil.copy2(os.path.join(BK, os.path.basename(p)), p)
    for f in json.load(open(os.path.join(BK, "copied.json"))):
        if os.path.exists(f):
            os.remove(f)
    print("restored", list(FILES), "and removed the test files")
    sys.exit()

import polearm_swap
os.makedirs(BK, exist_ok=True)
for p in FILES.values():
    b = os.path.join(BK, os.path.basename(p))
    if not os.path.exists(b):
        shutil.copy2(p, b)
mt = open(FILES["modeldb"], encoding="latin-1", newline="").read()
count, (c0, c1), E = parse(mt)
D = {e["name"]: e for e in E}
assert "test_halberd_conv" not in D, "already installed - run --remove first"
src = D["medm_nspear_milit16"]
new, copied = [], []
for w, ty, dic in TESTS:
    man = polearm_swap.convert("medm_nspear_milit16", w, f"test_{w}_conv", STAGE, faction="commonwealth")
    for f in os.listdir(STAGE):
        if f.startswith(f"test_{w}_conv"):
            shutil.copy2(os.path.join(STAGE, f), os.path.join(CUSTOM, f)); copied.append(os.path.join(CUSTOM, f))
    facs = [t[0] for t in src["tex"]]
    new.append({"name": f"test_{w}_conv", "flag": src["flag"], "lods": [(man["mesh"], 1000000)],
                "tex": [(f, man["body"][0], man["body"][1], "") for f in facs],
                "att": [(f, man["att"][0], man["att"][1], 0) for f in facs],
                "mounts": [man["mount"]], "torch": src["torch"]})
body = mt[:c0] + str(count + len(new)) + mt[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body); assert c2 == count + len(new) and len(E2) + 1 == c2
open(FILES["modeldb"], "w", encoding="latin-1", newline="").write(body)

edu = open(FILES["edu"], encoding="latin-1", newline="").read()
nl = "\r\n" if "\r\n" in edu else "\n"
blk = re.search(r"(?ms)^type\s+British Halberdmen[ \t]*\r?$.*?(?=^recruit_priority_offset)", edu).group(0)
out = []
for w, ty, dic in TESTS:
    b = re.sub(r"(?m)^type\s+.*$", f"type             {ty}", blk)
    b = re.sub(r"(?m)^dictionary\s+.*$", f"dictionary       {dic}", b)
    b = re.sub(r"(?m)^soldier\s+[^,]+", f"soldier          test_{w}_conv", b)
    b = re.sub(r"(?m)^armour_ug_models\s+.*$", "armour_ug_models " + ", ".join([f"test_{w}_conv"] * 4), b)
    if w == "pike":
        b = re.sub(r"(?m)^(attributes\s+.*?)\s*$", r"\1, pike", b)
    out.append(b.rstrip() + nl + "recruit_priority_offset    0")
edu = edu.rstrip("\r\n") + nl + nl + "; ===== TEMPORARY polearm conversion test units (polearm_test_units.py) =====" + nl + (nl + nl).join(out) + nl + nl
open(FILES["edu"], "w", encoding="latin-1", newline="").write(edu)

u = open(FILES["text"], encoding="utf-16", newline="").read()
u = u.rstrip("\r\n") + "\n" + "\n".join(f"{{{dic}}}{ty}\n{{{dic}_descr}}Temporary test of the {w} conversion.\n{{{dic}_descr_short}}Test unit." for w, ty, dic in TESTS) + "\n"
open(FILES["text"], "w", encoding="utf-16", newline="").write(u)
for w, ty, dic in TESTS:
    for sub, a, b in (("units", "#Halberdmen_stir.tga", f"#{dic}.tga"), ("unit_info", "Halberdmen_stir_info.tga", f"{dic}_info.tga")):
        s = os.path.join(SD, "ui", sub, "commonwealth", a); d = os.path.join(SD, "ui", sub, "commonwealth", b)
        if os.path.exists(s):
            shutil.copy2(s, d); copied.append(d)
json.dump(copied, open(os.path.join(BK, "copied.json"), "w"))
print("installed:", [t[1] for t in TESTS], "modeldb", count, "->", c2)
