"""Orc Skeletons (Warcraft, UnitLibrary/WTW) for all six dead factions. User 2026-12-13: "Orc Skeletons go in to all undead as
basic slave social, no militia training, professional scaled armor half helmet / they get no recruit line, they spawn only in
undead rising events if one of the sides was orc". So there are no EDB lines here: script/ss63/risen_kin.nut (for battlefield_dead.nut and
haunt.nut) puts them into the risings.

    <toolkit>/runtime/python.exe orc_skeletons.py [--dry] | --apply | --remove | --battle --apply

- Mesh: the source leaves a quarter of the soldiers bareheaded; they get a helmet here.
- Animation: the source's double-axe set strikes with the left hand, which is empty. This is the one-weapon set of the same
  size (110%).
After --apply: `stat_generator --write --force`, `horde_split kin`. To re-apply after a --remove, unpack
WTW_orcskeletons_backup_2026-12-13.zip (beside UnitLibrary) into the library first.
"""
import re
import shutil
import sys
from array import array
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
from tanarukk_orcs import install as I  # noqa: E402

U = "orc_skeletons"
START = "Undead Skeleton Warriors"                                            # attributes, voice and the rest come from here
DEAD = ["undead", "ironbound", "marshknights", "drowned", "cairndead", "deadelves"]
DIR = "unit_models/_Units/orc_skeletons_wtw"
MESH = "unit_models/_Units/warcraft/troll/skeletonorc2_grunts_lod0.mesh"
POL = "unit_models/_Units/warcraft/polish/orc_skeletonsnewer_"
SHEETS = {"body": POL + "a_orctrollund", "body_n": POL + "a_orctrollundn_n", "kit": POL + "b_gor_att", "kit_n": POL + "b_gor_att_norm_n"}
TAGS = {U: dict(species="undead", nation="Undead", social="slave", kind="none", level="professional", homeland="rural",
                armour="scaled", helmet="half")}
SHORT = "Risen orcs with axes and spiked shoulder plates"
LONG = ("Dead orcs, up again in the helmets and scaled armour they were buried in, with an axe apiece.\\n\\nOrcs leave their "
        "fallen where they drop, or burn them if there is time. Usually there is no time. When something calls on a "
        "battlefield where orcs fell, the orcs answer as well, and nobody has ever had to teach them what the axe is for. The "
        "dead lords cannot raise them anywhere else: no orc village ever kept a graveyard.")
KEYS = {"type": U, "dictionary": f"{U}      ; orc_skeletons.py 2026-12-13", "soldier": f"{U}, 125, 0, 1",
        "formation": "1.5, 1.5, 3, 3, 5, square", "stat_pri": "2, 1, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1",
        "stat_pri_attr": "ap", "stat_pri_armour": "5, 0, 0, metal", "armour_ug_levels": "0", "armour_ug_models": U,
        "ownership": ", ".join(DEAD) + ", slave"}


def ruled(units):
    """guesses {type lower: tags} with this unit's set (tag_prefill.py calls it)"""
    return {**units, **{t: dict(g) for t, g in TAGS.items() if t in units}}


def build(root):
    from unittransfer import mesh
    m = mesh.read_mesh(root / MESH, layout=True)
    g = {x.texture_group: x for x in m.groups}
    assert len(g["Helmet13s"].indices) < 12
    g["Helmet13s"].indices = array("H", g["Helmet32"].indices)
    mesh.write_mesh(m, I.DATA / DIR / f"{U}.mesh")


def entry(sprite):
    t = lambda x: f"{DIR}/textures/{x}.texture"
    facs = [*DEAD, "slave", "merc"]
    return dict(name=U, flag="1", lods=[(f"{DIR}/{U}.mesh", d) for d in (121, 900, 2500, 6400)],
                tex=[(f, t("body"), t("body_n"), sprite) for f in facs], att=[(f, t("kit"), t("kit_n"), 0) for f in facs],
                mounts=[I.row("none", "warhammer_scale1.1_mace", ["warhammer_scale1.1_mace_primary", I.SHIELD])],
                torch=["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"])


def mdb(s, new):
    I.MODELS = {U: None}
    return I.edit_mdb(s, new)


def undo(F):
    F[I.EDU] = "".join(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) != U)
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{{U}(_descr|_descr_short)?\}}", l))
    if f" {U} " in F[I.MDB]:
        F[I.MDB] = mdb(F[I.MDB], [])


def add(F):
    import modeldb
    b = next(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) == START).replace("\r\n", "\n").rstrip("\n") + "\n\n"
    for k, v in KEYS.items():
        b = I.put(b, k, v)
    F[I.EDU] = F[I.EDU].rstrip("\n") + "\n\n" + b
    F[I.TXT] = F[I.TXT].rstrip("\r\n") + "\r\n" + f"{{{U}}}Orc Skeletons\r\n{{{U}_descr}}{LONG}\r\n{{{U}_descr_short}}{SHORT}\r\n"
    like = next(e for e in modeldb.parse(F[I.MDB])[2] if e["name"].lower() == "ud_vampire_skeleton")
    F[I.MDB] = mdb(F[I.MDB], [entry(next(t[3] for t in like["tex"] if t[0] == "merc"))])
    return b


def cards(on):
    """small cards: the source's until unit_cards/build_cards.py renders ours; large: our own render
    (the source's is nearly black)"""
    ui, src = I.DATA / "ui", I.WTW / "ui"
    for f in [*DEAD, "merc"]:
        small, big = ui / "units" / f.replace("merc", "mercs") / f"#{U}.tga", ui / "unit_info" / f / f"{U}_info.tga"
        if not on:
            small.unlink(missing_ok=True), big.unlink(missing_ok=True)
            continue
        for p in (small, big):
            p.parent.mkdir(parents=True, exist_ok=True)
        if not small.exists():
            shutil.copy2(src / "units" / "scourge" / f"#{U}.tga", small)
        if not big.exists():
            shutil.copy2(TOOLS / "orc_skeletons_info.tga", big)


def battle():
    """playable look battle OSK_Look_01 (Knights of the Marshes): --battle --apply | --battle --remove"""
    from tanarukk_orcs import battle as B
    B.FACTION, B.PREFIX = "marshknights", "OSK"
    B.BATTLES = {"OSK_Look_01": ("Orc Skeletons", "The risen orcs beside other units of the Knights of the Marshes.",
                                 [("Undead Wight Guard", 0)] + [(U, 0)] * 4 + [("Undead Grave Guard Halberdiers", 0), ("Undead Zombies", 0)])}
    B.main()


def main():
    if "--battle" in sys.argv:
        return battle()
    F = I.read_all()
    undo(F)
    if "--remove" in sys.argv:
        I.save(F), cards(False), shutil.rmtree(I.DATA / DIR, ignore_errors=True)
        return print("removed")
    print(add(F))
    if "--apply" not in sys.argv:
        return print("dry run, nothing written")
    T = I.DATA / DIR / "textures"
    T.mkdir(parents=True, exist_ok=True)
    if (I.WTW / MESH).exists():                      # gone from the library after the install: ours stay as they are
        build(I.WTW)
        for d, s in SHEETS.items():
            shutil.copy2(I.WTW / f"{s}.texture", T / f"{d}.texture")
    for p in [I.DATA / DIR / f"{U}.mesh", *(T / f"{d}.texture" for d in SHEETS)]:
        assert p.exists(), p
    I.save(F), cards(True)
    print("applied")


if __name__ == "__main__":
    main()
