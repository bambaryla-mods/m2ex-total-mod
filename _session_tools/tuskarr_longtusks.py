"""The Tuskarr Longtusks (Warcraft walrus-folk of UnitLibrary/WTW) for the Gnawing Swarm (user 2026-12-13: "rare but
powerful / plate armor, no helmet, old guard professional").

    <toolkit>/runtime/python.exe tuskarr_longtusks.py [--dry] | --apply | --remove | --battle --apply

Recruit lines twin the Armored Trolls' (snowy provinces, one at a time). Nation tag Big Dudes = the Harad troll-men's rule:
man-like, much bigger. Skeleton: the one-weapon 1.2 orc, because half the blows of the source's two-axe one come from the
empty left hand. Skeleton names are case-sensitive: spelled as in skeletons.idx. Left out of the scripted hosts (horde_split/kin.py RARE). After --apply: `stat_generator --write --force`.
The library copy is gone (WTW_tuskarr_backup_2026-12-13.zip beside UnitLibrary): unpack it there to re-apply after a --remove.
"""
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
from tanarukk_orcs import install as I  # noqa: E402

NAME, TWIN, OWNER = "tuskarr_longtusks", "tw_armored_trolls", "ratswarm"
DIR = "unit_models/_Units/tuskarr_wtw"
SRC = "unit_models/_Units/warcraft"
FILES = {f"{DIR}/{NAME}.mesh": f"{SRC}/slave/tuskarr_armored_warriors_lod0.mesh",
         **{f"{DIR}/textures/{NAME}_{p}{n}.texture": f"{SRC}/polish/tuskarr_armored_warriors_{s}{n if not n else '_normal_n'}.texture"
            for p, s in (("body", "a_units2body"), ("mace", "b_units2weapons")) for n in ("", "_n")}}
TAGS = dict(species="beastmen", nation="Big Dudes", social="soldier", kind="oldguard", level="professional",
            homeland="coast", armour="plate", helmet="none")
KEYS = {"category": "infantry", "class": "heavy", "soldier": f"{NAME}, 76, 0, 3.5, 0.5, 1.7",
        "attributes": "sea_faring, can_withdraw, hardy", "move_speed_mod": "0.9",
        "formation": "2.2, 2.2, 3.6, 3.6, 5, square", "stat_health": "1, 0",
        "stat_pri": "20, 11, no, 0, 0, melee, melee_blade, blunt, mace, 25, 1", "stat_pri_attr": "ap",
        "stat_pri_armour": "9, 1, 0, metal", "stat_ground": "0, -2, -2, 4",
        "stat_mental": "10, normal, trained", "armour_ug_models": NAME}
SHOWN = "Tuskarr Longtusks"
SHORT = "Walrus-folk in plate with great maces"
LONG = ("Walrus-folk in plate, swinging maces no man could lift.\\n\\nThe Tuskarr fished and hunted along the frozen "
        "shores until the Gnawing Swarm came out of the taiga. Most of them took to the sea. A few of the old warriors "
        "stayed by their villages, and now march beside the rats who spared them. They go bareheaded, since no helmet "
        "fits over the tusks. There are never many of them, but where they stand a line breaks.")
MODEL = dict(
    name=NAME, flag="1", lods=[(f"{DIR}/{NAME}.mesh", d) for d in (121, 900, 2500, 6400)],
    tex=[(f, f"{DIR}/textures/{NAME}_body.texture", f"{DIR}/textures/{NAME}_body_n.texture", I.BLACK) for f in (OWNER, "slave", "merc")],
    att=[(f, f"{DIR}/textures/{NAME}_mace.texture", f"{DIR}/textures/{NAME}_mace_n.texture", 0) for f in (OWNER, "slave", "merc")],
    mounts=[I.row("none", "warhammer_orc_scale1.2_sword_slow", [I.MACE, I.SHIELD])],
    torch=["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"])


def ruled(units):
    """guesses {type lower: tags} with this unit's set (tag_prefill.py calls it)"""
    return {**units, NAME: dict(TAGS)} if NAME in units else dict(units)


def undo(F):
    F[I.EDU] = "".join(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) != NAME)
    F[I.EDB] = "".join(l for l in F[I.EDB].splitlines(True) if f'recruit_pool "{NAME}"' not in re.sub(r"\s+", " ", l))
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{{NAME}(_descr|_descr_short)?\}}", l))
    if f" {NAME} " in F[I.MDB]:
        F[I.MDB] = mdb(F[I.MDB], [])


def mdb(s, new):
    I.MODELS = {NAME: None}
    return I.edit_mdb(s, new)


def add(F):
    b = next(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) == TWIN).replace("\r\n", "\n").rstrip("\n") + "\n\n"
    b = I.put(I.put(b, "type", NAME), "dictionary", f"{NAME}      ; tuskarr_longtusks.py 2026-12-13")
    for k, v in KEYS.items():
        b = I.put(b, k, v)
    b = I.put(b, "ownership", f"{OWNER}, slave")
    F[I.EDU] = F[I.EDU].rstrip("\n") + "\n\n" + b
    out, n = [], 0
    for l in F[I.EDB].splitlines(True):
        out.append(l)
        m = I.LINE.match(l.rstrip("\r\n"))
        if m and m.group(2) == TWIN and OWNER in m.group(5) and float(m.group(4)) >= I.MIN_RATE:
            out.append(l.replace(f'"{TWIN}"', f'"{NAME}"'))
            n += 1
    F[I.EDB] = "".join(out)
    F[I.TXT] = F[I.TXT].rstrip("\r\n") + "\r\n" + f"{{{NAME}}}{SHOWN}\r\n{{{NAME}_descr}}{LONG}\r\n{{{NAME}_descr_short}}{SHORT}\r\n"
    F[I.MDB] = mdb(F[I.MDB], [MODEL])
    return b, n


def cards(on):
    """small cards: the source's until unit_cards/build_cards.py renders ours; large picture: the source's painting"""
    ui, src = I.DATA / "ui", I.WTW / "ui"
    for d in (OWNER, "mercs"):
        one(ui / "units" / d / f"#{NAME}.tga", src / "units/mercs/#tuskarr_armored_warriors.tga", on)
    for d in (OWNER, "merc"):
        one(ui / "unit_info" / d / f"{NAME}_info.tga", src / "unit_info/merc/tuskarr_armored_warriors_info.tga", on)


def one(dst, src, on):
    if not on:
        dst.unlink(missing_ok=True)
    elif not dst.exists() and dst.parent.parent.name == "unit_info":        # without the source's gold frame
        Image.open(src).convert("RGBA").crop((58, 23, 374, 149)).resize((432, 172), Image.LANCZOS).save(dst)
    elif not dst.exists():
        shutil.copy2(src, dst)


def battle():
    """playable look battle TUSK_Look_01: --battle --apply | --battle --remove"""
    from tanarukk_orcs import battle as B
    B.FACTION, B.PREFIX = OWNER, "TUSK"
    B.BATTLES = {"TUSK_Look_01": ("Gnawing Swarm: the Tuskarr Longtusks", "Tuskarr Longtusks with the trolls and thralls of the Gnawing Swarm.",
                                  [("bt_warlords_guard", 0)] + [(NAME, 0)] * 3 + [(TWIN, 0)] + [("bt_skavenslaves", 0), ("bt_skavenslave_spears", 0)] * 2)}
    B.main()


def main():
    if "--battle" in sys.argv:
        return battle()
    F = I.read_all()
    undo(F)
    if "--remove" in sys.argv:
        I.save(F), cards(False), shutil.rmtree(I.DATA / DIR, ignore_errors=True)
        return print("removed")
    block, n = add(F)
    print(block, n, "recruit lines")
    assert n == 10, n
    if "--apply" not in sys.argv:
        return print("dry run, nothing written")
    for d, s in FILES.items():
        if (I.WTW / s).exists():                     # gone from the library after the install: ours stay as they are
            (I.DATA / d).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(I.WTW / s, I.DATA / d)
        assert (I.DATA / d).exists(), d
    I.save(F), cards(True)
    print("applied")


if __name__ == "__main__":
    main()
