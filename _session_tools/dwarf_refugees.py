"""Dwarven Refugees: five Warcraft dwarves (UnitLibrary/WTW) as Commonwealth refugee companies (user 2026-12-13: "Dwarven guys
follow the refugee logic, with wildhammer storm hammers being dropped").

    <toolkit>/runtime/python.exe dwarf_refugees.py [--dry] | --apply | --remove | --battle --apply

The refugee logic (tw_build/batch2_recruit.py, eneidain_refugees.py): a line in every castle of the Commonwealth (the Keep and
castle_barracks), shut until a realm of their people has bordered it (event_counter REFUGEE_DWARF, script/ss63/refugees.nut).
castle_keep.py wipes the Keep's lines: run --apply again after it. Then: `stat_generator --write --force`, gen_army_sort,
gen_recruit_filter, gen_research_data.
--apply also merges two Warcraft skeletons (rider and ram) on top of barrow_batch.py's five; undo this tool before that one.
To re-apply after a --remove, unpack WTW_dwarf_refugees_backup_2026-12-13.zip (beside UnitLibrary) into the library first.
"""
import re
import shutil
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
from tanarukk_orcs import install as I  # noqa: E402

OWNER, FACS = "commonwealth", ("commonwealth", "slave", "merc")
DIR, DMOUNT = "unit_models/_Units/dwarf_refugees_wtw", I.DATA / "descr_mount.txt"
WA, AX, RI, GU, HA = ("dwf_ref_warriors", "dwf_ref_axemen", "dwf_ref_ram_riders", "dwf_ref_ram_guard", "dwf_ref_ram_hammerers")
RAM, RAM_TYPE, GATE = "dwf_ref_ram", "dwarven goat ram", "REFUGEE_DWARF"
MODEL = {WA: "dwarven_soldiers", AX: "dwarven_axemen", RI: "mounted_dwarven_soldiers", GU: "stormpike_chargers",
         HA: "stonefist_bashers", RAM: "halframs"}                              # the library's model entries
SHEETS = {"dwarf": (WA, "main"), "dwarf_kit": (WA, "attach"), "noble": (GU, "main"), "noble_kit": (GU, "attach"), "ram": (RAM, "main")}
SKELETONS = ["Warhammer_orc_boar_axe_0.8", "Warhammer_wolf_mount_1.1"]

_D = dict(species="dwarves", nation="Dwarves", homeland="mountains", social="soldier", kind="professional", level="professional",
          armour="halfplate", helmet="half")
TAGS = {WA: dict(_D), AX: dict(_D), RI: dict(_D), GU: dict(_D, level="veteran", armour="plate"),
        HA: dict(_D, social="noble", kind="oldguard", level="elite", armour="advplate", helmet="full")}
TIERS = {WA: "prof", AX: "prof", RI: "prof", GU: "elite", HA: "royal"}          # the user's marks on the library units
FLED = ("\\n\\nDwarves who lost their halls and came down to the Commonwealth with what they could carry. It gave them a roof, and "
        "they pay for it the way dwarves pay for things, in full. A few companies at a time, they serve in any castle of the "
        "Commonwealth once it has bordered a dwarven realm.")
FOOT, RIDE = "sea_faring, hide_forest, hardy, can_withdraw", "sea_faring, hardy, can_withdraw"
MELEE = "melee, melee_blade"
# hit points, mount bonus and charge distance of our other dwarven goat riders
_C = {"mount": RAM_TYPE, "stat_health": "1, 8", "mount_effect": "horse +1, elephant +3, camel +3", "stat_charge_dist": "25", "attributes": RIDE, "stat_sec": "0, 0, no, 0, 0, no, melee_simple, blunt, none, 25, 1", "stat_sec_attr": "no",
      "formation": "2, 3.4, 3, 4.4, 3, square", "stat_ground": "0, 2, -2, 1"}
UNITS = {       # type: (start block, noun, short, long, EDU values)
    WA: ("doomforge_overseers", "Warriors", "Refugee dwarves with axe and round shield",
         "Dwarven soldiers in mail and steel shoulder plates, with axes and round shields. They still carry the hammer badge of "
         "the hall they lost.",
         {"soldier": f"{WA}, 41, 0, 1.5", "attributes": FOOT, "stat_pri": f"8, 2, no, 0, 0, {MELEE}, slashing, axe, 25, 1",
          "stat_pri_attr": "no", "stat_pri_armour": "7, 5, 6, metal"}),
    AX: ("doomforge_overseers", "Axemen", "Refugee dwarves with two-handed axes",
         "Dwarven soldiers who leave the shield behind for a long two-handed axe. Armour does little against it.",
         {"soldier": f"{AX}, 41, 0, 1.5", "attributes": FOOT, "stat_pri": f"12, 3, no, 0, 0, {MELEE}, slashing, axe, 25, 1",
          "stat_pri_attr": "ap", "stat_pri_armour": "7, 5, 0, metal"}),
    RI: ("ene_ref_lancers", "Ram Riders", "Refugee dwarves with axe and shield on war rams",
         "Dwarven soldiers with axes and shields, on the great armoured rams of the high pastures. The herds came with them.",
         {**_C, "soldier": f"{RI}, 25, 0, 1.6", "stat_pri": f"9, 5, no, 0, 0, {MELEE}, slashing, axe, 25, 1", "stat_pri_attr": "no",
          "stat_pri_armour": "7, 5, 4, metal"}),
    GU: ("ene_ref_lancers", "Ram Guard", "Refugee dwarf veterans in plate on war rams",
         "Veteran dwarves in blue-grey plate, with heavy axes and red shields, on armoured rams. They were a king's riders, and "
         "they have outlived the king.",
         {**_C, "soldier": f"{GU}, 25, 0, 1.8", "stat_pri": f"11, 6, no, 0, 0, {MELEE}, slashing, axe, 25, 1", "stat_pri_attr": "no",
          "stat_pri_armour": "9, 6, 4, metal"}),
    HA: ("ene_ref_lancers", "Ram Hammerers", "Refugee dwarf lords in golden plate with war hammers on rams",
         "Lords of the lost halls, in spiked golden plate, with war hammers, on armoured rams. Each of them would be a prince "
         "somewhere else. Here they ride in one company and take orders from a castellan.",
         {**_C, "soldier": f"{HA}, 25, 0, 2", "stat_pri": f"12, 6, no, 0, 0, {MELEE}, blunt, mace, 25, 1", "stat_pri_attr": "ap",
          "stat_pri_armour": "11, 7, 4, metal", "stat_mental": "16, normal, highly_trained"})}
MOUNT_TEXT = "\r\n" + "".join(f"{k}\t{v}\r\n" for k, v in (               # tabs: the game does not take spaces here
    ("type", RAM_TYPE), ("class", "horse"), ("model", RAM), ("radius", "1.0"), ("x_radius", "0.25"), ("y_offset", "0.5"),
    ("height", "1.25"), ("mass", "10"), ("banner_height", "0"), ("bouyancy_offset", "1.8"), ("water_trail_effect", "horse_water_trail"),
    ("root_node_height", "1.0"), ("rider_offset", "0.0, 0.3, 0.3")))


def ruled(units):
    """guesses {type lower: tags} with these units' set (tag_prefill.py calls it)"""
    return {**units, **{t: dict(g) for t, g in TAGS.items() if t in units}}


def sources():
    """({our mesh: library file}, {our sheet: library file}), as the library's model entries pair them"""
    from unittransfer import modeldb as wdb
    E = {x.name.lower(): x for x in reversed(wdb.parse_text((I.WTW / "unit_models/battle_models.modeldb").read_text(encoding=wdb.ENCODING)).entries)}
    tex = {}
    for ours, (u, part) in SHEETS.items():
        x = next(x for x in getattr(E[MODEL[u]], f"{part}_textures") if x.faction == "khazmodan")
        tex[ours], tex[ours + "_n"] = x.texture, x.normal
    return {u: E[m].lods[0][0] for u, m in MODEL.items()}, tex


def anims(revert=False):
    sys.path.insert(0, str(TOOLS / "me_build"))
    import anim_merge_dac as am
    am.DA, am.BACKUP = str(I.WTW / "animations"), str(I.DATA / "_backup_dwarf_refugees_anim_2026-12-13")
    am._c.clear()
    if not revert:
        return am.apply(SKELETONS)
    if (Path(am.BACKUP) / "state.json").exists():
        am.revert()


def entries(s):
    import modeldb
    E = {e["name"].lower(): e for e in modeldb.parse(s)[2]}
    sprite = lambda n: E[n]["tex"][0][3]
    t = lambda x: (f"{DIR}/textures/{x}.texture", f"{DIR}/textures/{x}_n.texture")
    torch = ["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"]

    def one(n, body, kit, row, far, spr):
        return dict(name=n, flag="1", lods=[(f"{DIR}/{n}.mesh", d) for d in (121, 900, 2500, far)],
                    tex=[(f, *t(body), spr) for f in FACS], att=[(f, *t(kit), 0) for f in FACS] if kit else [],
                    mounts=[row], torch=torch if kit else ["-1"] + ["0"] * 6)
    foot, ride = sprite("dwarven_warriors_ug3"), sprite("me_wargoat_rider")
    return [one(WA, "dwarf", "dwarf_kit", I.row("none", "warhammer_dwarf_mace_fast", [I.MACE, I.SHIELD]), 6400, foot),
            one(AX, "dwarf", "dwarf_kit", I.row("none", "Warhammer_Dwarf_2H_Axe_Fast", [I.MACE]), 6400, foot),
            *(one(n, b, b + "_kit", I.row("horse", SKELETONS[0], [I.MACE, I.SHIELD]), 6400, ride)
              for n, b in ((RI, "dwarf"), (GU, "noble"), (HA, "noble"))),
            one(RAM, "ram", None, I.row("horse", SKELETONS[1], []), 10000, sprite("me_goat_mount"))]


def mdb(s, new):
    I.MODELS = dict.fromkeys([*UNITS, RAM])
    return I.edit_mdb(s, new)


def undo(F):
    F[I.EDU] = "".join(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) not in UNITS)
    F[I.EDB] = "".join(l for l in F[I.EDB].splitlines(True) if not ((m := I.LINE.match(l.rstrip("\r\n"))) and m.group(2) in UNITS))
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{({'|'.join(UNITS)})(_descr|_descr_short)?\}}", l))
    F[DMOUNT] = F[DMOUNT].replace(MOUNT_TEXT, "")
    if f" {RAM} " in F[I.MDB]:
        F[I.MDB] = mdb(F[I.MDB], [])


RATE = {("infantry", "prof"): ("0.325", "0.358", "0.39", "3"), ("cavalry", "prof"): ("0.163", "0.179", "0.195", "3"),
        "elite": ("0.085", "0.094", "0.102", "2"), "royal": ("0.043", "0.047", "0.051", "1")}    # as the other refugees, at the three building levels


def recruit(s, tiers=TIERS, gate=GATE):
    """(EDB text, lines a unit): beside every line of the Eneidain Refugee Swordsmen, with our gate (doomforge_dwarves.py calls
    it for the Duergar refugees)"""
    out, n = [], 0
    for l in s.splitlines(True):
        out.append(l)
        if '"ene_ref_swordsmen"' in l and "REFUGEE_ENEIDAIN" in l:
            at = ("0.085", "0.094", "0.102").index(l.split()[3])                 # the Eneidain are elites
            for u, tier in tiers.items():
                r = RATE.get(tier) or RATE["cavalry" if u == RI else "infantry", tier]
                start = "0" if tier == "royal" else "1"
                out.append(re.sub(r'"ene_ref_swordsmen"  \S+  \S+  \S+ ', f'"{u}"  {start}  {r[at]}  {r[3]} ', l)
                           .replace("REFUGEE_ENEIDAIN", gate))
            n += 1
    assert n, "no refugee lines to stand beside (run tw_build/eneidain_refugees.py --apply first)"
    return "".join(out), n


def add(F):
    B = {I.typ(b): b for b in I.edu_blocks(F[I.EDU])}
    new = []
    for n, (start, noun, short, long, keys) in UNITS.items():
        b = B[start].replace("\r\n", "\n").rstrip("\n") + "\n\n"
        b = re.sub(r"(?m)^officer[ \t][^\n]*\n", "", b)
        b = I.put(I.put(b, "type", n), "dictionary", f"{n}      ; dwarf_refugees.py 2026-12-13")
        for k, v in {"armour_ug_levels": "0", "armour_ug_models": n, **keys, "ownership": f"{OWNER}, slave"}.items():
            b = I.put(b, k, v)
        new.append(b)
        F[I.TXT] = (F[I.TXT].rstrip("\r\n") + f"\r\n{{{n}}}Dwarven Refugee {noun}\r\n{{{n}_descr}}{long}{FLED}\r\n"
                    f"{{{n}_descr_short}}{short}\r\n")
    F[I.EDU] = F[I.EDU].rstrip("\n") + "\n\n" + "".join(new)
    F[I.EDB], n = recruit(F[I.EDB])
    F[DMOUNT] += MOUNT_TEXT
    F[I.MDB] = mdb(F[I.MDB], entries(F[I.MDB]))
    return "".join(new), n


def cards(on):
    """small cards: the source's until unit_cards/build_cards.py renders ours; large pictures: our renders in dwarf_refugees_info/"""
    ui = I.DATA / "ui"
    for n in UNITS:
        for f in (OWNER, "merc"):
            small, big = ui / "units" / f.replace("merc", "mercs") / f"#{n}.tga", ui / "unit_info" / f / f"{n}_info.tga"
            if not on:
                small.unlink(missing_ok=True), big.unlink(missing_ok=True)
                continue
            if not small.exists():
                shutil.copy2(next(p for p in sorted((I.WTW / "ui/units").glob("*/*.tga")) if p.stem.lower() == f"#{MODEL[n]}"), small)
            mine = TOOLS / "dwarf_refugees_info" / f"{n}.tga"
            if mine.exists():
                shutil.copy2(mine, big)


def battle():
    """playable look battle DWRF_Look_01: --battle --apply | --battle --remove"""
    from tanarukk_orcs import battle as B
    B.FACTION, B.PREFIX, B.ENEMY = OWNER, "DWRF", "tanarukk"
    B.BATTLES = {"DWRF_Look_01": ("Commonwealth: Dwarven Refugees", "The five companies of Dwarven Refugees beside the Doomforge dwarves.",
                                  [("Volunteer Infantry BG", 0)] + [(u, 0) for u in UNITS for _ in range(2)]
                                  + [("doomforge_overseers", 0), ("moltenfist_harbingers", 0), ("Dwarven Hammerguard Mix", 0)])}
    B.main()


def main():
    if "--battle" in sys.argv:
        return battle()
    F = I.read_all()
    F[DMOUNT] = I.rd(DMOUNT)
    undo(F)
    if "--remove" in sys.argv:
        I.save(F), cards(False), shutil.rmtree(I.DATA / DIR, ignore_errors=True), anims(revert=True)
        return print("removed")
    block, n = add(F)
    print(block, n, "lines a unit")
    if "--apply" not in sys.argv:
        return print("dry run, nothing written")
    T = I.DATA / DIR / "textures"
    T.mkdir(parents=True, exist_ok=True)
    if (I.WTW / "unit_models/mounts/halframs/half_armoured_ram1.mesh").exists():      # gone from the library after the install: ours stay as they are
        mesh, tex = sources()
        for u, p in mesh.items():
            shutil.copy2(I.WTW / p, I.DATA / DIR / f"{u}.mesh")
        for d, s in tex.items():
            shutil.copy2(I.WTW / s, T / f"{d}.texture")
    for p in [I.DATA / DIR / f"{x}.mesh" for x in MODEL] + [T / f"{c}{x}.texture" for c in SHEETS for x in ("", "_n")]:
        assert p.exists(), p
    anims(), I.save(F), cards(True)
    print("applied")


if __name__ == "__main__":
    main()
