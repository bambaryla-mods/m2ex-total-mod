"""Models of the new units (spec "Rosters"): every one is a soldier of its own set with another weapon or a horse.
  sib(...)   a sibling mesh of the same set already carries the weapon: groups are only shown, hidden or renamed
  swap(...)  the weapon comes from elsewhere in SS6.3 through unit_models/build_gunmen.py
usage: python -m new_realms.models [--apply] [names...]        stage + previews in new_realms/_stage (dry), or installed
--apply writes data/unit_models/_Units/ss63_realms/ and (re)writes our modeldb entries only."""
import os, sys, json, shutil
import numpy as np
from PIL import Image
from . import common as C
sys.path.insert(0, os.path.join(C.ST, "unit_models"))
import texio, modeldb
from m2mesh import Mesh
import build_gunmen as bg
from build_officer_flags_lib import save_tc

OUT = "unit_models/_Units/ss63_realms/"
STAGE = os.path.join(C.HERE, "_stage")
NUM, SUD = "numeriil", "sudmerigo"
ROWS = {NUM: [NUM, "slave", "merc"], SUD: [SUD, "slave", "merc"]}

# ---- mounts: skeletons of units already in the game
FOOT = lambda p, s, pa, sa: dict(type="None", pskel=p, sskel=s, pri=pa, sec=sa)
HORSE = lambda p, s, pa, sa: dict(type="Horse", pskel=p, sskel=s, pri=pa, sec=sa)
SPEAR = FOOT("MTW2_Spear", "", ["MTW2_Spear_primary", "fs_test_shield"], [])
HALB = FOOT("MTW2_Halberd_Primary", "MTW2_Halberd_Secondary", ["MTW2_Pike_primary"], ["MTW2_Pike_primary"])
XBOW = FOOT("MTW2_Fast_Crossbow", "MTW2_Non_Shield_Fast", ["MTW2_Crossbow_Primary"], ["MTW2_Sword_Primary"])
BOW = FOOT("MTW2_Fast_Shortbowman_String", "MTW2_Non_Shield_Fast", ["MTW2_Bowman_Primary"], ["MTW2_Sword_Primary"])
H_SWORD = HORSE("MTW2_HR_Sword", "", ["MTW2_Sword_Primary", "fs_test_shield"], [])
H_BARE = HORSE("MTW2_HR_Non_Shield", "", ["MTW2_Sword_Primary"], [])
H_LANCE = HORSE("MTW2_HR_Lance", "MTW2_HR_Sword", ["MTW2_HR_Lance_Primary", "fs_test_shield"], ["MTW2_Sword_Primary", "fs_test_shield"])


def donor(entry, group, sec=None, mount=None, **kw):
    """a weapon source for build_gunmen: modeldb entry (mesh and sheets read from it), its weapon group(s)"""
    return dict(entry=entry, group=group, sec_group=sec, mount=mount, **kw)


DONORS = {
    "voulge": donor("pospolite_halberds0", "halberd primary_45", "halberd secondary_47", HALB),
    "halberd": donor("pospolite_halberds0", "halberd primary_44", "halberd secondary_46", HALB),
    "xbow": donor("eur_crossbow_militia_portugal", "crossbow_26", None, XBOW),
    "steelbow": donor("tw_camlorn_crossbow", "steel crossbow_29", None, XBOW),
    "bow": donor("tw_dismounted_daggerfall_bowmen", "primary_bow", None, BOW, extra=["Cylinder01"]),
    "lance": donor("se_bodyguard", "heavy lance_3", None, H_LANCE),
}

GUARDS = {"ak": "tw_arrow_in_the_knee_{}_ak_tx", "bk": "tw_arrow_in_the_knee_{}_bk_tx", "flk": "tw_falkreath_{}_flk_tx",
          "hjl": "tw_hjaalmarch_{}_hjl_tx", "slt": "tw_solitude_{}_slt_tx", "wht": "tw_whiterun_{}_wht_tx",
          "eas": "tw_windhelm_{}_eas_tx", "wtr": "tw_winterhold_{}_wtr_tx"}


def guard(k, kind):
    """modeldb name of one of the eight militia looks: kind sw (sword), bow, hs (horse)"""
    if k in ("ak", "bk"):
        return GUARDS[k].format({"sw": "sw", "bow": "bowmen", "hs": "hs"}[kind])
    if kind == "hs" and k == "eas":
        return "tw_eastmarch_patrol_eas_tx"
    return GUARDS[k].format({"sw": "guard", "bow": "archers", "hs": "patrol"}[kind])


def swap(fac, src, weapon, **opts):
    return dict(how="swap", fac=fac, src=src, weapon=weapon, opts=opts)


def sib(fac, src, mount, hide=(), primary=()):
    """hide: group names put away; primary: secondary groups that become the main weapon"""
    return dict(how="sib", fac=fac, src=src, mount=mount, hide=list(hide), primary=list(primary))


MODELS = {}
for _k in GUARDS:                                           # Numeriilic Militia: each kind in the eight looks
    MODELS[f"num_mil_spear_{_k}"] = sib(NUM, guard(_k, "hs"), SPEAR, hide=["sword primary_29", "axe_01"])
    MODELS[f"num_mil_halb_{_k}"] = swap(NUM, guard(_k, "bow"), "voulge", hide=["EquipmentQuiver"])  # (the swordsman's shield is part of his body)
    MODELS[f"num_mil_xbow_{_k}"] = swap(NUM, guard(_k, "bow"), "xbow", hide=["EquipmentQuiver"])
    MODELS[f"num_mil_axerider_{_k}"] = sib(NUM, guard(_k, "hs"), H_SWORD, hide=["spear_1", "spear_2", "sword primary_29"], primary=["axe_01"])
MODELS.update({
    # Numeriilic Soldiers (the Yrch Stompers)
    "num_sol_spear": sib(NUM, "tw_nordplate_cavalry", SPEAR, hide=["2h sword_02", "axe_01"]),
    "num_sol_halb": swap(NUM, "tw_skyrim_huscarles", "halberd"),
    "num_sol_bow": swap(NUM, "tw_skyrim_huscarles", "bow", extra_into="ln_gothic_body_01"),
    "num_sol_xbow": swap(NUM, "tw_skyrim_huscarles", "steelbow"),
    "num_sol_lightcav": sib(NUM, "tw_skyrim_huscarles", H_SWORD),
    # Republican Guard
    "num_rep_halb": swap(NUM, "tw_dismounted_daggerfall_guard", "halberd"),
    "num_rep_xbow": swap(NUM, "tw_dismounted_daggerfall_bowmen", "steelbow", hide=["EquipmentQuiver"]),
    "num_rep_lightcav": sib(NUM, "tw_dismounted_daggerfall_bowmen", H_BARE, hide=["primary_bow", "Cylinder01"], primary=["sword primary_29"]),
    "num_rep_lancer": swap(NUM, "tw_daggerfall_lances", "lance", keep_shields=True),
    # Cascadian Legion
    "sud_cas_halb": swap(SUD, "tw_elite_swordsmen", "voulge"),
    "sud_cas_xbow": swap(SUD, "tw_elite_archers", "xbow"),
    "sud_cas_lightcav": sib(SUD, "tw_elite_archers", H_BARE, hide=["ShieldImp"], primary=["Sword01"]),
    # the refugees and the Ondonti
    "sud_orc_cav": sib(SUD, "tw_orsinium_warriors", H_SWORD),
    "sud_ond_halb": swap(SUD, "tw_camlorn_infantry", "halberd"),
    "sud_ond_bow": swap(SUD, "tw_camlorn_crossbow", "bow", hide=["quiver"], extra_into="Body 01"),
    "sud_ond_lightcav": sib(SUD, "tw_camlorn_crossbow", H_BARE, hide=["steel crossbow_29", "cb quiver_41"], primary=["sword primary_29"]),
})


def entries():
    return {e["name"]: e for e in modeldb.parse(C.rd(C.MDB))[2]}


def path(root, rel):
    """a file of ours in the stage, or any data file"""
    p = os.path.join(root, *rel.split("/"))
    return p if os.path.exists(p) else os.path.join(C.SD, *rel.split("/"))


def build_sib(name, s, E, out):
    e = E[s["src"]]; m = Mesh(os.path.join(C.SD, *e["lods"][0][0].split("/")))
    names = {g.name for g in m.groups}
    assert set(s["hide"]) | set(s["primary"]) <= names, (name, set(s["hide"]) | set(s["primary"]), names)
    for g in m.groups:
        if g.name in s["hide"]:
            v = g.tris[0][0]; g.cat, g.tris = "no" + g.cat, [(v, v, v)]
        elif g.name in s["primary"]:
            g.cat = "primaryactive0"
        elif g.cat.lower() == "primaryactive":
            g.cat = "primaryactive0"
    assert any(g.cat == "primaryactive0" and len(g.tris) > 1 for g in m.groups), (name, "no weapon")
    m.save(os.path.join(out, f"{name}_lod0.mesh"))
    return dict(body=list(e["tex"][0][1:3]), att=list(e["att"][0][1:3]), mount=s["mount"])


def build_swap(name, s, E, out):
    d = dict(DONORS[s["weapon"]]); e = E[d["entry"]]
    gun = dict(model=d["entry"], mesh=e["lods"][0][0], group=d["group"], mount=d["mount"], body=e["tex"][0][1], body_norm=e["tex"][0][2],
               att=e["att"][0][1], att_norm=e["att"][0][2])
    if d.get("sec_group"):
        gun["sec_group"] = d["sec_group"]
    if d.get("extra"):
        gun["extra"] = d["extra"]
    key = "nr_" + s["weapon"]
    bg.GUNS[key] = gun
    bg.TARGETS[name] = (s["src"], "slave", key, s["opts"])
    r = bg.build(C.SD, out, name, E, OUT)
    return dict(body=r["body"], att=r["att"], mount=r["mount"])


def entry(name, s, r, E):
    e = E[s["src"]]; rows = ROWS[s["fac"]]; sprite = e["tex"][0][3]
    mount = {k: (list(v) if isinstance(v, list) else v) for k, v in r["mount"].items()}
    return dict(name=name, flag=e["flag"], lods=[(f"{OUT}{r.get('mesh', name)}_lod0.mesh", 6400)],
                tex=[(f, *r["body"], sprite) for f in rows], att=[(f, *r["att"], e["att"][0][3]) for f in rows],
                mounts=[mount], torch=e["torch"])


def build(names, out):
    E = entries(); os.makedirs(out, exist_ok=True); texio.save = save_tc; res = []
    for n in names:
        s = MODELS[n]
        r = (build_sib if s["how"] == "sib" else build_swap)(n, s, E, out)
        mp = os.path.join(out, f"{n}_lod0.mesh"); data = open(mp, "rb").read()
        for k in res:                                       # the eight looks share one mesh
            if k["name"].rsplit("_", 1)[0] == n.rsplit("_", 1)[0] and n.startswith("num_mil_"):
                first = k["lods"][0][0].split("/")[-1]
                if open(os.path.join(out, first), "rb").read() == data:
                    os.remove(mp); r["mesh"] = first[:-len("_lod0.mesh")]
                break
        res.append(entry(n, s, r, E))
    return res


def install(res):
    """our entries replaced or appended, nothing else touched"""
    t = C.rd(C.MDB)
    for e in res:
        count, span, all_ = modeldb.parse(t)
        old = [x for x in all_ if x["name"] == e["name"]]
        if old:
            a, b = old[0]["span"]; t = t[:a] + modeldb.emit(e).rstrip("\r\n") + t[b:]
        else:
            t = t.rstrip(" \r\n") + " \r\n" + modeldb.emit(e)
            t = t[:span[0]] + str(count + 1) + t[span[1]:]
    c, _, es = modeldb.parse(t)
    assert c == len(es) + 1 or c == len(es), (c, len(es))
    C.wr(C.MDB, t)


def main(argv):
    names = [a for a in argv if not a.startswith("-")] or list(MODELS)
    apply = "--apply" in argv
    out = os.path.join(C.SD, *OUT.strip("/").split("/")) if apply else os.path.join(STAGE, *OUT.strip("/").split("/"))
    if apply:
        C.game_closed()
    res = build(names, out)
    json.dump(res, open(os.path.join(STAGE if not apply else C.HERE, "models.json"), "w"), indent=1)
    if apply:
        install(res)
    print("models:", len(res), "installed" if apply else "staged")


if __name__ == "__main__":
    main(sys.argv[1:])
