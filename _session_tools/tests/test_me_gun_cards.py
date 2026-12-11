"""User 2026-11-25 on the gun unit cards (T-pose renders): 'cut off their hands and give them a rifle across and the
icon and it will be good'. card_layers(entry, stage) -> (body, gun, card), all 48x64 RGBA in card space: the body is
rendered without weapons and cropped at the shoulders (no outstretched arms), the gun is rendered on its own, side-on,
and laid diagonally across the chest; card = gun over body."""
import os, sys, json, unittest
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "me_build"), os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
STAGE = os.path.join(HERE, "..", "me_build", "guns_stage")


@unittest.skipUnless(os.path.exists(os.path.join(STAGE, "units.json")), "no guns_stage")
class TestGunCards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import guns_cards as gc
        cls.gc = gc
        U = json.load(open(os.path.join(STAGE, "units.json"), encoding="utf-8"))["units"]
        E = gc.staged_entries(STAGE)
        pick = [u["model"] for u in U if u["kind"] != "crew"]
        cls.models = [pick[0], next(m for m in pick if m.endswith("_rifle")), pick[-1]]
        cls.layers = {m: gc.card_layers(E[m], STAGE) for m in cls.models}

    def test_sizes(self):
        for m, L in self.layers.items():
            for im in L:
                self.assertEqual(im.size, (48, 64), m)

    def test_body_has_no_outstretched_arms(self):
        for m, (body, gun, card) in self.layers.items():
            a = np.asarray(body)[:, :, 3] > 40
            cols = np.where(a.any(0))[0]
            self.assertLessEqual(cols[-1] - cols[0] + 1, 0.6 * 48, m)

    def test_gun_lies_diagonally(self):
        for m, (body, gun, card) in self.layers.items():
            ys, xs = np.where(np.asarray(gun)[:, :, 3] > 40)
            self.assertGreater(len(xs), 40, m)
            c = np.cov(np.vstack([xs - xs.mean(), ys - ys.mean()]))
            w, v = np.linalg.eigh(c)
            ang = abs(np.degrees(np.arctan2(v[1, -1], v[0, -1]))) % 180
            ang = min(ang, 180 - ang)
            self.assertTrue(30 <= ang <= 60, (m, ang))

    def test_card_is_gun_over_body(self):
        for m, (body, gun, card) in self.layers.items():
            g = np.asarray(gun)[:, :, 3] > 200
            self.assertTrue((np.abs(np.asarray(card)[g].astype(int)[:, :3] - np.asarray(gun)[g].astype(int)[:, :3]) <= 40).mean() > 0.8, m)


if __name__ == "__main__":
    unittest.main()
