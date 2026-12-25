"""The two realms in every data file that enumerates factions, cloned from Anduin Vale with horde_split's cloner.
usage: python -m new_realms.factions [--apply]      (re-runnable; then new_realms.symbols, new_realms.bearers)"""
import os, re, shutil, sys
from . import common as C
from horde_split import factions as HF


class _C:                                   # what horde_split/factions.py reads from its own common module
    SS, SD, STRAT_DIR, BACKUP, NEW = C.SS, C.SD, C.STRAT_DIR, C.BACKUP, C.NEW
    FACTIONS = {**{f: dict(v, name=v["name"], kind="realm") for f, v in C.FACTIONS.items()},
                "anduin": dict(name="Anduin Vale", kind="realm")}
    rd, wr, backup = staticmethod(C.rd), staticmethod(C.wr), staticmethod(C.backup)


NAMES_OF = {"numeriil": "anduin", "sudmerigo": "rohan"}          # whose personal names its people carry (a man's name pool)
TITLES = {  # faction screen and character titles
    "numeriil": {"FACTION_LEADER_TITLE": "First Consul", "FACTION_LEADER_NAME": "First Consul %S", "FACTION_HEIR_TITLE": "Second Consul",
                 "FACTION_HEIR_NAME": "Consul %S", "FORMER_FACTION_LEADER_TITLE": "Former Consul", "NAMED_CHARACTER_1": "Numeriilic Patrician",
                 "PRINCESS": "Numeriilic Consul's Daughter", "SPECIAL": ("Citizen soldiers in number, disciplined infantry, heavy lancers.",
                                                  "The Republican Guard", "No guns, and enemies on every side.")},
    "sudmerigo": {"FACTION_LEADER_TITLE": "King", "FACTION_LEADER_NAME": "King %S", "FACTION_HEIR_TITLE": "Crown Prince",
                  "FACTION_HEIR_NAME": "Prince %S", "FORMER_FACTION_LEADER_TITLE": "Former King", "NAMED_CHARACTER_1": "Prince of Sudmerigo",
                  "SPECIAL": ("Men, elves, orcs and dwarves under one crown, strong in every role.", "The Ondonti", "No guns, and a small land to start from.")}}


def plan():
    HF.C, HF.OLD_NAMES = _C, {"anduin": "Anduin Vale"}
    cur = {k: C.rd(p) for k, p in HF.FILES.items()}
    new = HF.plan(cur)
    for f in C.NEW:                                       # on the map from turn 0
        new["smf"] = re.sub(rf"(?m)^(faction\t+{f}),[^\r\n]*", r"\1", new["smf"])
        t = NAMES_OF[f]
        parts = re.split(r"(?m)^(?=faction:\s*\S+)", new["dn"])
        src = next(p for p in parts if re.match(rf"faction:\s*{t}\s", p))
        new["dn"] = "".join(re.sub(r"^faction:\s*\S+", f"faction: {f}", src, count=1) if re.match(rf"faction:\s*{f}\s", p) else p for p in parts)
        a = C.FACTIONS[f]
        T = new["exp"]
        # people, armies and towns are "Numeriilic Army"; the realm's own name stays where the realm itself is meant
        T = re.sub(rf"(?m)^(\{{EMT_{f.upper()}_[^}}]*\}}){re.escape(a['name'])} ", lambda m: m.group(1) + a["adj"] + " ", T)
        T = re.sub(rf"(?m)^(\{{EMT_[A-Z_]*_{f.upper()}\}}.*)\b{re.escape(a['name'])}", lambda m: m.group(1) + "the " + a["name"], T)
        T = re.sub(rf"(?m)^(\{{EMT_VICTORY_{f.upper()}\}})the ", r"\1The ", T)
        T = HF._put_lines(T, [(f"EMT_{f.upper()}_{k}", v) for k, v in TITLES[f].items() if k != "SPECIAL"]
                          + [(f"{f.upper()}_{k}", v) for k, v in zip(("STRENGTH", "UNIT", "WEAKNESS"), TITLES[f]["SPECIAL"])])
        new["exp"] = T.replace("the the ", "the ")
    return cur, new


def main(argv):
    cur, new = plan()
    cp = [(s, d) for s, d in HF._assets() if not os.path.exists(d)]
    print("files:", [k for k in new if new[k] != cur[k]], "| pictures to copy:", len(cp))
    if "--show" in argv:
        for l in new["exp"].splitlines():
            if re.search(r"^\{[^}]*(NUMERIIL|SUDMERIGO)", l):
                print(l.encode("ascii", "replace").decode())
    if "--apply" not in argv:
        return
    C.game_closed()
    for k in new:
        if new[k] != cur[k]:
            C.wr(HF.FILES[k], new[k])
    for b in HF.BINS:
        if os.path.exists(b):
            os.remove(b)
    for s, d in cp:
        shutil.copy2(s, d)


if __name__ == "__main__":
    main(sys.argv[1:])
