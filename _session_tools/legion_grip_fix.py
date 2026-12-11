"""2026-12-06 (user: "Militia legion infantry dont hold swords in hand but in front of their hands").
legion_assets.graft measured the target's right hand AFTER the primary weapon swap; on looks without a native
secondary (watch, aux, triarii, praet) the replaced weapon's orphaned vertices then counted as "right hand" and every
grafted sidearm (gladius, halberd sidearm, axe, mounted skirmisher spear) landed ~0.3 m in front of the hand.

Fix in place: the true hand = bone-12 vertices used by non-weapon groups. The reference is legion_hastati_inf (gladius
grafted hastati -> hastati, so exactly the donor's grip). Per look, corr = ref - the look's own inf gladius offset;
every secondaryactive vertex bound to the hand/weapon bones (12, 20) in that look's meshes moves by corr.
Idempotent (corr ~ 0 after a run). Backups: <mesh>.bak_grip_2026-12-06.
usage: python -I legion_grip_fix.py [--apply]"""
import glob, os, shutil, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
sys.path.insert(0, HERE)
from m2mesh import Mesh  # noqa: E402
from comments_models3 import write_vertex  # noqa: E402

D = os.path.join(HERE, "..", "data", "unit_models", "_Units", "ss63_legion")
W = ("primaryactive", "secondaryactive")
APPLY = "--apply" in sys.argv


def true_rhand(m):
    B, P = m.bone_idx(), m.positions()
    used = {i for g in m.groups if not g.cat.lower().startswith(W) for t in g.tris for i in t}
    h = [i for i in used if B[i, 2] == 12]
    assert len(h) > 20
    return P[h].mean(0)


def sidearm(m, cat="secondaryactive"):
    B = m.bone_idx()
    return sorted({i for g in m.groups if g.cat.lower().startswith(cat) for t in g.tris for i in t if B[i, 2] in (12, 20)})


def rel(m, cat="secondaryactive"):
    vs = sidearm(m, cat)
    return m.positions()[vs].min(0) - true_rhand(m)


ref = rel(Mesh(os.path.join(D, "legion_hastati_inf_lod0.mesh")))
ref_pri = rel(Mesh(os.path.join(D, "legion_hastati_inf_lod0.mesh")), "primaryactive")
looks = sorted({os.path.basename(p).split("_")[1] for p in glob.glob(os.path.join(D, "legion_*_inf_lod0.mesh"))})
for look in looks:
    inf = Mesh(os.path.join(D, f"legion_{look}_inf_lod0.mesh"))
    corr = ref - rel(inf)
    pri_off = rel(inf, "primaryactive") - ref_pri
    print(f"{look:10s} sidearm corr {np.round(corr, 3)}  (javelin vs ref {np.round(pri_off, 3)})")
    if np.linalg.norm(corr) < 0.05:
        continue
    for p in sorted(glob.glob(os.path.join(D, f"legion_{look}_*_lod*.mesh"))):
        m = Mesh(p)
        vs = sidearm(m)
        if not vs:
            continue
        P = m.positions()
        for v in vs:
            write_vertex(m, v, 2, (P[v] + corr).astype("<f4").tobytes())
        print(f"   {os.path.basename(p)}: {len(vs)} vertices moved")
        if APPLY:
            if not os.path.exists(p + ".bak_grip_2026-12-06"):
                shutil.copy2(p, p + ".bak_grip_2026-12-06")
            open(p, "wb").write(m.tobytes())
print("applied" if APPLY else "[DRY RUN]")
