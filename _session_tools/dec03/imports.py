"""Task 1: import every model the three notes name (plus transplant donors) as d3_<name>, commonwealth/slave/merc rows.
Riders used on foot get a None mount (ruling: riders on foot). usage: python -m dec03.imports [--apply]"""
import sys
from dec03.common import *
import medm_import as mi
from modeldb import parse

# name -> (mod, texture slot, extra/replacement mounts)
CREW = [dict(type="None", pskel="MTW2_Crew_Basilisk", sskel="", pri=["MTW2_Knife_Primary"], sec=[])]
FOOT_GUN = dict(type="None", pskel="MTW2_Fast_Musket", sskel="MTW2_Non_Shield_Fast", pri=["MTW2_Musket_Primary"],
                sec=["MTW2_Sword_Primary"])
# foot pistol: the only foot pistol rig is the undead's (mtw2_zomb_pistol) - the dismounted Sejmguard walked like
# zombies (user 2026-12-03). The human musket set instead: aim + fire the pistol, then the sword.
FOOT_PISTOL = dict(FOOT_GUN)
FOOT_SWORD = dict(type="None", pskel="MTW2_Swordsman", sskel="", pri=["MTW2_Sword_Primary"], sec=[])
O = "OiM2_1550"
# slots: never "saxons" (pike_merc_poland + vanilla attachments do not fit these meshes; dec03.retex, 2026-12-03)
MODELS = {
    # officers / generals
    "ataman": (O, "mongols", None), "doge": (O, "venice", None), "don_general": (O, "mongols", None),
    "don_captain": (O, "mongols", None), "grusia_cap": (O, "grusia", None), "gruzin": (O, "grusia", None),
    "king_euro": (O, "hre", None), "hetman_general": (O, "poland", None), "loui": (O, "france", None),
    "rotmistr": (O, "poland", None), "venger_captain": (O, "hungary", None), "tat_cap": (O, "timurids", None),
    "tat_gen": (O, "timurids", None),
    "roman_captain": ("DBM", "slave", None), "roman_general": ("DBM", "slave", ("add", [FOOT_SWORD])),
    "adv_dismounted_feudal_knights": ("CRPFR", "teutonic_order", None),
    # Burgher
    "pistolers1550": (O, "hre", ("set", CREW)),
    "avangard1550_p": (O, "france", None), "rondashier1550": (O, "saxons", None), "rundashir1550": (O, "byzantium", None),
    "swiss_guard1550": (O, "slave", None), "halberdier_1550": (O, "france", None), "swiss_guard_new": (O, "venice", None),
    "paveseir1550": (O, "venice", None), "nma_dragoons_new": (O, "bavaria", None), "dragoons_new": (O, "bavaria", None),
    "master_new": (O, "normans", None),
    "karabiners6": (O, "denmark", ("add", [FOOT_GUN])), "shevoleger1550": (O, "bavaria", ("add", [FOOT_GUN])),
    "lancer_1550": (O, "hre", None), "max_knights": (O, "hre", None), "knights_1550": (O, "hre", None),
    "black_reiters": (O, "hre", ("add", [FOOT_PISTOL])), "pikemen1550": (O, "moors", None),
    # Polish
    "vibranz": (O, "poland", None), "zholner_m": (O, "poland", None), "gorodovoi": (O, "poland", None),
    "draby_arquebus": (O, "poland", None), "arquebusiers_fr1550": (O, "france", None),
    "arquebusiers_ar1550": (O, "spain", None),
}


def name(src):
    return P + src.lower()


def build():
    t = rd(MODDB)
    have = {e["name"].lower() for e in parse(t)[2]}
    entries, files, warn = [], {}, []
    for src, (mod, slot, mounts) in MODELS.items():
        if name(src) in have:
            continue
        e = mi.import_model(mod, src, slot, name(src), FACS, DEST, files, warn)
        if mounts:
            how, ms = mounts
            e["mounts"] = [dict(m) for m in ms] if how == "set" else e["mounts"] + [dict(m) for m in ms]
        entries.append(e)
    return entries, files, warn


if __name__ == "__main__":
    apply = "--apply" in sys.argv
    entries, files, warn = build()
    for w in warn:
        print("warn:", w)
    print(f"{len(entries)} entries, {len(files)} files")
    if entries:
        backup(MODDB)
        n = mi.install(entries, files, BK, dry=not apply)
        print(("applied" if apply else "dry"), "modeldb count ->", n)
        if apply:
            from regional_batch.models import _fix_dds
            import json
            log = []
            for dst in files.values():
                _fix_dds(os.path.join(SD, dst), log)
            print(len(log), "dds headers fixed")
            mp = os.path.join(BK, "imports_manifest.json")
            old = json.load(open(mp)) if os.path.exists(mp) else {"names": [], "files": []}
            old["names"] = sorted(set(old["names"]) | {e["name"] for e in entries})
            old["files"] = sorted(set(old["files"]) | set(files.values()))
            json.dump(old, open(mp, "w"), indent=1)
