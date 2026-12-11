"""Look-check historical battles for the TESTWUP imports (2026-11-27): TW_Look_1/2, Commonwealth vs the Draugr (undead),
AlpineRedux map, Massive head counts (me_build/look_battles helpers).
usage: python look_battles.py [--dry] | --remove"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
import look_battles as lb

M = json.load(open(os.path.join(HERE, "installed.json")))["types"]
CW = [t for t in M if not t.startswith("tw_draugr")]
UD = [t for t in M if t.startswith("tw_draugr")]
LONG = {"TW_Look_1": "Cascadian Legions, Republican Guard, Yrch Stompers",
        "TW_Look_2": "Dawnguard, Ondonti remnants, Hunters' Order, Oathkeepers, Sejm Levy"}
CUT = CW.index("tw_dawnguard_regiment")
BATTLES = [("TW_Look_1", "TW look 1: Legions, Guard, Yrch", CW[:CUT]),
           ("TW_Look_2", "TW look 2: Hunters, Ondonti, Sejm",
            CW[CUT:])]


def apply(dry):
    t = open(lb.TXT, encoding="utf-16", newline="").read()
    add = []
    for name, title, cw in BATTLES:
        bt = {"name": name, "title": title, "sides": [("commonwealth", [(x, 0) for x in cw]), ("undead", [(x, 0) for x in UD])]}
        print(name, len(cw), "vs", len(UD))
        if dry:
            continue
        d = os.path.join(lb.CUSTOM, name)
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(lb.BASE_MAP, f), os.path.join(d, f))
        open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(lb.descr_battle(bt))
        key = name.upper()
        if "{" + key + "_TITLE}" not in t:
            add += ["{%s_TITLE}%s" % (key, title), "{%s_DESCR}Look check for the TESTWUP imports: %s vs Draugr." % (key, LONG[name])]
    if add:
        open(lb.TXT, "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + "\r\n" + "\r\n".join(add) + "\r\n")
    if os.path.exists(lb.TXT + ".strings.bin"):
        os.remove(lb.TXT + ".strings.bin")


def remove():
    for name, _, _ in BATTLES:
        shutil.rmtree(os.path.join(lb.CUSTOM, name), ignore_errors=True)
    t = open(lb.TXT, encoding="utf-16", newline="").read()
    t = re.sub(r"(?m)^\{TW_LOOK_\d+_(TITLE|DESCR)\}[^\r\n]*\r?\n", "", t)
    open(lb.TXT, "w", encoding="utf-16", newline="").write(t)
    print("removed")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else apply("--dry" in sys.argv)
