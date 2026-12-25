"""Look battle D24_Look_01: every unit of the 2026-12-24 batch at every armour look, against Angmar.
usage: python -m dec24.battle --apply | --remove"""
import os, re, shutil, sys
from dec03 import battles as B
from dec03.common import EDU, SD, edu_block, get_line, rd
from dec24.units import BATCH, put

NAME, TITLE = "D24_Look_01", "Christmas Eve batch: Britonus professionals, nobles, Scots"
TXT = os.path.join(SD, "text", "battle_descriptions.txt")


def strip(t):
    return "".join(l for l in t.splitlines(True) if not re.match(r"\{D24_LOOK_01_(TITLE|DESCR)\}", l))


def main(argv):
    d = os.path.join(B.CUSTOM, NAME)
    t0 = rd(TXT, "utf-16")
    t = strip(t0)
    if argv == ["--apply"]:
        edu = rd(EDU)
        units = []
        for u in BATCH:
            s, e = edu_block(edu, u)
            units += [(u, i) for i in range(len(get_line(edu[s:e], "armour_ug_models").split(",")))]
        assert len(units) <= 20, len(units)
        B.NAME, B.TITLE = NAME, TITLE
        B.FIXED = [("commonwealth", units), ("dominion", [(u, 0) for u in ("Northguard", "Angmarim Levies", "Iron Crown Warriors")])]
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(B.MAP, f), d)
        with open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="") as f:
            f.write(B.descr())
        nl = "\r\n" if "\r\n" in t else "\n"
        t = t.rstrip("\r\n") + nl + f"{{D24_LOOK_01_TITLE}}{TITLE}" + nl + "{D24_LOOK_01_DESCR}Every changed unit at every armour level." + nl
    elif argv == ["--remove"]:
        shutil.rmtree(d, ignore_errors=True)
    else:
        return print(__doc__)
    put(TXT, t, "utf-16")
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    print(argv[0], NAME)


if __name__ == "__main__":
    main(sys.argv[1:])
