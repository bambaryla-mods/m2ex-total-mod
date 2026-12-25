"""2026-12-21 (user: "Army Handguns aim into the ground"): two foot units use OiM rider models whose carbine is held at
the mounted angle, 18 degrees off every infantry musket, so on MTW2_Fast_Musket the barrel points 13 degrees down.
Turns the gun (weapon-bone vertices of the primaryactive groups only) in the hand onto the line of the Town Watch's
carbine, which aims level. ll_king_musketir_foot shares its mesh with the mounted musketeers, so it gets its own file.
Re-run after dec03/round3.py, dec03/imports.py or late_line/models.py. Already-fixed meshes are skipped.
usage: python gun_pitch_fix.py [--apply]      backup: data/_backup_gun_pitch_2026-12-21"""
import os, shutil, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import modeldb
import build_gunmen as bg
from m2mesh import Mesh

DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data"))
MDB = os.path.join(DATA, "unit_models", "battle_models.modeldb")
BK = os.path.join(DATA, "_backup_gun_pitch_2026-12-21")
REF = "d3_nma_dragoons_new"
TARGETS = {"d3_karabiners6_foot": None,
           "ll_king_musketir_foot": "unit_models/_Units/ss63_late_line/Mercenary/king_musketir_foot_lod0.mesh"}


def gun_verts(m):
    B, names = m.bone_idx(), bg.bone_names(m)
    vs = {i for g in m.groups if g.cat.lower().startswith("primaryactive") for t in g.tris for i in t}
    other = {i for g in m.groups if not g.cat.lower().startswith("primaryactive") for t in g.tris for i in t}
    gun = sorted(i for i in vs if B[i, 2] < len(names) and names[B[i, 2]] == "bone_weapon01")
    assert gun and not other & set(gun)
    return gun


def line(Q):
    """direction (muzzle forward) and centre of the gun, Q relative to the hand"""
    c = Q.mean(0); d = np.linalg.svd(Q - c, full_matrices=False)[2][0]
    return (d if d[2] > 0 else -d), c


def turn(m, ref):
    """rotate the gun about the vertical axis through the hand, then move it across its line to the reference's grip"""
    gun, hand = gun_verts(m), bg.rhand_centroid(m).astype(float)
    P = m.positions().astype(float); Q = P[gun] - hand
    rd, rc = ref; d, _ = line(Q)
    a = np.arctan2(rd[0], rd[2]) - np.arctan2(d[0], d[2])
    if abs(np.degrees(a)) < 3:
        return None
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    Q = Q @ R.T
    d, c = line(Q); off = rc - c; off -= (off @ d) * d
    P[gun] = Q + off + hand
    rest = bytearray(m.rest)

    def put(i, arr):
        o = m.arr_offs[i] + 4; rest[o:o + m.strides[i] * m.N] = arr.tobytes()

    put(2, P.astype("<f4"))
    for i in range(4, m.narr):                              # normal, tangent, binormal: bytes z y x w
        V = np.frombuffer(m.array(i), "u1").reshape(-1, 4).copy()
        v = (V[gun][:, [2, 1, 0]] / 127.5 - 1) @ R.T
        V[np.ix_(gun, [2, 1, 0])] = np.clip(np.rint((v + 1) * 127.5), 0, 255).astype("u1")
        put(i, V)
    m.rest = bytes(rest)
    return np.degrees(a), np.linalg.norm(off)


def main(apply):
    t = open(MDB, encoding="latin-1", newline="").read()
    E = {}
    for e in modeldb.parse(t)[2]:
        E.setdefault(e["name"].lower(), e)
    full = lambda p: os.path.join(DATA, p)
    rm = Mesh(full(E[REF]["lods"][0][0]))
    ref = line(rm.positions()[gun_verts(rm)].astype(float) - bg.rhand_centroid(rm))
    new_t = t
    for n, own in TARGETS.items():
        e = E[n]; src = e["lods"][0][0]; assert len(e["lods"]) == 1
        m = Mesh(full(src)); assert m.tobytes() == open(full(src), "rb").read()
        r = turn(m, ref)
        if r is None:
            print(n, "already in line, skipped"); continue
        dst = own or src
        print(f"{n}: gun turned {r[0]:.1f} deg, moved {r[1] * 100:.1f} cm -> {dst}")
        if own:
            raw = t[e["span"][0]:e["span"][1]]
            old, new = modeldb.S(src), modeldb.S(own); assert raw.count(old) == 1 and new_t.count(raw) == 1
            new_t = new_t.replace(raw, raw.replace(old, new))
        if apply:
            os.makedirs(BK, exist_ok=True)
            b = os.path.join(BK, os.path.basename(src))
            if not os.path.exists(b):
                shutil.copy2(full(src), b)
            m.save(full(dst) + ".tmp"); os.replace(full(dst) + ".tmp", full(dst))
    if new_t != t:
        assert modeldb.parse(new_t)[0] == modeldb.parse(t)[0]
        if apply:
            shutil.copy2(MDB, BK)
            open(MDB + ".tmp", "w", encoding="latin-1", newline="").write(new_t); os.replace(MDB + ".tmp", MDB)
    print("APPLIED" if apply else "DRY RUN")


if __name__ == "__main__":
    main("--apply" in sys.argv)
