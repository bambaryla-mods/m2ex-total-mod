"""Army sort for any M2EX mod: classify the mod's units and install the script.

    python make_army_sort.py <mod folder>            show the result, write nothing
    python make_army_sort.py <mod folder> --list     the same, with every unit by category
    python make_army_sort.py <mod folder> --apply    install into <mod folder>/script/modules/army_sort/

Reads data/export_descr_unit.txt and data/unit_models/battle_models.modeldb. If the mod keeps them packed, extract them
somewhere and name that data folder with --data. Run it again whenever the mod's units change.

To correct a unit or change the order, write <mod folder>/script/modules/army_sort/overrides.txt:
    order: spear, spearwall, halberd, sword1h, twohand, archer, crossbow, gun, heavy_cav, light_cav, missile_cav, artillery
    Highland Nobles = sword1h
`order:` needs all twelve categories. Lines starting with ; are comments. Run the tool again afterwards.

Needs Python 3.8 or newer and nothing else.
"""
import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CATS = ["heavy_cav", "light_cav", "missile_cav", "spear", "spearwall", "halberd", "sword1h", "twohand", "archer",
        "crossbow", "gun", "artillery"]


# --- battle_models.modeldb: which skeletons each model uses --------------------------------------------------------
class Reader:
    """The modeldb is a Boost text archive: numbers and length-prefixed strings separated by white space."""

    def __init__(self, text):
        self.t, self.p = text, 0

    def tok(self):
        t = self.t
        while self.p < len(t) and t[self.p].isspace():
            self.p += 1
        start = self.p
        while self.p < len(t) and not t[self.p].isspace():
            self.p += 1
        return t[start:self.p]

    def int(self):
        return int(self.tok())

    def str(self):
        n = self.int()
        if n == 0:
            return ""
        s = self.t[self.p + 1:self.p + 1 + n]
        self.p += 1 + n
        return s

    def skip(self, n):
        for _ in range(n):
            self.tok()


def load_skeletons(text):
    """{model name in lower case: (primary skeleton, secondary skeleton)}"""
    r = Reader(text)
    if r.str() != "serialization::archive":
        raise ValueError("this is not a battle_models.modeldb")
    r.skip(5)
    r.int()
    r.skip(2)
    out, last = {}, "the file header"
    # Boost writes two class numbers the first time a type appears, so only in the first entry. This holds for the
    # original game's file and for the ones that start with a "blank" model.
    extra = 2
    try:
        while r.t[r.p:r.p + 64].strip():
            name = r.str()
            r.tok()                                     # scale
            r.skip(extra)
            for i in range(r.int()):                    # meshes: path, distance
                r.skip(extra if i == 0 else 0)
                r.str(), r.int()
            r.skip(extra)
            for i in range(r.int()):                    # body textures: faction, diffuse, normal, sprite
                r.skip(extra if i == 0 else 0)
                r.str(), r.str(), r.str(), r.str()
            for _ in range(r.int()):                    # attachment textures, the same four
                r.str(), r.str(), r.str(), r.str()
            r.skip(extra)
            mounts = []
            for i in range(r.int()):                    # per mount: type, skeletons, weapon names
                r.skip(extra if i == 0 else 0)
                r.str()
                mounts.append((r.str(), r.str()))
                r.skip(extra if i == 0 else 0)
                for _ in range(r.int()):
                    r.str()
                for _ in range(r.int()):
                    r.str()
            r.skip(7 + extra)                           # torch
            extra = 0
            if mounts:
                out[name.lower()] = mounts[0]
            last = repr(name)
    except ValueError as e:
        raise ValueError(f"cannot read the model after {last}: {e}") from None
    return out


# --- export_descr_unit.txt -----------------------------------------------------------------------------------------
def field(block, key):
    m = re.search(rf"(?m)^[ \t]*{key}[ \t]+([^\n;]*)", block)
    return m.group(1).strip() if m else ""


def unit_blocks(edu):
    """(type name, its lines) for every unit"""
    for block in re.split(r"(?m)^(?=[ \t]*type[ \t])", edu):
        name = field(block, "type")
        if name and field(block, "category"):
            yield name, block


def melee(skeleton):
    sk = skeleton.lower()
    if "pike" in sk:
        return "spearwall"
    if "halberd" in sk or "poleaxe" in sk:
        return "halberd"
    if "2h" in sk or sk == "warhammer_swordmaster":
        return "twohand"
    if "spear" in sk or "lance" in sk:
        return "spear"
    if any(w in sk for w in ("sword", "mace", "axe", "hammer", "knife", "club", "dagger")):
        return "sword1h"
    return None


def classify(block, skeletons):
    """The unit's category, or None for ships and non-combatants, which are never sorted."""
    category = field(block, "category").lower()
    pri = [x.strip().lower() for x in field(block, "stat_pri").split(",")] + [""] * 11
    shot, kind, tech, sound = pri[2], pri[5], pri[6], pri[8]
    if category in ("siege", "handler"):
        return "artillery"
    if category in ("ship", "non_combatant"):
        return None
    if category.startswith("cavalry"):
        if shot != "no" and kind in ("missile", "thrown"):
            return "missile_cav"
        return "heavy_cav" if field(block, "class").lower() == "heavy" else "light_cav"
    if shot != "no" and kind == "missile":
        if "gunpowder" in tech or "bullet" in shot:
            return "gun"
        return "crossbow" if "bolt" in shot else "archer"
    attributes = field(block, "stat_pri_attr").lower()
    if "long_pike" in attributes:
        return "spearwall"
    # Melee infantry goes by what the model holds. Javelin throwers go by the weapon they draw afterwards.
    pskel, sskel = skeletons.get(field(block, "soldier").split(",")[0].strip().lower(), ("", ""))
    if any(w in pskel.lower() for w in ("javelin", "pilum")):
        pskel = sskel or pskel
    return melee(pskel) or ("spear" if sound == "spear" or "spear" in attributes else "sword1h")


# --- overrides and output ------------------------------------------------------------------------------------------
def read_overrides(path):
    """(order, {type: category}) from overrides.txt"""
    order, fixes = CATS, {}
    if not os.path.isfile(path):
        return order, fixes
    with open(path, encoding="utf-8-sig") as fh:
        lines = fh.readlines()
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith(";"):
            continue
        if line.lower().startswith("order:"):
            order = [c.strip() for c in line[6:].split(",") if c.strip()]
            if sorted(order) != sorted(CATS):
                sys.exit(f"overrides.txt line {n}: order needs each of these once: {', '.join(CATS)}")
            continue
        unit, eq, cat = (x.strip() for x in line.rpartition("="))
        if not eq or not unit or cat not in CATS:
            sys.exit(f"overrides.txt line {n}: expected 'Unit type = category', with one of: {', '.join(CATS)}")
        fixes[unit] = cat
    return order, fixes


def emit(table, order):
    def q(s):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    lines = ["// GENERATED by make_army_sort.py from this mod's units. Do not edit: use overrides.txt and run it again.",
             "return {",
             "  cats = [" + ", ".join(q(c) for c in order) + "]",
             "  rank = {"]
    lines += [f"    [{q(t)}] = {order.index(table[t])}," for t in sorted(table)]
    return "\n".join(lines + ["  }", "}"]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mod", help="the mod folder, for example mods/My_Mod")
    ap.add_argument("--data", help="read the unit files from this data folder instead of <mod>/data")
    ap.add_argument("--list", action="store_true", help="print every unit by category")
    ap.add_argument("--apply", action="store_true", help="install the script and the generated table")
    a = ap.parse_args(argv)

    if not os.path.isdir(a.mod):
        sys.exit(f"no such folder: {a.mod}")
    data = a.data or os.path.join(a.mod, "data")
    texts = []
    for rel in ("export_descr_unit.txt", "unit_models/battle_models.modeldb"):
        path = os.path.join(data, rel)
        if not os.path.isfile(path):
            sys.exit(f"not found: {path}\nIf it is in a .pack, extract it and pass that data folder with --data.")
        with open(path, encoding="latin-1") as fh:
            texts.append(fh.read())
    try:
        skeletons = load_skeletons(texts[1])
    except ValueError as e:
        sys.exit(f"battle_models.modeldb: {e}")

    dest = os.path.join(a.mod, "script", "modules", "army_sort")
    order, fixes = read_overrides(os.path.join(dest, "overrides.txt"))
    table = {}
    for name, block in unit_blocks(texts[0]):
        cat = classify(block, skeletons)
        if cat:
            table[name] = cat
    for name, cat in fixes.items():
        if name not in table:
            print(f"warning: overrides.txt names a unit the mod does not have: {name}")
        else:
            table[name] = cat

    print(f"{len(table)} units, {len(fixes)} overrides")
    for c in order:
        names = sorted(t for t in table if table[t] == c)
        print(f"  {c:12} {len(names)}")
        if a.list:
            for t in names:
                print(f"      {t}")
    if not a.apply:
        print("nothing written: add --apply to install")
        return 0
    os.makedirs(dest, exist_ok=True)
    shutil.copyfile(os.path.join(HERE, "main.nut"), os.path.join(dest, "main.nut"))
    with open(os.path.join(dest, "data.nut"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(emit(table, order))
    print(f"installed into {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
