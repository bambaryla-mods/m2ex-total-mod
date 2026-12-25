"""TEMP test battles for the battle doctrines (2026-11-30): one historical battle per scenario, Poland (the player)
against one or two AI factions, optionally with an AI ally on Poland's side. Map + snapshot copied from ORD_Look_01.
Run them with script/dev/doctrine_battle_hooks.nut as script/ss63/dev_hooks.nut.

    python _session_tools/doctrine_battles.py            # write data/world/maps/battle/custom/DOC_<id>/ + titles
    python _session_tools/doctrine_battles.py --remove   # delete them again (folders + their title lines only)
"""
import os, re, shutil, sys

MOD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CUSTOM = os.path.join(MOD, "data", "world", "maps", "battle", "custom")
# every look battle is fought on one tile, same terrain: take the first one still installed (ORD_Look_01 is gone)
BASE = next((os.path.join(CUSTOM, b) for b in ("ORD_Look_01", "LL_Look_01", "B2_Look_01")
             if os.path.isdir(os.path.join(CUSTOM, b))), os.path.join(CUSTOM, "ORD_Look_01"))
TXT = os.path.join(MOD, "data", "text", "battle_descriptions.txt")
TILE = re.search(r"custom_location\s+Lombardy\s*\{\s*location\s+(\d+)\s+(\d+)",      # kept on land by map/custom_locations.py
                 open(os.path.join(MOD, "data", "custom_locations.txt"), encoding="latin-1").read()).groups()

MINE = ["Gondor Infantry", "Gondor Infantry", "Gondor Infantry", "Gondor Infantry", "Gondor Spearmen", "Gondor Spearmen",
        "Gondor Spearmen", "Kingsguard", "Kingsguard", "Gondor Infantry"]
# (name, the AI side attacks?, enemy armies [(faction, units)], AI allies on Poland's side [(faction, units)])
BATTLES = [
    ("Undead", False, [("undead", ["Undead Skeleton Warriors", "Undead Skeleton Warriors", "Undead Zombies",
                                   "Undead Zombies", "tw_draugr", "Tomb Skeleton Archers"])], []),
    ("Forest", False, [("forest", ["Gor Herd", "Gor Herd", "Bestigor Herd", "Ungor Spearmen", "Ungor Raiders",
                                   "Minotaurs"])], []),
    ("Rohan", False, [("rohan", ["rohan rider", "rohan rider", "Rohan Horsearchers", "Rohan Horsearchers",
                                 "Rohan Axemen", "archers"])], []),
    ("Gondor", False, [("gondor", ["Gondor Spearmen", "Gondor Spearmen", "Gondor Pikemen", "Gondor Infantry",
                                   "Citadel Guard Archers", "gondor yeomen archers"])], []),
    ("Harad", False, [("harad", ["Southron Spearmen", "Southron Spearmen", "Harad Archers", "Corsairs"])], []),
    # added after the final review (2026-12-01): the other doctrines, AI attackers, and a mixed battle
    ("Arnor", False, [("arnor", ["Arnor Militia", "Arnor Pikemen", "Dismounted Arnor MAA", "Arnorian Archers",
                                 "Arnorian Archers", "Arnor Knights"])], []),
    ("Dale", False, [("dale", ["Bardian Archers", "Dale Longbowmen", "Dale Woodsmen", "Dalesmen", "Rhovanion Spearmen",
                               "Dale Cavalry"])], []),
    ("Tanarukk", True, [("tanarukk", ["Black Orcs", "Mutate Boyz", "Mutate Stabbas", "Mutate Arrer Boyz",
                                      "Savage Big Uns", "Mutate Boar Boyz"])], []),
    ("Goblins", False, [("goblins", ["Goblin Orcs", "Moria Orcs", "Moria Halberd", "Goblin Archers", "Goblin Wargs",
                                     "Snaga Skirmishers"])], []),
    ("Angmar", True, [("dominion", ["Angmarim Levies", "Angmarim Infantry", "Iron Crown Halberdiers",
                                    "Angmarim Archers", "Warg Raiders", "Guardians of Carn Dum"])], []),
    ("Mixed", False, [("harad", ["Southron Spearmen", "Harad Archers", "Corsairs"]),
                      ("gondor", ["Gondor Spearmen", "Gondor Pikemen", "Gondor Infantry", "Citadel Guard Archers",
                                  "gondor yeomen archers", "Gondor Infantry"])],
     [("amroth", ["Amrothian Pikemen", "Sea-ward Footmen", "Amrothian Archers", "Sea-ward Lancers"])]),
]
SOLDIERS = 120
LEFT = ((-380, -236), (-191, -114))   # deployment boxes (min, max)
RIGHT = ((-60, -236), (130, -114))


def units_block(names):
    return "\n".join(f"unit\t\t{n}\t\t\t\tsoldiers {SOLDIERS} exp 0 armour 0 weapon_lvl 0" for n in names)


def placements(n, x0, step, angle):
    out = []
    for i in range(n):
        col, row = divmod(i, 5)
        out.append(f"unit\t\t\t{i}, {x0 + step * col:.3f}, {-226 + row * 24:.3f}, {angle}, formation_type square, "
                   f"formation_width 20.000")
    return "\n".join(out)


def area(box):
    (x0, y0), (x1, y1) = box
    return "\n".join(f"deployment_area_point\t{x:.3f}, {y:.3f}" for x, y in [(x1, y0), (x1, y1), (x0, y1), (x0, y0)])


def army(faction, units, box, x0, step, angle, withdraw):
    flag = ", no_withdraw" if not withdraw else ""
    return f"army\t{faction}, 0{flag}, supporting_armies 0\n\n{area(box)}\n\n{placements(len(units), x0, step, angle)}\n"


def descr(bid, ai_attacks, enemies, allies):
    mine = [("commonwealth", MINE)] + allies
    factions = mine + enemies
    names = [f for f, _u in factions]
    chars = ["Albert Baranowski", "Adam De_Luca", "Piotr Nowak", "Jan Kowal"]
    fac_blocks = "\n\n".join(f"faction\t{f}\ncharacter\t{chars[i % 4]}, general, male, age 30, x {TILE[0]}, y {TILE[1]}\narmy\n"
                             f"{units_block(u)}" for i, (f, u) in enumerate(factions))
    mine_role, their_role = ("defending", "attacking") if ai_attacks else ("attacking", "defending")
    armies = []
    for i, (f, u) in enumerate(mine):   # Poland's side on the left; an ally stands a column further back
        armies.append(army(f, u, LEFT, -216 - 60 * i, -30, 90, f != "commonwealth"))
    for i, (f, u) in enumerate(enemies):   # enemies on the right; a second army stands further back
        armies.append(army(f, u, RIGHT, -35 + 60 * i, 30, -90, True))
    return f"""; TEMP battle-doctrines test battle (generated by _session_tools/doctrine_battles.py, 2026-12-01)

battle\t\t{bid}
playable
\tcommonwealth
end
nonplayable
""" + "".join(f"\t{n}\n" for n in names[1:]) + f"""end


start_date\t1200 summer
end_date\t1200 summer


{fac_blocks}

battle\t{TILE[0]}, {TILE[1]}
battle_time\t12.00\t0.00
weather\tclear

home_faction\tcommonwealth
alliance\t{", ".join(f for f, _u in mine)}, {mine_role}
alliance\t{", ".join(f for f, _u in enemies)}, {their_role}

{chr(10).join(armies)}

objectives
alliance 0
condition destroy_or_rout_enemy

alliance 1
condition destroy_or_rout_enemy
"""


def read_txt():
    with open(TXT, "rb") as f:
        return f.read().decode("utf-16")


def write_txt(s):
    with open(TXT, "wb") as f:
        f.write(s.encode("utf-16"))


def strip_titles(s):
    """Remove this tool's own title lines (keys built from BATTLES, so no other DOC_ key is touched)."""
    keys = "|".join(f"DOC_{b[0].upper()}" for b in BATTLES)
    return re.sub(r"\r\n\{(" + keys + r")_(TITLE|DESCR)\}[^\r\n]*", "", s)


def main():
    bak = os.path.join(MOD, "data", "_backup_battle_doctrines_2026-11-30", "battle_descriptions.txt")
    if not os.path.exists(bak):
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(TXT, bak)
    txt = strip_titles(read_txt())
    for b in BATTLES:
        shutil.rmtree(os.path.join(CUSTOM, f"DOC_{b[0]}"), ignore_errors=True)
    if "--remove" in sys.argv:
        write_txt(txt)
        print("removed")
        return
    add = ""
    for name, ai_attacks, enemies, allies in BATTLES:
        bid = f"DOC_{name}"
        d = os.path.join(CUSTOM, bid)
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(BASE, f), os.path.join(d, f))
        with open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="\r\n") as f:
            f.write(descr(bid, ai_attacks, enemies, allies))
        add += f"\r\n{{{bid.upper()}_TITLE}}Doctrine test: {name}\r\n{{{bid.upper()}_DESCR}}Battle doctrines test battle: {name}."
    write_txt(txt.rstrip("\r\n") + add + "\r\n")
    print(f"wrote {len(BATTLES)} battles")


if __name__ == "__main__":
    main()
