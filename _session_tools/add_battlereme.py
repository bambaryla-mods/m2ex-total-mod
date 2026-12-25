"""Commonwealth warship "Battlereme" (user 2026-12-12): the best ship in the game, cost 500, upkeep 100.

Appends the unit to export_descr_unit.txt, gives the Commonwealth a recruit line on all 8 port levels (city + castle),
adds the names and puts in the cards. Safe to run again: whatever is already there is left alone.
usage: python add_battlereme.py [--remove]      then: python unit_models/card_weapon_icons.py --apply   (card style)
"""
import os, re, shutil, sys

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
EDU, EDB, TXT = (os.path.join(D, *p) for p in (("export_descr_unit.txt",), ("export_descr_buildings.txt",),
                                               ("text", "export_units.txt")))
BK = os.path.join(D, "_backup_battlereme_2026-12-12")
NAME = "Battlereme"
UNIT = """type             Battlereme
dictionary       Battlereme
category         ship
class            light
voice_type       Light
soldier          Peasants, 40, 0, 1
ship             heavy warship
attributes       sea_faring, can_withdraw
formation        50, 50, 75, 75, 1, square
stat_health      1, 3
stat_pri         20, 0, no, 0, 0, melee, melee_simple, slashing, none, 25, 1
stat_pri_attr    no
stat_sec         0, 0, no, 0, 0, no, melee_simple, blunt, none, 25, 1
stat_sec_attr    no
stat_pri_armour  0, 20, 0, flesh
stat_sec_armour  0, 0, flesh
stat_heat        0
stat_ground      0, 0, 0, 0
stat_mental      15, normal, trained
stat_charge_dist 30
stat_fire_delay  0
stat_food        60, 300
stat_cost        2, 500, 100, 100, 100, 500, 4, 120
armour_ug_levels 0
armour_ug_models Peasants
ownership        commonwealth
recruit_priority_offset   8

"""
# port level -> replenish per turn, most in stock
LEVELS = {"port": (0.25, 2), "shipwright": (0.34, 2), "dockyard": (0.5, 3), "naval_drydock": (0.5, 4)}
DESCR = ("The Battlereme is the pride of the Commonwealth's fleet: a long oared warship with two gun decks, a bronze ram and "
         "fighting castles fore and aft. Her rowers keep her moving when the wind drops, and her marines are picked from "
         "the river regiments of the Vistula. No ship afloat can match her in a straight fight.")
SHORT = "The strongest warship afloat, oared and armed with guns."
CARDS = (("units/adunaim/#galleass.tga", "units/commonwealth/#Battlereme.tga"),
         ("unit_info/amroth/lanternas_info.tga", "unit_info/commonwealth/Battlereme_info.tga"))


def read(p, enc="latin-1"):
    with open(p, encoding=enc, newline="") as f:
        return f.read()


def write(p, t, enc="latin-1"):
    with open(p, "w", encoding=enc, newline="") as f:
        f.write(t)


def edu_without(t):
    return re.sub(rf"(?ms)^type +{NAME}\r?\n.*?(?=^type |\Z)", "", t)


def edb_without(t):
    return re.sub(rf'(?m)^ *recruit_pool "{NAME}" [^\n]*\n', "", t)


def edb_with(t):
    for lvl, (rate, most) in LEVELS.items():
        for head in (rf"    {lvl} city", rf"    c_{lvl} castle"):
            line = f'        recruit_pool "{NAME}"  1   {rate}   {most}  0  requires factions {{ commonwealth, }}\r\n'
            t, n = re.subn(rf"(?ms)(^{head} requires [^\n]*\n.*?^      capability\r\n      \{{\r\n)",
                           lambda m: m.group(1) + line, t, count=1)
            assert n == 1, head
    return t


def txt_without(t):
    return re.sub(rf"\{{{NAME}(?:_descr|_descr_short)?\}}[^\r\n]*\r\n", "", t)


def main():
    edu, edb, txt = read(EDU), read(EDB), read(TXT, "utf-16-le")      # -le keeps the BOM as a character
    if not os.path.exists(BK):
        os.makedirs(BK)
        for p in (EDU, EDB, TXT):
            shutil.copy2(p, BK)
    edu2, edb2, txt2 = edu_without(edu), edb_without(edb), txt_without(txt)
    if "--remove" not in sys.argv:
        assert edu2.endswith("\n\n") and txt2.endswith("\r\n")
        edu2 += UNIT
        edb2 = edb_with(edb2)
        txt2 += f"{{{NAME}}}{NAME}\r\n{{{NAME}_descr}}{DESCR}\r\n{{{NAME}_descr_short}}{SHORT}\r\n"
    for p, a, b, enc in ((EDU, edu, edu2, "latin-1"), (EDB, edb, edb2, "latin-1"), (TXT, txt, txt2, "utf-16-le")):
        if a != b:
            write(p, b, enc)
        print(os.path.basename(p), "changed" if a != b else "already done")
    for src, dst in CARDS:
        dst = os.path.join(D, "ui", dst)
        if "--remove" in sys.argv:
            if os.path.exists(dst):
                os.remove(dst)
        elif not os.path.exists(dst):
            shutil.copy2(os.path.join(D, "ui", src), dst)


main()
