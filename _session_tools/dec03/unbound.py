"""User 2026-12-03 (Sejmguard on horse "glitching in the armpit"): some OiM meshes carry drawn vertices bound to no
bone (bone index 255, weights 0) - reiters_old has 12 at the armpits; gruzin, loui, tat_cap, lancer_1550 a few. Each
gets the bone indices + weights of the nearest properly bound drawn vertex. Every .mesh under the batch folder
(unit_models/_Units/ss63_dec03, grafts and banner holders included) is patched in place (backup under BK/unbound/).
usage: python -m dec03.unbound [--apply]"""
import sys
from dec03.common import *
import numpy as np
import guns_mesh


def fix(path, write):
    m = guns_mesh.Mesh(path)
    B = m.bone_idx()
    used = np.array(sorted({i for g in m.groups if len(g.tris) > 1 for t in g.tris for i in t}))
    bad = [i for i in used if B[i, 2] == 255]
    if not bad:
        return 0
    good = np.array([i for i in used if B[i, 2] != 255])
    P = m.positions()
    rest = bytearray(m.rest)
    wo, bo = m.arr_offs[1] + 4, m.arr_offs[3] + 4
    for i in bad:
        j = good[np.argmin(((P[good] - P[i]) ** 2).sum(1))]
        rest[wo + 8 * i:wo + 8 * i + 8] = rest[wo + 8 * j:wo + 8 * j + 8]
        rest[bo + 4 * i:bo + 4 * i + 4] = rest[bo + 4 * j:bo + 4 * j + 4]
    if write:
        rel = os.path.relpath(path, SD).replace(os.sep, "__")
        bk = os.path.join(BK, "unbound", rel)
        if not os.path.exists(bk):
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            shutil.copy2(path, bk)
        m.rest = bytes(rest)
        m.save(path)
        B2 = guns_mesh.Mesh(path).bone_idx()
        assert not (B2[used, 2] == 255).any(), path
    return len(bad)


if __name__ == "__main__":
    write = "--apply" in sys.argv
    root = os.path.join(SD, *DEST.split("/"))
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.lower().endswith(".mesh"):
                n = fix(os.path.join(dp, f), write)
                if n:
                    print(f"{n:3d} unbound -> fixed" if write else f"{n:3d} unbound", os.path.relpath(os.path.join(dp, f), root))
