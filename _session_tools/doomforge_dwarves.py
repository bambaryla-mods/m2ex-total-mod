"""Doomforge Overseers and Moltenfist Harbingers (Warcraft Dark Iron dwarves of UnitLibrary/WTW) for the Commonwealth, as refugees
of the Duergar (user 2026-12-13: "doomforge and moltenfist should be specifically related to duergar, so refugees specifically
from duergar"; until then "They go to CW, no recruit lines"; Harbingers: "take away his offhand weapon and give him
the overseers' shield instead").

    <toolkit>/runtime/python.exe doomforge_dwarves.py [--dry] | --apply | --remove | --battle --apply

Both share one weapons sheet and one skeleton. Recruit lines and rates as in dwarf_refugees.py, behind event_counter
REFUGEE_DUERGAR (script/ss63/refugees.nut: the Commonwealth has bordered the Duergar). castle_keep.py wipes the Keep's lines:
run --apply again after it. After --apply: `stat_generator --write --force`, gen_army_sort, gen_recruit_filter, gen_research_data.
To re-apply after a --remove, unpack WTW_doomforge_backup_2026-12-13.zip (beside UnitLibrary) into the library first.
"""
import re
import shutil
import sys
from array import array
from pathlib import Path

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
from tanarukk_orcs import install as I  # noqa: E402

START, OWNER, FACS = "Axemen of Erebor", "commonwealth", ("commonwealth", "slave", "merc")
DIR = "unit_models/_Units/doomforge_wtw"
SRC, POL = "unit_models/_Units/warcraft/darkiron", "unit_models/_Units/warcraft/polish"
OV, HB = "doomforge_overseers", "moltenfist_harbingers"
MESH = {OV: f"{SRC}/doomforge_overseer_lod0.mesh", HB: f"{SRC}/moltenfist_harbinger_lod0.mesh"}
TEX = {"overseer_body": "dark_iron_golem_a_darkiron1_body", "overseer_body_n": "dark_iron_golem_a_dwarf_body_normal_n",
       "harbinger_body": "moltenfist_harbingers_a_darkiron1_body", "harbinger_body_n": "moltenfist_harbingers_a_dwarf_body_normal_n",
       "weapons": "doomforge_overseers_b_darkiron1_weapons", "weapons_n": "doomforge_overseers_b_dwarf_weapon_normal_n"}
BODY = {OV: "overseer_body", HB: "harbinger_body"}
GATE, TIERS = "REFUGEE_DUERGAR", {OV: "elite", HB: "royal"}                # the user's marks on the library units
_T = dict(species="dwarves", nation="Duergar", homeland="mountains")
TAGS = {OV: dict(_T, social="soldier", kind="professional", level="veteran", armour="plate", helmet="half"),
        HB: dict(_T, social="noble", kind="oldguard", level="elite", armour="advplate", helmet="advanced")}
IRON = ("\\n\\nRefugees of the Duergar, from the deep forges where the soot never leaves the skin. The Duergar count everything "
        "twice and forgive nothing, and these are the ones who came out wrong in the count. They serve in any castle of the "
        "Commonwealth, a few at a time, once it has bordered the Duergar. ")
UNITS = {       # shown name, short, long, EDU values
    OV: ("Doomforge Overseers", "Duergar refugees in plate with hammer and shield",
         "Masters of the Duergar forges, with hammer, shield and full plate." + IRON + "The Overseers drive the forge "
         "gangs in peace and lead them in war. They fight the way they work, steadily and without rest.",
         {"soldier": f"{OV}, 41, 0, 1.75", "attributes": "sea_faring, hide_forest, hardy, can_withdraw",
          "stat_pri": "12, 2, no, 0, 0, melee, melee_blade, blunt, mace, 40, 1", "stat_mental": "10, normal, highly_trained"}),
    HB: ("Moltenfist Harbingers", "Duergar refugee champions in fire-lit plate with axe and shield",
         "Champions of the Moltenfist, in black plate that still glows from the forge." + IRON + "The Harbingers are "
         "their oldest veterans. Each wears armour he made himself, and quenches his axe in front of the enemy.",
         {"soldier": f"{HB}, 29, 0, 2", "attributes": "sea_faring, hide_forest, very_hardy, can_withdraw",
          "stat_pri": "18, 3, no, 0, 0, melee, melee_blade, slashing, axe, 40, 1", "stat_mental": "16, normal, highly_trained"})}


def ruled(units):
    """guesses {type lower: tags} with these units' set (tag_prefill.py calls it)"""
    return {**units, **{t: dict(g) for t, g in TAGS.items() if t in units}}


def harbinger(dst, root=None):
    """the Harbinger mesh without the left axe, with the Overseers' shield"""
    from unittransfer import mesh
    root = root or I.WTW
    h, o = (mesh.read_mesh(root / MESH[n], layout=True) for n in (HB, OV))
    from wtw_fit import labels
    low, ol = labels(h), labels(o)
    P, Q = (np.array(m.positions, "f8").reshape(-1, 3) for m in (h, o))
    g = next(g for g in h.groups if g.name == "primaryactive0")
    T = np.array(g.indices, int).reshape(-1, 3)
    g.indices = array("H", T[P[T][:, :, 0].mean(1) > 0].ravel().tolist())
    s = next(x for x in o.groups if x.name == "Shield")
    v, t = np.unique(np.array(s.indices, int), return_inverse=True)

    def arm(P, main):                                        # middle of the left forearm and hand, without pauldrons
        k = np.isin(main, ["bone_lelbow", "bone_lhand"]) & (np.abs(P[:, 0] + .8) < .12)
        return np.percentile(P[k], 50, axis=0)
    body = lambda m: np.isin(np.arange(len(m.positions) // 3), np.unique(np.concatenate([np.array(x.indices, int) for x in m.groups if x.name == "Body"])))
    mh, mo = (np.where(body(m), l[3], "") for m, l in ((h, low), (o, ol)))
    print("forearm difference", (arm(P, mh) - arm(Q, mo)).round(3))
    n = len(P)
    pick = lambda a, k: np.array(a).reshape(-1, k)[v]
    B = np.frombuffer(bytes(o.bone_ids), "u1").reshape(-1, 4)[v].copy()
    same = np.array([low[0].index(b) for b in ol[0]], "u1")   # the two meshes' bone lists
    B[:, 1:3] = np.where(B[:, 1:3] < 255, same[np.minimum(B[:, 1:3], len(same) - 1)], 255)
    h.positions = array("f", np.vstack([P, Q[v]]).ravel().tolist())
    for k, w in (("normals", 3), ("uvs", 2), ("weights", 2)):
        setattr(h, k, array("f", np.vstack([np.array(getattr(h, k)).reshape(-1, w), pick(getattr(o, k), w)]).ravel().tolist()))
    h.bone_ids = bytes(h.bone_ids) + B.tobytes()
    h.groups.append(mesh.MeshGroup(name="shield0", texture_group="shield", indices=array("H", (t + n).tolist()), flag=s.flag))
    mesh.write_mesh(h, dst)
    assert len(mesh.read_mesh(dst).positions) == 3 * (n + len(v))


def entry(n):
    t = lambda x: f"{DIR}/textures/{x}.texture"
    b = BODY[n]
    return dict(name=n, flag="1", lods=[(f"{DIR}/{n}.mesh", d) for d in (121, 900, 2500, 6400)],
                tex=[(f, t(b), t(b + "_n"), "unit_sprites/bt_byzantium_thunderers_ug1_sprite.spr") for f in FACS],
                att=[(f, t("weapons"), t("weapons_n"), 0) for f in FACS],
                mounts=[I.row("none", "warhammer_dwarf_mace_fast", [I.MACE, I.SHIELD])],
                torch=["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"])


def mdb(s, new):
    I.MODELS = dict.fromkeys(UNITS)
    return I.edit_mdb(s, new)


def undo(F):
    F[I.EDU] = "".join(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) not in UNITS)
    F[I.EDB] = "".join(l for l in F[I.EDB].splitlines(True) if not ((m := I.LINE.match(l.rstrip("\r\n"))) and m.group(2) in UNITS))
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{({OV}|{HB})(_descr|_descr_short)?\}}", l))
    if any(f" {n} " in F[I.MDB] for n in UNITS):
        F[I.MDB] = mdb(F[I.MDB], [])


def add(F):
    start = next(b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) == START).replace("\r\n", "\n").rstrip("\n") + "\n\n"
    start = re.sub(r"(?m)^(officer|mount_effect)[ \t][^\n]*\n", "", start)
    out = []
    for n, (shown, short, long, keys) in UNITS.items():
        b = I.put(I.put(start, "type", n), "dictionary", f"{n}      ; doomforge_dwarves.py 2026-12-13")
        for k, v in {**keys, "armour_ug_levels": "0", "armour_ug_models": n, "ownership": f"{OWNER}, slave"}.items():
            b = I.put(b, k, v)
        out.append(b)
        F[I.TXT] = F[I.TXT].rstrip("\r\n") + "\r\n" + f"{{{n}}}{shown}\r\n{{{n}_descr}}{long}\r\n{{{n}_descr_short}}{short}\r\n"
    F[I.EDU] = F[I.EDU].rstrip("\n") + "\n\n" + "".join(out)
    F[I.MDB] = mdb(F[I.MDB], [entry(n) for n in UNITS])
    from dwarf_refugees import recruit
    F[I.EDB], n = recruit(F[I.EDB], TIERS, GATE)
    return "".join(out) + f"{n} lines a unit"


def cards(on):
    """small cards: the source's until unit_cards/build_cards.py renders ours; large pictures: the source's, unframed"""
    ui, src = I.DATA / "ui", I.WTW / "ui"
    for n in UNITS:
        for d, s in ((OWNER, f"units/mercs/#{n}.tga"), ("mercs", f"units/mercs/#{n}.tga"),
                     (OWNER, f"unit_info/merc/{n}_info.tga"), ("merc", f"unit_info/merc/{n}_info.tga")):
            dst = ui / s.split("/")[0] / d / s.split("/")[2]
            if not on:
                dst.unlink(missing_ok=True)
            elif not dst.exists() and s.startswith("unit_info"):
                Image.open(src / s).convert("RGBA").crop((58, 23, 374, 149)).resize((432, 172), Image.LANCZOS).save(dst)
            elif not dst.exists():
                shutil.copy2(src / s, dst)


def battle():
    """playable look battle DOOM_Look_01: --battle --apply | --battle --remove"""
    from tanarukk_orcs import battle as B
    B.FACTION, B.PREFIX, B.ENEMY = OWNER, "DOOM", "tanarukk"
    B.BATTLES = {"DOOM_Look_01": ("Commonwealth: Doomforge Overseers and Moltenfist Harbingers", "The two Duergar refugee units beside other dwarves of the Commonwealth.",
                                  [("Volunteer Infantry BG", 0)] + [(OV, 0)] * 3 + [(HB, 0)] * 3 + [("Dwarven Hammerguard Mix", 0), (START, 0)])}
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
    (I.DATA / DIR / "textures").mkdir(parents=True, exist_ok=True)
    if (I.WTW / MESH[HB]).exists():                  # gone from the library after the install: ours stay as they are
        for d, s in TEX.items():
            shutil.copy2(I.WTW / POL / f"{s}.texture", I.DATA / DIR / "textures" / f"{d}.texture")
        shutil.copy2(I.WTW / MESH[OV], I.DATA / DIR / f"{OV}.mesh")
        harbinger(I.DATA / DIR / f"{HB}.mesh")
    for e in map(entry, UNITS):
        for f in (e["lods"][0][0], *e["tex"][0][1:], *e["att"][0][1:3]):
            assert (I.DATA / f).exists(), f
    I.save(F), cards(True)
    print("applied")


if __name__ == "__main__":
    main()
