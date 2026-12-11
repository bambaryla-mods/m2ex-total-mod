"""TESTWUP Phase 3, Task 2: the undead recruit the Draugr (spec: professional level, the undead's own lines).
Each Draugr gets a copy of every EDB line of its template (tw_groups.DRAUGR_LINES) outside the castle_keep chain
or dark_lair (castle_keep.py / gen_dark_lairs.py regenerate those), right after the template's line, only the unit name
changed. Idempotent; a Draugr line found inside a regenerated chain is removed (review fix 2026-11-27).
usage: python draugr.py [--dry]      backup: data/_backup_tw_phase3_2026-11-27/draugr/"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tw_groups as G

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDB = os.path.join(SD, "export_descr_buildings.txt")
BK = os.path.join(SD, "_backup_tw_phase3_2026-11-27", "draugr")
POOL = re.compile(r'^\s*recruit_pool\s+"([^"]+)"')
SKIP = ("castle_keep", "dark_lair")          # chains rebuilt by their own generators


def plan(edb):
    """(new EDB text, lines added)."""
    lines = edb.split("\n")
    have = {l.rstrip("\r") for l in lines}
    out, building, n = [], None, 0
    for l in lines:
        m = re.match(r"\s*building\s+(\S+)", l)
        if m:
            building = m.group(1)
        m = POOL.match(l)
        if m and building in SKIP and m.group(1) in G.DRAUGR_LINES:
            n += 1                                   # ours, in a regenerated chain: drop it
            continue
        out.append(l)
        if not m or building in SKIP:
            continue
        for t, tpl in G.DRAUGR_LINES.items():
            if m.group(1) == tpl:
                new = l.replace(f'"{tpl}"', f'"{t}"', 1)
                if new.rstrip("\r") not in have:
                    out.append(new)
                    n += 1
    return "\n".join(out), n


def apply(dry):
    edb = open(EDB, encoding="latin-1", newline="").read()
    new, n = plan(edb)
    print(f"draugr: {n} lines added or removed", "(dry)" if dry else "")
    if not dry and n:
        os.makedirs(BK, exist_ok=True)
        if not os.path.exists(os.path.join(BK, "export_descr_buildings.txt")):
            shutil.copy2(EDB, BK)
        open(EDB, "w", encoding="latin-1", newline="").write(new)
    return n


if __name__ == "__main__":
    apply("--dry" in sys.argv)
