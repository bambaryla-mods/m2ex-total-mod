"""User 2026-11-25: 'can we swap the ringlo head for head from another model?' Ringlo Pikemen (me_ringlovale_pike) and the
Dol Amroth riflemen built on it (gun_amroth_rifle) wear the Gondor Regulars' faces (me_gondor_archers' head + eyes),
placed where Ringlo's heads were; helmets and hair stay Ringlo's."""
import os, sys, unittest
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "unit_models"), os.path.join(HERE, "..", "me_build")]
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
TARGETS = ["me_ringlovale_pike", "gun_amroth_rifle"]
DONOR = "me_gondor_archers"


def entries():
    import modeldb as mdb
    t = open(os.path.join(SD, "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read()
    return {e["name"].lower(): e for e in mdb.parse(t)[2]}


def head_stats(e, cats=("head", "eyes")):
    import guns_mesh
    m = guns_mesh.Mesh(os.path.join(SD, *e["lods"][0][0].split("/")))
    P = m.positions()
    out = {}
    for g in m.groups:
        if g.cat.lower() in cats and len(g.tris) > 1:
            vs = sorted({i for t in g.tris for i in t})
            out.setdefault(g.cat.lower(), []).append((len(g.tris), P[vs].mean(0)))
    return m, out


class TestHeadSwap(unittest.TestCase):
    def test_faces_come_from_the_donor_art(self):
        import texio
        E = entries()
        dm, dstat = head_stats(E[DONOR])
        for n in TARGETS:
            e = E[n]
            m, st = head_stats(e)
            self.assertEqual(len(st["head"]), 3 if n == "me_ringlovale_pike" else 2, n)   # the rifle gave one to the bayonet
            self.assertTrue(all(k == 1380 for k, _ in st["head"]), n)
            # 'i meant whole head with helmet': the helmets (and hair/beards) are the donor's too
            _, hst = head_stats(e, cats=("helmet", "hair"))
            self.assertTrue(hst.get("helmet") and all(k == 852 for k, _ in hst["helmet"]), (n, hst.get("helmet")))
            # still where Ringlo's head was (y ~ 0.734), not at the donor's height (0.71)
            for _, c in st["head"]:
                self.assertAlmostEqual(float(c[1]), 0.734, delta=0.006)
            # the face texels it samples match the donor's face art
            att = texio.load(os.path.join(SD, *e["att"][0][1].split("/")))[0].convert("RGB")
            datt = texio.load(os.path.join(SD, *E[DONOR]["att"][0][1].split("/")))[0].convert("RGB")
            UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
            dUV = np.frombuffer(dm.array(0), "<f4").reshape(-1, 2)
            g = next(g for g in m.groups if g.cat.lower() == "head")
            dg = next(g for g in dm.groups if g.cat.lower() == "head")
            def samples(img, uv, tris):
                W, H = img.size
                vs = sorted({i for t in tris for i in t})[::40]
                px = [img.getpixel((min(W - 1, int((2 * uv[i, 0] - 1) * W)), min(H - 1, int(uv[i, 1] * H)))) for i in vs]
                return np.array(px, float).mean(0)
            a, b = samples(att, UV, g.tris), samples(datt, dUV, dg.tris)
            self.assertLess(float(np.abs(a - b).max()), 12, (n, a, b))


if __name__ == "__main__":
    unittest.main()
