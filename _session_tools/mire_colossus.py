"""The Mire Colossus: Warcraft's Scourge Colossus (UnitLibrary/WTW) for the Knights of the Marshes (user 2026-12-13: "yes, add it
to the knights of the marshes").

    <toolkit>/runtime/python.exe mire_colossus.py [--dry] | --apply | --remove | --battle --apply

Set up like the Frost Giants of barrow_batch.py, and copied from them: that tool must be installed (it holds the giants'
skeleton and the unseen rider). Two unseen riders make one colossus; melee only. After --apply: `stat_generator --write --force`,
`horde_split kin`, gen_army_sort, gen_battle_rosters.
To re-apply after a --remove, unpack WTW_colossus_backup_2026-12-13.zip (beside UnitLibrary) into the library first.
"""
import re
import shutil
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
import barrow_batch as BB  # noqa: E402
from barrow_batch import DMOUNT, I  # noqa: E402

OWNER, FACS = "marshknights", ("marshknights", "slave", "merc")
DIR, BEAST, RIDER, MOUNT = "unit_models/_Units/colossus_wtw", "mire_colossus", "mire_colossus_rider", "mire giant"
MESH = "unit_models/mounts/elephant/scourge_colossus.mesh"
POLISH = "unit_models/_Units/warcraft/polish/scourge_colossus_a_scourge_colossus_body"
TEX = {"body": f"{POLISH}.texture", "body_n": f"{POLISH}_normal_n.texture"}
TAGS = {BEAST: dict(species="undead", nation="Undead", homeland="rural", social="slave", kind="militia", level="elite",
                    armour="none", helmet="none")}
NAME, SHORT = "Mire Colossus", "Giants sewn together from the corpses of the marshes"
LONG = ("Giants sewn together from a hundred corpses, with one bearded skull stitched low on the chest to do the looking.\\n\\nThe "
        "marshes never give back what they take, and they have taken whole armies. The black knights drag up what is left and have "
        "it stitched into one body, hide and harness and bone together. It is told where to walk, and it walks there. A few are "
        "enough to break a line of any depth.")
MOUNT_TEXT = BB.GIANT_TEXT.replace("frost giant", MOUNT).replace(BB.GIANT, BEAST).replace("mass\t45", "mass\t40")


def ruled(units):
    """guesses {type lower: tags} with this unit's set (tag_prefill.py calls it)"""
    return {**units, **{t: dict(g) for t, g in TAGS.items() if t in units}}


def entries(s):
    import modeldb
    E = {e["name"].lower(): e for e in modeldb.parse(s)[2]}
    tex = [(f, f"{DIR}/textures/body.texture", f"{DIR}/textures/body_n.texture") for f in FACS]
    beast = dict(name=BEAST, flag="1", lods=[(f"{DIR}/{BEAST}.mesh", 90000)], tex=[(*t, "") for t in tex], att=[(*t, 0) for t in tex],
                 mounts=[I.row("elephant", "Warhammer_giant", [])], torch=["-1"] + ["0"] * 6)
    rider = {k: v for k, v in E[BB.RIDER].items() if k != "span"}
    for k in ("tex", "att"):
        rider[k] = [(OWNER if r[0] == BB.OWNER else r[0], *r[1:]) for r in rider[k]]
    return [beast, {**rider, "name": RIDER}]


def mdb(s, new):
    I.MODELS = dict.fromkeys([BEAST, RIDER])
    return I.edit_mdb(s, new)


def undo(F):
    F[I.EDU] = "".join(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) != BEAST)
    F[I.EDB] = "".join(l for l in F[I.EDB].splitlines(True) if not ((m := I.LINE.match(l.rstrip("\r\n"))) and m.group(2) == BEAST))
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{{BEAST}(_descr|_descr_short)?\}}", l))
    F[DMOUNT] = F[DMOUNT].replace(MOUNT_TEXT, "")
    if f" {BEAST} " in F[I.MDB]:
        F[I.MDB] = mdb(F[I.MDB], [])


def recruit(s):
    """(EDB text, lines): at the Frost Giants' rate, beside the Grave Guard of the highest barracks"""
    out, n = [], 0
    for l in s.splitlines(True):
        out.append(l)
        m = I.LINE.match(l.rstrip("\r\n"))
        if m and m.group(2) == "Grave guard" and OWNER in m.group(5) and float(m.group(4)) > .15:
            out.append(f'{m.group(1)}"{BEAST}"  0   0.065   1  1  requires factions {{ {OWNER}, }}{m.group(6)}{l[len(l.rstrip()):]}')
            n += 1
    return "".join(out), n


def add(F):
    b = next(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) == BB.FG).replace("\r\n", "\n").rstrip("\n") + "\n\n"
    for k, v in {"type": BEAST, "dictionary": f"{BEAST}      ; mire_colossus.py 2026-12-13", "mount": MOUNT, "armour_ug_models": RIDER,
                 "soldier": f"{RIDER}, 4, 1, 16", "ownership": f"{OWNER}, slave"}.items():
        b = I.put(b, k, v)
    F[I.EDU] = F[I.EDU].rstrip("\n") + "\n\n" + b
    F[I.TXT] = (F[I.TXT].rstrip("\r\n") + f"\r\n{{{BEAST}}}{NAME}\r\n{{{BEAST}_descr}}{LONG}\r\n{{{BEAST}_descr_short}}{SHORT}\r\n")
    F[I.EDB], n = recruit(F[I.EDB])
    F[DMOUNT] += MOUNT_TEXT
    F[I.MDB] = mdb(F[I.MDB], entries(F[I.MDB]))
    return b, n


def cards(on):
    """small card: the source's until unit_cards/build_cards.py renders ours; large picture: our render in mire_colossus_info/"""
    ui = I.DATA / "ui"
    for f in (OWNER, "merc"):
        small, big = ui / "units" / f.replace("merc", "mercs") / f"#{BEAST}.tga", ui / "unit_info" / f / f"{BEAST}_info.tga"
        if not on:
            small.unlink(missing_ok=True), big.unlink(missing_ok=True)
            continue
        if not small.exists():
            shutil.copy2(next((I.WTW / "ui/units").glob("*/#scourge_colossus.tga")), small)
        mine = TOOLS / "mire_colossus_info" / f"{BEAST}.tga"
        if mine.exists():
            shutil.copy2(mine, big)


def battle():
    """playable look battle MIRE_Look_01: --battle --apply | --battle --remove"""
    from tanarukk_orcs import battle as B
    B.FACTION, B.PREFIX = OWNER, "MIRE"
    units = ["Undead Wight Guard", BEAST, BEAST, "Grave guard", "Grail knights", "Undead Crypt Ghouls", "Undead Zombies", "Undead Zombies"]
    B.BATTLES = {"MIRE_Look_01": ("Knights of the Marshes: the Mire Colossus", "Two units of the Mire Colossus with a host of the marshes.",
                                  [(u, 0) for u in units])}
    B.main()


def main():
    if "--battle" in sys.argv:
        return battle()
    F = I.read_all()
    F[DMOUNT] = I.rd(DMOUNT)
    undo(F)
    if "--remove" in sys.argv:
        I.save(F), cards(False), shutil.rmtree(I.DATA / DIR, ignore_errors=True)
        return print("removed")
    block, n = add(F)
    print(block, n, "lines")
    if "--apply" not in sys.argv:
        return print("dry run, nothing written")
    T = I.DATA / DIR / "textures"
    T.mkdir(parents=True, exist_ok=True)
    if (I.WTW / MESH).exists():                      # gone from the library after the install: ours stay as they are
        shutil.copy2(I.WTW / MESH, I.DATA / DIR / f"{BEAST}.mesh")
        for d, s in TEX.items():
            shutil.copy2(I.WTW / s, T / f"{d}.texture")
    for p in [I.DATA / DIR / f"{BEAST}.mesh"] + [T / f"{d}.texture" for d in TEX]:
        assert p.exists(), p
    I.save(F), cards(True)
    print("applied")


if __name__ == "__main__":
    main()
