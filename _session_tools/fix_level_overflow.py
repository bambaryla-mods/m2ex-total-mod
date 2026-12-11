"""Fix the engine's "Too many armour upgrade levels declared" (more than 4 armour_ug_levels entries) and
"Missing skeleton for secondary weapon" (2026-12-02 game log).

* 39 units got a 5th level from the 2026-12-01 hidden-model promotion:
  - last two models the same -> the last level goes (no look is lost);
  - otherwise the promoted stand-in in front of a complete 4-step chain goes (models[1:], levels[:-1]) - the
    pre-promotion tree.
* Red Shields of Erkenbrand (horse archers) sat on a FOOT axeman model (me_redshieldsm2): back on me_fold_riders,
  the Westfold horse-archer model.
* King's Mounted Hammerguard / Khazad War-Goat Spearguard: their goat models carry only the primary weapon; the
  unused sidearm (stat_sec) is dropped so the engine stops asking for a secondary skeleton.
Backup: _backup_level_overflow_2026-12-02. usage: python fix_level_overflow.py [--apply]
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
BK = os.path.join(SS, "_backup_level_overflow_2026-12-02")
NO_SEC = "0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1"
RED_SHIELDS = ("me_the_red_shields_of_erkenbrand", "me_fold_riders")
GOATS = ["me_king_s_mounted_hammerguard", "me_khazad_war_goat_spearguard"]


def get(b, k):
    m = re.search(r"(?m)^" + k + r"[ \t]+([^\r\n;]*)", b)
    return m.group(1).strip() if m else ""


def set_line(b, k, v):
    m = re.search(r"(?m)^(" + k + r"[ \t]+)([^\r\n]*)", b)
    assert m, k
    return b[:m.start(2)] + v + b[m.end(2):]


def set_soldier(b, model):
    m = re.search(r"(?m)^(soldier[ \t]+)([^,\r\n]+)(,)", b)
    return b[:m.start(2)] + model + b[m.end(2):]


def main(apply):
    raw = open(EDU, "rb").read().decode("latin-1")
    starts = [m.start() for m in re.finditer(r"(?m)^type[ \t]+", raw)]
    out, pos, notes = [], 0, []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(raw)
        b = raw[s:e]
        typ = re.match(r"type[ \t]+([^\r\n]*?)[ \t]*\r?$", b.split("\n", 1)[0] + "\n".rstrip("\n")).group(1)
        L = [x.strip() for x in get(b, "armour_ug_levels").split(",") if x.strip()]
        M = [x.strip() for x in get(b, "armour_ug_models").split(",") if x.strip()]
        nb = b
        if len(L) > 4 and len(L) == len(M):
            while len(L) > 4:
                if M[-1].lower() == M[-2].lower():
                    L, M, how = L[:-1], M[:-1], "last repeat dropped"
                else:
                    L, M, how = L[:-1], M[1:], f"stand-in {M[0]} dropped"
            nb = set_line(nb, "armour_ug_levels", ", ".join(L))
            nb = set_line(nb, "armour_ug_models", ", ".join(M))
            nb = set_soldier(nb, M[0])
            notes.append(f"  {typ}: {how} -> {', '.join(L)} | {', '.join(M)}")
        if typ == RED_SHIELDS[0]:
            n = len(M)
            nb = set_line(nb, "armour_ug_models", ", ".join([RED_SHIELDS[1]] * n))
            nb = set_soldier(nb, RED_SHIELDS[1])
            notes.append(f"  {typ}: model -> {RED_SHIELDS[1]}")
        if typ in GOATS:
            nb = set_line(nb, "stat_sec", NO_SEC)
            notes.append(f"  {typ}: sidearm dropped")
        out.append(raw[pos:s] + nb)
        pos = e
    new = "".join(out) + raw[pos:]
    print("\n".join(notes))
    print(f"{len(notes)} edits")
    if not apply:
        print("dry run - nothing written")
        return
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "export_descr_unit.txt")):
        shutil.copy2(EDU, os.path.join(BK, "export_descr_unit.txt"))
    tmp = EDU + ".tmp"
    open(tmp, "wb").write(new.encode("latin-1"))
    os.replace(tmp, EDU)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
