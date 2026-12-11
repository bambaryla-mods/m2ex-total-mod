"""Sejmguard Cavalry (EDU 'Reiksguard') -> single model, like Dismounted Sejmguard was (2026-11-17), and officers for both.
  - soldiers block (crp_impg*_hre + _brand, crp_gothkn_* at armour 3) -> soldier crp_impg0_hre, armour_ug_levels 0, 3, 6, 9,
    armour_ug_models crp_impg0_hre, crp_impg1_hre, crp_impg1_hre, crp_impg1_hre (mirrors the dismounted unit)
  - modeldb: crp_impg0_brand, crp_impg1_brand, crp_gothkn_hre, crp_gothkn_brand removed; gothic_knights lod meshes (only
    theirs) moved to the backup's files/
  - officers on both Sejmguard units: Commonwealth flag (plate body), the Order champion, Lithuanian Pogon banner
usage: python sejmguard_single.py <SS6.3 mod dir>   (idempotent)
Backup: data/_backup_sejmguard_cav_2026-11-17/"""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse

SS = sys.argv[1]
D = os.path.join(SS, "data")
EDU = os.path.join(D, "export_descr_unit.txt")
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
BK = os.path.join(D, "_backup_sejmguard_cav_2026-11-17")
DROP = {"crp_impg0_brand", "crp_impg1_brand", "crp_gothkn_hre", "crp_gothkn_brand"}
OFFICERS = ["flag_plate_rzeczpospolita", "Knights_of_origo_champion", "flag_plate_pogon_banner"]

os.makedirs(os.path.join(BK, "files"), exist_ok=True)
for f in (EDU, MODELDB):
    if not os.path.exists(os.path.join(BK, os.path.basename(f))):
        shutil.copy2(f, BK)

edu = open(EDU, encoding="latin-1", newline="").read()
parts = re.split(r"(?m)^(?=type\s)", edu)
for k, b in enumerate(parts):
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not m or m.group(1) not in ("Reiksguard", "dismounted Reiksguard"):
        continue
    nl = "\r\n" if "\r\n" in b else "\n"
    if m.group(1) == "Reiksguard":
        blk = re.search(r"(?m)^soldiers\s+([^\r\n]+)\r?\n\{.*?^\}\r?\n", b, re.S)
        if blk:
            b = (b[:blk.start()] + "soldier          crp_impg0_hre, " + blk.group(1).strip() + nl + b[blk.end():])
            b = re.sub(r"(?m)^armour_ug_(levels|models)[^\r\n]*\r?\n", "", b)
            b = re.sub(r"(?m)^(ownership\s)", "armour_ug_levels 0, 3, 6, 9" + nl +
                       "armour_ug_models crp_impg0_hre, crp_impg1_hre, crp_impg1_hre, crp_impg1_hre" + nl + r"\1", b, count=1)
    b = re.sub(r"(?m)^officer\s[^\r\n]*\r?\n", "", b)
    b = re.sub(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda mm: mm.group(1) + "".join(f"officer          {o}{nl}" for o in OFFICERS), b, count=1)
    parts[k] = b
edu = "".join(parts)
open(EDU, "w", encoding="latin-1", newline="").write(edu)
left = [x for x in DROP if re.search(r"\b%s\b" % x, edu, re.I)]
assert not left, left

st = open(MODELDB, encoding="latin-1", newline="").read()
count, (c0, c1), E = parse(st)
gone = [e for e in E if e["name"].lower() in DROP]
keep_meshes = {l[0].lower() for e in E if e["name"].lower() not in DROP for l in e["lods"]}
for e in sorted(gone, key=lambda e: e["span"][0], reverse=True):
    s0, t0 = e["span"]
    while t0 < len(st) and st[t0] in " \r\n":
        t0 += 1
    st = st[:s0] + st[t0:]
count2, (c0, c1), E2 = parse(st)
st = st[:c0] + str(count - len(gone)) + st[c1:]
c3, _, E3 = parse(st)
assert c3 == len(E3) + 1 == count - len(gone) and len(E3) == len(E) - len(gone)
open(MODELDB, "w", encoding="latin-1", newline="").write(st)
moved = 0
for e in gone:
    for l in e["lods"]:
        p = os.path.join(D, *l[0].split("/"))
        if l[0].lower() not in keep_meshes and os.path.exists(p):
            shutil.move(p, os.path.join(BK, "files", l[0].replace("/", "__"))); moved += 1
print("removed entries:", [e["name"] for e in gone], "| meshes moved:", moved)
