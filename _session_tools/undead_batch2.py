"""Six more Warcraft units for the dead factions (UnitLibrary/WTW, user 2026-12-13):

  skel_archers            plated Skeleton Archers for the Drowned Fleet and the Armoured Dead: "make it the same way you did
                          with other skeletals" - plated_skeletons.py's mesh and two sheets, on foot. They take the place of
                          the Undead Bows (Vampire skeleton archer) of the Armoured Dead.
  drowned_ghouls          Ghouls for the Drowned Fleet, "scourge-color only" (viewer comment)
  risen_elf_swords        "helf_footmen" and
  risen_elf_riders        "deathguards3" (Death Riders): "follow the same rules as orc skeleton, but for elves" - all six dead
                          factions, no recruit line; script/ss63/risen_kin.nut puts them into risings where elves fought
  qt_foot_knights,        "royal undead" of the undead elves; "they have gigantic shields so weigh that in": shield size
  brightwing_vindicators  "huge" of the stat generator (tables/shield.csv, HUGE_SHIELDS in facts.py)

    <toolkit>/runtime/python.exe undead_batch2.py [--dry] | --apply | --remove | --battle --apply

Runs after plated_skeletons.py (remove this one first). After --apply: `stat_generator --write --force`, `horde_split kin`,
gen_army_sort, gen_battle_rosters. To re-apply after a --remove, unpack WTW_undead2_backup_2026-12-13.zip (beside
UnitLibrary) into the library first.
"""
import re
import shutil
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
from tanarukk_orcs import install as I  # noqa: E402

DEAD = ["undead", "ironbound", "marshknights", "drowned", "cairndead", "deadelves"]
DIR = "unit_models/_Units/undead2_wtw"
PLATED = "unit_models/_Units/skeletons_wtw"
W = "unit_models/_Units/warcraft"
SA, GH, ES, ER, FK, BV = "skel_archers", "drowned_ghouls", "risen_elf_swords", "risen_elf_riders", "qt_foot_knights", "brightwing_vindicators"
HORSE, HORSE_MODEL = "undead barded charger", "risen_elf_horse"
DMOUNT = I.DATA / "descr_mount.txt"
OWN = {SA: ["ironbound", "drowned"], GH: ["drowned"], ES: DEAD, ER: DEAD, FK: ["deadelves"], BV: ["deadelves"]}
MESH = {GH: f"{W}/undead/ghoul1n_lod0.mesh", ES: f"{W}/elf/silvermoon_footman_lod0.mesh",
        ER: f"{W}/human/DEATHGUARDF2_lod0.mesh", FK: f"{W}/elf/foot_knights_lod0.mesh",
        BV: f"{W}/elf/brightwing_vindicators_lod0.mesh", HORSE_MODEL: "unit_models/mounts/skeleton_horse/undeadhorse1_lod0.mesh"}
SHEETS = {        # our sheet: (library model, body or attachment, faction row)
    "ghoul": ("ghoulss", "main", "scourge"), "rider": ("deathguards3", "main", "hungary"),
    "horse": ("undead1horse", "main", "hungary"), "knight": ("foot_knights", "main", "hungary"),
    "knight_kit": ("foot_knights", "attach", "hungary"), "elf": ("brightwing_vindicators", "main", "slave"),
    "elf_kit": ("brightwing_vindicators", "attach", "slave")}
BOWS, REST = "ironbound, marshknights, cairndead, deadelves", "marshknights, cairndead, deadelves"   # owners of the Undead Bows
BOW = "Vampire skeleton archer"

_D = dict(species="undead", homeland="rural", nation="Undead")
_E = dict(species="undead", homeland="forest", nation="Undead Elves", armour="advplate", helmet="advanced", level="professional")
TAGS = {SA: dict(_D, social="slave", kind="militia", level="recruit", armour="plate", helmet="full"),
        GH: dict(_D, social="slave", kind="militia", level="veteran", armour="none", helmet="none"),
        ES: dict(_E, social="slave", kind="none"), ER: dict(_E, social="slave", kind="none"),
        FK: dict(_E, social="noble", kind="professional"), BV: dict(_E, social="noble", kind="professional")}
ROYAL = {FK, BV}
RISEN = ("\\n\\nElves do not expect to come back. These did, in the armour they died in, and nobody asked them. They can only be "
         "raised from a field where elves fell, and they fight for whoever raised them, with the skill they had and none of "
         "the will.")
HOUSE = ("\\n\\nThe undead elves keep a court as the living ones do, and it has its guards. Their shields cover them from the "
         "eyes to the knee. ")
PLATE = {"stat_pri_armour": "13, 3, 6, metal", "armour_ug_levels": "0"}
HUGE = {"stat_pri_armour": "13, 4, 9, metal", "armour_ug_levels": "0", "formation": "1.4, 1.4, 1.4, 1.4, 4, square",
        "stat_health": "1, 2"}
UNITS = {       # type: (start block, shown name, short, long, EDU values)
    SA: (BOW, "Skeleton Archers", "Skeletons in full plate with bows",
         "Skeletons in plate and closed helmets, with long bows.\\n\\nMost of the risen dead come out of the ground with nothing "
         "but a rusted blade. These were buried in their harness, or went down with it, and they have worn it ever since. An "
         "enemy who reaches them expects easy work and finds armour.",
         {"soldier": f"{SA}, 125, 0, 0.8", "stat_pri_armour": "7, 0, 0, metal", "armour_ug_levels": "0"}),
    GH: ("Undead Crypt Ghouls", "Ghouls", "Fast, clawed corpse-eaters",
         "Ghouls fight with their claws and teeth and wear what is left of their clothes.\\n\\nThe Drowned Fleet does not raise "
         "them. They come down to the beach by themselves when the ships land, because where the ships land there will be bodies. "
         "They are quick and they frighten people, but they have nothing to stop a blade with.",
         {"soldier": f"{GH}, 125, 0, 0.9", "stat_pri_armour": "0, 2, 0, flesh", "armour_ug_levels": "0"}),
    ES: ("bt_bleakswords", "Risen Elven Swordsmen", "Fallen elves in their own plate, with sword and shield",
         "Elven swordsmen in full harness, raised where they fell." + RISEN,
         {**PLATE, "soldier": f"{ES}, 125, 0, 1.1", "formation": "1.3, 1.3, 1.3, 1.3, 5, square"}),
    ER: ("hs_deadelf_riders", "Death Riders", "Fallen elven lancers on dead, armoured horses",
         "Elven lancers on horses as dead as they are." + RISEN,
         {"soldier": f"{ER}, 81, 0, 1.4", "class": "heavy", "mount": HORSE, "stat_pri_armour": "13, 3, 4, metal",
          "armour_ug_levels": "0", "stat_sec": "4, 2, no, 0, 0, melee, melee_blade, piercing, sword, 25, 1"}),
    FK: ("bt_druchii_nobles", "Deathless Knights", "Royal guard of the undead elves, with great shields",
         "Knights of the undead elven court, in the finest plate there is, with sword and great shield." + HOUSE +
         "They swore to hold their ground until relieved, and no relief has come.", HUGE),
    BV: ("bt_druchii_nobles", "Brightwing Vindicators", "Royal champions of the undead elves, with great shields",
         "Champions of the undead elven court in gilded plate, with curved blades and wing-shaped great shields." + HOUSE +
         "The gold is polished before every battle, by hands that have no skin left to blister.", HUGE)}
MOUNT_ENTRY = [("type", HORSE), ("class", "horse"), ("model", HORSE_MODEL), ("radius", "1.5"), ("x_radius", "0.5"),
               ("y_offset", "0.7"), ("height", "2.5"), ("mass", "5"), ("banner_height", "0"), ("bouyancy_offset", "1.8"),
               ("water_trail_effect", "horse_water_trail"), ("root_node_height", "1.0"), ("rider_offset", "0.0, 0.38, 0.70")]
MOUNT_TEXT = "\r\n" + "".join(f"{k}\t{v}\r\n" for k, v in MOUNT_ENTRY)         # tabs: the game does not take spaces here


def ruled(units):
    """guesses {type lower: tags} with these units' set (tag_prefill.py calls it)"""
    return {**units, **{t: dict(g) for t, g in TAGS.items() if t in units}}


# ---- looks (user 2026-12-13, after the first install) -------------------------------------------------------------------
def capeless(p):
    """the Death Riders' capes stand out like boards: every cape group shrinks to one empty triangle (groups must stay)"""
    from array import array
    from unittransfer import mesh
    m = mesh.read_mesh(p, layout=True)
    capes = [g for g in m.groups if g.name == "cloaking"]
    assert len(capes) == 8
    for g in capes:
        g.indices = array("H", [g.indices[0]] * 3)
    mesh.write_mesh(m, p)


def matte(src, dst):
    """the Foot Knights' "overly reflective" armour: their sheets have no shine map, the glare is painted. Bright paint is
    pressed down to grey steel (nothing above ~160 of 255); that also greys the sheets' white background, which bled over
    the edges at a distance"""
    import numpy as np
    from PIL import Image
    import texio
    im, head = texio.load(src)
    a = np.asarray(im).astype(np.float32)
    lum = a[..., :3] @ np.array([.3, .59, .11], np.float32)
    new = np.where(lum > 90, 90 + 80 * (1 - np.exp(-(lum - 90) / 80)), lum)
    a[..., :3] *= (new / np.maximum(lum, 1))[..., None]
    texio.save(dst, Image.fromarray(a.clip(0, 255).round().astype("u1"), "RGBA"), head)


def looks(root, T):
    """both changes, from the library's own files"""
    tex = textures()
    capeless(I.DATA / DIR / f"{ER}.mesh")
    for k in ("knight", "knight_kit"):
        matte(root / tex[k], T / f"{k}.texture")


# ---- registration ----------------------------------------------------------------------------------------------------
def entries(sprite):
    t = lambda x: (f"{DIR}/textures/{x}.texture", f"{DIR}/textures/{x}_n.texture")
    torch = ["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"]
    MACE11 = I.row("none", "warhammer_scale1.1_mace", ["warhammer_scale1.1_mace_primary", I.SHIELD])

    def man(n, body, kit, row, mesh=None):
        f = [*OWN[n], "slave", "merc"]
        return dict(name=n, flag="1", lods=[(mesh or f"{DIR}/{n}.mesh", d) for d in (121, 900, 2500, 6400)],
                    tex=[(x, *body(x), sprite[n]) for x in f], att=[(x, *kit(x), 0) for x in f], mounts=[row], torch=torch)

    def one(n, body, kit, row):
        return man(n, lambda f: t(body), lambda f: t(kit), row)

    def plated(f):
        c = "sea" if f == "drowned" else "steel"
        return f"{PLATED}/textures/{c}.texture", f"{PLATED}/textures/{c}_n.texture"

    return [man(SA, plated, plated, I.row("none", "MTW2_Fast_Bowman", ["MTW2_Bowman_Primary", I.SHIELD], "MTW2_Fast_Swordsman",
                                          [I.SWORD, I.SHIELD]), f"{PLATED}/skel_horse_archers.mesh"),
            one(GH, "ghoul", "ghoul", I.row("none", "mtw2_ghol_fast_dualwield", [I.MACE, I.SHIELD])),
            one(ES, "elf", "elf_kit", MACE11), one(FK, "knight", "knight_kit", MACE11), one(BV, "elf", "elf_kit", MACE11),
            one(ER, "rider", "rider", I.row("horse", "MTW2_HR_Spear", ["MTW2_HR_spear_Primary", I.SHIELD], "MTW2_HR_Sword",
                                            [I.SWORD, I.SHIELD])),
            dict(name=HORSE_MODEL, flag="1.12", lods=[(f"{DIR}/{HORSE_MODEL}.mesh", 10000)],
                 tex=[(f, *t("horse"), sprite[HORSE_MODEL]) for f in [*DEAD, "slave", "merc"]], att=[],
                 mounts=[I.row("horse", "fs_heavy_horse", [])], torch=["-1", "0", "0", "0", "0", "0", "0"])]


def sprites(s):
    """far-away sprites borrowed from the units the game has"""
    import modeldb
    E = {e["name"].lower(): e for e in modeldb.parse(s)[2]}
    take = {SA: "vampire_skeleton_archer", GH: "ghoul", ES: "bt_fabius_de_warrior_ug0", ER: "hs_deadelf_riders", FK: "bt_de_master",
            BV: "bt_de_master", HORSE_MODEL: "skel_war_horse"}
    return {n: next((t[3] for t in E[m]["tex"] if t[0] == "merc"), E[m]["tex"][0][3]) for n, m in take.items()}


def mdb(s, new):
    I.MODELS = dict.fromkeys([*UNITS, HORSE_MODEL])
    return I.edit_mdb(s, new)


def undo(F):
    B = [b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) not in UNITS]
    F[I.EDU] = "".join(re.sub(rf"(?m)^(ownership[ \t]+){REST}", rf"\g<1>{BOWS}", b) if I.typ(b) == BOW else b for b in B)
    out = []
    for l in F[I.EDB].splitlines(True):
        m = I.LINE.match(l.rstrip("\r\n"))
        if m and m.group(2) in UNITS:
            continue
        out.append(l.replace("{ " + REST + ", }", "{ " + BOWS + ", }") if m and m.group(2) == BOW else l)
    F[I.EDB] = "".join(out)
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{({'|'.join(UNITS)})(_descr|_descr_short)?\}}", l))
    F[DMOUNT] = F[DMOUNT].replace(MOUNT_TEXT, "")
    if f" {SA} " in F[I.MDB]:
        F[I.MDB] = mdb(F[I.MDB], [])


def recruit(s):
    """(EDB text, {unit: lines}): the archers beside the Undead Bows, the ghouls beside the Crypt Ghouls; the royal pair only
    where the Druchii Nobles are at their best (the top barracks), one company a town"""
    n, out = dict.fromkeys(UNITS, 0), []
    for l in s.splitlines(True):
        m = I.LINE.match(l.rstrip("\r\n"))
        new = []
        if m and float(m.group(4)) >= I.MIN_RATE:
            if m.group(2) == BOW and BOWS in m.group(5):
                l = l.replace("{ " + BOWS + ", }", "{ " + REST + ", }")
                new = [(SA, m.group(3), "{ ironbound, drowned, }")]
            elif m.group(2) == "Undead Crypt Ghouls":
                new = [(GH, m.group(3), "{ drowned, }")]
            elif m.group(2) == "bt_druchii_nobles" and float(m.group(4)) > 0.14:
                new = [(u, "  1   0.1   1  2  requires factions ", m.group(5)) for u in (FK, BV)]
        out.append(l)
        for u, nums, who in new:
            out.append(f'{m.group(1)}"{u}"{nums}{who}{m.group(6)}{l[len(l.rstrip()):]}')
            n[u] += 1
    return "".join(out), n


def add(F):
    B = I.edu_blocks(F[I.EDU])
    new = []
    for n, (start, shown, short, long, keys) in UNITS.items():
        b = next(b for b in B if I.typ(b) == start).replace("\r\n", "\n").rstrip("\n") + "\n\n"
        b = re.sub(r"(?m)^officer[ \t][^\n]*\n", "", b).replace("mercenary_unit, ", "")
        b = I.put(I.put(b, "type", n), "dictionary", f"{n}      ; undead_batch2.py 2026-12-13")
        soldier = re.sub(r"^[^,]+", n, I.get(b, "soldier"))
        for k, v in {"soldier": soldier, **keys, "armour_ug_models": n, "ownership": ", ".join(OWN[n]) + ", slave"}.items():
            b = I.put(b, k, v)
        new.append(b)
        F[I.TXT] = F[I.TXT].rstrip("\r\n") + "\r\n" + f"{{{n}}}{shown}\r\n{{{n}_descr}}{long}\r\n{{{n}_descr_short}}{short}\r\n"
    for i, b in enumerate(B):
        if I.typ(b) == BOW:
            B[i], k = re.subn(rf"(?m)^(ownership[ \t]+){BOWS}", rf"\g<1>{REST}", b)
            assert k == 1
    F[I.EDU] = "".join(B).rstrip("\n") + "\n\n" + "".join(new)
    F[I.EDB], n = recruit(F[I.EDB])
    F[DMOUNT] += MOUNT_TEXT
    F[I.MDB] = mdb(F[I.MDB], entries(sprites(F[I.MDB])))
    return "".join(new), n


CARD = {SA: "skeleton_archers", GH: "ghoul", ES: "helf_footmen", ER: "death_riders", FK: "foot_knights", BV: "brightwing_vindicators"}


def cards(on):
    """small cards: the source's until unit_cards/build_cards.py renders ours; large pictures: our renders in
    undead_batch2_info/ (one for each colour of the archers)"""
    ui = I.DATA / "ui"
    for n, own in OWN.items():
        for f in [*own, "merc"]:
            small, big = ui / "units" / f.replace("merc", "mercs") / f"#{n}.tga", ui / "unit_info" / f / f"{n}_info.tga"
            if not on:
                small.unlink(missing_ok=True), big.unlink(missing_ok=True)
                continue
            small.parent.mkdir(parents=True, exist_ok=True), big.parent.mkdir(parents=True, exist_ok=True)
            if not small.exists():
                shutil.copy2(next((I.WTW / "ui/units").glob(f"*/#{CARD[n]}.tga")), small)
            mine = TOOLS / "undead_batch2_info" / f"{n}{'_sea' if n == SA and f == 'drowned' else ''}.tga"
            if mine.exists():
                shutil.copy2(mine, big)


def battle():
    """playable look battles UD2E_Look_01 (undead elves) and UD2S_Look_01 (Drowned Fleet): --battle --apply | --remove"""
    from tanarukk_orcs import battle as B
    for B.FACTION, B.PREFIX, title, about, units in (
            ("deadelves", "UD2E", "Undead elves: the new royal and risen units", "Foot Knights, Vindicators and risen elves.",
             ["bt_druchii_nobles", FK, FK, BV, BV, ES, ES, ER, ER, "bt_bleakswords"]),
            ("drowned", "UD2S", "Drowned Fleet: archers and ghouls", "The plated archers and the ghouls beside older units.",
             ["Undead Wight Guard", SA, SA, GH, GH, "skel_soldiers", "Wreck Men o Bones"])):
        B.BATTLES = {f"{B.PREFIX}_Look_01": (title, about, [(u, 0) for u in units])}
        B.main()


def textures():
    """{our name: library file}, as the library's own model entries pair them"""
    from unittransfer import modeldb as wdb
    E = {x.name.lower(): x for x in reversed(wdb.parse_text((I.WTW / "unit_models/battle_models.modeldb").read_text(encoding=wdb.ENCODING)).entries)}
    out = {}
    for ours, (model, part, fac) in SHEETS.items():
        x = next(x for x in getattr(E[model], f"{part}_textures") if x.faction == fac)
        out[ours], out[ours + "_n"] = x.texture, x.normal
    return out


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
    print(block, n)
    if "--apply" not in sys.argv:
        return print("dry run, nothing written")
    T = I.DATA / DIR / "textures"
    T.mkdir(parents=True, exist_ok=True)
    if (I.WTW / MESH[FK]).exists():                  # gone from the library after the install: ours stay as they are
        for u, p in MESH.items():
            shutil.copy2(I.WTW / p, I.DATA / DIR / f"{u}.mesh")
        for d, s in textures().items():
            shutil.copy2(I.WTW / s, T / f"{d}.texture")
        looks(I.WTW, T)
    for p in [I.DATA / DIR / f"{x}.mesh" for x in MESH] + [T / f"{c}{n_}.texture" for c in SHEETS for n_ in ("", "_n")]:
        assert p.exists(), p
    I.save(F), cards(True)
    print("applied")


if __name__ == "__main__":
    main()
