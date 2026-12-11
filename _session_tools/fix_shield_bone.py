"""Shields weighted to bone 22 (the shield attachment bone) instead of the left hand. The viewer leaves such a shield
frozen at its T-pose spot (floating left of the body); its sibling looks bind the shield to bone 16 (left hand).
Rebinds every shield-group vertex whose main bone is 22 to bone 16, writing a copy of the mesh under ss63_custom and
pointing the modeldb entry at it. 2026-12-02 (user: Mirkwood Heavy Spearmen L1 shield).
usage: python fix_shield_bone.py MODEL [MODEL ...] [--apply]     backup: _backup_shield_bone_2026-12-02
"""
import collections
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
sys.path[:0] = [os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
import m2mesh  # noqa: E402
import guns_mesh  # noqa: E402
from modeldb import parse, emit  # noqa: E402

MDB = os.path.join(D, "unit_models", "battle_models.modeldb")
BK = os.path.join(SS, "_backup_shield_bone_2026-12-02")
CUSTOM = "unit_models/_Units/ss63_custom"
FROM, TO = 22, 16


def load(path):
    try:
        m = m2mesh.Mesh(path)
    except AssertionError:
        m = guns_mesh.Mesh(path)
    assert m.tobytes() == open(path, "rb").read(), path
    return m


def main(models, apply):
    t = open(MDB, "rb").read().decode("latin-1")
    count, _c, entries = parse(t)
    E = {e["name"].lower(): e for e in entries}
    files, touched = [], set()
    for name in models:
        e = E[name.lower()]
        for k, (rel, dist) in enumerate(e["lods"]):
            m = load(os.path.join(D, *rel.split("/")))
            B = m.bone_idx()
            vs = sorted({v for g in m.groups if g.cat.lower().startswith("shield") for tr in g.tris for v in tr})
            hit = [v for v in vs if B[v][2] == FROM]
            print(f"{name} lod{k}: shield verts {len(vs)}, main bone {dict(collections.Counter(int(B[v][2]) for v in vs))}, rebinding {len(hit)}")
            if not hit:
                continue
            rest = bytearray(m.rest)
            base = m.arr_offs[3] + 4
            for v in hit:
                rest[base + 4 * v + 2] = TO
            m.rest = bytes(rest)
            assert all(m.bone_idx()[v][2] == TO for v in hit)
            new = f"{CUSTOM}/{os.path.basename(rel)[:-5]}_shieldfix.mesh"
            files.append((new, m.tobytes()))
            e["lods"][k] = (new, dist)
            touched.add(e["name"].lower())
    parts, pos = [], 0
    for e in sorted((x for x in entries if x["name"].lower() in touched), key=lambda x: x["span"][0]):
        parts += [t[pos:e["span"][0]], emit(e).rstrip("\r\n") + " "]
        pos = e["span"][1]
    body = "".join(parts) + t[pos:]
    c2, _, E2 = parse(body)
    assert c2 == count and len(E2) == len(entries)
    if not apply:
        print("dry run")
        return
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "battle_models.modeldb")):
        shutil.copy2(MDB, os.path.join(BK, "battle_models.modeldb"))
    with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as f:
        for rel, data in files:
            p = os.path.join(D, *rel.split("/"))
            assert not os.path.exists(p), p
            open(p, "wb").write(data)
            f.write(p + "\n")
    tmp = MDB + ".tmp"
    open(tmp, "wb").write(body.encode("latin-1"))
    os.replace(tmp, MDB)
    print("written; backup in", BK)


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.startswith("--")], "--apply" in sys.argv)
