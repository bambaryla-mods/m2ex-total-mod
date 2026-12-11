"""Elite school units need the whole region (2026-11-20, docs/features/2026-11-20-school-early-lockin.md).

Every Commonwealth recruit line gated on `hidden_resource school_polonus|britonus|romanus|burgher` whose unit is NOT in
that school's EARLY set gets `and hidden_resource region_full` appended; `region_full` is declared on the
hidden_resources line. schools.nut sets region_full on every province of a region that is fully held and established.
Native lines are not touched. Idempotent: lines that already carry region_full are skipped.
Afterwards re-run rebuild_boon_data.py --apply and gen_recruit_filter.py --apply.
usage: python school_elite_lock.py [--apply]"""
import os, re, sys, shutil, collections

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
EDB = os.path.join(SS, "data", "export_descr_buildings.txt")
BK = os.path.join(SS, "data", "_backup_school_elite_2026-11-20")
APPLY = "--apply" in sys.argv
RES = "region_full"

EARLY = {
    "polonus": {"Polish Empire archers", "Polish Halberdmen", "Polish Handgunners", "Polish Swordsmen of Empire",
                "Polish Swordsmen of Empire mounted", "Noble Spearmen", "Dismounted Polish Nobles", "Polish Nobles",
                "Polonus Serpentine"},
    "britonus": {"British Empire archers", "British Halberdmen", "British Handgunners", "British Swordsmen of Empire",
                 "British Swordsmen of Empire mounted", "Arnor Serpentine", "Dunedain Arquebusier Company",
                 "Elven Rifle Company", "Northmen Bandolets"},
    "romanus": {"Roman Empire archers", "Roman Halberdmen", "Roman Handgunners", "Roman Swordsmen of Empire",
                "Roman Swordsmen of Empire mounted", "Romanus Serpentine"},
    "burgher": {"Burgher Town Watch", "Burgher City Handguns", "Empire archers", "Halberdmen", "Handgunners",
                "Swordsmen of Empire", "Swordsmen of Empire mounted", "Army Serpentines"},
}
GATE = re.compile(r"(?<!not )hidden_resource school_(polonus|britonus|romanus|burgher)\b")
POOL = re.compile(r'^\s*recruit_pool\s+"([^"]+)"')


def main():
    raw = open(EDB, encoding="latin-1", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)
    seen = collections.defaultdict(collections.Counter)    # school -> type -> lines
    early = collections.Counter()
    elite = collections.Counter()
    changed = 0
    declared = False
    for i, l in enumerate(lines):
        if l.startswith("hidden_resources"):
            words = l.split()
            if RES in words:
                declared = True
            else:
                lines[i] = l.rstrip() + " " + RES
                changed += 1
            continue
        m = POOL.match(l)
        if not m:
            continue
        g = GATE.search(l)
        if not g:
            continue
        school, unit = g.group(1), m.group(1)
        seen[school][unit] += 1
        if unit in EARLY[school]:
            early[school] += 1
            continue
        elite[school] += 1
        if RES in l:
            continue
        lines[i] = l.rstrip() + " and hidden_resource " + RES
        changed += 1
    for school in EARLY:
        missing = EARLY[school] - set(seen[school])
        print(f"== {school}: {early[school]} early / {elite[school]} elite lines")
        for unit, n in sorted(seen[school].items()):
            print(f"   {'early' if unit in EARLY[school] else 'ELITE'}  {n:3d}  {unit}")
        if missing:
            print(f"   !! early types with no line: {sorted(missing)}")
    print(f"region_full declared before: {declared}; lines to change: {changed}")
    if not APPLY or changed == 0:
        return
    os.makedirs(BK, exist_ok=True)
    dst = os.path.join(BK, "export_descr_buildings.txt")
    if not os.path.exists(dst):
        shutil.copy2(EDB, dst)
    open(EDB, "w", encoding="latin-1", newline="").write(nl.join(lines))
    print(f"written; backup at {dst}")


if __name__ == "__main__":
    import sys
    sys.exit("RETIRED 2026-11-22: tiers now come from cw_tiers.py; run cw_recruit_rules.py instead (re-running this would re-lock everything outside the old early set). EARLY stays importable for gen_research_data.py.")
    main()
