"""Plated skeletons (Warcraft, UnitLibrary/WTW) for the Drowned Fleet (sea-green, the source's `hungary` sheet) and the Armoured
Dead (dark steel, its `scourge` sheet), instead of the basic skeletons all dead factions share (user 2026-12-13: "Skeleton
Soldiers, Skeleton Spearmen and Skeleton Horse Archers, colour: hungary go to the drowned fleet instead of the base skeletons
... plate armor and full helmet. The same units but scourge colored could replace the militia level basic skeletons for
armoured dead"). One unit each, two texture rows; no officer (viewer comment).

    <toolkit>/runtime/python.exe plated_skeletons.py [--dry] | --apply | --remove | --battle --apply

- Meshes: the source draws some soldiers without helmet, breastplate or shield; those variants get the full kit here. The
  horse archers' jerkin gives way to the foot soldiers' plate (same body, same sheet).
- Recruit lines: per building level the twin of the faction's earliest basic skeleton line; horse archers twin the skeleton
  riders of the Knights of the Marshes. The Armoured Dead keep the Undead Bows: the new set has no foot archers.
After --apply: `stat_generator --write --force`, `horde_split kin`. To re-apply after a --remove, unpack
WTW_skeletons_backup_2026-12-13.zip (beside UnitLibrary) into the library first.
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

SEA, STEEL = "drowned", "ironbound"
SO, SP, HA = "skel_soldiers", "skel_spearmen", "skel_horse_archers"
HORSE, HORSE_MODEL = "skeleton war horse", "skel_war_horse"
DIR = "unit_models/_Units/skeletons_wtw"
SRC, POL = "unit_models/_Units/warcraft/undead", "unit_models/_Units/warcraft/polish"
MESH = {SO: f"{SRC}/skeleton_warriors_upgradenew_lod0.mesh", SP: f"{SRC}/skeleton_warriors1_upgradenew_lod0.mesh",
        HA: f"{SRC}/skeleton_archer_upgradenew_lod0.mesh", HORSE_MODEL: "unit_models/mounts/skeleton_horse/undeadhorse2_lod0.mesh"}
DMOUNT = I.DATA / "descr_mount.txt"
FACS = {SEA: "sea", STEEL: "steel", "slave": "steel", "merc": "steel"}

ALL = "ironbound, marshknights, drowned, cairndead, deadelves"           # owners of a basic skeleton before this tool ...
REST, BOWS = "marshknights, cairndead, deadelves", "ironbound, marshknights, cairndead, deadelves"      # ... and after
BASE = {"Vampire skeleton spears": REST, "Vampire skeleton": REST, "Undead Skeleton Warriors": REST,
        "Undead Skeleton Spearmen": REST, "Vampire skeleton archer": BOWS}
TWINS = {SP: ("Undead Skeleton Spearmen", "Vampire skeleton spears"), SO: ("Undead Skeleton Warriors", "Vampire skeleton spears"),
         HA: ("Vampire skeleton mount chaos",)}

_T = dict(species="undead", nation="Undead", social="slave", kind="militia", level="recruit", homeland="rural",
          armour="plate", helmet="full")
TAGS = {SO: dict(_T), SP: dict(_T), HA: dict(_T)}
WHO = ("\\n\\nMost of the risen dead come out of the ground with nothing but a rusted blade. These were buried in their "
       "harness, or went down with it, and they have worn it ever since. ")
PLATE = {"stat_pri_armour": "7, 0, 6, metal", "armour_ug_levels": "0"}
UNITS = {       # type: (start block, shown name, short, long, EDU values)
    SO: ("Undead Skeleton Warriors", "Skeleton Soldiers", "Skeletons in full plate with sword and shield",
         "Skeletons in plate and closed helmets, with sword and shield." + WHO + "They are no better with a sword than the "
         "other bones of the host, but it takes far longer to break them apart.",
         {**PLATE, "stat_pri": "2, 1, no, 0, 0, melee, melee_blade, slashing, sword, 25, 1"}),
    SP: ("Undead Skeleton Spearmen", "Skeleton Spearmen", "Skeletons in full plate with spear and shield",
         "Skeletons in plate and closed helmets, with spear and shield." + WHO + "They stand where horsemen are expected, "
         "and they do not mind being ridden into.", PLATE),
    HA: ("Tomb Skeleton Horse Archers", "Skeleton Horse Archers", "Plated skeletons with bows on dead horses",
         "Skeletons in plate, shooting bows from the backs of dead horses." + WHO + "Neither the rider nor the horse "
         "ever tires, so they can circle an army from morning until night.",
         {"soldier": f"{HA}, 81, 0, 1.2", "mount": HORSE, "stat_pri_armour": "7, 0, 0, metal",
          "stat_sec": "5, 1, no, 0, 0, melee, melee_blade, slashing, sword, 25, 1"})}
MOUNT_ENTRY = [("type", HORSE), ("class", "horse"), ("model", HORSE_MODEL), ("radius", "1.5"), ("x_radius", "0.5"),
               ("y_offset", "0.7"), ("height", "2.5"), ("mass", "2.0"), ("banner_height", "0"), ("bouyancy_offset", "1.8"),
               ("water_trail_effect", "horse_water_trail"), ("root_node_height", "1.0"), ("rider_offset", "0.0, 0.38, 0.70")]
MOUNT_TEXT = "\r\n" + "".join(f"{k}\t{v}\r\n" for k, v in MOUNT_ENTRY)         # tabs: the game does not take spaces here


def ruled(units):
    """guesses {type lower: tags} with these units' set (tag_prefill.py calls it)"""
    return {**units, **{t: dict(g) for t, g in TAGS.items() if t in units}}


# ---- meshes ----------------------------------------------------------------------------------------------------------
BARE = {"BODY3snaked": "BODY3", "LORDAERONhelmsss": "LORDAERONhelm", "shoulderpads1": "shoulderpads", "FORShe11": "FORShe",
        "FORSshoul2222": "FORSshoul", "shield123": "shield", "lordlingHELM44": "lordlingHELM", "FORShe123123": "FORShe"}


def full_kit(m):
    """the group variants that leave a piece out repeat the full one, so every soldier wears everything"""
    g = {x.texture_group: x for x in m.groups}
    for bare, full in BARE.items():
        if bare in g:
            assert len(g[bare].indices) < len(g[full].indices) / 5, bare
            g[bare].indices = array("H", g[full].indices)
    return m


def read(p):
    from unittransfer import mesh
    return mesh.read_mesh(p, layout=True)


def horse_archer(dst, root):
    """the archer mesh in the foot soldiers' plate: their breastplate and shoulder pieces take the jerkin's groups"""
    from unittransfer import mesh
    from wtw_fit import labels
    a, w = full_kit(read(root / MESH[HA])), full_kit(read(root / MESH[SO]))
    la, lw = labels(a)[0], labels(w)[0]
    wear = [g for g in w.groups if g.texture_group in ("BODY3", "shoulderpads", "FORSshoul")]
    v, t = np.unique(np.concatenate([np.array(g.indices, int) for g in wear]), return_inverse=True)
    n = len(a.positions) // 3
    for k, c in (("positions", 3), ("normals", 3), ("uvs", 2), ("weights", 2)):
        setattr(a, k, array("f", np.vstack([np.array(getattr(a, k)).reshape(-1, c), np.array(getattr(w, k)).reshape(-1, c)[v]]).ravel().tolist()))
    B = np.frombuffer(bytes(w.bone_ids), "u1").reshape(-1, 4)[v].copy()
    same = np.array([la.index(b) if b in la else 255 for b in lw], "u1")                # the two meshes' bone lists
    B[:, 1:3] = np.where(B[:, 1:3] < 255, same[np.minimum(B[:, 1:3], len(same) - 1)], 255)
    a.bone_ids = bytes(a.bone_ids) + B.tobytes()
    for g in a.groups:
        if g.name == "armored":
            g.indices = array("H", (t.ravel() + n).tolist())
    mesh.write_mesh(a, dst)
    assert len(mesh.read_mesh(dst).positions) == 3 * (n + len(v))


def build(root):
    from unittransfer import mesh
    for n in (SO, SP):
        mesh.write_mesh(full_kit(read(root / MESH[n])), I.DATA / DIR / f"{n}.mesh")
    horse_archer(I.DATA / DIR / f"{HA}.mesh", root)
    shutil.copy2(root / MESH[HORSE_MODEL], I.DATA / DIR / f"{HORSE_MODEL}.mesh")


# ---- registration ----------------------------------------------------------------------------------------------------
def entries(tex):
    t = lambda x: f"{DIR}/textures/{x}.texture"
    sheet = {f: (t(c), t(c + "_n")) for f, c in FACS.items()}
    foot = ["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"]
    man = lambda n, rows: dict(name=n, flag="1", lods=[(f"{DIR}/{n}.mesh", d) for d in (121, 900, 2500, 6400)],
                               tex=[(f, *s, tex[n]) for f, s in sheet.items()], att=[(f, *s, 0) for f, s in sheet.items()],
                               mounts=rows, torch=foot)
    bow = dict(I.row("horse", "MTW2_HR_Bow", ["MTW2_HR_Bow_Primary", I.SHIELD], "MTW2_HR_Sword", [I.SWORD, I.SHIELD]))
    return [man(SO, [I.row("none", "MTW2_Swordsman", [I.SWORD, I.SHIELD])]),
            man(SP, [I.row("none", "MTW2_Spear", ["MTW2_Spear_primary", I.SHIELD])]), man(HA, [bow]),
            dict(name=HORSE_MODEL, flag="1", lods=[(f"{DIR}/{HORSE_MODEL}.mesh", 10000)],
                 tex=[(f, t("horse"), t("horse_n"), tex[HORSE_MODEL]) for f in FACS], att=[],
                 mounts=[I.row("horse", "fs_heavy_horse", [])], torch=["-1", "0", "0", "0", "0", "0", "0"])]


def sprites(s):
    """far-away sprites borrowed from the skeletons the game has"""
    import modeldb
    E = {e["name"].lower(): e for e in modeldb.parse(s)[2]}
    take = {SO: "ud_vampire_skeleton", SP: "ud_vampire_skeleton_spears", HA: "tomb_skeleton_harcher", HORSE_MODEL: "ud_grail_skeleton_horse"}
    return {n: next(t[3] for t in E[m]["tex"] if t[0] == "merc") for n, m in take.items()}


def mdb(s, new):
    I.MODELS = dict.fromkeys([*UNITS, HORSE_MODEL])
    return I.edit_mdb(s, new)


def undo(F):
    B = [b for b in I.edu_blocks(F[I.EDU]) if I.typ(b) not in UNITS]
    for i, b in enumerate(B):
        new = BASE.get(I.typ(b))
        own = I.get(b, "ownership")
        if new and own.split(", slave")[0] == new:
            B[i] = re.sub(r"(?m)^(ownership[ \t]+)" + re.escape(new), r"\g<1>" + ALL, b)
    F[I.EDU] = "".join(B)
    out = []
    for l in F[I.EDB].splitlines(True):
        m = I.LINE.match(l.rstrip("\r\n"))
        if m and m.group(2) in UNITS:
            continue
        out.append(l.replace("{ " + BASE[m.group(2)] + ", }", "{ " + ALL + ", }") if m and m.group(2) in BASE else l)
    F[I.EDB] = "".join(out)
    F[I.TXT] = "".join(l for l in F[I.TXT].splitlines(True) if not re.match(rf"\{{({'|'.join(UNITS)})(_descr|_descr_short)?\}}", l))
    F[DMOUNT] = F[DMOUNT].replace(MOUNT_TEXT, "")
    if f" {SO} " in F[I.MDB]:
        F[I.MDB] = mdb(F[I.MDB], [])


def recruit(s):
    """(EDB text, {unit: twinned lines})"""
    L = s.splitlines(True)
    M = [I.LINE.match(l.rstrip("\r\n")) for l in L]
    level = np.cumsum([bool(re.match(r"\s*capability\b", l)) for l in L])
    after, n = {}, dict.fromkeys(UNITS, 0)
    for unit, srcs in TWINS.items():
        for lv in np.unique(level):
            at = [i for i in np.flatnonzero(level == lv) if M[i] and float(M[i].group(4)) >= I.MIN_RATE]
            for src in srcs:
                hit = [i for i in at if M[i].group(2) == src and ("marshknights" in M[i].group(5))]
                if hit:
                    for i in hit:
                        m = M[i]
                        end = L[i][len(L[i].rstrip("\r\n")):]
                        after.setdefault(i, []).append(f'{m.group(1)}"{unit}"{m.group(3)}{{ {STEEL}, {SEA}, }}{m.group(6)}{end}')
                        n[unit] += 1
                    break
    out = []
    for i, l in enumerate(L):
        m = M[i]
        if m and m.group(2) in BASE and "{ " + ALL + ", }" in l:
            l = l.replace("{ " + ALL + ", }", "{ " + BASE[m.group(2)] + ", }")
        out += [l, *after.get(i, [])]
    return "".join(out), n


def add(F):
    B = I.edu_blocks(F[I.EDU])
    new = []
    for n, (start, shown, short, long, keys) in UNITS.items():
        b = next(b for b in B if I.typ(b) == start).replace("\r\n", "\n").rstrip("\n") + "\n\n"
        b = I.put(I.put(b, "type", n), "dictionary", f"{n}      ; plated_skeletons.py 2026-12-13")
        soldier = re.sub(r"^[^,]+", n, I.get(b, "soldier"))
        for k, v in {"soldier": soldier, **keys, "armour_ug_levels": "0", "armour_ug_models": n, "ownership": f"{STEEL}, {SEA}, slave"}.items():
            b = I.put(b, k, v)
        new.append(b)
        F[I.TXT] = F[I.TXT].rstrip("\r\n") + "\r\n" + f"{{{n}}}{shown}\r\n{{{n}_descr}}{long}\r\n{{{n}_descr_short}}{short}\r\n"
    for i, b in enumerate(B):
        if I.typ(b) in BASE:
            B[i], k = re.subn(r"(?m)^(ownership[ \t]+)" + re.escape(ALL), r"\g<1>" + BASE[I.typ(b)], b)
            assert k == 1, I.typ(b)
    F[I.EDU] = "".join(B).rstrip("\n") + "\n\n" + "".join(new)
    F[I.EDB], n = recruit(F[I.EDB])
    F[DMOUNT] += MOUNT_TEXT
    F[I.MDB] = mdb(F[I.MDB], entries(sprites(F[I.MDB])))
    return "".join(new), n


CARD = {SO: "skeleton_soldiers", SP: "skeleton_spearmen", HA: "skeleton_skirmishers"}


def cards(on):
    """small cards: the source's until unit_cards/build_cards.py renders ours; large pictures: ours in
    plated_skeletons_info/, the Soldiers' is the source's painting without its frame"""
    ui, src = I.DATA / "ui", I.WTW / "ui"
    for n, s in CARD.items():
        for f, own in ((SEA, "hungary"), (STEEL, "scourge"), ("merc", "scourge")):
            small, big = ui / "units" / f.replace("merc", "mercs") / f"#{n}.tga", ui / "unit_info" / f / f"{n}_info.tga"
            if not on:
                small.unlink(missing_ok=True), big.unlink(missing_ok=True)
                continue
            if not small.exists():
                small.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src / "units" / own / f"#{s}.tga", small)
            if not big.exists():
                big.parent.mkdir(parents=True, exist_ok=True)
                mine = TOOLS / "plated_skeletons_info" / f"{n}_{f.replace('merc', STEEL)}.tga"
                if mine.exists():                    # the source has no finished picture of these two: our own renders
                    shutil.copy2(mine, big)
                    continue
                Image.open(src / "unit_info" / own / f"{s}_info.tga").convert("RGBA").crop((58, 23, 374, 149)).resize((432, 172), Image.LANCZOS).save(big)


def battle():
    """playable look battles SKD_Look_01 (Drowned Fleet) and SKI_Look_01 (Armoured Dead): --battle --apply | --battle --remove"""
    from tanarukk_orcs import battle as B
    for B.FACTION, B.PREFIX, who, rest in (
            (SEA, "SKD", "Drowned Fleet", ["Wreck Men o Bones", "Wreck Zombie Gunners"]),
            (STEEL, "SKI", "Armoured Dead", ["tw_garlythi_chosen", "tw_montalion_grave_company"])):
        B.BATTLES = {f"{B.PREFIX}_Look_01": (f"{who}: the plated skeletons", f"The new skeletons beside other units of the {who}.",
                                             [("Undead Wight Guard", 0)] + [(n, 0) for n in UNITS] * 2 + [(r, 0) for r in rest])}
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
    print(block, n)
    if "--apply" not in sys.argv:
        return print("dry run, nothing written")
    T = I.DATA / DIR / "textures"
    T.mkdir(parents=True, exist_ok=True)
    if (I.WTW / MESH[SO]).exists():                  # gone from the library after the install: ours stay as they are
        build(I.WTW)
        for d, s in textures().items():
            shutil.copy2(I.WTW / s, T / f"{d}.texture")
    for p in [I.DATA / DIR / f"{x}.mesh" for x in (*UNITS, HORSE_MODEL)] + [T / f"{c}{n_}.texture" for c in ("sea", "steel", "horse") for n_ in ("", "_n")]:
        assert p.exists(), p
    I.save(F), cards(True)
    print("applied")


def textures():
    """{our name: library file}, as the library's own model entries pair them"""
    from unittransfer import modeldb as wdb
    E = {x.name.lower(): x for x in reversed(wdb.parse_text((I.WTW / "unit_models/battle_models.modeldb").read_text(encoding=wdb.ENCODING)).entries)}
    out = {}
    for ours, model, fac in (("sea", "skeleton_warriors_new", "hungary"), ("steel", "skeleton_warriors_new", "scourge"), ("horse", "undead2horse", "hungary")):
        t = next(t for t in E[model].main_textures if t.faction == fac)
        out[ours], out[ours + "_n"] = t.texture, t.normal
    return out


if __name__ == "__main__":
    main()
