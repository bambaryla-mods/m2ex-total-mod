"""Rescale the `European *` (Europa + Commonwealth) and `Imperial *` (Imperium) units to the
level of Gondor / the northern factions, and make Rhovanion units Dale-only.

Rules (agreed with the user 2026-11-11):
  * stats (attack, charge, armour, skill, shield, morale) = max(current, anchor)  -> never lowered
  * squad size: European = max(current, round(anchor * 1.10)) capped at 90
                Imperium = orc-level: infantry 68, ranged 72, cavalry 56 (guards scaled), never lowered
  * cost, ranged range/ammo, weapons, attributes are NOT touched
  * Rhovanion Spearmen/Hunters/Rider: drop gondor + arnor from `ownership`; remove the two Arnor
    `recruit_pool "Rhovanion Rider"` lines from export_descr_buildings.txt. `slave` (rebel pools) is kept.

Usage: python -I rescale_eu_imperium.py [--apply]
Dry run prints a before/after table. --apply backs up the touched files to
data/_backup_rescale_<date>/ and rewrites them in place (bytes outside edited fields untouched).
"""
import datetime, os, re, shutil, sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(MOD, "data")
EDU = os.path.join(DATA, "export_descr_unit.txt")
EDB = os.path.join(DATA, "export_descr_buildings.txt")

# ---- pairings: unit -> anchor (anchor stats are read from the EDU itself) -------------------
EURO = {  # European -> Gondor (mounted-ranged borrowed from Rohan)
    "European Mounted Sergeants": "Gondor Cavalry",
    "European Cavalry Retainers": "Kingsguard BG",
    "European Feudal Knights": "Riders of Lossarnach",
    "European Mailed Knights": "Knights Minas Tirith",
    "European Knights Guard": "Gondor Bodyguard",
    "European Horse Archers": "aum Rohan Royal Horsearcher",
    "European Mounted Crossbowmen": "Rohan Horsearchers",
    "European Pistoliers": "rohirrim",
    "European Mounted Arquebusiers": "Rohan Horsearchers",
    "European Spear Militia": "gondor guardsmen",
    "European Spearmen": "Gondor Spearmen",
    "European Pikemen": "Gondor Pikemen",
    "European Landsknecht Pikemen": "Osgiliath Pikemen",
    "European Sword Militia": "gondor light swordsmen",
    "European Men-at-Arms": "Gondor Infantry",
    "European Halberdiers": "Gondor Pikemen",
    "European Axemen": "Axemen of Lossarnach",
    "European Two-Handed Swordsmen": "Winged Swordsmen",
    "European Foot Knights": "Kingsguard",
    "European Dismounted Knights": "Minas Ithil Guardians",
    "European Guard": "Kingsguard",
    "European Levy Archers": "gondor yeomen archers",
    "European Archers": "Blackroot Archers",
    "European Longbowmen": "Gondor Archers",
    "European Crossbowmen": "Blackroot Archers",
    "European Pavise Crossbowmen": "Ithilien Rangers",
    "European Arquebusiers": "Gondor Arquebusiers",
    "European Late Arquebusiers": "Gondor Arquebusiers",
    "European Skirmishers": "Axethrowers",
}
IMPERIAL = {  # Imperium -> Rohan / Dale / Thorns / Eriador / Dominion
    "Imperial Swordsmen": "Angmarim Infantry",
    "Imperial Doublehanders": "Thorn Bladesmen",
    "Imperial Spearmen": "Dorwinion Infantry",
    "Imperial Halberdiers": "Rohan Axemen",
    "Imperial State Halberdiers": "Iron Crown Halberdiers",
    "Imperial Pikemen": "Rhudaur Huscarles",
    "Imperial Greatswords": "Dorwinion Armsmen",
    "Imperial Guard": "Northguard",
    "Imperial Mounted Swordsmen": "Thorn Riders",
    "Imperial Knights": "Mount Gram Marauders",
    "Imperial Spear Knights": "Horseguards",
    "Imperial Black Knights": "Privateer Cavalry",
    "Imperial Wolf Knights": "Guardians of Carn Dum",
    "Imperial Knights Guard": "Earls",
    "Imperial Pistoliers": "Thorn Patrolers",
    "Imperial Outriders": "Grey Company",
    "Imperial Archers": "Dunedain Rangers",
    "Imperial Crossbowmen": "Thorn Crossbowmen",
    "Imperial Handgunners": "Angmarim Arquebusiers",
    "Imperial Ironsides": "Dale Bandolet Infantry",
}
# Imperium squad sizes (orc-level): by unit kind; guards are scaled from their line unit.
IMP_SIZE = {
    "Imperial Guard": 41,          # 68 * 36/60
    "Imperial Knights Guard": 32,  # 56 * 15/26
}
IMP_DEFAULT = {"infantry": 68, "cavalry": 56, "ranged": 72}
EURO_CAP, EURO_FACTOR = 90, 1.10
RHOVANION = ["Rhovanion Spearmen", "Rhovanion Hunters", "Rhovanion Rider"]
RHOV_DROP = {"gondor", "arnor"}


def read_lines(path):
    with open(path, encoding="latin-1", newline="") as f:
        return f.read().splitlines(keepends=True)


def split_blocks(lines):
    """name -> (start, end) line indexes of each `type` block."""
    starts = [(i, re.match(r"type\s+(.+?)\s*$", l).group(1))
              for i, l in enumerate(lines) if re.match(r"type\s+\S", l)]
    out = {}
    for k, (i, name) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
        out[name] = (i, end)
    return out


def find(lines, blk, key):
    for i in range(blk[0], blk[1]):
        if re.match(key + r"\s", lines[i]):
            return i
    return None


def nums(line, key):
    rest = re.sub(r"^" + key + r"\s+", "", line.split(";")[0]).strip()
    return [t for t in re.split(r"[,\s]+", rest) if t]


def stats(lines, blk):
    d = {}
    i = find(lines, blk, "soldier")
    if i is not None:
        d["men"] = int(nums(lines[i], "soldier")[1])
    else:
        i = find(lines, blk, "soldiers")
        d["men"] = int(float(nums(lines[i], "soldiers")[0]))
    p = nums(lines[find(lines, blk, "stat_pri")], "stat_pri")
    d["atk"], d["chg"] = int(p[0]), int(p[1])
    a = nums(lines[find(lines, blk, "stat_pri_armour")], "stat_pri_armour")
    d["arm"], d["skill"], d["shield"] = int(a[0]), int(a[1]), int(a[2])
    d["mor"] = int(nums(lines[find(lines, blk, "stat_mental")], "stat_mental")[0])
    d["cat"] = nums(lines[find(lines, blk, "category")], "category")[0]
    d["missile"] = p[5] != "melee"
    return d


def set_fields(line, key, idxs_vals):
    """Replace the first number inside comma fields idx of `line`, keeping all spacing."""
    m = re.match(r"^(" + key + r"\s+)(.*?)(\r?\n)?$", line, re.S)
    head, body, eol = m.group(1), m.group(2), m.group(3) or ""
    comment = ""
    if ";" in body:
        body, comment = body.split(";", 1)
        comment = ";" + comment
    fields = body.split(",")
    for idx, val in idxs_vals.items():
        fields[idx] = re.sub(r"-?\d+(?:\.\d+)?", str(val), fields[idx], count=1)
    return head + ",".join(fields) + comment + eol


def apply_unit(lines, blk, new, stat_keys):
    i = find(lines, blk, "soldier")
    if i is not None:
        lines[i] = set_fields(lines[i], "soldier", {1: new["men"]})
    else:
        i = find(lines, blk, "soldiers")
        lines[i] = set_fields(lines[i], "soldiers", {0: new["men"]})
    i = find(lines, blk, "stat_pri")
    lines[i] = set_fields(lines[i], "stat_pri", {0: new["atk"], 1: new["chg"]})
    i = find(lines, blk, "stat_pri_armour")
    lines[i] = set_fields(lines[i], "stat_pri_armour", {0: new["arm"], 1: new["skill"], 2: new["shield"]})
    i = find(lines, blk, "stat_mental")
    lines[i] = set_fields(lines[i], "stat_mental", {0: new["mor"]})


def main():
    do_apply = "--apply" in sys.argv
    lines = read_lines(EDU)
    blocks = split_blocks(lines)
    cur = {n: stats(lines, blocks[n]) for n in list(EURO) + list(IMPERIAL)}
    anchors = {a: stats(lines, blocks[a]) for a in set(EURO.values()) | set(IMPERIAL.values())}

    plan = {}
    for name, anc in EURO.items():
        c, a = cur[name], anchors[anc]
        men = max(c["men"], min(EURO_CAP, round(a["men"] * EURO_FACTOR)))
        plan[name] = dict(anchor=anc, men=men, **{k: max(c[k], a[k]) for k in ("atk", "chg", "arm", "skill", "shield", "mor")})
    for name, anc in IMPERIAL.items():
        c, a = cur[name], anchors[anc]
        kind = "cavalry" if c["cat"] == "cavalry" else ("ranged" if c["missile"] else "infantry")
        target = IMP_SIZE.get(name, IMP_DEFAULT[kind])
        plan[name] = dict(anchor=anc, men=max(c["men"], target), **{k: max(c[k], a[k]) for k in ("atk", "chg", "arm", "skill", "shield", "mor")})

    print(f"{'unit':32}{'anchor':28}  men      atk     chg     armour        morale")
    for name, p in plan.items():
        c = cur[name]
        f = lambda k: (f"{c[k]}" if c[k] == p[k] else f"{c[k]}>{p[k]}")
        print(f"{name:32}{p['anchor']:28}  {f('men'):8} {f('atk'):7} {f('chg'):7} "
              f"{f('arm')}/{f('skill')}/{f('shield')}".ljust(20) + f"  {f('mor')}")
        apply_unit(lines, blocks[name], p, None)

    # --- Rhovanion ownership (EDU)
    for n in RHOVANION:
        i = find(lines, blocks[n], "ownership")
        m = re.match(r"^(ownership\s+)(.*?)(\r?\n)?$", lines[i], re.S)
        owners = [o.strip() for o in m.group(2).split(",")]
        keep = [o for o in owners if o not in RHOV_DROP]
        print(f"ownership {n}: {', '.join(owners)} -> {', '.join(keep)}")
        lines[i] = m.group(1) + ", ".join(keep) + (m.group(3) or "")

    # --- Arnor Rhovanion Rider pools (EDB)
    edb = read_lines(EDB)
    drop = [i for i, l in enumerate(edb) if re.search(r'recruit_pool\s+"Rhovanion Rider".*factions\s*\{\s*arnor\s*,\s*\}', l)]
    for i in drop:
        print(f"EDB line {i+1}: remove {edb[i].strip()}")
    edb = [l for i, l in enumerate(edb) if i not in set(drop)]

    if not do_apply:
        print("\ndry run - pass --apply to write")
        return
    bak = os.path.join(DATA, f"_backup_rescale_{datetime.date.today():%Y-%m-%d}")
    os.makedirs(bak, exist_ok=True)
    for p in (EDU, EDB):
        dst = os.path.join(bak, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    with open(EDU, "w", encoding="latin-1", newline="") as f:
        f.write("".join(lines))
    with open(EDB, "w", encoding="latin-1", newline="") as f:
        f.write("".join(edb))
    print(f"\nwritten; backup in {bak}")


if __name__ == "__main__":
    main()
