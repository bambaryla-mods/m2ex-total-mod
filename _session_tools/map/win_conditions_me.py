"""ME plan 4, Task 5: win conditions of the factions placed on Middle-earth (2026-11-24). Their hold_regions were copied
from their template factions (European capitals); now each holds its own start provinces (place_factions.PLACEMENT),
in the normal and the short campaign. take_regions / outlive stay (absent factions in outlive lists: plan 3).
Also drops any hold_regions entry that names a province no longer on the map.
usage: python win_conditions_me.py [--dry]      backup: data/_backup_me_map_2026-11-24/placement/"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import place_factions as pf

WIN = os.path.join(pf.CAMP, "descr_win_conditions.txt")


def apply(dry):
    t = pf.rd(WIN)
    have = set(re.findall(r"(?m)^(\S+_Province)\s*$", pf.rd(os.path.join(pf.BASE, "descr_regions.txt"))))
    lines, fac, n = t.split("\n"), None, 0
    for i, l in enumerate(lines):
        m = re.match(r"^(\w+)\s*\r?$", l)
        if m:
            fac = m.group(1)
            continue
        m = re.match(r"^((?:short_campaign )?hold_regions )([^\r]*)(\r?)$", l)
        if not m:
            continue
        if fac in pf.PLACEMENT:
            new = " ".join(pf.PLACEMENT[fac]) + " "
        else:
            new = " ".join(x for x in m.group(2).split() if x in have) + " "
        if new != m.group(2):
            lines[i] = m.group(1) + new + m.group(3)
            n += 1
    print(f"{n} hold_regions lines changed", "(dry)" if dry else "")
    if dry:
        return
    bk = os.path.join(pf.BACKUP, "descr_win_conditions.txt")
    os.makedirs(pf.BACKUP, exist_ok=True)
    if not os.path.exists(bk):
        shutil.copy2(WIN, bk)
    open(WIN, "wb").write("\n".join(lines).encode("latin-1"))


if __name__ == "__main__":
    apply("--dry" in sys.argv)
