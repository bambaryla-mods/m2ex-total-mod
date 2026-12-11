"""TESTWUP Phase 3, Task 3: the 4 regional nations (Cascadian Legions, Republican Guard, Yrch Stompers, Ondonti remnants)
recruit exactly like the existing regional nations (user 2026-11-27).
- EDB: each unit gets copies of its same-role/tier Commonwealth template's school lines with `prot_<group>` + the tier
  gates (me_protectorates._add_lines / _prot_line); castle_keep.py then moves them into the Keep (prof from keep_castle,
  elite from keep_citadel, all needing region_full).
- the 4 resources are declared on the hidden_resources line (121 in all);
- protectorate_data.nut is rewritten by protectorate_build.protectorate_data (INCLUDE_TW block) WITHOUT re-running
  protectorate_build.py (as prot_poland.py does); schools.nut then sets prot_<group> on the regions' provinces.
Idempotent (refuses to add lines twice). usage: python regionals.py [--dry]
backup: data/_backup_tw_phase3_2026-11-27/regionals/. After it: the EDB re-run order (castle_keep first)."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
import tw_groups as G

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
EDB = os.path.join(SD, "export_descr_buildings.txt")
EDU = os.path.join(SD, "export_descr_unit.txt")
NUT = os.path.join(SS, "script", "ss63", "protectorate_data.nut")
ROSTERS = os.path.join(SS, "_session_tools", "protectorate_rosters.json")
BK = os.path.join(SD, "_backup_tw_phase3_2026-11-27", "regionals")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def roster():
    return {"units": [{"type": t, "role": role, "tier": tier, "nation_id": g}
                      for t, (g, role, tier) in G.UNITS.items() if G.GROUPS[g]["kind"] == "regional"]}


def declare(edb):
    lines = edb.split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith("hidden_resources"))
    body, cr = lines[i].rstrip("\r"), "\r" if lines[i].endswith("\r") else ""
    have = body.split()[1:]
    add = [g["res"] for g in G.GROUPS.values() if g["kind"] == "regional" and g["res"] not in have]
    lines[i] = body + "".join(" " + r for r in add) + cr
    return "\n".join(lines), add


def apply(dry):
    import me_protectorates as mp
    import protectorate_build as PB
    edb, edu = rd(EDB), rd(EDU)
    if any(re.search(r'recruit_pool\s+"%s"' % re.escape(u["type"]), edb) for u in roster()["units"]):
        print("regionals: lines already present, nothing to do"); return 0
    edb, added_res = declare(edb)
    edb, n = mp._add_lines(edb, edu, roster())
    nut = PB.protectorate_data({"rosters": json.load(open(ROSTERS, encoding="utf-8"))["nations"]})
    print(f"regionals: +{n} lines, resources +{added_res}", "(dry)" if dry else "")
    if dry:
        return n
    os.makedirs(BK, exist_ok=True)
    for f in (EDB, NUT):
        if not os.path.exists(os.path.join(BK, os.path.basename(f))):
            shutil.copy2(f, BK)
    open(EDB, "w", encoding="latin-1", newline="").write(edb)
    open(NUT, "w", encoding="utf-8", newline="\n").write(nut)
    return n


if __name__ == "__main__":
    apply("--dry" in sys.argv)
