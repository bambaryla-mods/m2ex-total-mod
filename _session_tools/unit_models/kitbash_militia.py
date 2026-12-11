"""Support Infantry tier 1: MEDM Infantry Militia (light_men_at_armn) with a sword in every hand.
MEDM's modeldb defines light_men_at_armn TWICE; the game uses the FIRST (2sergea26_swordsmen: axe + 2 maces, its UVs
match cs_Peasan2_Padded). The second (2sergean2_swordsmen) has longswords but a body UV layout that does NOT match the
texture (garbled body in game). So: take the first mesh, append the second mesh's longsword_01/02 vertices (their UVs
are on the attachment half and both entries use the same ns_attachments sheet, so they stay valid), shift the hand-bound
ones by the difference of the two axes' centroids, and point the axe/mace groups at the swords. Group count unchanged.
usage: python kitbash_militia.py <MEDM data dir> <out .mesh>"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh

def build(medm_data, out):
    d = os.path.join(medm_data, "unit_models", "_Units", "EN_Lmail_Hmail")
    tm = Mesh(os.path.join(d, "2sergea26_swordsmen_lod0.mesh"))
    sm = Mesh(os.path.join(d, "2sergean2_swordsmen_lod0.mesh"))
    assert tm.narr == sm.narr == 7
    SB = sm.bone_idx()
    def centroid(m, name):
        g = next(g for g in m.groups if g.name == name)
        return m.positions()[sorted({i for t in g.tris for i in t})].mean(0)
    delta = (centroid(tm, "smal_axe_05") - centroid(sm, "smal_axe_05")).astype("<f4")
    swords = [g for g in sm.groups if g.name in ("longsword_01", "longsword_02")]
    assert len(swords) == 2
    need = sorted({i for g in swords for t in g.tris for i in t})
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        parts = sm.vertex_bytes(v)[:tm.narr]
        if 12 in SB[v][1:3]:                     # right-hand bound: follow the target's hand
            parts[2] = (np.frombuffer(parts[2], "<f4") + delta).astype("<f4").tobytes()
        for i in range(tm.narr):
            arrays[i] += parts[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    sw_tris = [[tuple(remap[i] for i in t) for t in g.tris] for g in swords]
    pri = [g for g in tm.groups if g.cat == "primaryactive0"]
    assert [g.name for g in pri] == ["smal_axe_05", "mace primary_50", "mace primary_50"], [g.name for g in pri]
    for k, g in enumerate(pri):
        g.tris = sw_tris[k % 2]
        g.name = f"longsword_{k % 2 + 1:02d}"
    assert tm.N < 65536
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tm.save(out)
    r = Mesh(out)
    assert r.tobytes() == open(out, "rb").read()
    assert max(max(t) for g in r.groups for t in g.tris) < r.N
    return out

if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]))
