"""REVERTED 2026-12-02 - DO NOT RUN: SS6.3 has no descr_caps_ex.txt, so M2EX runs the vanilla `per_unit` armour rule
(the armour_ug_levels entries limit armourer upgrades) and removing repeated levels cuts upgrades. The user chose
M2TW-style armour; the viewer shows repeats as one model instead. Original description:

Drop armour upgrade levels that repeat the previous level's model (user, 2026-12-02:
"if we have the same model on multiple levels, there's no point defining it").

SS6.3 runs M2EX `armour_upgrade_gating universal` (no own descr_caps_ex.txt, so the
base data/descr_caps_ex.txt applies): every unit can take the full armour upgrades
whatever its armour_ug_levels says, and missing tiers reuse the last model. So a
level that only repeats its neighbour's model changes nothing in game.

Each run of the same model keeps its FIRST level (the unit's starting armour level
stays). Units without an armour_ug_models line (mixed `soldiers {}` blocks) are
left alone. Each block keeps its own line ending.

usage: python collapse_repeat_levels.py [--apply]     (dry run by default)
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
BK = os.path.join(SS, "_backup_collapse_levels_2026-12-02")

LEVELS = re.compile(r"(?m)^(armour_ug_levels[ \t]+)([^\r\n;]*)")
MODELS = re.compile(r"(?m)^(armour_ug_models[ \t]+)([^\r\n;]*)")
TYPE = re.compile(r"(?m)^type[ \t]+(.+?)[ \t]*\r?$")


def collapse(levels, models):
    """-> (levels, models) with each run of one model reduced to its first entry."""
    keep = [i for i in range(len(models)) if i == 0 or models[i].lower() != models[i - 1].lower()]
    return [levels[i] for i in keep], [models[i] for i in keep]


def split(s):
    return [x.strip() for x in s.split(",") if x.strip()]


def main():
    sys.exit("collapse_repeat_levels.py is retired - see the docstring")
    apply = "--apply" in sys.argv
    raw = open(EDU, encoding="latin-1", newline="").read()
    blocks = re.split(r"(?m)^(?=type[ \t])", raw)
    out, changed, mismatch = [], [], []
    for b in blocks:
        t, lv, md = TYPE.search(b), LEVELS.search(b), MODELS.search(b)
        if not (t and lv and md):
            out.append(b)
            continue
        L, M = split(lv.group(2)), split(md.group(2))
        if len(L) != len(M):
            mismatch.append(t.group(1))
            out.append(b)
            continue
        L2, M2 = collapse(L, M)
        if M2 == M:
            out.append(b)
            continue
        changed.append((t.group(1), L, M, L2, M2))
        # models line comes after the levels line: replace it first so offsets stay valid
        b = b[:md.start(2)] + ", ".join(M2) + b[md.end(2):]
        lv = LEVELS.search(b)
        b = b[:lv.start(2)] + ", ".join(L2) + b[lv.end(2):]
        out.append(b)
    new = "".join(out)
    for name, L, M, L2, M2 in changed[:25]:
        print(f"  {name}: {', '.join(L)} | {', '.join(M)}  ->  {', '.join(L2)} | {', '.join(M2)}")
    print(f"{len(changed)} units collapsed; level/model count mismatches left alone: {mismatch}")
    if not apply:
        print("dry run; pass --apply to write")
        return
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "export_descr_unit.txt")):
        shutil.copy2(EDU, os.path.join(BK, "export_descr_unit.txt"))
    tmp = EDU + ".tmp"
    open(tmp, "w", encoding="latin-1", newline="").write(new)
    os.replace(tmp, EDU)
    print("written; backup in", BK)


if __name__ == "__main__":
    main()
