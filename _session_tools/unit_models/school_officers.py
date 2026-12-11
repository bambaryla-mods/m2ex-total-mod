"""School standard bearers (2026-11-17, user): the first officer of every
  Romanus unit   = the roman signifer with the SPQR vexillum          flag_roman_spqr
  Burgher unit   = the 1648 hat bearer with the Hanseatic (Lubeck) flag flag_hat_lubeck
  Polonus unit   = the knight with the Commonwealth of Two Nations flag flag_knight_rzeczpospolita
  Britonus unit  = the hat bearer with the Union Flag                   flag_hat_britain
"They lose other officers for now": every other officer line of those units is removed.
A unit's school = the hidden_resource school_<x> on its EDB recruit lines. Mixed units (a `soldiers { }` block) can't
carry officers (the engine fails to start), so they are skipped and listed.
usage: python school_officers.py <SS6.3 mod dir>      Backup: data/_backup_school_officers_2026-11-17/"""
import sys, os, re, shutil

SS = sys.argv[1]
D = os.path.join(SS, "data")
EDU = os.path.join(D, "export_descr_unit.txt")
BK = os.path.join(D, "_backup_school_officers_2026-11-17")
BEARER = {"romanus": "flag_roman_spqr", "burgher": "flag_hat_lubeck", "polonus": "flag_knight_rzeczpospolita",
          "britonus": "flag_hat_britain"}

edb = open(os.path.join(D, "export_descr_buildings.txt"), encoding="latin-1").read()
school = {}
for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource\s+school_(\w+)', edb):
    if m.group(2) in BEARER:
        school.setdefault(m.group(1), set()).add(m.group(2))
clash = {u: s for u, s in school.items() if len(s) > 1}
assert not clash, clash

os.makedirs(BK, exist_ok=True)
if not os.path.exists(os.path.join(BK, "export_descr_unit.txt")):
    shutil.copy2(EDU, BK)
edu = open(EDU, encoding="latin-1", newline="").read()
parts = re.split(r"(?m)^(?=type\s)", edu)
done, mixed = {s: 0 for s in BEARER}, []
for k, b in enumerate(parts):
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not m or m.group(1) not in school:
        continue
    s = next(iter(school[m.group(1)]))
    if re.search(r"(?m)^soldiers[^\n]*\n\{", b):
        mixed.append((s, m.group(1))); continue
    nl = "\r\n" if "\r\n" in b else "\n"
    b = re.sub(r"(?m)^officer\s[^\r\n]*\r?\n", "", b)
    b, n = re.subn(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda mm: mm.group(1) + f"officer          {BEARER[s]}{nl}", b, count=1)
    assert n == 1, m.group(1)
    parts[k] = b; done[s] += 1
open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
print("units with the school bearer:", done)
print("mixed, skipped:", len(mixed))
for s, u in sorted(mixed):
    print(f"  {s:9} {u}")
