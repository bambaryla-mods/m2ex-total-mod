"""TEST (2026-11-17): can a mixed unit (EDU `soldiers { }` block) carry officers on the current M2EX build?
An earlier build failed at startup ("Missing attributes field") when officer lines followed the block. The user asked
to re-check on the newest version.
apply  <unit> <officer> : one officer line right after the block's closing brace (where a normal unit has them)
revert              : the EDU back from the copy taken by apply
usage: python test_mixed_officer.py <SS6.3 mod dir> apply "Halberdmen" flag_hat_lubeck | revert"""
import sys, os, re, shutil

SS, mode = sys.argv[1], sys.argv[2]
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
BK = os.path.join(SS, "data", "_backup_mixed_officer_test_2026-11-17.txt")
if mode == "revert":
    shutil.copy2(BK, EDU); os.remove(BK); print("EDU restored"); sys.exit()
unit, officer = sys.argv[3], sys.argv[4]
assert not os.path.exists(BK), "a test is already applied - revert first"
shutil.copy2(EDU, BK)
edu = open(EDU, encoding="latin-1", newline="").read()
parts = re.split(r"(?m)^(?=type\s)", edu)
for k, b in enumerate(parts):
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if m and m.group(1) == unit:
        nl = "\r\n" if "\r\n" in b else "\n"
        blk = re.search(r"(?m)^soldiers[^\n]*\n\{.*?^\}\r?\n", b, re.S)
        assert blk, "not a mixed unit"
        parts[k] = b[:blk.end()] + f"officer          {officer}{nl}" + b[blk.end():]
        print(parts[k][blk.start():blk.end() + 60].splitlines()[-2:])
        break
else:
    raise SystemExit("unit not found")
open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
print("applied to", unit)
