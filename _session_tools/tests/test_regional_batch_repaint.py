"""Regional batch repaint (user 2026-11-28: "try to repaint and then do a historical battle with examples"): the units
whose look is generic (area-pool texture, the rebels' texture, or no texture of their own) get their cloth recoloured
to their nation's flag colours."""
import os, sys, json, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models"), os.path.join(HERE, "..", "me_build")]


@need("CRPFR")
class TestRepaint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import repaint
        cls.r = repaint
        cls.R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))
        cls.T = repaint.targets(cls.R)
        cls.P = repaint.plan(cls.R)

    def test_targets_are_the_generic_looks(self):
        names = {t["unit"] for t in self.T}
        for must in ("Burg Spearmen", "Burg Crossbowmen", "Croatian Spear Militia", "Vlach Axemen", "Kroaten"):
            self.assertIn(must, names)
        self.assertNotIn("Bohemian Swordsmen", names)
        self.assertGreaterEqual(len(self.T), 25)

    def test_every_nation_has_a_palette(self):
        for t in self.T:
            pal = self.r.palette(t["nation"])
            self.assertGreaterEqual(len(pal), 2, t["nation"])
            self.assertTrue(all(len(c) == 3 for c in pal))

    def test_only_cloth_changes(self):
        """outside the body-group cloth mask nothing changes, and pale skin never does (greys/browns INSIDE a cloth
        patch take the patch colour since the camo fix)"""
        for job in list(self.P["textures"].values())[:6]:
            old = np.asarray(job["old"].convert("RGB")).astype(int)
            new = np.asarray(job["new"].convert("RGB")).astype(int)
            changed = (np.abs(old - new).sum(2) > 0)
            self.assertFalse((changed & ~job["mask"]).any(), job["rel"])
            self.assertFalse((changed & job["keep"] & ~job["cloth"]).any(), job["rel"])
            # a texture whose cloth is already in the flag colours legitimately stays as it was

    def test_no_pixel_camo(self):
        """user 2026-11-28: 'what is this man pixel camo' - one cloth patch must take ONE colour, even when its
        pixels are noisy (hue jitter, washed-out texels): no speckle of different colours or untouched pixels"""
        from PIL import Image
        rng = np.random.default_rng(1)
        a = np.zeros((48, 48, 4), np.uint8); a[..., 3] = 255
        a[..., :3] = (170, 40, 40)                                   # a red tunic
        jit = rng.random((48, 48))
        a[jit < 0.3] = (180, 95, 40, 255)                             # 30 % orange-ish threads
        a[(jit >= 0.3) & (jit < 0.5)] = (150, 120, 115, 255)          # 20 % washed-out, low saturation
        new, cloth, keep = self.r.recolour(Image.fromarray(a, "RGBA"), np.ones((48, 48), bool), [(30, 60, 160), (230, 200, 20)])
        n = np.asarray(new.convert("RGB")).astype(int)
        blueish = (n[..., 2] > n[..., 0] + 20) & (n[..., 2] > n[..., 1])
        self.assertGreater(blueish.mean(), 0.95)

    def test_only_real_fabric_panels(self):
        """zoom check 2026-11-28: a red-brown leather belt turned white, red specks appeared on quilted armour, rosy
        cheeks turned red. Thin straps, scattered specks and skin must stay; a big tunic panel must change."""
        from PIL import Image
        rng = np.random.default_rng(2)
        a = np.zeros((128, 128, 4), np.uint8); a[..., 3] = 255
        a[:, :, :3] = (120, 115, 85)                               # khaki quilt (low saturation)
        spk = rng.random((128, 128)) < 0.04
        a[spk, :3] = (150, 50, 40)                                 # scattered red stitches
        a[60:63, :, :3] = (140, 50, 35)                            # a 3 px red-brown belt
        a[:40, 64:, :3] = (170, 40, 40)                            # a big red tunic panel
        a[80:110, 10:40, :3] = (225, 150, 130)                     # rosy face
        new, cloth, keep = self.r.recolour(Image.fromarray(a, "RGBA"), np.ones((128, 128), bool), [(30, 60, 160), (230, 200, 20)])
        n = np.asarray(new.convert("RGB")).astype(int)
        o = a[..., :3].astype(int)
        same = (n == o).all(2)
        self.assertTrue(same[42:58].all(), "quilt with specks changed")
        self.assertTrue(same[60:63, :60].all(), "belt changed")
        self.assertTrue(same[80:110, 10:40].all(), "face changed")
        self.assertFalse(same[5:35, 70:120].any(), "tunic panel unchanged")

    def test_wide_belts_and_matching_panels_stay(self):
        """zoom check 2: a ~15 px leather belt turned white; a red tunic in a red-flag nation went blotchy red-on-red;
        a pale blue tunic changed only in half"""
        from PIL import Image
        a = np.zeros((160, 160, 4), np.uint8); a[..., 3] = 255
        a[:, :, :3] = (60, 60, 60)                                  # dark grey cloth
        a[20:34, :, :3] = (130, 45, 35)                             # a 14 px leather belt
        a[60:100, 10:70, :3] = (170, 40, 40)                        # red tunic (red is in the palette)
        a[60:100, 90:150, :3] = (120, 150, 175)                     # pale blue tunic
        pal = [(196, 28, 28), (230, 200, 20)]
        new, cloth, keep = self.r.recolour(Image.fromarray(a, "RGBA"), np.ones((160, 160), bool), pal)
        n = np.asarray(new.convert("RGB")).astype(int); o = a[..., :3].astype(int)
        same = (n == o).all(2)
        self.assertTrue(same[20:34].all(), "belt changed")
        self.assertTrue(same[60:100, 10:70].all(), "red tunic repainted red")
        self.assertFalse(same[64:96, 94:146].any(), "pale blue tunic not (fully) changed")

    def test_pink_skin_is_kept(self):
        """sheet check 2026-11-28: a pale pinkish face on Catalan Knights ug2 turned red. A skin patch next to a cloth
        patch: the skin stays, the cloth changes."""
        from PIL import Image
        a = np.zeros((16, 16, 4), np.uint8); a[..., 3] = 255
        a[:, :8, :3] = (232, 176, 166)                 # face
        a[:, 8:, :3] = (180, 30, 30)                   # red tunic
        new, cloth, keep = self.r.recolour(Image.fromarray(a, "RGBA"), np.ones((16, 16), bool), [(30, 120, 60), (230, 200, 20)])
        n = np.asarray(new.convert("RGB")).astype(int)
        self.assertTrue((n[:, :6] == (232, 176, 166)).all())
        self.assertFalse((n[:, 10:] == (180, 30, 30)).all(2).any())

    def test_cloth_takes_the_nation_colour(self):
        import colorsys
        for job in list(self.P["textures"].values())[:6]:
            old = np.asarray(job["old"].convert("RGB")).astype(int)
            new = np.asarray(job["new"].convert("RGB")).astype(int)
            ch = (np.abs(old - new).sum(2) > 0)
            if ch.sum() < 500:
                continue                                       # already in flag colours: nothing repainted
            pix = new[ch]
            hues = [colorsys.rgb_to_hsv(*(c / 255.0 for c in p))[0] for p in pix[:: max(1, len(pix) // 400)]]
            pal_h = [colorsys.rgb_to_hsv(*(c / 255.0 for c in col))[0] for col in self.r.palette(job["nation"])]
            near = sum(1 for h in hues if min(min(abs(h - p), 1 - abs(h - p)) for p in pal_h) < 0.06)
            self.assertGreater(near / max(1, len(hues)), 0.6, job["rel"])

    def test_look_battle_shows_the_repainted_units(self):
        from regional_batch.apply import load_manifest
        from regional_batch import battles
        M = load_manifest(self.r.SS)
        types = self.r.unit_types(self.R, M)
        allt = set(M["units"]["types"]) | {s["type"] for s in M["swaps"]["list"]}
        self.assertGreaterEqual(len(types), 25)
        self.assertTrue(set(types) <= allt)
        self.assertEqual(battles.selected_types(dict(self.R, look_battles="repaint"), M), types)

    def test_entries_point_at_repainted_files(self):
        for name, e in self.P["new_entries"].items():
            for row in e["tex"]:
                self.assertIn("_rp_", row[1], (name, row[1]))


if __name__ == "__main__":
    unittest.main()
