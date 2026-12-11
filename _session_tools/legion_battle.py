"""Historical battle LEG_Battle_01 (user 2026-12-02: "a historical battle between polonus and romanus with a mix of
armor upgrades"): Polonus Legion (Commonwealth) vs Romanus Legion (rebels; the 27 Romanus units get 'slave' ownership,
their models already have slave rows). 20 units a side, every role, all three tiers, each at one of its tier's three
armour looks. Map = AlpineRedux (the look battles' map). usage: python legion_battle.py [--apply | --remove]"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "me_build")]
from adunaim_batch import FILES, rd, blocks, get, set_line, D, SS  # noqa: E402
import look_battles as lb  # noqa: E402

NAME = "LEG_Battle_01"
CUSTOM = os.path.join(D, "world", "maps", "battle", "custom", NAME)
MAP = os.path.join(D, "..", "_session_tools", "fixtures", "AlpineRedux")
TXT = os.path.join(D, "text", "battle_descriptions.txt")
BK = os.path.join(SS, "_backup_legion_battle_2026-12-02")
LEVELS = {"Militia": [0, 3, 6], "Professional": [2, 5, 8], "Elite": [4, 7, 10]}
ROLE = {"spear": "Spearmen", "halberd": "Halberdiers", "archer": "Archers", "xbow": "Crossbowmen", "inf": "Infantry",
        "gun": "Handgunners", "mskirm": "Mounted Skirmishers", "lcav": "Light Cavalry", "hcav": "Heavy Cavalry"}
# (tier, role, look index 0..2): every role, every tier, every look at least once
ARMY = [("Militia", "spear", 0), ("Militia", "halberd", 1), ("Militia", "archer", 2), ("Militia", "inf", 0),
        ("Militia", "lcav", 1), ("Militia", "mskirm", 2),
        ("Professional", "spear", 1), ("Professional", "inf", 0), ("Professional", "xbow", 2), ("Professional", "gun", 1),
        ("Professional", "hcav", 0), ("Professional", "archer", 1), ("Professional", "halberd", 2),
        ("Elite", "inf", 2), ("Elite", "spear", 2), ("Elite", "halberd", 0), ("Elite", "gun", 2), ("Elite", "hcav", 2),
        ("Elite", "lcav", 0), ("Elite", "xbow", 1)]


def side(line):
    return [(f"{line} {tier} Legion {ROLE[role]}", LEVELS[tier][k]) for tier, role, k in ARMY]


def apply():
    edu = rd("edu")
    B = blocks(edu)
    n = 0
    for t in list(B):
        if t.startswith("Romanus ") and " Legion " in t:
            s, e = blocks(edu)[t]
            b = edu[s:e]
            own = [o.strip() for o in get(b, "ownership").split(",")]
            if "slave" not in own:
                edu = edu[:s] + set_line(b, "ownership", ", ".join(own + ["slave"])) + edu[e:]
                n += 1
    os.makedirs(BK, exist_ok=True)
    p, enc = FILES["edu"]
    if not os.path.exists(os.path.join(BK, "export_descr_unit.txt")):
        shutil.copy2(p, os.path.join(BK, "export_descr_unit.txt"))
    open(p + ".tmp", "wb").write(edu.encode(enc))
    os.replace(p + ".tmp", p)
    bt = {"name": NAME, "sides": [("commonwealth", side("Polonus")), ("slave", side("Romanus"))]}
    for _f, us in bt["sides"]:
        missing = [t for t, _a in us if t not in blocks(edu)]
        assert not missing, missing
    os.makedirs(CUSTOM, exist_ok=True)
    for f in ("map.wfc", "snapshot_battle.tga"):
        shutil.copy2(os.path.join(MAP, f), os.path.join(CUSTOM, f))
    open(os.path.join(CUSTOM, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(lb.descr_battle(bt))
    t = open(TXT, "rb").read().decode("utf-16")
    t = "".join(l for l in t.splitlines(True) if not l.startswith("{" + NAME.upper() + "_"))
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.rstrip("\r\n") + nl + "{" + NAME.upper() + "_TITLE}Legions: Polonus vs Romanus" + nl + \
        "{" + NAME.upper() + "_DESCR}The blue legions of the Polonus school against the red legions of the Romanus " \
        "school: every role, all three tiers, a mix of armour upgrades on each side." + nl
    open(TXT, "wb").write(t.encode("utf-16"))
    sb = TXT + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)
    print(f"{n} Romanus units got slave ownership; battle {NAME} written ({len(ARMY)} units a side)")


def remove():
    if os.path.isdir(CUSTOM):
        shutil.rmtree(CUSTOM)
    t = open(TXT, "rb").read().decode("utf-16")
    t = "".join(l for l in t.splitlines(True) if not l.startswith("{" + NAME.upper() + "_"))
    open(TXT, "wb").write(t.encode("utf-16"))
    print("battle removed (Romanus slave ownership kept)")


if __name__ == "__main__":
    if "--remove" in sys.argv:
        remove()
    elif "--apply" in sys.argv:
        apply()
    else:
        print("\n".join(f"{a} | {b}" for a, b in zip(side("Polonus"), side("Romanus"))))
