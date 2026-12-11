"""Knightly orders, convert area (2026-11-29): the weapon swaps (W) of roster.py with build_gunmen.
Model oc_<order>_<slot> = the base slot's first model + the recipe's weapon. Built in orders_build/_stage, copied to
data/unit_models/_Units/ss63_custom (build_gunmen's texture paths point there), modeldb entries appended.
A build that fails is reported in the manifest; the units area then stops with an assertion naming the missing model
(fail loud, no silent stand-in)."""
import os, sys, json, shutil, traceback
from orders_build.common import SD, BK, MODDB, FACS, rd, wr, load_manifest, save_manifest
from orders_build import roster as RS, models as MD
import medm_import as mi
import build_gunmen as bg
from modeldb import parse
from regional_batch.models import strip_entries

STAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_stage")
CUSTOM = "unit_models/_Units/ss63_custom"
NO_SEC_SWORD = ["MTW2_Sword_Primary"]
# recipe -> (GUNS key, donor dict for bg.GUNS or None when build_gunmen already has it, build opts)
RECIPES = {
    "musket": ("musket", None, {}),
    "halberd": ("ord_halberd", dict(model="ren_crpf_order_halberdiers", group="halberd primary_44", sec_group="halberd secondary_46"), {}),
    # spear bodies with neither shield nor sidearm (polearm_swap's fallback): the halberd alone, keep_shields path
    "halberd_nosec": ("ord_halberd_nosec", dict(model="ren_crpf_order_halberdiers", group="halberd primary_44",
                                                mount=dict(type="None", pskel="MTW2_Halberd_Primary", sskel="",
                                                           pri=["MTW2_Pike_primary"], sec=[])), {"keep_shields": True}),
    "xbow": ("ord_xbow", dict(model="medm_crossbow_militia", group="crossbow_26",
                              mount=dict(type="None", pskel="MTW2_Fast_Crossbow", sskel="MTW2_Non_Shield_Fast",
                                         pri=["MTW2_Crossbow_Primary"], sec=NO_SEC_SWORD)), {}),
    "bow": ("ord_bow", dict(model="luchniki", group="luk_01",
                            mount=dict(type="None", pskel="MTW2_Mass_Bowman", sskel="MTW2_Non_Shield",
                                       pri=["MTW2_Bowman_Primary"], sec=NO_SEC_SWORD)), {}),
    "bow_nosec": ("ord_bow_nosec", dict(model="luchniki", group="luk_01",
                                        mount=dict(type="None", pskel="MTW2_Mass_Bowman", sskel="",
                                                   pri=["MTW2_Bowman_Primary"], sec=[])), {"keep_shields": True}),
    # Templar macemen: no shield, five mace variants -> the last two stay as the sidearm, the rest take the bow (review)
    "bow_macesec": ("ord_bow", None, {"keep_shields": True, "prim_to_sec": 2}),
    "spear": ("ord_spear", dict(model="triarii", group="Short Spear_01",
                                mount=dict(type="None", pskel="MTW2_Spear", sskel="",
                                           pri=["MTW2_Spear_primary", "fs_test_shield"], sec=[])),
              {"keep_shields": True, "grip": True}),           # grip: the shaft where the body's own weapon sat (round 4)
    # round 2 (2026-11-29): a one-handed sword (shields stay), riders built on a foot body (lance, no sidearm: the body
    # has none), a spear for riders that keep their own sword, the Tsardoms Polish lancers' lance
    "sword": ("ord_sword", dict(model="crp_sgsw1_hre", group="sword primary_22",
                                mount=dict(type="None", pskel="MTW2_Slow_Swordsman", sskel="",
                                           pri=["MTW2_Sword_Primary", "fs_test_shield"], sec=[])), {"keep_shields": True}),
    # + the Oathkeeper knights' sword as the sidearm (user 2026-11-29: "can't we give them a sidearm?"): split into half
    # the body's primary (else shield) variants by build_gunmen's "sidearm" option; a body with its own sidearm keeps it
    "rider_lance": ("ord_rider_lance", dict(model="tw_oath_knight", group="gun_1", sec_group="secondary_1",
                                            mount=dict(type="Horse", pskel="MTW2_HR_Lance", sskel="MTW2_HR_Sword",
                                                       pri=["MTW2_HR_Lance_Primary", "fs_test_shield"],
                                                       sec=["MTW2_Sword_Primary", "fs_test_shield"])),
                    {"keep_shields": True, "sidearm": True, "grip": True}),
    # round 3 (user 2026-11-29: "Light cavalries shouldn't have lances but spears"; "oathkeeper light cavalry has no
    # weapon"): the Stradiots' cavalry spear + their sword as the sidearm; the engine's weapon name is
    # 'MTW2_HR_spear_Primary' (lower-case s) - 'MTW2_HR_Spear_Primary' drew no weapon at all
    "rider_spear": ("ord_rider_spear", dict(model="Stradiots", group="cav_spear_01", sec_group="sword_sidearm_01",
                                            mount=dict(type="Horse", pskel="MTW2_HR_Spear", sskel="MTW2_HR_Sword",
                                                       pri=["MTW2_HR_spear_Primary", "fs_test_shield"],
                                                       sec=["MTW2_Sword_Primary", "fs_test_shield"])),
                    {"keep_shields": True, "sidearm": True, "grip": True}),
    "lance_pl": ("ord_lance_pl", dict(model="om_dawnguard_pl_0", group="lance-1",
                                      mount=dict(type="Horse", pskel="MTW2_HR_Lance", sskel="MTW2_HR_Sword",
                                                 pri=["MTW2_HR_Lance_Primary", "fs_test_shield"],
                                                 sec=["MTW2_Sword_Primary", "fs_test_shield"])), {"keep_shields": True}),
    "musket_nosec": ("ord_musket_nosec", "copy:musket", {"keep_shields": True}),
    "xbow_nosec": ("ord_xbow_nosec", "copy:ord_xbow", {"keep_shields": True}),
    "twoh_nosec": ("ord_twoh_nosec", "copy:ord_twoh", {"keep_shields": True}),
    "twoh": ("ord_twoh", dict(model="om_teutonic_twoh_0", group="2h sword_47",
                              mount=dict(type="None", pskel="MTW2_2HSwordsman", sskel="MTW2_Non_Shield",
                                         pri=["MTW2_2HSwordsman_Primary"], sec=NO_SEC_SWORD)), {}),
}


def conv_name(order_id, slot, i=0):
    """the swap at position i of the slot's model list (batch 2, 2026-12-03: one per level of the base)"""
    return f"oc_{order_id}_{slot}" + (f"_{i}" if i else "")


def targets():
    """[(new model, order id, slot, recipe, base model)]"""
    names = MD.names()
    out = []
    for o in RS.ALL:
        for slot in RS.SLOT_IDS:
            for i, spec in enumerate(o["slots"][slot]):
                if spec[0] == "conv":
                    lv = spec[3] if len(spec) > 3 else 0
                    out.append((conv_name(o["id"], slot, i), o["id"], slot, spec[1], names[(o["id"], spec[2])][lv]))
    return out


def _register(E):
    L = {k.lower(): k for k in E}
    for key, donor, _o in RECIPES.values():
        if donor is None or isinstance(donor, str):
            continue
        e = E[L[donor["model"].lower()]]
        bg.GUNS[key] = dict(model=e["name"], mesh=e["lods"][0][0], group=donor["group"],
                            **({"sec_group": donor["sec_group"]} if donor.get("sec_group") else {}),
                            **({"mount": donor["mount"]} if donor.get("mount") else {}))
    for key, donor, _o in RECIPES.values():          # "copy:<GUNS key>": the same weapon with no sidearm
        if isinstance(donor, str):
            g = dict(bg.GUNS[donor.split(":", 1)[1]])
            g.pop("sec_group", None)
            m = dict(g.get("mount") or E[L[g["model"].lower()]]["mounts"][0])
            m.update(sskel="", sec=[])
            g["mount"] = m
            bg.GUNS[key] = g
    return L


def build(only=None):
    """Build every target (or the model names in `only`) into STAGE. Returns (records, failures)."""
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    L = _register(E)
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    recs, fails = [], {}
    bg.TARGETS.clear()
    for new, oid, slot, recipe, base in targets():
        if only is not None and new not in only:
            continue
        key, _d, opts = RECIPES[recipe]
        bg.TARGETS[new] = (L[base.lower()], "commonwealth", key, opts)
        try:
            try:
                man = bg.build(SD, STAGE, new)
            except AssertionError as ex:
                if "nowhere to put the secondary weapon" not in str(ex) or recipe + "_nosec" not in RECIPES:
                    raise
                key, _d, opts = RECIPES[recipe + "_nosec"]
                bg.TARGETS[new] = (L[base.lower()], "commonwealth", key, opts)
                man = bg.build(SD, STAGE, new)
            man["base"] = L[base.lower()]
            if slot in RS.NO_SHIELD:                  # round 3: no shield in hand on missile / two-hander / halberd units
                from orders_build import shields as OS
                import guns_mesh                      # (me_build: on the path once regional_batch.shields loads)
                mp = os.path.join(STAGE, f"{new}_lod0.mesh")
                tm = guns_mesh.Mesh(mp)
                if OS.strip_held(tm):
                    tm.save(mp)
            recs.append(man)
        except Exception as ex:
            fails[new] = f"{type(ex).__name__}: {ex}"
            traceback.print_exc(limit=2)
    json.dump({"recs": recs, "fails": fails}, open(os.path.join(STAGE, "manifest.json"), "w"), indent=1)
    return recs, fails


def _entry(man, E):
    b = E[man["base"]]
    sprite = man.get("sprite") or ""
    return {"name": man["name"], "flag": b["flag"], "lods": [(man["mesh"], 1000000)],
            "tex": [(f, man["body"][0], man["body"][1], sprite) for f in FACS],
            "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS], "mounts": [_mount(man)], "torch": b["torch"]}


def _mount(man):
    """a build that found no place for its sidearm draws no secondary weapon (no sword skeleton)"""
    m = dict(man["mount"])
    if man.get("sidearm") is False:
        m.update(sskel="", sec=[])
    return m


def apply(dry, only=None):
    recs, fails = build(only)
    msg = f"built {len(recs)}, failed {len(fails)}" + "".join(f"\n   FAIL {k}: {v}" for k, v in fails.items())
    if dry:
        return msg + " (dry: staged only)"
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    have = {k.lower() for k in E}
    new = [_entry(m, E) for m in recs if m["name"].lower() not in have]
    files = []
    os.makedirs(os.path.join(SD, CUSTOM), exist_ok=True)
    for m in recs:
        for f in os.listdir(STAGE):
            if f.startswith(m["name"] + "_"):
                shutil.copy2(os.path.join(STAGE, f), os.path.join(SD, CUSTOM, f))
                files.append(f"{CUSTOM}/{f}")
    tail_added = not rd(MODDB).endswith("\r\n")
    count = mi.install(new, {}, os.path.join(BK, "convert"), False) if new else len(E) + 1
    M = load_manifest()
    mm = M.setdefault("convert", {"names": [], "files": [], "fails": {}})
    mm.setdefault("tail_added", tail_added)
    mm["names"] = sorted(set(mm["names"]) | {e["name"] for e in new})
    mm["files"] = sorted(set(mm["files"]) | set(files))
    mm["fails"] = fails
    save_manifest(M)
    return msg + f"; installed {len(new)}, modeldb now {count}"


def built():
    """Converted model names that are installed (the units area uses these; missing ones fall back)."""
    return set(load_manifest().get("convert", {}).get("names", []))


def remove():
    M = load_manifest()
    mm = M.get("convert")
    if not mm:
        return "nothing to remove"
    wr(MODDB, strip_entries(rd(MODDB), mm["names"], mm.get("tail_added")))
    gone = 0
    for rel in mm["files"]:
        p = os.path.join(SD, rel)
        if os.path.exists(p):
            os.remove(p); gone += 1
    M.pop("convert")
    save_manifest(M)
    return f"removed {len(mm['names'])} entries, {gone} files"
