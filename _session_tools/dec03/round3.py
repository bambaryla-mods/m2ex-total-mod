"""User battle-check round 3 + final-review fixes (2026-12-03).
User: crews hold pistols; Army Handguns "ride" underground; Army Handguns/Longswords/Pikes carry knight bearers; the
black Burgher militia is ugly (originals back); Sejmguard foot + horse glitch (pistol rigs) -> OiM long guns;
Polish Light Spears carry halberds (rename); Light Two-Handers have no two-hander; Light/Medium Horse look alike.
Review: #3 Heavy Spears pike phalanx on a halberd rig, #5 shield values vs models, #6 weapon types vs rigs,
#8 stray second {Reiksguard_descr_short}.
usage: python -m dec03.round3 [--apply]"""
import sys
from dec03.common import *
from dec03 import graft as G
from dec03 import burgher as BG
from dec03.burgher import set_text
from modeldb import parse
from m2mesh import Mesh

CREW = dict(type="None", pskel="MTW2_Crew_Basilisk", sskel="", pri=["MTW2_Knife_Primary"], sec=[])
HORSE_SWORD = dict(type="Horse", pskel="MTW2_HR_Sword", sskel="", pri=["MTW2_Sword_Primary", "fs_test_shield"], sec=[])
PROMOTE = {     # out -> (source, mount): the sidearm becomes the only weapon, the old primary is hidden
    P + "crew1550": (P + "pistolers1550", CREW),
    P + "polnobles_sw": ("prot_polish_nobles_poland", HORSE_SWORD),
    P + "polretainer2_sw": ("prot_polish_retainer2_poland", HORSE_SWORD),
    P + "polguard_sw": ("prot_polish_guard_poland", HORSE_SWORD),
}
FOOT = [P + "karabiners6", P + "shevoleger1550"]          # rider models Army Handguns use on foot -> *_foot (None row only)
GUN = [("primaryactive0", "primaryactive0", None)]
GRAFTS = {      # out -> (target, donor, mount donor)
    P + "reiters_carbine": (P + "black_reiters", P + "dragoons_new", P + "dragoons_new"),
    P + "reiters_musket": (P + "black_reiters", P + "arquebusiers_fr1550", P + "arquebusiers_fr1550"),
}
TWOH = {"pospolite_swords1": P + "pos_swords1_twoh", "pospolite_swords2": P + "pos_swords2_twoh"}
ARMY_FOOT = {"Swordsmen of Empire Hv": "mas", "Ostland spearman": "kar", "Burgher City Handguns": "kar"}
BEARER_BODIES = {"mas": P + "master_new", "kar": P + "karabiners6"}
ARMY_FLAGS = [("extra_2", False), ("lubeck", True), ("poland", True)]

# EDU: unit -> {line: value}; "models": soldier + armour_ug_models (padded with the last)
EDU_FIX = {
    "Reiksguard": {"models": [P + "reiters_carbine"], "stat_pri_armour": "29, 24, 0, metal"},
    "dismounted Reiksguard": {
        "models": [P + "reiters_musket"],
        "stat_pri": "16, 2, musket_bullet, 200, 15, missile, missile_gunpowder, piercing, none, musket_shot_set, 0, 1"},
    "Polish Light Horse": {"models": ["pospolite_mounted_sw0", "pospolite_mounted_sw1"]},
    # the note's pairs are armour upgrades (user: "i want it as i wrote it"); the look battles start at armour 0
    "Polish Medium Horse": {"models": ["pospolite_mounted_sw1", "pospolite_mounted_sw2"]},
    "Polish Heavy Horse": {"models": ["pospolite_mounted_sw2", "pospolite_mounted_sw3"]},
    "Polish Light Halberds": {"models": [P + "pos_swords1_twoh", P + "pos_swords2_twoh"]},
    "Polish Swordsmen of Empire mounted": {
        "models": [P + "polnobles_sw", P + "polretainer2_sw", P + "polguard_sw", P + "polguard_sw"]},
    # review #3: halberd rig -> no pike phalanx
    "Polish Heavy Spears": {"attributes": "sea_faring, hide_forest, hardy, can_withdraw, mercenary_unit",
                            "formation": "1, 1, 2, 2, 5, square, phalanx", "stat_pri_attr": "spear, spear_bonus_8",
                            "stat_pri_armour": "25, 26, 0, metal"},
    # review #6: spear model, no shield
    "Polish Swordsmen of Empire": {"stat_pri": "24, 10, no, 0, 0, melee, melee_blade, piercing, spear, 0, 1",
                                   "stat_pri_attr": "spear, spear_bonus_4", "formation": "1, 1, 2, 2, 5, square",
                                   "stat_pri_armour": "13, 24, 0, metal"},
    "Polish Medium Swords": {"stat_pri": "25, 19, no, 0, 0, melee, melee_blade, slashing, sword, 30, 1",
                             "stat_pri_attr": "no", "stat_pri_armour": "17, 17, 5, metal"},
    # review #5: shield value follows the model (lost shield -> defence + half of it, at most +10)
    "Polish Light Spears": {"stat_pri_armour": "9, 12, 0, metal"},
    "Polish Pikes": {"stat_pri_armour": "13, 15, 0, metal"},
    "Polish Heavy Crossbows": {"stat_pri_armour": "20, 18, 0, flesh"},
    "Halberdmen": {"stat_pri_armour": "18, 15, 0, metal"},
    # "nma_dragoons_new --> rundashir1550 with same musket" = an upgrade chain (user 2026-12-03)
    "Burgher Town Watch": {"stat_pri_armour": "11, 11, 0, metal", "models": [P + "nma_dragoons_new", P + "townwatch"]},
    "Burgher City Handguns": {"models": [P + "karabiners6_foot", P + "shevoleger1550_foot"],
                              "stat_pri_armour": "14, 11, 0, metal"},
    "Swordsmen of Empire mounted": {"stat_pri_armour": "14, 23, 0, metal"},
    "Swordsmen of Empire mounted Hv": {"stat_pri_armour": "17, 26, 0, metal"},
}
TEXT = {
    "Prot_Polish_Light_Spears": "Polish Light Halberds",
    "Reiksguard_descr": "The Sejm's guard rides in black armour. Each man fires his carbine once at close range and "
                        "then charges home with the sword.\\n\\nIn peace, their role is to protect the Sejm assemblies, "
                        "to ensure the safety of decision processes.",
    "Reiksguard_descr_short": "Elite carbine cavalry.",
    "dismounted_Reiksguard_descr": "The Sejm's guard on foot, in black armour, with the musket and the sword.\\n\\n"
                                   "In peace, their role is to protect the Sejm assemblies, to ensure the safety of "
                                   "decision processes.",
    "dismounted_Reiksguard_descr_short": "Elite musket infantry.",
}


def _p(rel):
    return os.path.join(SD, *rel.replace("\\", "/").split("/"))


def degenerate(g):
    v = g.tris[0][0]
    g.tris = [(v, v, v)]


def promote(out, src, mount, E):
    e = E[src]
    lods = []
    for i, (rel, d) in enumerate(e["lods"]):
        m = Mesh(_p(rel))
        hid = up = 0
        for g in m.groups:
            if g.cat.lower().startswith("primaryactive"):
                g.cat = "noprimary"; degenerate(g); hid += 1
        for g in m.groups:
            if g.cat.lower().startswith("secondaryactive"):
                g.cat = "primaryactive" + g.cat[len("secondaryactive"):]; up += 1
        assert hid and up, (src, hid, up)
        dst = f"{DEST}/promote/{out}_lod{i}.mesh"
        os.makedirs(os.path.dirname(_p(dst)), exist_ok=True)
        m.save(_p(dst))
        lods.append((dst, d))
    ne = {k: v for k, v in e.items() if k != "span"}
    ne.update(name=out, lods=lods, mounts=[dict(mount)])
    return ne


def twoh():
    """polish_light_fix's two-hander build (Teutonic 2h sword_47 where the weapon is, held shields stripped)"""
    import polish_light_fix as PLF
    PLF.BODIES = dict(TWOH)
    recs = PLF.build_models()
    out = []
    for man, src in recs:
        for f in os.listdir(PLF.STAGE):
            if f.startswith(man["name"] + "_"):
                shutil.copy2(os.path.join(PLF.STAGE, f), os.path.join(PLF.CUSTOM, f))
        out.append({"name": man["name"], "flag": src["flag"], "lods": [(man["mesh"], 1000000)],
                    "tex": [(f, man["body"][0], man["body"][1], "") for f in FACS],
                    "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS],
                    "mounts": [man["mount"]], "torch": src["torch"]})
    return out


def models():
    import medm_import as mi
    import dec03.bearers as BR
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    new = []
    for out, (src, mount) in PROMOTE.items():
        if out not in E:
            new.append(promote(out, src, mount, E))
    for n in FOOT:
        if n + "_foot" not in E:
            e = {k: v for k, v in E[n].items() if k != "span"}
            e.update(name=n + "_foot", mounts=[dict(m) for m in E[n]["mounts"] if m["type"].lower() == "none"])
            assert e["mounts"], n
            new.append(e)
    for out, (t, d, md) in GRAFTS.items():
        if out not in E:
            new.append(G.graft(t, d, GUN, out, E[md]["mounts"], E=E, write=True))
    if not all(v in E for v in TWOH.values()):
        new += twoh()
    BR.BODIES.update(BEARER_BODIES)
    have = {k.lower() for k in E}
    new += [e for e in BR.build({tag: set(ARMY_FLAGS) for tag in set(ARMY_FOOT.values())}, write=True)
            if e["name"].lower() not in have]
    if new:
        print("modeldb +", [e["name"] for e in new], "->", mi.install(new, {}, BK, False))


def edu():
    t = rd(EDU)
    # the black Burgher militia back to the original colours, crews off the pistolers
    t = re.sub(r"\b(" + P + r"\w+?)_blk\b", r"\1", t)
    t = re.sub(r"\b" + P + r"pistolers1550\b", P + "crew1550", t)
    for u, spec in EDU_FIX.items():
        s, e = edu_block(t, u)
        b = t[s:e]
        for k, v in spec.items():
            if k != "models":
                b = set_line(b, k, v)
        if "models" in spec:
            ms = spec["models"]
            n = len([x for x in get_line(b, "armour_ug_levels").split(",") if x.strip()])
            ms = (ms + [ms[-1]] * n)[:n]
            sold = get_line(b, "soldier").split(",")
            b = set_line(b, "soldier", ", ".join([ms[0]] + [x.strip() for x in sold[1:]]))
            b = set_line(b, "armour_ug_models", ", ".join(ms))
        t = t[:s] + b + t[e:]
    for u, tag in ARMY_FOOT.items():      # foot bearers on the unit's own body
        s, e = edu_block(t, u)
        b = re.sub(r"(?m)^officer[ \t]+\S+[ \t]*\r?\n", "", t[s:e])
        offs = "".join(f"officer          bearer_{tag}_{'s_' if sm else ''}{fk}\r\n" for fk, sm in ARMY_FLAGS)
        b = re.sub(r"(?m)^(soldier[^\r\n]*\r?\n)", lambda m: m.group(1) + offs, b, count=1)
        t = t[:s] + b + t[e:]
    wr(EDU, t)


def text():
    t = rd(UNITS_TXT, "utf-16")
    t, n = re.subn(r"\{Reiksguard_descr_short\}Excellent heavy cavalry\r?\n", "", t, count=1)
    print("stray Reiksguard_descr_short removed:", n)
    for k, v in TEXT.items():
        t = set_text(t, k, v)
    wr(UNITS_TXT, t, "utf-16")


if __name__ == "__main__":
    if "--apply" not in sys.argv:
        print(__doc__); sys.exit(0)
    for p in (EDU, UNITS_TXT, MODDB):
        backup(p)
    models()
    edu()
    text()
