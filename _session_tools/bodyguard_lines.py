"""THE bodyguard grid (2026-11-29, docs/superpowers/specs/2026-11-29-bodyguard-allegiance-design.md).

Hand-written: every cell is the user's pick. One unit per cell, None = a visible gap. Every line has the same
8 rows x 4 tiers. Run with --apply to write script/ss63/bodyguard_lines.nut (the game reads only that file).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "script", "ss63", "bodyguard_lines.nut")

ROWS = ["Infantry", "Halberd / Two-hander", "Spearmen", "Archer / Crossbow", "Crossbow / Handgun", "Light Cav",
        "Heavy Cav", "Mounted Missile"]
TIERS = ["Volunteers", "Militia", "Professional", "Elite"]
_ = None

# T1, the same for every line
T1 = ["Volunteer Infantry BG", _, "bord spe", "LuchnikiC", _, "carlsson cav", _, "Wolosi"]

ALLEGIANCES = {
    "Polonus": {"label": "Polonus", "trait": "Polonus_Schooling", "school": "polonus",
                "lines": ["polonus", "black_laurel", "lazarus"]},
    "Burgensis": {"label": "Burgensis", "trait": "Burger_Schooling", "school": "burgher",
                  "lines": ["burgensis", "teutonic", "tau"]},
    "Romanus": {"label": "Romanus", "trait": "Roman_Schooling", "school": "romanus",
                "lines": ["romanus", "templar", "eaglewatch"]},
    "Britonus": {"label": "Britonus", "trait": "British_Schooling", "school": "britonus",
                 "lines": ["britonus", "hospitaller", "montesa"]},
    "Apostate": {"label": "Apostate", "trait": "Apostate", "school": None, "lines": ["oathkeepers", "santiago"]},
    "Hunter": {"label": "Hunter of the Dark", "trait": "Hunter_of_the_Dark", "school": None,
               "lines": ["dawnguard", "hunters"]},
}
ORDER = ["Polonus", "Burgensis", "Romanus", "Britonus", "Apostate", "Hunter"]

# rows:   Infantry, Halb/2H, Spear, Archer/Xbow, Xbow/Gun, Light cav, Heavy cav, Mounted missile
SCHOOL_LINES = {
    "polonus": ("Polonus", [
        ["Polish Swordsmen of Empire", "Polish Halberdmen", _, "Polish Empire archers", "Polish Handgunners",
         "Polish Swordsmen of Empire mounted", _, _],
        ["Dismounted Polish Nobles", _, "Noble Spearmen", "Luchniki", "Piechota", "Polish Nobles", _, _],
        ["Dismounted Polish Knights", "Polish Knight Halberdiers", _, "Polish Knight Archers", _, _, "Late Hussars", _],
    ]),
    "britonus": ("Britonus", [
        ["British Swordsmen of Empire", _, "British Halberdmen", "British Empire archers", "British Handgunners",
         "British Swordsmen of Empire mounted", _, _],
        # 2026-12-24 (user): two units each on the Uhlans' and the Mounted Cuirassiers' men
        [_, "Cuirassier Greatswords", "Uhlan Spearmen", "Uhlan Crossbowmen", "Cuirassier Handgunners",
         "Privateer Hussars", "Cuirassiers", _],
        ["Greystokes Cuirassers", _, "Noble Pikemen", "Scottish Crossbowmen", "Greystokes Rifles", _,
         "Britonus Mounted Knights", _],
    ]),
    "romanus": ("Romanus", [
        ["Roman Swordsmen of Empire", _, "Roman Halberdmen", "Roman Empire archers", "Roman Handgunners",
         "Roman Swordsmen of Empire mounted", _, _],
        ["Roman legion", _, "Triarii", "Hastati Bowmen", "Triarii Handgunners", _, "Romanus Equites", _],
        ["Pretorian Guard", _, _, "Byzantine Guard Archers", "Roman Arquebusiers", _, _,
         "Roman Medieval Praetorian Cavalry"],
    ]),
    "burgensis": ("Burgensis", [
        # cells re-picked 2026-12-03 after the Burgher rebuild (user: "fix the cells"): Halberdmen -> Halb, Wall Guard ->
        # Spear, Army Longswords -> 2H, Army Horses (lancers) -> Heavy cav, Dismounted Sejmguard (muskets) -> Gun,
        # Sejmguard Cavalry (carbines) -> Mounted missile; Polonus Professional Heavy Cavalry moved up to T4 Heavy cav
        ["Swordsmen of Empire", "Halberdmen", "Empire archers", _, _, _, _, "Swordsmen of Empire mounted"],
        [_, "Swordsmen of Empire Hv", "Ostland spearman", _, "Burgher City Handguns", _,
         "Swordsmen of Empire mounted Hv", _],
        [_, _, _, _, "dismounted Reiksguard", _, "Polonus Professional Heavy Cavalry", "Reiksguard"],
    ]),
    "black_laurel": ("Order of the Black Laurel", [
        ["Northmen Heavy Infantry A", "Dwarven Line Infantry Mix", "Elven Heavy Infantry B", "Dunedain Heavy Archers",
         "Thunderers", _, _, _],
        ["Elven Heavy Infantry A", "Dwarven Hammerguard Mix", _, _, _, _, "Dunedain Heavy Cavalry B", _],
        ["Knights of origo", _, "Order Spearmen", "Order Crossbowmen", "Order Handgunners", _, "Kislev Grifon legio", _],
    ]),
}

# order lines: key -> (label, allegiance, two-hander or halberd at T4, epithet)
ORDER_LINES = {
    "lazarus": ("St Lazarus", "Polonus", "twoh", None),
    "teutonic": ("Teutons", "Burgensis", "twoh", None),
    "tau": ("Knights of the Tau", "Burgensis", "halb", None),
    "templar": ("Templars", "Romanus", "twoh", None),
    "eaglewatch": ("Eagle Watch", "Romanus", "halb", None),
    "hospitaller": ("Hospitallers", "Britonus", "twoh", None),
    "montesa": ("Montesa", "Britonus", "halb", None),
    "oathkeepers": ("Oathkeepers", "Apostate", "twoh", None),
    "santiago": ("Santiago", "Apostate", "halb", None),
    "dawnguard": ("Dawnguard", "Hunter", "twoh", "of the Dawnguard"),
    "hunters": ("Hunters' Order", "Hunter", "halb", "of the Hunters' Order"),
}
NO_SWORD = {"dawnguard", "hunters", "oathkeepers"}   # their sergeant swordsmen were deleted (orders round 2)


def _order_cells(o, polearm):
    t3 = [_ if o in NO_SWORD else f"ord_{o}_sword", _, f"ord_{o}_spear", f"ord_{o}_bow", f"ord_{o}_gun",
          f"ord_{o}_lcav", _, _]
    t4 = [f"ord_{o}_dism", f"ord_{o}_{polearm}", _, f"ord_{o}_xbow", _, _, f"ord_{o}_knights", _]
    return [list(T1), [_] * 8, t3, t4]


def _build():
    allegiance_of = {l: a for a, v in ALLEGIANCES.items() for l in v["lines"]}
    lines = {}
    for k, (label, tiers) in SCHOOL_LINES.items():
        lines[k] = {"label": label, "allegiance": allegiance_of[k], "epithet": None, "cells": [list(T1)] + tiers}
    for k, (label, a, polearm, epithet) in ORDER_LINES.items():
        assert allegiance_of[k] == a, k
        lines[k] = {"label": label, "allegiance": a, "epithet": epithet, "cells": _order_cells(k, polearm)}
    return lines


LINES = _build()


def _q(v):
    if v is None:
        return "null"
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


def emit():
    out = ["// GENERATED by _session_tools/bodyguard_lines.py - edit the table there (hand-written grid, user picks).",
           "// lines[k].cells[tier 0..3][row 0..7] = EDU type or null (a visible gap).",
           "return {",
           "  rows = [" + ", ".join(_q(r) for r in ROWS) + "]",
           "  tiers = [" + ", ".join(_q(t) for t in TIERS) + "]",
           "  order = [" + ", ".join(_q(a) for a in ORDER) + "]",
           "  allegiances = {"]
    for a in ORDER:
        v = ALLEGIANCES[a]
        out.append(f"    {a} = {{ label = {_q(v['label'])}, trait = {_q(v['trait'])}, school = {_q(v['school'])}, "
                   f"lines = [{', '.join(_q(l) for l in v['lines'])}] }}")
    out.append("  }")
    out.append("  lines = {")
    for a in ORDER:
        for k in ALLEGIANCES[a]["lines"]:
            l = LINES[k]
            out.append(f"    {k} = {{ label = {_q(l['label'])}, allegiance = {_q(l['allegiance'])}, "
                       f"epithet = {_q(l['epithet'])}, cells = [")
            for t in l["cells"]:
                out.append("      [" + ", ".join(_q(u) for u in t) + "],")
            out.append("    ] }")
    out.append("  }")
    out.append("}")
    return "\n".join(out) + "\n"


def main(argv):
    text = emit()
    if "--apply" in argv:
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"wrote {OUT}")
    n = sum(1 for l in LINES.values() for t in l["cells"] for u in t if u)
    print(f"{len(LINES)} lines, {n} filled cells, {len(LINES) * 32 - n} gaps")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
