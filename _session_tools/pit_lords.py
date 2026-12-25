"""Pit Lords (Warcraft, UnitLibrary/WTW) for the Forest Herds: what Minotaurs are in the woods, they are on the steppe
(user 2026-12-13: "the Minotaur equivalent for centigor armies (steppe beastmen). Fast and furious, impetuous"; "full
plate, noble, elite, no helmet").

    <toolkit>/runtime/python.exe pit_lords.py [--dry] | --apply | --remove | --battle --apply

Steppe = provinces whose tiles are steppe or semi-arid for OPEN or more (map_climates.tga; centigor_pass.py's rule). They get
the hidden resource bm_steppe (EDB + descr_regions, NEW CAMPAIGN needed); the Minotaurs' lair line is closed there and a twin
opens for the Pit Lords. script/ss63/beast_steppe_data.nut makes beast_terrain.nut swap them in scripted garrisons and ambushes.
A rider (upper body) on a four-legged mount (lower body), so both models and the mount entry are needed. The library's rider
skeleton has no counterpart of its name here; general_orc_boar_scale1.4_sword is the same animation set at the same scale.
After --apply: `stat_generator --write --force`, delete map.rwm (it holds the resources; the game rebuilds it). To re-apply after a --remove, unpack
WTW_pitlords_backup_2026-12-13.zip (beside UnitLibrary) into the library first.
"""
import re
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
import beast_terrain as BT  # noqa: E402
from tanarukk_orcs import install as I  # noqa: E402

NAME, TWIN, OWNER = "pit_lords", "Minotaurs", "forest"
MOUNT, MOUNT_MODEL = "pit lord mount", "pit_lord_mount"
RES, OPEN = "bm_steppe", .4
CLIMATES = ((237, 28, 36), (0, 114, 188))                 # steppe, semi-arid
DIR = "unit_models/_Units/pitlord_wtw"
SRC = "unit_models/_Units/warcraft"
FILES = {f"{DIR}/{NAME}.mesh": f"{SRC}/legion/pitlord_rider_lod0.mesh",
         f"{DIR}/{MOUNT_MODEL}.mesh": "unit_models/mounts/elephant/mount_pitlord_mo1.mesh",
         **{f"{DIR}/textures/pit_{p}{n}.texture": f"{SRC}/polish/{s}{n and '_normal_n'}.texture"
            for p, s in (("body", "mount_pit_lord_a_pitbody"), ("glaive", "pit_lords_b_pitwep")) for n in ("", "_n")}}
REGIONS = Path(BT.REGIONS)
DMOUNT = I.DATA / "descr_mount.txt"
NUT = TOOLS.parent / "script" / "ss63" / "beast_steppe_data.nut"
TAGS = dict(species="beastmen", nation="Big Beast", social="noble", kind="oldguard", level="elite",
            homeland="steppes", armour="plate", helmet="none")
KEYS = {"category": "cavalry", "class": "heavy", "banner faction": "main_cavalry",
        "soldier": f"{NAME}, 20, 0, 30\nmount            {MOUNT}",
        "attributes": "sea_faring, can_withdraw, very_hardy, frighten_foot, frighten_mounted, power_charge, is_peasant\n"
                      "move_speed_mod   1.2",
        "formation": "5, 5, 6.4, 6.4, 4, square", "stat_health": "6, 4",
        "stat_pri": "17, 16, no, 0, 0, melee, melee_blade, slashing, axe, 10, 1", "stat_pri_attr": "area, launching",
        "stat_pri_armour": "14, 4, 0, metal", "stat_ground": "0, 0, -4, 1",
        "stat_mental": "9, impetuous, highly_trained", "stat_charge_dist": "45",
        "armour_ug_levels": "0", "armour_ug_models": NAME}
SHOWN = "Pit Lords"
SHORT = "Huge winged beasts in plate with great glaives"
LONG = ("Huge four-legged beasts in dark plate, with stunted wings and glaives as long as a wagon.\\n\\nOut on the open steppe the "
        "beastfolk grow differently than in the woods. Where a forest herd is led into battle by its Minotaurs, the Centigor "
        "bands follow the Pit Lords. They run as fast as the Centigors do, and no herd has ever taught them to wait for an "
        "order. When they see an enemy they charge, and the rest of the band goes in behind them.")
FACS = (OWNER, "slave", "merc")
t_ = lambda x: f"{DIR}/textures/pit_{x}.texture"
MODELS = [
    dict(name=NAME, flag="1", lods=[(f"{DIR}/{NAME}.mesh", d) for d in (121, 900, 2500, 6400)],
         tex=[(f, t_("body"), t_("body_n"), "unit_sprites/merc_beast_centigor_sprite.spr") for f in FACS],
         att=[(f, t_("glaive"), t_("glaive_n"), 0) for f in FACS],
         mounts=[I.row("horse", "general_orc_boar_scale1.4_sword", [I.MACE, I.SHIELD])],
         torch=["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"]),
    dict(name=MOUNT_MODEL, flag="1", lods=[(f"{DIR}/{MOUNT_MODEL}.mesh", 10000)],
         tex=[(f, t_("body"), t_("body_n"), "unit_sprites/merc_beast_mount_centigor_sprite.spr") for f in FACS],
         att=[(f, t_("body"), t_("body_n"), 0) for f in FACS],
         mounts=[I.row("horse", "fs_heavy_horse", [])], torch=["-1", "0", "0", "0", "0", "0", "0"])]
MOUNT_ENTRY = [("type", MOUNT), ("class", "horse"), ("model", MOUNT_MODEL), ("radius", "1.5"), ("x_radius", "0.5"),
               ("y_offset", "0.8"), ("height", "2.5"), ("mass", "30"), ("banner_height", "0"), ("bouyancy_offset", "0"),
               ("water_trail_effect", "horse_water_trail"), ("root_node_height", "1.0"), ("rider_offset", "0.0, 0.16, 1.45")]
MOUNT_TEXT = "\r\n" + "".join(f"{k}\t{v}\r\n" for k, v in MOUNT_ENTRY)         # tabs: the game does not take spaces here
CLOSED, OPENED = f" and not hidden_resource {RES}", f" and hidden_resource {RES}"


def ruled(units):
    """guesses {type lower: tags} with this unit's set (tag_prefill.py calls it)"""
    return {**units, NAME: dict(TAGS)} if NAME in units else dict(units)


def steppe():
    """{province: settlement} of the open country"""
    img = lambda f: np.array(Image.open(Path(BT.BASE) / f).convert("RGB")).astype(int) @ (65536, 256, 1)
    reg = img("map_regions.tga")
    cli = img("map_climates.tga")[1::2, 1::2][:reg.shape[0], :reg.shape[1]]
    dry = np.isin(cli, [c @ np.array((65536, 256, 1)) for c in map(np.array, CLIMATES)])
    out = {}
    for prov, sett, col, _i in BT.region_blocks()[1]:
        m = reg == np.array(col) @ (65536, 256, 1)
        if m.any() and dry[m].mean() >= OPEN:
            out[prov] = sett
    return out


def regions(S):
    """descr_regions.txt with bm_steppe on the resource lines of the provinces in S and on no other"""
    lines, R = BT.region_blocks()
    for prov, _s, _c, i in R:
        v = re.sub(rf",\s*{RES}\b", "", lines[i])
        cr = "\r" if v.endswith("\r") else ""
        lines[i] = v.rstrip("\r") + f", {RES}" + cr if prov in S else v
    return "\n".join(lines)


def nut(S):
    q = lambda xs: "".join(f'    "{x}" : true\n' for x in sorted(xs))
    return (f"// GENERATED by _session_tools/pit_lords.py - do not edit. Open country (steppe, semi-arid): there `to` takes the place\n"
            f'// of `from` in scripted beast garrisons and ambushes (beast_terrain.nut).\nreturn {{\n  from = "{TWIN}", to = "{NAME}"\n'
            f"  prov = {{\n{q(S)}  }}\n  sett = {{\n{q(S.values())}  }}\n}}\n")


def mdb(s, new):
    I.MODELS = {m["name"]: None for m in MODELS}
    return I.edit_mdb(s, new)


def undo(F):
    F[I.EDU] = "".join(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) != NAME)
    edb = "".join(l for l in F[I.EDB].splitlines(True) if f'recruit_pool "{NAME}"' not in l)
    F[I.EDB] = re.sub(rf"(?m)^(hidden_resources[^\r\n]*) {RES}\b", r"\1", edb).replace(CLOSED, "")
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{{NAME}(_descr|_descr_short)?\}}", l))
    F[DMOUNT] = F[DMOUNT].replace(MOUNT_TEXT, "")
    if f" {NAME} " in F[I.MDB]:
        F[I.MDB] = mdb(F[I.MDB], [])


def add(F):
    b = next(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) == TWIN).replace("\r\n", "\n").rstrip("\n") + "\n\n"
    b = I.put(I.put(b, "type", NAME), "dictionary", f"{NAME}      ; pit_lords.py 2026-12-13")
    for k, v in KEYS.items():
        b = I.put(b, k, v)
    F[I.EDU] = F[I.EDU].rstrip("\n") + "\n\n" + b
    out, n = [], 0
    for l in re.sub(r"(?m)^(hidden_resources[^\r\n]*?)([ \t]*)(?=\r?$)", rf"\1 {RES}\2", F[I.EDB], count=1).splitlines(True):
        m = I.LINE.match(l.rstrip("\r\n"))
        if m and m.group(2) == TWIN and OWNER in m.group(5) and float(m.group(4)) >= I.MIN_RATE:
            body = l.rstrip("\r\n")
            out += [body + CLOSED + l[len(body):], body.replace(f'"{TWIN}"', f'"{NAME}"') + OPENED + l[len(body):]]
            n += 1
        else:
            out.append(l)
    F[I.EDB] = "".join(out)
    F[I.TXT] = F[I.TXT].rstrip("\r\n") + "\r\n" + f"{{{NAME}}}{SHOWN}\r\n{{{NAME}_descr}}{LONG}\r\n{{{NAME}_descr_short}}{SHORT}\r\n"
    F[DMOUNT] += MOUNT_TEXT
    F[I.MDB] = mdb(F[I.MDB], MODELS)
    return b, n


def cards(on):
    """small cards: the source's until unit_cards/build_cards.py renders ours; large picture: the source's, unframed"""
    ui, src = I.DATA / "ui", I.WTW / "ui"
    for d in (OWNER, "mercs"):
        one(ui / "units" / d / f"#{NAME}.tga", src / "units/mercs/#pit_lords.tga", on)
    for d in (OWNER, "merc"):
        one(ui / "unit_info" / d / f"{NAME}_info.tga", src / "unit_info/merc/pit_lords_info.tga", on)


def one(dst, src, on):
    if not on:
        dst.unlink(missing_ok=True)
    elif not dst.exists() and dst.parent.parent.name == "unit_info":        # without the source's gold frame
        Image.open(src).convert("RGBA").crop((58, 23, 374, 149)).resize((432, 172), Image.LANCZOS).save(dst)
    elif not dst.exists():
        shutil.copy2(src, dst)


def battle():
    """playable look battle PIT_Look_01: --battle --apply | --battle --remove"""
    from tanarukk_orcs import battle as B
    B.FACTION, B.PREFIX = OWNER, "PIT"
    B.BATTLES = {"PIT_Look_01": ("Forest Herds: the Pit Lords", "Pit Lords at the head of a Centigor band from the steppe.",
                                 [("Chieftain Bodyguard", 0)] + [(NAME, 0)] * 3 + [("Centigors", 0), ("Centigor Raiders", 0)] * 3 + [(TWIN, 0)])}
    B.main()


def main():
    if "--battle" in sys.argv:
        return battle()
    F = I.read_all()
    F[DMOUNT] = I.rd(DMOUNT)
    undo(F)
    if "--remove" in sys.argv:
        F[REGIONS] = regions({})
        I.save(F), cards(False), shutil.rmtree(I.DATA / DIR, ignore_errors=True)
        I.wr(NUT, nut({}))
        return print("removed")
    block, n = add(F)
    S = steppe()
    F[REGIONS] = regions(S)
    print(block, n, "recruit line,", len(S), "steppe provinces")
    assert n == 1, n
    if "--apply" not in sys.argv:
        return print("dry run, nothing written")
    for d, s in FILES.items():
        if (I.WTW / s).exists():                     # gone from the library after the install: ours stay as they are
            (I.DATA / d).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(I.WTW / s, I.DATA / d)
        assert (I.DATA / d).exists(), d
    I.save(F), cards(True)
    I.wr(NUT, nut(S))
    print("applied")


if __name__ == "__main__":
    main()
