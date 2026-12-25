"""Look battles after the horde split (left installed, feedback-keep-test-battles).
HS_Look_01: the 14 new family units (marsh kin + lizardlings attack barrow dead + dead elves), in catalogue blocks.
HS_Marsh_01, HS_Marsh_02, HS_Barrow_01, HS_Elves_01 (user 2026-12-12): the same units in real fights against the
peoples who live next to them, both sides about equal by price (stat_cost).
descr() is shared with evil_import_battle.py: each side's units are fielded by the faction that owns them now, one army
per faction, stacked down the side's deployment strip.
usage: python -m horde_split.look_battle [--apply | --remove]"""
import os, re, sys, json, shutil
from . import common as C
from .units import EDU, edu_owners, FAMILY

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "me_build")]
CUSTOM = os.path.join(C.SD, "world", "maps", "battle", "custom")
TXT = os.path.join(C.SD, "text", "battle_descriptions.txt")
MAP = os.path.join(C.SS, "_session_tools", "fixtures", "AlpineRedux")

NEW_BEAST = ["hs_marsh_lumber_swords", "hs_marsh_lumber_spears", "hs_marsh_lumber_bows", "hs_marsh_sword_axes",
             "hs_marsh_sword_spears", "hs_marsh_sword_bows", "hs_skink_spears", "hs_skink_warriors",
             "tw_argonian_lumbermen", "tw_argonian_swordsmen", "tw_daedroths", "bt_skink_cohort"]
NEW_DEAD = ["hs_barrow_axes", "hs_barrow_elite_swords", "hs_barrow_elite_axes", "hs_barrow_elite_spears",
            "hs_barrow_elite_xbows", "tw_draugr", "Warrior of chaos of Nurgl", "hs_deadelf_riders",
            "bt_high_elf_spears", "bt_druchii_nobles"]
# A fight: each side is {faction: columns}, front column first, each column listed along the line. The general is the first
# unit of the LAST column (he stands behind the line, in the middle: see _line).
FIGHTS = {
    "HS_Marsh_01": (
        {"marshkin": [["hs_marsh_lumber_spears", "hs_marsh_sword_spears", "hs_marsh_sword_axes", "hs_marsh_sword_axes",
                       "hs_marsh_sword_spears", "hs_marsh_lumber_swords"],
                      ["tw_daedroths", "hs_marsh_lumber_bows", "hs_marsh_sword_bows", "hs_marsh_lumber_bows"]]},
        {"lizards": [["hs_skink_spears", "hs_skink_warriors", "hs_skink_spears", "hs_skink_warriors", "hs_skink_spears",
                      "hs_skink_warriors", "hs_skink_spears"],
                     ["bt_kroxigors", "bt_skink_cohort", "hs_skink_warriors", "bt_skink_cohort"]]}),
    "HS_Marsh_02": (
        {"uruks": [["Orc Band", "Morannon Guard", "Mordor Uruks", "Mordor Halberd", "Mordor Uruks", "Morannon Guard",
                    "Orc Band"],
                   ["Uruk Bodyguards", "Mordor Scouts", "Uruk Archers", "Mordor Scouts"]]},
        {"marshkin": [["hs_marsh_lumber_spears", "hs_marsh_sword_spears", "hs_marsh_sword_axes", "hs_marsh_sword_axes",
                       "hs_marsh_sword_spears", "hs_marsh_lumber_swords"],
                      ["tw_daedroths", "hs_marsh_lumber_bows", "hs_marsh_sword_bows", "hs_marsh_lumber_bows"]]}),
    "HS_Barrow_01": (
        {"cairndead": [["hs_barrow_axes", "barrow_dwarf_militia", "iron_steelshapers"],
                       ["iron_stoneguards", "frostborn_crossbows"]]},
        {"alpenluin": [["Longbeard Phalanx", "Gabilgathol Guard", "Beleriand Honour Guard", "Azaghals Tomb Protectors",
                        "Grimborn Reavers", "Gabilgathol Guard", "Longbeard Phalanx"],
                       ["Longbeard Crossbows", "Broadbeam Marksmen", "Longbeard Crossbows", "Broadbeam Marksmen"],
                       ["Dragonslayers", "Firebeard Warriors", "Beleriand Honour Guard", "Firebeard Warriors"]]}),
    "HS_Elves_01": (
        {"deadelves": [["hs_deadelf_riders", "bt_high_elf_spears", "bt_druchii_nobles", "bt_high_elf_spears",
                        "hs_deadelf_riders"],
                       ["bt_high_elf_archers"]]},
        {"svart": [["Svartalf Axemen", "Svartalf Warriors", "Svartalf Ironbreakers", "Svartalf Longbeards",
                    "Svartalf Ironbreakers", "Svartalf Warriors", "Svartalf Axemen"],
                   ["Svartalf Quarrellers", "Svartalf Thunderers", "Svartalf Quarrellers"],
                   ["Svartalf Hammerers", "Svartalf Troll Slayers", "Svartalf Hammerers", "Svartalf Troll Slayers"]]})}
BATTLES = {"HS_Look_01": (NEW_BEAST, NEW_DEAD), **FIGHTS}
TITLES = {"HS_Look_01": ("Horde split: the new family units",
                         "Marsh kin and lizardlings against the barrow dead and the dead elves: the units made for the "
                         "horde split on 2026-12-11."),
          "HS_Marsh_01": ("The Reeds and the Lakes",
                          "The Marsh Kin push north out of the swamps and meet the lizardlings of the Great Lakes. Neither "
                          "people wants the other's land. They fight because the other is there."),
          "HS_Marsh_02": ("The Uruks Enter the Marsh",
                          "An Uruk column marches into the reeds of south-eastern Numerica looking for loot. The Marsh Kin "
                          "have been watching it for two days."),
          "HS_Barrow_01": ("The Cairns Open",
                           "The Barrow Dead climb out of the cold hills in armour better than most lords can buy. The "
                           "Dwarves of Altishar-Luin hold the road and are not inclined to move."),
          "HS_Elves_01": ("The Riders from the Coast",
                          "Dead Elves come up from the western shore in good order, horse on both wings. The Svartalf "
                          "have shields, crossbows and powder, and nowhere better to be.")}
X = [((-380, -191), 90), ((-60, 130), -90)]       # side 0 attacks from the west, side 1 defends (dec03 strips)


def by_owner(sides):
    """[(side units)] -> [[(faction, [units])]]: each unit goes to its family faction (else its first evil owner)"""
    own = edu_owners(C.rd(EDU))
    out = []
    for units in sides:
        if isinstance(units, dict):                       # a fight names its factions itself
            out.append(list(units.items()))
            continue
        side = {}
        for t in units:
            fac = FAMILY[t][0] if t in FAMILY else next(f for f in own[t] if f in C.FACTIONS)
            side.setdefault(fac, []).append(t)
        out.append(list(side.items()))
    return out


def flat(units):
    """a side's units in army order: a fight's general first, then column by column"""
    if not isinstance(units[0], list):
        return units
    return [units[-1][0]] + [t for c in units[:-1] for t in c] + units[-1][1:]


LINE_TOP, LINE_STEP = -400, 48                            # a fight's line: rows along y, 48 apart


def _line(cols, x0, x1, face):
    """(deployment area y0, y1, [(x, y)] in flat() order): each column centred on the longest one"""
    n = max(map(len, cols))
    spots = []
    for k, c in enumerate(cols):
        ys = [LINE_TOP + LINE_STEP * (i + (n - len(c)) / 2) for i in range(len(c))]
        if k == len(cols) - 1:                            # the general takes the middle of the back column
            ys.insert(0, ys.pop(len(ys) // 2))
        x = (x1 - 25 - k * 50) if face == 90 else (x0 + 25 + k * 50)
        spots.append([(x, y) for y in ys])
    return LINE_TOP - 30, LINE_TOP + LINE_STEP * (n - 1) + 30, [spots[-1][0]] + [p for c in spots[:-1] for p in c] + spots[-1][1:]


def descr(name, sides):
    import look_battles as lb
    blocks = lb._blocks()
    facs = [f for side in sides for f, _ in side]
    L = [f"; horde split look battle (generated by _session_tools/horde_split/look_battle.py)", "",
         f"battle\t\t{name}", "playable"] + [f"\t{f}" for f in facs] + ["end", "nonplayable", "end", "", "",
         "start_date\t1200 summer", "end_date\t1200 summer", "", "", "; >>>> start of factions section <<<<", ""]
    for side in sides:
        for fac, units in side:
            L += [f"faction\t{fac}", f"character\t{lb._name(fac)}, general, male, age 30, x {lb.battle_tile()[0]}, y {lb.battle_tile()[1]}", "army"]
            L += [f"unit\t\t{t}\t\t\t\tsoldiers {min(600, round(lb._men(blocks[t]) * lb.UNIT_SCALE))} exp 0 armour 0 "
                  f"weapon_lvl 0" for t in flat(units)]
            L.append("")
    L += ["; >>>> start of battle section <<<<", "", "battle\t%d, %d" % lb.battle_tile(), "battle_time\t12.00\t0.00", "weather\tclear", "",
          f"home_faction\t{facs[0]}",
          f"alliance\t{', '.join(f for f, _ in sides[0])}, attacking",
          f"alliance\t{', '.join(f for f, _ in sides[1])}, defending", ""]
    for side, ((x0, x1), face) in zip(sides, X):
        y = -480
        for fac, units in side:
            fight = isinstance(units[0], list)
            if fight:
                y0, y1, spots = _line(units, x0, x1, face)
            else:
                rows = (len(units) + 4) // 5
                y0, y1 = y, y + 30 + rows * 24
            L += [f"army\t{fac}, 0, no_withdraw, supporting_armies 0", ""]
            L += [f"deployment_area_point\t{px:.3f}, {py:.3f}" for px, py in ((x1, y0), (x1, y1), (x0, y1), (x0, y0))]
            L.append("")
            for i, (px, py) in enumerate(spots if fight else []):
                L.append(f"unit\t\t\t{i}, {px:.3f}, {py:.3f}, {face}, formation_type square, formation_width 40.000")
            for i in range(0 if fight else len(units)):
                col, row = divmod(i, 5)
                px = (x1 - 25 - col * 40) if face == 90 else (x0 + 25 + col * 40)
                L.append(f"unit\t\t\t{i}, {px:.3f}, {y0 + 15 + row * 24:.3f}, {face}, formation_type square, "
                         f"formation_width 20.000")
            L += ["", ""]
            y = y1 + 20
    L += ["objectives", "alliance 0", "condition destroy_or_rout_enemy", "", "alliance 1",
          "condition destroy_or_rout_enemy", ""]
    return "\r\n".join(L)


def _strip(t):
    keys = "|".join(re.escape(n.upper()) for n in BATTLES)
    return "".join(l for l in t.splitlines(True) if not re.match(r"\{(%s)_(TITLE|DESCR)\}" % keys, l))


def apply():
    t0 = C.rd(TXT)
    man = C.load_manifest()
    tail = man.get("look_battles", {}).get("tail", t0[len(t0.rstrip("\r\n")):])
    t = _strip(t0)
    nl = "\r\n" if "\r\n" in t else "\n"
    add = []
    for name, sides in BATTLES.items():
        d = os.path.join(CUSTOM, name)
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(MAP, f), os.path.join(d, f))
        with open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="") as fh:
            fh.write(descr(name, by_owner(sides)))
        add += [f"{{{name.upper()}_TITLE}}{TITLES[name][0]}", f"{{{name.upper()}_DESCR}}{TITLES[name][1]}"]
    C.wr(TXT, t.rstrip("\r\n") + nl + nl.join(add) + nl)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    man["look_battles"] = {"dirs": list(BATTLES), "tail": tail}
    C.save_manifest(man)
    return f"look battles: {list(BATTLES)}"


def remove():
    man = C.load_manifest()
    m = man.pop("look_battles", None)
    if m:
        for d in m["dirs"]:
            shutil.rmtree(os.path.join(CUSTOM, d), ignore_errors=True)
        C.wr(TXT, _strip(C.rd(TXT)).rstrip("\r\n") + m["tail"])
        if os.path.exists(TXT + ".strings.bin"):
            os.remove(TXT + ".strings.bin")
    C.save_manifest(man)
    return "look battles: removed"


if __name__ == "__main__":
    print(remove() if "--remove" in sys.argv else apply() if "--apply" in sys.argv
          else descr("HS_Look_01", by_owner(BATTLES["HS_Look_01"])))
