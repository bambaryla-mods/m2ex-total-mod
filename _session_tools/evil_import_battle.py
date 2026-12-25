"""Look battle EVIL_Import_01 for the 2026-12-11 evil-horde library import (evil_import.py): the 12 new undead units
attack the 19 new forest units. Left installed (feedback-keep-test-battles); --remove takes it out.
Built with dec03.battles' generator (its module globals swapped); own text keys {EVIL_IMPORT_01_*}.
usage: python evil_import_battle.py [--apply | --remove]"""
import os, sys, json, re, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build"), os.path.join(HERE, "tw_build")]
from dec03 import battles as DB
from dec03.common import rd, wr, edu_block, get_line, EDU
from evil_import import SPECS

NAME, TITLE = "EVIL_Import_01", "Evil import: new undead vs new forest units"
MAN = os.path.join(HERE, "evil_import_battle.json")
FIXED = [(fac, [(s[2], 0) for s in SPECS if s[3] == fac]) for fac in ("undead", "forest")]


def _strip(t):
    return "".join(l for l in t.splitlines(True) if not re.match(r"\{EVIL_IMPORT_\d+_(TITLE|DESCR)\}", l))


def sides():
    """horde split 2026-12-11: each unit fielded by the faction that owns it now (one army per faction)"""
    from horde_split.look_battle import by_owner
    return by_owner([[u for u, _a in units] for _fac, units in FIXED])


def descr():
    from horde_split.look_battle import descr as hs_descr
    return hs_descr(NAME, sides())


def apply():
    t = rd(EDU)
    for fac, units in [a for side in sides() for a in side]:
        assert len(units) <= 19, (fac, len(units))
        for u in units:
            s, e = edu_block(t, u)
            assert fac in [x.strip() for x in get_line(t[s:e], "ownership").split(",")], (u, fac)
    d = os.path.join(DB.CUSTOM, NAME)
    os.makedirs(d, exist_ok=True)
    for f in ("map.wfc", "snapshot_battle.tga"):
        shutil.copy2(os.path.join(DB.MAP, f), os.path.join(d, f))
    open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(descr())
    t0 = rd(DB.TXT, "utf-16")
    tail = json.load(open(MAN))["tail"] if os.path.exists(MAN) else t0[len(t0.rstrip("\r\n")):]
    t = _strip(t0)
    nl = "\r\n" if "\r\n" in t else "\n"
    add = [f"{{{NAME.upper()}_TITLE}}{TITLE}",
           f"{{{NAME.upper()}_DESCR}}The units brought in on 2026-12-11, one army per family: barrow dead, dead elves and "
           f"armoured dead for the restless dead; rat-folk, lizard-folk, marsh kin and the forest herds for the beasts."]
    wr(DB.TXT, t.rstrip("\r\n") + nl + nl.join(add) + nl, "utf-16")
    if os.path.exists(DB.TXT + ".strings.bin"):
        os.remove(DB.TXT + ".strings.bin")
    json.dump({"dirs": [NAME], "tail": tail}, open(MAN, "w"))
    print(NAME, [(f, len(us)) for f, us in FIXED])


def remove():
    m = json.load(open(MAN))
    for d in m["dirs"]:
        shutil.rmtree(os.path.join(DB.CUSTOM, d), ignore_errors=True)
    t = _strip(rd(DB.TXT, "utf-16"))
    wr(DB.TXT, t.rstrip("\r\n") + m["tail"], "utf-16")
    if os.path.exists(DB.TXT + ".strings.bin"):
        os.remove(DB.TXT + ".strings.bin")
    os.remove(MAN)
    print("removed", m["dirs"])


if __name__ == "__main__":
    if "--remove" in sys.argv:
        remove()
    elif "--apply" in sys.argv:
        apply()
    else:
        print(descr())
