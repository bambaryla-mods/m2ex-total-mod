"""The model entries: wo_<order>_<slot>, every path under DIR."""
from wtw_orders.common import DIR, ORDERS, SERGEANTS

FACS = ["commonwealth", "slave", "merc"]
SHIELD = "fs_test_shield"
SWORD, SPEAR = "MTW2_Sword_Primary", "MTW2_Spear_primary"


def row(type_, pskel, pri, sskel="", sec=()):
    return dict(type=type_, pskel=pskel, sskel=sskel, pri=list(pri), sec=list(sec))


SWORDSMAN = row("None", "MTW2_Swordsman", [SWORD, SHIELD])
MOUNTS = {
    "sword": SWORDSMAN,
    "dism": SWORDSMAN,
    "spear": row("None", "MTW2_Spear", [SPEAR, SHIELD]),
    "bow": row("None", "MTW2_Fast_Bowman", ["MTW2_Bowman_Primary"], "MTW2_Non_Shield_Fast", [SWORD]),
    "sxbow": row("None", "MTW2_Fast_Crossbow_String", ["MTW2_Crossbow_Primary"], "MTW2_Non_Shield_Fast", [SWORD]),
    "gun": row("None", "MTW2_Musket", ["MTW2_Musket_Primary"], "MTW2_Non_Shield", [SWORD]),
    "lcav": row("Horse", "MTW2_HR_Spear", ["MTW2_HR_spear_Primary", SHIELD], "MTW2_HR_Sword", [SWORD, SHIELD]),
    "knights": row("Horse", "MTW2_HR_Lance", ["MTW2_HR_Lance_Primary", SHIELD], "MTW2_HR_Sword", [SWORD, SHIELD]),
    "xbow": row("None", "MTW2_Fast_Crossbow_String", ["MTW2_Crossbow_Primary"], "MTW2_Non_Shield_Fast", [SWORD]),
    "twoh": row("None", "warhammer_swordmaster", ["MTW2_Mace_Primary"]),
    "halb": row("None", "MTW2_Halberd_Primary", ["MTW2_Pike_primary"], "MTW2_Halberd_Secondary", ["MTW2_Pike_primary"]),
}
MOUNTS["sxbow"] = MOUNTS["xbow"]
SGT_SLOTS = ["sword", "spear", "bow", "sxbow", "gun", "lcav"]
TORCH = ["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"]
LODS = (121, 900, 2500, 6400)
p = lambda f: f"{DIR}/{f}"


def entry(name, mesh, body, normal, mount, att=None, att_n="flat.texture", sprite="", lods=LODS):
    return dict(name=name, flag="1", lods=[(p(mesh), d) for d in lods], tex=[(f, p(body), p(normal), sprite) for f in FACS],
                att=[(f, p(att or body), p(att_n if att else normal), 0) for f in FACS],
                mounts=mount if isinstance(mount, list) else [mount], torch=list(TORCH))


def sergeants(sprite=lambda kind: ""):
    return [entry(f"wo_{o}_{s}", f"{o}_{s}.mesh", f"{o}_sergeant.texture", "sergeant_n.texture", MOUNTS[s], f"{o}_arms.texture", sprite=sprite(s))
            for o in SERGEANTS for s in SGT_SLOTS]


def knights():
    from wtw_orders.knights import LEVELS
    out = []
    for o in ORDERS:
        for s, levels in LEVELS.items():
            for k in levels:
                b = 1 if k < 3 else 3
                n = f"lazarus_{b}_normal.texture" if o == "lazarus" else f"orders_{b}_normal.texture"
                e = entry(f"wo_{o}_{s}_{k}", f"{o}_{s}_{k}.mesh", f"{o}_{b}_body.texture", n, MOUNTS[s], *([f"{o}_arms.texture"] if s != "dism" else []))
                out.append(e)
    return out


HORSE_MESH = "unit_models/Mounts/barded_horse_tgc/mount_barded_horse_tgc_lod0.mesh"


def horses():
    """wo_<order>_horse: the same barded horse, five caparisons"""
    out = []
    for o in ORDERS:
        e = entry(f"wo_{o}_horse", "horse.mesh", f"{o}_horse.texture", "horse_n.texture", row("Horse", "fs_horse_marka", []), lods=(121, 900, 2500, 10000))
        e["att"] = []
        out.append(e)
    return out


def all_entries():
    from wtw_orders import specials
    return sergeants() + knights() + specials.entries() + horses()


def mount_blocks():
    """descr_mount.txt (tabs, as the file has them): the mailed warhorse's numbers, the barded horse's seat"""
    return "".join(f"""type\t\t\t\two_{o}_horse
class\t\t\t\thorse
model\t\t\t\two_{o}_horse
radius\t\t\t\t1.2
x_radius\t\t\t0.5
y_offset\t\t\t0.7
height\t\t\t\t2.5
mass\t\t\t\t4.0
banner_height\t\t0
bouyancy_offset\t\t1.8
water_trail_effect\thorse_water_trail
root_node_height\t1.0
rider_offset\t\t0.0, 0.37, 0.75

""" for o in ORDERS).replace("\n", "\r\n")
