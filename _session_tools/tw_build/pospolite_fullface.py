"""Top armour level of the Pospolite Ruszenie (tw_hr_*_ever, High Rock bodies): every man wears Helm05, the full-face
helmet. The open ones (Helm01-04) leave the HelmetHR category and shrink to one degenerate triangle; group count kept.
Re-run after the High Rock meshes are re-imported or rebuilt. Safe to run twice.
usage: python pospolite_fullface.py [--dry | --remove]      way back: <mesh>.before_fullface
"""
import os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
from m2mesh import Mesh

DIR = os.path.join(HERE, "..", "..", "data", "unit_models", "_Units", "tw_testwup", "breton")
MESHES = ["bswm_lod0.mesh", "bpkm_lod0.mesh", "bbwm_lod0.mesh", "bknm_lod0.mesh"]  # swords, halberds, bows, mounted
KEEP, OPEN = "Helm05", {"Helm01", "Helm02", "Helm03", "Helm04"}


def main(args):
    for f in MESHES:
        p = os.path.join(DIR, f)
        bak = p + ".before_fullface"
        if "--remove" in args:
            if os.path.exists(bak):
                shutil.copy2(bak, p); os.remove(bak); print(f, "restored")
            continue
        m = Mesh(p)
        assert m.tobytes() == open(p, "rb").read(), f
        worn = {g.name for g in m.groups if g.cat == "HelmetHR"}
        if worn == {KEEP}:
            print(f, "already full-face only"); continue
        assert worn == OPEN | {KEEP}, (f, worn)
        for g in m.groups:
            if g.cat == "HelmetHR" and g.name in OPEN:
                v = g.tris[0][0]
                g.cat, g.tris = "nohelm", [(v, v, v)]
        if "--dry" not in args:
            shutil.copy2(p, bak)
            m.save(p)
        print(f, "hid", sorted(OPEN), "(dry)" if "--dry" in args else "")


if __name__ == "__main__":
    main(sys.argv[1:])
