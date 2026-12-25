"""Mass of foot pikemen, halberdiers and spearmen in export_descr_unit.txt, from their tags (user, 2026-12-15).

mass = 1 + 0.2 x armour points of the best armour tag over all the unit's upgrade levels + shield; undead x 0.75.
The weapon only decides who is covered, not the number. Safe to re-run after units, shields or tags change.
    python _session_tools/infantry_mass.py           list what would change
    python _session_tools/infantry_mass.py --apply   back up the unit file and write it
"""
import os, re, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stat_generator import facts, tables, tagsrc

EDU = os.path.join(os.path.dirname(HERE), "data", "export_descr_unit.txt")
NAMES = os.path.join(os.path.dirname(HERE), "data", "text", "export_units.txt")
COVERED = ("pike", "polearm", "spear")
SHIELD = {"none": 0, "small": 0.25, "large": 0.5, "huge": 0.75}
UNDEAD = 0.75
# the stat line names another weapon than the one the model and the description show
RULED = {
    "Tirith Aear Wardens": "polearm", "me_sons_of_numenor": "polearm", "me_fang_guard": "polearm",
    "me_dragons_wrath_guardians": "polearm", "me_yavannas_chosen": "polearm", "me_galadhrim_guards": "polearm",
    "me_saralainn_mercenaries": "polearm",
    "me_rhalkhun_dragonpikes": "pike",
    "me_sworn_spearmen": "spear", "me_tharbad_tollkeepers": "spear", "me_rhudaur_spearmen": "spear",
    "me_heavy_falathrim_spears": "spear", "Avari Spearmen": "spear",
}
_TYPE = re.compile(r"type\s+([^;\r\n]*)")
_SOLDIER = re.compile(r"(?m)^(soldier\s+[^,;\r\n]+,\s*\d+\s*,\s*[\d.]+\s*,\s*|soldiers\s+\d+\s*,\s*[\d.]+\s*,\s*)([\d.]+)")


def wanted(text):
    """{type: mass} of every covered unit"""
    raw = open(NAMES, "rb").read()
    strings = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "latin-1")
    names = {k.lower(): v for k, v in re.findall(r"(?m)^\{([^}]+)\}[ \t]*(.*?)\r?$", strings)}
    tb, live, out, seen = tables.load(), tagsrc.load_live(), {}, set()
    for u in facts.parse(text):
        seen.add(u["type"])
        c = facts.classify(u, tb, names.get(u["dictionary"].lower()))
        if u["category"] != "infantry" or c["cavalry"]:
            continue
        kind = RULED.get(u["type"]) or ("" if c["pri_missile"] else c["pri"])
        if kind not in COVERED:
            continue
        unit = live.get(u["type"].lower())
        if not unit or not unit["tags"].get("armour"):
            print("NO ARMOUR TAG, left alone:", u["type"])
            continue
        tags = unit["tags"]
        worn = [tags.get("armour@%d" % r["idx"]) or tags["armour"] for r in unit["runs"]] + [tags["armour"]]
        mass = 1 + 0.2 * max(tb["armour"][a]["armour"] for a in worn) + SHIELD[c["shield"]]
        out[u["type"]] = round(mass * (UNDEAD if tags.get("species") == "undead" else 1), 2)
    assert not set(RULED) - seen, set(RULED) - seen
    return out


def rewritten(text):
    want, changes = wanted(text), []
    blocks = re.split(r"(?m)^(?=type\s)", text)
    for i, b in enumerate(blocks):
        t = _TYPE.match(b)
        mass = want.get(t[1].strip()) if t else None
        if mass is None:
            continue
        m = _SOLDIER.search(b)
        assert m, t[1]
        if float(m[2]) != mass:
            blocks[i] = b[:m.start(2)] + f"{mass:g}" + b[m.end(2):]
            changes.append((t[1].strip(), m[2], f"{mass:g}"))
    return "".join(blocks), changes, len(want)


if __name__ == "__main__":
    text = open(EDU, "rb").read().decode("latin-1")
    new, changes, total = rewritten(text)
    for c in sorted(changes):
        print("%-40s %s -> %s" % c)
    up = sum(float(c[2]) > float(c[1]) for c in changes)
    print("%d units covered, %d up, %d down" % (total, up, len(changes) - up))
    if "--apply" in sys.argv and changes:
        d = os.path.join(HERE, "_backup_infantry_mass_" + time.strftime("%Y-%m-%d_%H%M%S"))
        os.makedirs(d)
        shutil.copy2(EDU, d)
        open(EDU, "wb").write(new.encode("latin-1"))
        print("written; old file in", d)
