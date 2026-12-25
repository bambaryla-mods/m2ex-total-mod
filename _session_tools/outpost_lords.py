"""The traits of the generals who live in outposts (2026-12-24, script/ss63/outpost_lords.nut).
python outpost_lords.py [--apply | --remove]   the game must be closed. --apply takes the old entries out first.
The seven traits go in behind the last Trait of export_descr_character_traits.txt, their texts at the end of export_vnvs.txt."""
import os, re, sys
SS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDCT = os.path.join(SS, "data", "export_descr_character_traits.txt")
VNVS = os.path.join(SS, "data", "text", "export_vnvs.txt")
A, Z = ";--- outpost lords (outpost_lords.py) ---", ";--- end of outpost lords ---"
LINE = ";------------------------------------------"
MORE = "more income from this {} while he lives there"
# trait: (effect, its three values, what the effect is called, three level names, description, what he does for the place, its three values)
LORDS = {
    "CW_Lord_Fortress": ("Command", (1, 2, 3), "Command", ("Castellan", "Seasoned Castellan", "Lord of the Fortress"),
                         "He keeps a fortress for the Commonwealth, and its walls have taught him war.",
                         "% of their men regained each turn by the garrison while he lives there", (2, 4, 6)),
    "CW_Lord_Village": ("LocalPopularity", (1, 2, 3), "Popularity", ("Village Steward", "Good Steward", "Father of the Village"),
                        "He lives among farmers and knows what a field can give.", "% " + MORE.format("village"), (25, 50, 75)),
    "CW_Lord_Foundry": ("SiegeEngineering", (5, 10, 15), "Siege Engineering", ("Master of the Works", "Master of Ordnance", "Lord of the Furnaces"),
                        "He has slept beside the furnaces and can tell a good gun by its ring.", None, None),
    "CW_Lord_Inn": ("Trading", (5, 10, 15), "% on trade income", ("Friend of the Inn", "Patron of the Road", "Lord of the Highway"),
                    "Every merchant on the road has drunk at his table.", "% " + MORE.format("inn"), (25, 50, 75)),
    "CW_Lord_Manor": ("Loyalty", (1, 2, 3), "Loyalty", ("Landed Gentleman", "Lord of the Manor", "Great Landowner"),
                      "He has land of his own to lose, and that makes a man loyal.", "% " + MORE.format("manor"), (25, 50, 75)),
    "CW_Lord_Monastery": ("Piety", (1, 2, 3), "Piety", ("Guest of the Brothers", "Protector of the Abbey", "Shield of the Abbey"),
                          "He prays with the brothers of the orders and guards their gate.", None, None),
    "CW_Lord_Muster": ("TroopMorale", (1, 2, 3), "Morale for all troops on the battlefield", ("Drillmaster", "Master of the Drill Field", "Father of Regiments"),
                       "He has trained whole armies, and soldiers trust the man who trained them.", None, None),
}


def traits():
    out = [A]
    for t, (eff, vals, *_rest) in LORDS.items():
        out += [f"Trait {t}", " Characters family", ""]
        for i, v in enumerate(vals, 1):
            k = f"{t}_{i}"
            out += [f" Level {k}", f"   Description {k}_desc", f"   EffectsDescription {k}_effects_desc", f"   Threshold {i}", "", f"   Effect {eff} {v}", ""]
        out.append(LINE)
    return "\r\n".join(out + [Z]) + "\r\n"


def texts():
    out = []
    for t, (eff, vals, shown, names, desc, does, amounts) in LORDS.items():
        for i in (1, 2, 3):
            k, v = f"{t}_{i}", vals[i - 1]
            effects = f"+{v}{shown}" if shown[0] == "%" else f"+{v} {shown}"
            if does:
                effects += f", {amounts[i - 1]}{does}"
            out += [f"{{{k}}}\t{names[i - 1]}", f"{{{k}_desc}}\t{desc}", f"{{{k}_effects_desc}}\t{effects}"]
    return "\r\n".join(out) + "\r\n"


def strip(edct, vnvs):
    edct = re.sub(re.escape(A) + r".*?" + re.escape(Z) + r"\r\n", "", edct, flags=re.S)
    return edct, re.sub(r"\{CW_Lord_\w+\}\t[^\r\n]*\r\n", "", vnvs)


def add(edct, vnvs):
    i = edct.index("\r\nTrigger ") + 2      # behind the last trait: the order of the others stays, saves may count on it
    assert "\nTrait " not in edct[i:]
    assert vnvs.endswith("\r\n")
    return edct[:i] + traits() + edct[i:], vnvs + texts()


def main(flags):
    assert set(flags) <= {"--apply", "--remove"} and len(flags) < 2, __doc__
    e = open(EDCT, encoding="latin-1", newline="").read()
    v = open(VNVS, encoding="utf-16", newline="").read()
    e2, v2 = strip(e, v)
    if flags != ["--remove"]:
        e2, v2 = add(e2, v2)
    print(f"traits {e.count(chr(10) + 'Trait ')} -> {e2.count(chr(10) + 'Trait ')}, texts {len(v)} -> {len(v2)}")
    if flags:
        from new_realms.common import game_closed
        game_closed()
        for p, t, enc in ((EDCT, e2, "latin-1"), (VNVS, "\ufeff" + v2, "utf-16-le")):
            with open(p + ".tmp", "w", encoding=enc, newline="") as f:
                f.write(t)
            os.replace(p + ".tmp", p)
        print("done:", flags[0])


if __name__ == "__main__":
    main(sys.argv[1:])
