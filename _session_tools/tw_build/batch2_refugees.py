"""Batch 2 items 8 + 9 (user 2026-12-03): the models of the Elven / Orc Refugees (units: batch2_units.py, recruit lines:
batch2_recruit.py, contact gate: script/ss63/refugees.nut). Ledger .superpowers/sdd/2026-12-03-batch2/progress.md.
  * bearers: the Polish banner (flag_knight_poland) held by the Aldmeri captain of each colour (bearer_ald_<colour>_poland)
    and by the Orsinium bodyguard (bearer_orsin_poland) - dec03.bearers (the hussar banner technique on any human rig).
    The refugees carry only these: no Commonwealth officers.
  * tw_orsinium_xbow: the Orsinium warrior with the Yrch (Isengard) crossbow of me_uruk_crossbow (build_gunmen recipe:
    crossbow replaces the axe/sword, the sidearm goes where the shield was).
Re-runnable: our entries are dropped from the modeldb and rebuilt.
usage: python batch2_refugees.py [--apply] | --remove      backup: data/_backup_tw_batch2_2026-12-03 (modeldb, once)"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.dirname(HERE)
sys.path[:0] = [HERE, ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")]
import tw_common as tc
from dec03 import bearers as B
import build_gunmen as bg
from modeldb import parse
from batch2_polish import drop_models, BACKUP

mi = tc.mi
SD = tc.SD
MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
COLOURS = ["black", "red", "blue", "green"]
BODIES = {f"ald_{c}": f"tw_aldmeri_captain_{c}" for c in COLOURS}
BODIES["orsin"] = "tw_orsinium_bodyguard"
FLAG = "poland"
XBOW = ("tw_orsinium_xbow", "tw_orsinium_warriors", "me_uruk_crossbow", "crossbow1")
CUSTOM = "unit_models/_Units/ss63_custom"
NAMES = [f"bearer_{t}_{FLAG}" for t in BODIES] + [XBOW[0]]
B.OUT = "unit_models/_Units/ss63_batch2/bearers"


def bearer_name(colour_or_orc):
    return f"bearer_{'orsin' if colour_or_orc == 'orc' else 'ald_' + colour_or_orc}_{FLAG}"


def build(write=True):
    B.BODIES.update(BODIES)
    out = B.build({t: {(FLAG, False)} for t in BODIES}, write=write)
    E = {e["name"]: e for e in parse(tc.rd(MDB))[2]}
    de = E[XBOW[2]]
    bg.GUNS["xbow_yrch"] = dict(model=de["name"], mesh=de["lods"][0][0], group=XBOW[3],
                                mount=dict(type="None", pskel="MTW2_Fast_Crossbow", sskel="MTW2_Non_Shield_Fast",
                                           pri=["MTW2_Crossbow_Primary"], sec=["MTW2_Sword_Primary"]))
    bg.TARGETS[XBOW[0]] = (XBOW[1], "commonwealth", "xbow_yrch")
    stage = os.path.join(SD, *CUSTOM.split("/")) if write else os.path.join(HERE, "_stage_refugees")
    os.makedirs(stage, exist_ok=True)
    r = bg.build(SD, stage, XBOW[0])
    se = E[XBOW[1]]
    facs = ("commonwealth", "merc", "slave")
    out.append({"name": XBOW[0], "flag": se["flag"], "lods": [(r["mesh"], 6400)],
                "tex": [(f, r["body"][0], r["body"][1], r["sprite"]) for f in facs],
                "att": [(f, r["att"][0], r["att"][1], 0) for f in facs],
                "mounts": [r["mount"]], "torch": se["torch"]})
    print(f"{XBOW[0]}: mount {r['mount']['pskel']}/{r['mount']['sskel']}, sidearm {r.get('sidearm')}")
    return out


def main():
    if "--remove" in sys.argv:
        drop_models(NAMES)
        print("removed", NAMES)
        return
    apply = "--apply" in sys.argv
    if apply:
        os.makedirs(BACKUP, exist_ok=True)
        drop_models(NAMES)
    out = build(write=apply)
    if apply:
        mi.install(out, {}, BACKUP, False)
    print("models:", [e["name"] for e in out], "" if apply else "(dry)")


if __name__ == "__main__":
    main()
