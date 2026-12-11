"""User look-check round 2 (2026-11-25): Dol Amroth riflemen / Ringlo Pikemen faces and helmets 'crunchy'. Their
face/helmet normal map (DaC ringlovale_pike_atch_normal) carried grain 33 where native SS6.3 and other DaC maps measure
2-15; soften_normals.py tames it."""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "unit_models"), os.path.join(HERE, "..", "me_build")]
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))


class TestNormalGrain(unittest.TestCase):
    def test_trial_maps_within_native_range(self):
        import texio, soften_normals as sn
        for rel in sn.TRIAL:
            g = sn.grain(texio.load(os.path.join(SD, *rel.split("/")))[0])
            self.assertLess(g, 15, rel)


if __name__ == "__main__":
    unittest.main()
