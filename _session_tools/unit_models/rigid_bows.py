"""TESTWUP archers: black spikes from the hands to the boots (2026-12-10, user screenshots on Pospolite Bows' High Rock
top look; same on Fast_Shortbowman_String and Fast_Longbowman_String). Their bow groups bind the bow limbs/string to
bones 20/21 (bowoffset/bowstring) and the right-hand arrow piece partly to 22 (sling); the game's bow animations do not
put those bones where these meshes expect, so the pieces stretch away from the hands.
Fix (the Rangers' way, bow bound to the hand only): in bow/arrow groups, 20/21 -> 16 (left hand), 22 -> 12 (right hand),
single bone weight 1. The string no longer draws back when shooting; nothing stretches.
usage: python rigid_bows.py [--apply]     (backs up each mesh once as <mesh>.before_rigidbow)"""
import os, sys, shutil
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh

DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data"))
D = "unit_models/_Units/tw_testwup/"
REMAP = {20: 16, 21: 16, 22: 12}


def find_meshes():
    """every TESTWUP mesh whose bow/arrow groups use bones 20-22 (primaryactive / shieldactive 'strela')"""
    out = {}
    root = os.path.join(DATA, *D.split("/"))
    for dp, _, fs in os.walk(root):
        for f in fs:
            if not f.endswith("_lod0.mesh"):
                continue
            p = os.path.join(dp, f)
            try:
                m = Mesh(p + ".before_rigidbow" if os.path.exists(p + ".before_rigidbow") else p)
            except Exception:
                continue
            B = m.bone_idx()
            gs = []
            for g in m.groups:
                if not g.cat.lower().startswith(("primaryactive", "shieldactive")):
                    continue
                vs = {v for t in g.tris for v in t}
                if any(int(B[v][2]) in REMAP or (int(B[v][1]) in REMAP and B[v][1] != 255) for v in vs):
                    gs.append(g.name)
            if gs and len(B) and len(bone_names(p)) == 29:
                out[p] = gs
    return out


def bone_names(p):
    import re
    return re.findall(rb"bone_[A-Za-z0-9_]+", open(p, "rb").read())


def fix(m, groups):
    B = m.bone_idx().copy(); W = np.frombuffer(m.array(1), '<f4').reshape(-1, 2).copy()
    vs = sorted({v for g in m.groups if g.name in groups and g.cat.lower().startswith(("primaryactive", "shieldactive"))
                 for t in g.tris for v in t})
    n = 0
    for v in vs:
        b1, b2, w1 = int(B[v][2]), int(B[v][1]), float(W[v][0])
        if b1 not in REMAP and b2 not in REMAP:
            continue
        # the dominant bone decides the hand; one bone, weight 1
        main = b1 if (w1 >= 0.5 or b2 == 255) else b2
        B[v][2] = REMAP.get(main, main); B[v][1] = 0; W[v] = (1.0, 0.0)
        n += 1
    rest = bytearray(m.rest)
    a1, a3 = m.arr_offs[1] + 4, m.arr_offs[3] + 4
    rest[a1:a1 + 8 * m.N] = W.astype('<f4').tobytes()
    rest[a3:a3 + 4 * m.N] = B.astype('u1').tobytes()
    m.rest = bytes(rest)
    return n, len(vs)


def main(apply):
    for p, groups in sorted(find_meshes().items()):
        src = p + ".before_rigidbow" if os.path.exists(p + ".before_rigidbow") else p
        m = Mesh(src)
        n, tot = fix(m, groups)
        print(f"{os.path.relpath(p, DATA)}: {groups} {n}/{tot} vertices rebound")
        if apply:
            if not os.path.exists(p + ".before_rigidbow"):
                shutil.copy2(p, p + ".before_rigidbow")
            m.save(p)
            assert Mesh(p).tobytes() == open(p, 'rb').read()
    print("written" if apply else "dry run")


if __name__ == "__main__":
    main("--apply" in sys.argv)
