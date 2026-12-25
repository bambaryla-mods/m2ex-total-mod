"""Eleven Warcraft units for the Barrow Dead (UnitLibrary/WTW, user 2026-12-13: "Iron Dwarf Stoneguards, Golems,
SteelShapers, Frostborns, dwarven militia (darkiron), icebound bonewraiths, undead trolls and molten giants go to the draugr
undead. I'd like you to hue shift the molten giant to blueish so it fits"), and the move of the five Nurgle-bodied elites
(the Cairn Lords, now the Drowned Lords) to the Drowned Fleet: "the currently draugr-related nurgle undeads go to sunken
fleet instead as elites".

    <toolkit>/runtime/python.exe barrow_batch.py [--dry] | --apply | --remove | --sea | --battle --apply

--sea does the move; it can be run again and has no undo (names and recruit lines live in horde_split/newunits.py).
--apply also merges the five Warcraft skeletons of these units into data/animations (--remove takes them out again; if
anything else was merged after them, undo that first: dwarf_refugees.py was). The game then rebuilds aninterp.cache on its next start, which
makes that start slow. After --apply: `stat_generator --write --force`, `horde_split kin`, gen_army_sort,
gen_battle_rosters. To re-apply after a --remove, unpack WTW_barrow_backup_2026-12-13.zip (beside UnitLibrary) first.
"""
import re
import shutil
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
from tanarukk_orcs import install as I  # noqa: E402

OWNER, FACS = "cairndead", ("cairndead", "slave", "merc")
DIR = "unit_models/_Units/barrow_wtw"
W = "unit_models/_Units/warcraft"
BM, FS, FX, FR = "barrow_dwarf_militia", "frostborn_scouts", "frostborn_crossbows", "frostborn_bear_riders"
ST, SH, IG, DG = "iron_stoneguards", "iron_steelshapers", "iron_golems", "dark_iron_golems"
IW, UT, FG = "icebound_wraiths", "barrow_trolls", "frost_giants"
BEAR, GIANT, RIDER = "frostborn_bear", "frost_giant", "frost_giant_rider"          # two mounts, the giant's unseen rider
DMOUNT = I.DATA / "descr_mount.txt"
MESH = {BM: f"{W}/dwarf/dwarf_militia_lod0.mesh", FS: f"{W}/dwarf/frostborn_soldier_lod0.mesh",
        FX: f"{W}/dwarf/frostborn_arbalest_lod0.mesh", FR: f"{W}/dwarf/frostborn_rider_lod0.mesh",
        ST: f"{W}/darkiron/animated_stoneguard_lod0.mesh", SH: f"{W}/slave/iron_dwarf_steelshapers_lod0.mesh",
        IG: f"{W}/darkiron/dark_iron_golem_lod0.mesh", IW: f"{W}/undead/frozen_skeleto_lod0.mesh",
        UT: f"{W}/troll/undeadtrolls2_lod0.mesh", BEAR: f"{W}/troll/warcraft_bear_lod0.mesh",
        GIANT: "unit_models/mounts/elephant/molten_giant_lod0.mesh",
        RIDER: "unit_models/_Units/warhammer/None/invisrider_lod0.mesh"}
SHEETS = {        # our sheet: (library model, body or attachment, faction row)
    "militia": ("dwarven_militia", "main", "darkiron"), "militia_kit": ("dwarven_militia", "attach", "darkiron"),
    "frostborn": ("frostborn_scouts", "main", "khazmodan"), "bear": ("mount_amanibear", "main", "drakari"),
    "stone": ("iron_dwarf_stoneguards", "main", "darkiron"), "stone_kit": ("iron_dwarf_stoneguards", "attach", "darkiron"),
    "shaper": ("iron_dwarf_steelshapers", "main", "darkiron"), "shaper_kit": ("iron_dwarf_steelshapers", "attach", "darkiron"),
    "golem": ("iron_dwarf_golem", "main", "darkiron"), "dark_golem": ("dark_iron_golem", "main", "darkiron"),
    "wraith": ("skeleton_frozen", "main", "scourge"), "troll": ("undead_trollsnew", "main", "scourge"),
    "giant": ("mount_molten_giant", "main", "darkiron"), "unseen": ("nevers", "main", "khazmodan")}
SKELETONS = ["Warhammer_giant", "Warhammer_Dwarf_Bomb", "Warhammer_Dwarf_2H_Axe_Fast", "Warhammer_Dwarf_Crossbow_Fast",
             "Warhammer_orc_scale1.6_Double_Axe_Slow"]

# ---- tags and texts --------------------------------------------------------------------------------------------------
_D = dict(species="undead", nation="Draugr", homeland="mountains", social="slave", kind="militia")
TAGS = {BM: dict(_D, level="recruit", armour="leather", helmet="none"),
        FS: dict(_D, level="professional", armour="plate", helmet="full"),
        FX: dict(_D, level="professional", armour="halfplate", helmet="half"),
        FR: dict(_D, kind="professional", level="elite", armour="plate", helmet="full"),
        ST: dict(_D, level="elite", armour="plate", helmet="half"),
        SH: dict(_D, level="elite", armour="halfplate", helmet="none"),
        IW: dict(_D, social="noble", kind="professional", level="professional", armour="plate", helmet="full"),
        UT: dict(_D, nation="Big Dudes", level="veteran", armour="none", helmet="none"),
        DG: dict(_D, nation="Big Beast", level="veteran", armour="plate", helmet="full"),
        IG: dict(_D, nation="Big Beast", level="elite", armour="advplate", helmet="full"),
        FG: dict(_D, level="elite", armour="none", helmet="none")}
TIERS = {BM: "militia", FS: "prof", FX: "prof", FR: "prof", ST: "elite", SH: "elite", IW: "royal", IG: "royal", DG: "elite",
         UT: "elite", FG: "royal"}
FROST = ("\\n\\nThe Frostborn were a dwarven clan of the far north who went up onto the ice and stayed there. The cold kept "
         "them, beards and all, until the barrows called them down again. ")
IRON = ("\\n\\nThe old dwarves buried their craft along with their kings. What lay in those halls was never alive and so never "
        "died, and it answers the dead as it once answered the living. ")
FOOT = "sea_faring, can_withdraw, hide_forest, very_hardy, frighten_foot"
UNITS = {       # type: (start block, shown name, short, long, EDU values)
    BM: ("tw_draugr", "Barrow Dwarf Militia", "Risen dwarves with sword and shield",
         "Dwarves with a short sword, a round shield and the clothes they were buried in.\\n\\nThey dug too close to the "
         "barrows and were walled in when the tunnel fell. Their beards are still red. Nobody trained them and nobody needs "
         "to: they do as they are told and they do not stop for wounds.",
         {"stat_pri_armour": "2, 2, 6, flesh", "stat_pri": "4, 0, no, 0, 0, melee, melee_blade, piercing, sword, 25, 1",
          "stat_pri_attr": "no", "attributes": FOOT, "soldier": f"{BM}, 125, 0, 1"}),
    FS: ("tw_draugr_archers", "Frostborn Scouts", "Dead dwarves in frozen plate with javelins and shields",
         "Frostborn dwarves in plate, with heavy javelins and shields." + FROST + "The scouts walk ahead of the barrow hosts, "
         "because snow and ice do not slow them.",
         {"stat_pri_armour": "9, 2, 6, metal", "stat_pri": "6, 1, quality_javelin, 55, 4, thrown, missile_mechanical, piercing, spear, 25, 1",
          "stat_pri_attr": "thrown", "stat_sec": "5, 1, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1",
          "attributes": FOOT, "soldier": f"{FS}, 125, 0, 1.5", "stat_ground": "0, 2, 4, 0"}),
    FX: ("hs_barrow_elite_xbows", "Frostborn Crossbows", "Dead dwarves with crossbows and axes",
         "Frostborn dwarves with steel crossbows, and axes for when the bolts are gone." + FROST + "The strings of their "
         "crossbows froze with them and have not lost their pull.",
         {"stat_pri_armour": "7, 2, 0, metal", "stat_sec": "5, 1, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1",
          "attributes": FOOT + ", crossbow", "soldier": f"{FX}, 125, 0, 1.4", "formation": "1.3, 1.6, 2.6, 3.2, 5, square",
          "stat_ground": "0, 2, 4, 0"}),
    FR: ("skel_horse_archers", "Frostborn Bear Riders", "Dead dwarves with javelins on white bears",
         "Frostborn dwarves in plate, with javelins, shields and swords, riding the great white bears of the ice." + FROST +
         "The bears were frozen beside their riders and rose with them. Horses will not go near them.",
         {"mount": "frostborn bear", "stat_pri_armour": "9, 2, 4, metal", "class": "missile",
          "stat_pri": "6, 1, quality_cav_javelin, 55, 4, thrown, missile_mechanical, piercing, spear, 25, 1", "stat_pri_attr": "thrown",
          "stat_sec": "5, 2, no, 0, 0, melee, melee_blade, slashing, sword, 25, 1", "mount_effect": "horse +4, camel +4",
          "attributes": "sea_faring, can_withdraw, hide_forest, very_hardy, frighten_foot, frighten_mounted",
          "soldier": f"{FR}, 81, 0, 1.6", "formation": "3, 3.4, 3.4, 3.8, 4, square", "stat_ground": "0, 2, 4, 0"}),
    ST: ("tw_draugr", "Iron Dwarf Stoneguards", "Dwarves of living stone with two great hammers",
         "Guards carved from black stone, taller than a man, with a hammer in each hand." + IRON + "The Stoneguards stood at "
         "the doors of the royal tombs. They walk slowly, and they walk through whatever is in the way.",
         {"stat_pri_armour": "9, 3, 0, metal", "stat_pri": "10, 2, no, 0, 0, melee, melee_blade, blunt, mace, 25, 1",
          "stat_pri_attr": "no", "attributes": FOOT + ", frighten_mounted", "move_speed_mod": "0.85",
          "soldier": f"{ST}, 125, 0, 3", "formation": "1.4, 1.4, 2.6, 2.6, 4, square"}),
    SH: ("tw_draugr", "Iron Dwarf Steelshapers", "Rune-lit dwarven smiths with two-handed weapons",
         "Dwarven smiths whose flesh turned to iron, with two-handed hammers and blades of their own making." + IRON + "The "
         "Steelshapers made the rest of them. The blue runes on their arms burn brighter when they work, and killing is work.",
         {"stat_pri_armour": "7, 3, 0, metal", "stat_pri": "12, 2, no, 0, 0, melee, melee_blade, blunt, mace, 25, 1",
          "stat_pri_attr": "ap", "attributes": FOOT, "soldier": f"{SH}, 125, 0, 2",
          "formation": "1.4, 1.4, 2.6, 2.6, 4, square"}),
    IW: ("tw_draugr", "Icebound Bonewraiths", "The barrow kings' own guard, in black ice and plate",
         "Horned skeletons in black plate, with blades and winged shields rimmed with ice.\\n\\nThese were the sworn men of "
         "the barrow kings. They were not killed in battle: when the king died they walked into the barrow after him and the "
         "stone was rolled shut. They have kept his grave since, and they leave it only when he does.",
         {"stat_pri_armour": "9, 4, 6, metal", "stat_pri": "9, 1, no, 0, 0, melee, melee_blade, slashing, sword, 25, 1",
          "stat_pri_attr": "no", "attributes": FOOT + ", frighten_mounted", "soldier": f"{IW}, 125, 0, 1.6",
          "formation": "1.4, 1.4, 2.6, 2.6, 4, square", "stat_mental": "17, disciplined, trained"}),
    UT: ("tw_draugr", "Undead Trolls", "Dead trolls that fight with claws and fists",
         "Trolls, dead and still hungry, with bone claws strapped over their fists.\\n\\nA troll's wounds close by themselves, "
         "and in some of them that does not stop with death. The barrow dead dig them out of the snow and point them at the "
         "living. They wear nothing and feel nothing.",
         {"stat_pri_armour": "0, 3, 0, flesh", "stat_pri": "12, 3, no, 0, 0, melee, melee_blade, slashing, sword, 25, 1",
          "stat_pri_attr": "no", "attributes": FOOT + ", frighten_mounted", "soldier": f"{UT}, 80, 0, 2.2, 0.5, 2",
          "formation": "1.9, 1.9, 2.6, 2.6, 4, horde"}),
    DG: ("bt_crypt_horrors", "Dark Iron Golems", "Walking siege hammers of dark iron",
         "Golems of dark iron, twice the height of a man, that fight with their fists." + IRON + "These were built to carry "
         "ore. Nobody has told them that soldiers are not ore.", {}),
    IG: ("bt_crypt_horrors", "Iron Golems", "The great golems of the dwarf kings",
         "Golems of black iron with blue fire behind their runes, twice the height of a man." + IRON + "Only a king could "
         "order one made, and only a few were. Swords leave scratches on them.", {}),
    FG: ("bt_carnosaur", "Frost Giants", "Giants of rock and blue fire, three times the height of a man",
         "Giants of broken rock, held together by a cold blue fire.\\n\\nThe oldest barrows were not built over graves. They "
         "were built over these, to keep them down. When the dead opened the barrows from inside, the giants stood up with "
         "them. A few are enough to break a line of any depth.",
         {"mount": "frost giant", "accent": "French", "soldier": f"{RIDER}, 4, 1, 16", "stat_health": "4, 12",
          "stat_pri_armour": "0, 0, 0, metal", "stat_sec_armour": "8, 20, flesh", "armour_ug_models": RIDER,
          "attributes": "sea_faring, can_withdraw, very_hardy, frighten_foot, frighten_mounted, power_charge",
          "stat_ground": "0, 2, 4, 0", "formation": "8, 8, 9, 9, 1, horde"})}
for _t, _a, _m in ((DG, "14, 4, 0, metal", "45"), (IG, "16, 4, 0, metal", "45")):
    UNITS[_t][4].update({"soldier": f"{_t}, 12, 0, {_m}, 0.9, 2.8", "stat_pri_armour": _a, "stat_pri_attr": "area, launching",
                         "stat_pri": "18, 14, no, 0, 0, melee, melee_blade, blunt, mace, 25, 1", "formation": "4, 4, 5, 5, 3, square",
                         "attributes": "sea_faring, can_withdraw, very_hardy, frighten_foot, frighten_mounted"})


def _mount(**v):
    return "\r\n" + "".join(f"{k.rstrip('_')}\t{x}\r\n" for k, x in v.items())    # tabs: the game does not take spaces here


BEAR_TEXT = _mount(type="frostborn bear", class_="horse", model=BEAR, radius="1.8", x_radius="0.8", y_offset="0.7", height="2.5",
                   mass="20", banner_height="0", bouyancy_offset="1.8", water_trail_effect="horse_water_trail",
                   root_node_height="1.0", rider_offset="0.0, 0.22, 0.7")
# as in the source mod: the two riders sit under the ground, where nothing hits them; two of them make one giant
GIANT_TEXT = _mount(type="frost giant", class_="elephant", model=GIANT, radius="1.5", x_radius="0.8", y_offset="0.2", height="1.0",
                    mass="45", banner_height="1", bouyancy_offset="3", water_trail_effect="elephant_water_trail",
                    root_node_height="2.84", attack_delay="2", dead_radius="3.5", tusk_z="2.5", tusk_radius="2.0", riders="2",
                    rider_offset="0, -6, 0\r\nrider_offset\t0, -6, 0")


def ruled(units):
    """guesses {type lower: tags} with these units' set (tag_prefill.py calls it)"""
    return {**units, **{t: dict(g) for t, g in TAGS.items() if t in units}}


# ---- looks -----------------------------------------------------------------------------------------------------------
def frost(src, dst):
    """the Molten Giant's fire in blue: red glow -> deep blue, orange -> bright blue, the yellow core -> pale ice; the rock
    keeps its shading with a cold cast"""
    import numpy as np
    from PIL import Image
    import texio
    im, head = texio.load(src)
    a = np.asarray(im).astype(np.float32)
    c = a[..., :3] / 255
    top, low = c.max(-1), c.min(-1)
    d = top - low
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    hue = np.where(top == r, (g - b) / np.maximum(d, 1e-6), np.where(top == g, 2 + (b - r) / np.maximum(d, 1e-6),
                                                                     4 + (r - g) / np.maximum(d, 1e-6))) * 60
    hue = np.where(hue > 300, hue - 360, hue)
    sat = np.where(top > 0, d / np.maximum(top, 1e-6), 0)
    warm = np.clip((85 - np.abs(hue - 15)) / 30, 0, 1)
    new = np.where(warm > 0, np.clip(222 - 1.1 * np.clip(hue, -20, 60), 170, 235), 212)
    s = np.where(warm > 0, sat * (1 - .25 * np.clip(hue / 60, 0, 1)), sat * .6)
    v = top * (1 + .12 * warm * sat)
    h6 = new / 60
    k = np.stack([(n + h6) % 6 for n in (5, 3, 1)], -1)
    out = v[..., None] * (1 - s[..., None] * np.clip(np.minimum(k, 4 - k), 0, 1))
    out *= 1 + (1 - sat[..., None]) * np.array([-.14, -.02, .14], np.float32)
    a[..., :3] = out * 255
    texio.save(dst, Image.fromarray(a.clip(0, 255).round().astype("u1"), "RGBA"), head)


def textures():
    """{our name: library file}, as the library's own model entries pair them"""
    from unittransfer import modeldb as wdb
    E = {x.name.lower(): x for x in reversed(wdb.parse_text((I.WTW / "unit_models/battle_models.modeldb").read_text(encoding=wdb.ENCODING)).entries)}
    out = {}
    for ours, (model, part, fac) in SHEETS.items():
        x = next(x for x in getattr(E[model], f"{part}_textures") if x.faction == fac)
        out[ours], out[ours + "_n"] = x.texture, x.normal
    return out


def anims(revert=False):
    """merge the five skeletons (542 clips, 12 MB) from the library's packed animations, or cut them out again"""
    sys.path.insert(0, str(TOOLS / "me_build"))
    import anim_merge_dac as am
    am.DA, am.BACKUP = str(I.WTW / "animations"), str(I.DATA / "_backup_barrow_anim_2026-12-13")
    am._c.clear()
    if revert:
        if (Path(am.BACKUP) / "state.json").exists():
            am.revert()
        return
    am.apply(SKELETONS)


# ---- registration ----------------------------------------------------------------------------------------------------
def entries(sprite):
    t = lambda x: (f"{DIR}/textures/{x}.texture", f"{DIR}/textures/{x}_n.texture")
    torch = ["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"]
    row, MACE, SWORD, SHIELD = I.row, I.MACE, I.SWORD, I.SHIELD
    AXE2 = "Warhammer_Dwarf_2H_Axe_Fast"

    def one(n, body, kit, rows, far=6400, mesh=None, lods=(121, 900, 2500)):
        return dict(name=n, flag="1", lods=[(f"{DIR}/{mesh or n}.mesh", d) for d in (*lods, far)],
                    tex=[(f, *t(body), sprite[n]) for f in FACS], att=[(f, *t(kit), 0) for f in FACS] if kit else [],
                    mounts=[rows], torch=torch if rows["type"] == "none" or n == FR else ["-1"] + ["0"] * 6)

    golem = row("none", "Warhammer_orc_scale1.6_Double_Axe_Slow", [MACE, SHIELD])
    return [one(BM, "militia", "militia_kit", row("none", "warhammer_dwarf_mace_fast", [MACE, SHIELD])),
            one(FS, "frostborn", "frostborn", row("none", "Warhammer_Dwarf_Bomb", [MACE], AXE2, [MACE])),
            one(FX, "frostborn", "frostborn", row("none", "Warhammer_Dwarf_Crossbow_Fast", ["MTW2_Crossbow_Primary"], AXE2, [MACE])),
            one(FR, "frostborn", "frostborn", row("horse", "MTW2_HR_Javelin", ["MTW2_HR_Javelin_Primary", SHIELD], "MTW2_HR_Sword",
                                                  [SWORD, SHIELD])),
            one(ST, "stone", "stone_kit", row("none", "warhammer_double_axe_slow_scale1.1", [MACE])),
            one(SH, "shaper", "shaper_kit", row("none", AXE2, [MACE])),
            one(IW, "wraith", "wraith", row("none", "MTW2_Swordsman", [SWORD, SHIELD])),
            one(UT, "troll", "troll", row("none", "warhammer_scale1.1_mace", ["warhammer_scale1.1_mace_primary", SHIELD]), 10000),
            one(DG, "dark_golem", "stone_kit", golem, 22500, IG), one(IG, "golem", "stone_kit", golem, 22500),
            one(BEAR, "bear", None, row("horse", "fs_horse_marka", []), 10000, lods=(121, 1225)),
            one(GIANT, "giant", "giant", row("elephant", "Warhammer_giant", []), 90000, lods=()),
            one(RIDER, "unseen", "unseen", row("elephant", "MTW2_Elephant_Crew", ["MTW2_Bowman_Primary"]), 6400, lods=())]


def sprites(s):
    """far-away sprites borrowed from the units the game has"""
    import modeldb
    E = {e["name"].lower(): e for e in modeldb.parse(s)[2]}
    dwarf, draugr, horror = "dwarven_warriors_ug3", "tw_draugr_infantry", "bt_crypt_horror"
    take = {**dict.fromkeys((BM, FS, FX, ST, SH), dwarf), IW: draugr, UT: draugr, DG: horror, IG: horror, FR: "skel_horse_archers",
            BEAR: "skel_war_horse", RIDER: draugr}
    return {GIANT: "", **{n: E[m]["tex"][0][3] for n, m in take.items()}}


def mdb(s, new, names=None):
    I.MODELS = dict.fromkeys(names or [*UNITS, BEAR, GIANT, RIDER])
    return I.edit_mdb(s, new)


def undo(F):
    F[I.EDU] = "".join(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) not in UNITS)
    F[I.EDB] = "".join(l for l in F[I.EDB].splitlines(True)
                       if not ((m := I.LINE.match(l.rstrip("\r\n"))) and m.group(2) in UNITS))
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{({'|'.join(UNITS)})(_descr|_descr_short)?\}}", l))
    F[DMOUNT] = F[DMOUNT].replace(BEAR_TEXT, "").replace(GIANT_TEXT, "")
    if f" {BM} " in F[I.MDB]:
        F[I.MDB] = mdb(F[I.MDB], [])


def recruit(s):
    """(EDB text, {unit: lines}). Militia beside the Undead Skeleton Warriors, the Frostborn on foot beside the Barrow Wardens
    and the bear riders beside the mounted skeletons (at the Wardens' rate); elites, royals and giants in the barracks and at
    the rates of the undead elves' nobles; trolls and dark iron golems beside their crypt horrors"""
    n, out = dict.fromkeys(UNITS, 0), []
    for l in s.splitlines(True):
        m = I.LINE.match(l.rstrip("\r\n"))
        out.append(l)
        if not m or float(m.group(4)) < I.MIN_RATE:
            continue
        src, nums, tail, rate = m.group(2), m.group(3), m.group(6), float(m.group(4))
        num = lambda a, r, b, c: f"  {a}   {r:g}   {b}  {c}  requires factions "
        new = []
        if src == "Undead Skeleton Warriors" and "cairndead" in m.group(5):
            new = [(BM, nums, tail)]
        elif src == "tw_draugr":
            new = [(FS, nums, tail), (FX, nums, tail)]
        elif src == "skel_horse_archers":
            new = [(FR, num(1, rate / 2, 3, 1), tail.replace("evil 20", "evil 35"))]
        elif src == "bt_druchii_nobles":
            new = [(ST, num(1, rate, 2, 1), tail), (SH, num(1, rate, 2, 1), tail)]
            if rate > .14:
                new.append((IW, num(1, .1, 1, 2), tail))
            if rate > .15:
                new += [(IG, num(0, .065, 1, 1), tail), (FG, num(0, .065, 1, 1), tail)]
        elif src == "bt_crypt_horrors":
            new = [(UT, num(1, rate, 2, 1), tail), (DG, num(1, rate, 2, 1), tail)]
        for u, x, end in new:
            out.append(f'{m.group(1)}"{u}"{x}{{ {OWNER}, }}{end}{l[len(l.rstrip()):]}')
            n[u] += 1
    return "".join(out), n


def add(F):
    B = {I.typ(b): b for b in I.edu_blocks(F[I.EDU])}
    new = []
    for n, (start, shown, short, long, keys) in UNITS.items():
        b = B[start].replace("\r\n", "\n").rstrip("\n") + "\n\n"
        b = re.sub(r"(?m)^(officer|crusading_upkeep_modifier|stat_stl|;stat_\w+)[ \t][^\n]*\n", "", b)
        if "accent" in keys and not I.get(b, "accent"):
            b = re.sub(r"(?m)^(voice_type[ \t][^\n]*\n)", r"\1accent           French\n", b)
        b = I.put(I.put(b, "type", n), "dictionary", f"{n}      ; barrow_batch.py 2026-12-13")
        for k, v in {"armour_ug_levels": "0", "armour_ug_models": n, **keys, "ownership": f"{OWNER}, slave"}.items():
            if k in ("move_speed_mod", "mount_effect") and not I.get(b, k):
                b = re.sub(r"(?m)^(attributes[ \t][^\n]*\n)", lambda m: m.group(1) + f"{k:<16} {v}\n", b, count=1)
                continue
            b = I.put(b, k, v)
        new.append(b)
        F[I.TXT] = F[I.TXT].rstrip("\r\n") + "\r\n" + f"{{{n}}}{shown}\r\n{{{n}_descr}}{long}\r\n{{{n}_descr_short}}{short}\r\n"
    F[I.EDU] = F[I.EDU].rstrip("\n") + "\n\n" + "".join(new)
    F[I.EDB], n = recruit(F[I.EDB])
    F[DMOUNT] += BEAR_TEXT + GIANT_TEXT
    F[I.MDB] = mdb(F[I.MDB], entries(sprites(F[I.MDB])))
    return "".join(new), n


CARD = {BM: "dwarven_militia", FS: "frostborn_scouts", FX: "frostborn_soldiers", FR: "mounted_frostborn_soldiers",
        ST: "iron_dwarf_stoneguards", SH: "iron_dwarf_steelshapers", IG: "iron_dwarf_golem", DG: "dark_iron_golem",
        IW: "icebound_wraith", UT: "undead_trolls", FG: "mount_molten_giant"}


def cards(on):
    """small cards: the source's until unit_cards/build_cards.py renders ours; large pictures: our renders in
    barrow_batch_info/"""
    ui = I.DATA / "ui"
    for n in UNITS:
        for f in (OWNER, "merc"):
            small, big = ui / "units" / f.replace("merc", "mercs") / f"#{n}.tga", ui / "unit_info" / f / f"{n}_info.tga"
            if not on:
                small.unlink(missing_ok=True), big.unlink(missing_ok=True)
                continue
            small.parent.mkdir(parents=True, exist_ok=True), big.parent.mkdir(parents=True, exist_ok=True)
            if not small.exists():
                shutil.copy2(next(p for p in sorted((I.WTW / "ui/units").glob("*/*.tga")) if p.stem.lower() == f"#{CARD[n]}"), small)
            mine = TOOLS / "barrow_batch_info" / f"{n}.tga"
            if mine.exists():
                shutil.copy2(mine, big)


# ---- the Cairn Lords go to sea ---------------------------------------------------------------------------------------
def sea():
    """the five Nurgle-bodied elites belong to the Drowned Fleet: ownership, recruit lines, texture rows, names, cards.
    Names and the line rule come from horde_split/newunits.py, so a re-run of horde_split gives the same result"""
    import modeldb
    from horde_split import newunits as NU
    F = I.read_all()
    B = I.edu_blocks(F[I.EDU])
    for i, b in enumerate(B):
        if I.typ(b) in NU.SEA:
            B[i] = re.sub(r"(?m)^(ownership[ \t]+[^\n]*)\bcairndead\b", r"\1drowned", b)
    F[I.EDU] = "".join(B)
    F[I.EDB] = "".join(NU.sea_line(l) if (m := I.LINE.match(l.rstrip("\r\n"))) and m.group(2) in NU.SEA else l
                       for l in F[I.EDB].splitlines(True))
    for t in NU.SEA:
        d = t.replace(" ", "_")
        shown, desc, short = NU.SEA_TEXT[t]
        for k, v in ((d, shown), (d + "_descr", desc), (d + "_descr_short", short)):
            F[I.TXT], n = re.subn(rf"(?m)^\{{{re.escape(k)}\}}[^\r\n]*", lambda m: f"{{{k}}}{v}", F[I.TXT])
            if not n:
                F[I.TXT] = F[I.TXT].rstrip("\r\n") + f"\r\n{{{k}}}{v}\r\n"
    names, new = {"vampire_skeleton_ug4", *(t for t in NU.SEA if t.startswith("hs_"))}, []
    for e in modeldb.parse(F[I.MDB])[2]:
        if e["name"].lower() in names:
            for k in ("tex", "att"):
                e[k] = [("drowned",) + tuple(r[1:]) if r[0] == "cairndead" else r for r in e[k]]
            new.append({k: v for k, v in e.items() if k != "span"})
    assert len(new) == 5
    F[I.MDB] = mdb(F[I.MDB], new, [e["name"] for e in new])
    I.save(F)
    ui = I.DATA / "ui"
    for t in NU.SEA:
        for p in (f"units/%s/#{t.replace(' ', '_')}.tga", f"unit_info/%s/{t.replace(' ', '_')}_info.tga"):
            a, b = ui / (p % "cairndead"), ui / (p % "drowned")
            if a.exists():
                b.parent.mkdir(parents=True, exist_ok=True), shutil.move(a, b)
            print(("card " if b.exists() else "NO CARD ") + str(b.relative_to(ui)))
    print("the Drowned Lords are at sea")


def battle():
    """playable look battles BARR_Look_01 (Barrow Dead) and SEAL_Look_01 (the Drowned Lords): --battle --apply | --remove"""
    from horde_split import newunits as NU
    from tanarukk_orcs import battle as B
    for B.FACTION, B.PREFIX, title, about, units in (
            (OWNER, "BARR", "Barrow Dead: dwarves, golems and giants", "The new Barrow Dead beside the Barrow Wardens.",
             ["Undead Wight Guard", "tw_draugr", BM, BM, FS, FS, FX, FX, FR, FR, ST, ST, SH, SH, IW, IW, UT, DG, IG, FG]),
            ("drowned", "SEAL", "Drowned Fleet: the Drowned Lords", "The five plated elites of the Drowned Fleet.",
             ["Undead Wight Guard", *NU.SEA, "skel_soldiers", "Wreck Men o Bones"])):
        B.BATTLES = {f"{B.PREFIX}_Look_01": (title, about, [(u, 0) for u in units])}
        B.main()


def main():
    if "--battle" in sys.argv:
        return battle()
    if "--sea" in sys.argv:
        return sea()
    F = I.read_all()
    F[DMOUNT] = I.rd(DMOUNT)
    undo(F)
    if "--remove" in sys.argv:
        I.save(F), cards(False), shutil.rmtree(I.DATA / DIR, ignore_errors=True), anims(revert=True)
        return print("removed")
    block, n = add(F)
    print(block, n)
    if "--apply" not in sys.argv:
        return print("dry run, nothing written")
    T = I.DATA / DIR / "textures"
    T.mkdir(parents=True, exist_ok=True)
    if (I.WTW / MESH[GIANT]).exists():               # gone from the library after the install: ours stay as they are
        for u, p in MESH.items():
            shutil.copy2(I.WTW / p, I.DATA / DIR / f"{u}.mesh")
        for d, s in textures().items():
            (frost if d == "giant" else shutil.copy2)(I.WTW / s, T / f"{d}.texture")
    for p in [I.DATA / DIR / f"{x}.mesh" for x in MESH] + [T / f"{c}{n_}.texture" for c in SHEETS for n_ in ("", "_n")]:
        assert p.exists(), p
    anims(), I.save(F), cards(True)
    print("applied")


if __name__ == "__main__":
    main()
