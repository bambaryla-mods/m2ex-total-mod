"""One-off recovery (2026-11-24): re-install the protectorate battle models into the modeldb.
polearm_test_units.py --remove restored a whole-file modeldb backup taken before Tasks 8/10, which dropped the 557
imported prot_* models and the 116 halberd/pike conversions. This replays protectorate_build.main()'s model part only
(the same calls, same names); EDU/EDB/text are NOT touched. usage: python recover_prot_models.py [--dry]"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "unit_models"))
import protectorate_build as pb
import medm_import as mi
from modeldb import parse


def main(dry):
    P = pb.plan()
    files, warn, entries, seen = {}, [], [], set()
    for u in P["units"]:
        for m, nm in zip(u["models"], u["src_models"]):
            if nm.startswith("prot_") and nm not in seen and pb.model_name(m, u["medm_slot"]) == nm:
                seen.add(nm); entries.append(mi.import_model("MEDM_1185", m, u["medm_slot"], nm, pb.FACS, pb.DEST, files, warn))
    mdb = os.path.join(pb.SD, "unit_models", "battle_models.modeldb")
    have = {e["name"].lower() for e in parse(pb.rd(mdb))[2]}
    entries = [e for e in entries if e["name"].lower() not in have]
    bk = os.path.join(pb.SD, "_backup_recovery_2026-11-24")
    print(f"models to import {len(entries)}; modeldb -> {mi.install(entries, files, bk, dry)}")
    if dry:
        print("DRY RUN"); return
    import polearm_swap
    stage, custom = os.path.join(pb.BK, "stage"), os.path.join(pb.SD, "unit_models", "_Units", "ss63_custom")
    os.makedirs(stage, exist_ok=True)
    E = {e["name"]: e for e in parse(pb.rd(mdb))[2]}
    conv = []
    for u in P["units"]:
        for src in (u["src_models"] if u["convert"] else []):
            out = f"{src}_{u['convert']}"
            if out in E or any(e["name"] == out for e in conv):
                continue
            man = polearm_swap.convert(src, u["convert"], out, stage, faction="commonwealth")
            for f in os.listdir(stage):
                if f.startswith(out):
                    shutil.copy2(os.path.join(stage, f), os.path.join(custom, f))
            conv.append({"name": out, "flag": E[src]["flag"], "lods": [(man["mesh"], 1000000)],
                         "tex": [(f, man["body"][0], man["body"][1], "") for f in pb.FACS],
                         "att": [(f, man["att"][0], man["att"][1], 0) for f in pb.FACS], "mounts": [man["mount"]], "torch": E[src]["torch"]})
    if conv:
        print("converted", len(conv), "->", mi.install(conv, {}, bk, False))


if __name__ == "__main__":
    main("--dry" in sys.argv)
