"""ME plan 4, Task 0: the staged Middle-earth world is built from the CURRENT live files and its checks pass."""
import os, re, unittest
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
STAGE = os.path.join(SS, "_session_tools", "map", "me_stage")
CAMP = os.path.join("world", "maps", "campaign", "imperial_campaign")


class TestStage(unittest.TestCase):
    def test_stage_is_current(self):
        log = os.path.join(STAGE, "build_log.txt")
        built = os.path.getmtime(log)
        for rel in (os.path.join(CAMP, "descr_mercenaries.txt"), os.path.join(CAMP, "descr_strat.txt"),
                    os.path.join("world", "maps", "base", "descr_regions.txt")):
            live = os.path.join(SS, "_session_tools", "fixtures", "me_map", rel)     # the pre-install live file
            if not os.path.exists(live):
                live = os.path.join(SS, "data", rel)
            self.assertGreater(built, os.path.getmtime(live), rel)

    def test_size(self):
        im = Image.open(os.path.join(STAGE, "data", "world", "maps", "base", "map_heights.tga"))
        self.assertEqual(im.size, (2 * 1728 + 1, 2 * 987 + 1))   # heights: 2 vertices per tile + 1
        im = Image.open(os.path.join(STAGE, "data", "world", "maps", "base", "map_regions.tga"))
        self.assertEqual(im.size, (1728, 987))

    def test_checks_clean(self):
        out = open(os.path.join(STAGE, "check_me_stage_output.txt"), encoding="utf-8").read()
        self.assertIn("mismatches 0", out)
        self.assertRegex(out, r"provinces 746, settlements 746")
        v = open(os.path.join(STAGE, "validate_world_output.txt"), encoding="utf-8").read()
        self.assertIn("provinces split more than in the reference: 0", v)


if __name__ == "__main__":
    unittest.main()
