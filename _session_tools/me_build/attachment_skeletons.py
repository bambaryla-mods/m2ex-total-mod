"""Every skeleton a modeldb entry names - primary, secondary AND the weapon attachment skeletons listed under them -
must exist in SS6.3's animation DB, or the battle dies ('Model me_crag_dual uses attachment skeleton
MTW2_Goblin_Sword_Primary which does not exist', look-check 2026-11-24). The DaC import only checked primary/secondary.
- missing(): {skeleton: [models]} not in skeletons.idx (case-insensitive, as the attachment lookup is);
- apply(): merges the ones DaC has (anim_merge_dac.apply: skeleton + its clips) and respells the rest per MAP.
usage: python attachment_skeletons.py [--dry]      backups: data/_backup_me_anim_2026-11-24, _backup_me_lookcheck_2026-11-24"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
from modeldb import parse, emit
import dac_import as di

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24")
MAP = {"MTW2_Mace1_Primary": "MTW2_Mace_Primary"}       # in no mod at hand; SS6.3's own protectorate models used it
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def missing():
    case = di.ss_skeleton_case()
    out = {}
    for e in parse(rd(DB))[2]:
        for q in e["mounts"]:
            for s in [q["pskel"], q["sskel"]] + q["pri"] + q["sec"]:
                if s and s.lower() not in case:
                    out.setdefault(s, []).append(e["name"])
    return out


def apply(dry):
    import anim_merge_dac as am
    M = missing()
    ds, _ = am._db(am.DA)
    dac = {am.key(r) for r in ds.recs}
    merge = sorted(s for s in M if s.lower() in dac)
    remap = sorted(s for s in M if s in MAP)
    left = sorted(set(M) - set(merge) - set(remap))
    print(f"missing {len(M)}: merge from DaC {merge}, respell {remap}, unresolved {left}", "(dry)" if dry else "")
    if left:
        raise SystemExit(f"no source for {left}")
    if dry:
        return
    if merge:
        am.apply(merge)
    if remap:
        os.makedirs(BACKUP, exist_ok=True)
        dst = os.path.join(BACKUP, "battle_models.before_attachment_skeletons.modeldb")
        if not os.path.exists(dst):
            shutil.copy2(DB, dst)
        t = rd(DB)
        for e in sorted(parse(t)[2], key=lambda e: -e["span"][0]):     # bottom-up keeps earlier spans valid
            hit = False
            for q in e["mounts"]:
                for k in ("pri", "sec"):
                    new = [MAP.get(s, s) for s in q[k]]
                    hit |= new != q[k]
                    q[k] = new
                for k in ("pskel", "sskel"):
                    if q[k] in MAP:
                        q[k], hit = MAP[q[k]], True
            if hit:
                s, end = e["span"]
                t = t[:s] + emit(e) + t[end:]
        open(DB, "w", encoding="latin-1", newline="").write(t)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
