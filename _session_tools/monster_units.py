"""Monster category (2026-12-01): switch the creature units to M2EX's `category monster`, so polearm infantry
gets its monsterEffect bonus against them in melee (script/ss63/monster_bane.nut sets the bonuses).
The user's list: Minotaurs, Bestigors (+ Chieftain Bodyguard on the bestigor model) and the trolls (not half-trolls or
troll-men). Balrogs: no such unit in the EDU (only orphan text entries), so none.

    python _session_tools/monster_units.py            # set category monster on MONSTERS
    python _session_tools/monster_units.py --check    # print each unit's current category
    python _session_tools/monster_units.py --remove   # set them back to infantry (all were infantry)
Backup of the EDU before the first run: _backup_monster_probe_2026-12-01/export_descr_unit.txt
"""
import os, re, sys

EDU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "export_descr_unit.txt")
MONSTERS = [
    # beastmen
    "Minotaurs", "Bestigor Herd", "Chieftain Bodyguard",
    # trolls
    "Mountain Trolls", "Battle Trolls", "Snow Trolls", "me_olog_hai", "me_trolls", "me_cave_trolls", "me_crag_trolls",
    "me_armoured_crag_trolls", "me_troll_avengers", "me_snow_trolls", "me_blue_crag_troll_hurlers",
    "me_trolls_of_the_white_hand", "me_troll_drummers", "me_cave_troll_drummers",
]


def main():
    with open(EDU, encoding="latin-1", newline="") as f:
        src = f.read()
    want = "infantry" if "--remove" in sys.argv else "monster"
    out = src
    for name in MONSTERS:
        pat = re.compile(r"(\ntype[ \t]+" + re.escape(name) + r"[ \t]*\r?\n(?:[^\n]*\n){0,4}?category[ \t]+)(\w+)")
        m = pat.search(out)
        if not m:
            sys.exit(f"not found: {name}")
        if "--check" in sys.argv:
            print(f"{name:32} {m.group(2)}")
            continue
        if m.group(2) not in ("infantry", "monster"):
            sys.exit(f"{name}: unexpected category {m.group(2)}")
        out = out[:m.start(2)] + want + out[m.end(2):]
    if "--check" in sys.argv:
        return
    if out != src:
        with open(EDU, "w", encoding="latin-1", newline="") as f:
            f.write(out)
    print(f"{len(MONSTERS)} units -> category {want}")


if __name__ == "__main__":
    main()
