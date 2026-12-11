"""Long mail skirt stretching between the legs (2026-12-10, user screenshot of Pospolite Bows' High Rock top look:
"stretchy legs"). The TESTWUP High Rock body binds the skirt's lower rows 100% to the CALF bones, so on a stride the
hem follows the back calf and the panel between the legs tears into a sheet.
Fix (classic robe weighting): every Body vertex below SKIRT_Y is bound to the two THIGHS only, blended by side:
x = 0 -> 50/50, |x| >= HALF -> its own thigh. No calf, so the hem swings with the thighs.
Vertex layout (checked): bone ids byte 2 (first) and byte 1 (second); weights array (w_first, w_second).
usage: python skirt_reweight.py [--apply]     (backs up each mesh once as <mesh>.before_skirt)"""
import os, sys, shutil, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh

DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data"))
DIR = os.path.join(DATA, "unit_models", "_Units", "tw_testwup", "breton")
MESHES = ["bbwm_lod0.mesh", "bswm_lod0.mesh", "bpkm_lod0.mesh"]   # High Rock archer, swordsman, halberdier (foot)
SKIRT_Y = -0.2          # skirt below the hips (waist rows above keep their pelvis/thigh weights)
HALF = 0.2              # |x| at which a vertex belongs fully to its own side's thigh
THIGH_POS, THIGH_NEG = 1, 17     # +x side thigh (calf 2), -x side thigh (calf 18) - measured on bbwm


def reweight(m):
    P, B = m.positions(), m.bone_idx().copy()
    W = np.frombuffer(m.array(1), '<f4').reshape(-1, 2).copy()
    body = sorted({v for g in m.groups if g.cat == "Body" for t in g.tris for v in t})
    # sanity: the sides are where we measured them
    assert P[B[:, 2] == THIGH_POS][:, 0].mean() > 0 > P[B[:, 2] == THIGH_NEG][:, 0].mean()
    n = 0
    for v in body:
        x, y = P[v, 0], P[v, 1]
        if y >= SKIRT_Y:
            continue
        wpos = float(np.clip(0.5 + 0.5 * x / HALF, 0.0, 1.0))
        B[v, 2], B[v, 1] = THIGH_POS, THIGH_NEG
        W[v] = (wpos, 1.0 - wpos)
        n += 1
    rest = bytearray(m.rest)
    a1, a3 = m.arr_offs[1] + 4, m.arr_offs[3] + 4
    rest[a1:a1 + 8 * m.N] = W.astype('<f4').tobytes()
    rest[a3:a3 + 4 * m.N] = B.astype('u1').tobytes()
    m.rest = bytes(rest)
    return n, len(body)


def main(apply):
    for f in MESHES:
        p = os.path.join(DIR, f)
        src = p + ".before_skirt" if os.path.exists(p + ".before_skirt") else p   # re-runs start from the original
        m = Mesh(src)
        n, tot = reweight(m)
        print(f"{f}: {n} of {tot} body vertices -> thigh blend")
        if apply:
            if not os.path.exists(p + ".before_skirt"):
                shutil.copy2(p, p + ".before_skirt")
            m.save(p)
            r = Mesh(p)
            assert r.N == m.N and r.tobytes() == open(p, 'rb').read()
    print("written" if apply else "dry run")


if __name__ == "__main__":
    main("--apply" in sys.argv)
