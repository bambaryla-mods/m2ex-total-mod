"""ME plan 4, Task 1: the staged world is installed into the live mod (map/install_middle_earth.py)."""
import os, re, sys, unittest
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "map"))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
BASE = os.path.join(SS, "data", "world", "maps", "base")


class TestInstall(unittest.TestCase):
    def test_installed_sizes(self):
        self.assertEqual(Image.open(os.path.join(BASE, "map_regions.tga")).size, (1728, 987))
        self.assertEqual(Image.open(os.path.join(BASE, "map_heights.tga")).size, (3457, 1975))
        t = open(os.path.join(BASE, "descr_terrain.txt"), encoding="latin-1").read()
        self.assertRegex(t, r"(?m)^dimensions\s*\{\s*$|1728")

    def test_text_files_installed(self):
        import install_middle_earth as im
        for src, dst in im.FILES:
            if dst.endswith(("descr_strat.txt", "descr_regions.txt",       # Tasks 4-6 edit them after the install
                             "imperial_campaign_regions_and_settlement_names.txt")):
                continue
            self.assertEqual(open(src, "rb").read(), open(dst, "rb").read(), dst)

    def test_rwm_not_stale(self):
        """No compiled map older than the installed layers (the game rebuilds it from them)."""
        rwm = os.path.join(BASE, "map.rwm")
        if os.path.exists(rwm):
            self.assertGreater(os.path.getmtime(rwm), os.path.getmtime(os.path.join(BASE, "map_regions.tga")))


if __name__ == "__main__":
    unittest.main()
