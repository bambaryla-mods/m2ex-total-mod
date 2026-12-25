"""table of the generator's numbers for the two realms (and everything else it would change)"""
import csv, os
from . import common as C, units as U
R = {r["\ufefftype"]: r for r in csv.DictReader(open(os.path.join(C.ST, "stat_generator/out/sheet.csv"), encoding="utf-8"))}
K = "men pri_atk pri_chg sec_atk arm dfn shd mor cost".split()
for f, ts in U.ROSTER.items():
    for t, us in ts.items():
        print("\n", f, t)
        for u in us:
            r = R.get(u["typ"])
            print(f"  {u['name'][:38]:<38}", r and r["tier"], r and r["homeland"], [r["new_" + k] for k in K] if r else "MISSING", r and r["pri_weapon"], r and r["sec_weapon"])
own = U.owner_of()
for n in U.ENEIDAIN_UNITS: print(n, [(R[n]["now_" + k], R[n]["new_" + k]) for k in K if R[n]["now_" + k] != R[n]["new_" + k]], R[n]["home"], R[n]["tier"])
ch = [n for n, r in R.items() if n not in own and any(r["now_" + k] != r["new_" + k] for k in K)]
print("others that change:", len(ch), [(n, [(k, R[n]["now_" + k], R[n]["new_" + k]) for k in K if R[n]["now_" + k] != R[n]["new_" + k]]) for n in ch[:12]])
