"""ME plan 4, Task 1 (now the 2026-12-17 satellite world map): the staged world (map/world_sat/ws_stage) is installed
into the live mod (map/world_sat/install.py)."""
import os, re, sys, unittest
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
BASE = os.path.join(SS, "data", "world", "maps", "base")
CAMP = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign")
STAGE = os.path.join(SS, "_session_tools", "map", "world_sat", "ws_stage")
NAMES = os.path.join(SS, "data", "text", "imperial_campaign_regions_and_settlement_names.txt")


def staged():
    """[(stage file, live file)] as install.py copies them"""
    out = [(os.path.join(STAGE, "base", f), os.path.join(BASE, f)) for f in os.listdir(os.path.join(STAGE, "base"))]
    out += [(os.path.join(STAGE, "camp", f), os.path.join(CAMP, f)) for f in os.listdir(os.path.join(STAGE, "camp"))]
    return out + [(os.path.join(STAGE, "names.txt"), NAMES)]


class TestInstall(unittest.TestCase):
    def test_installed_sizes(self):
        self.assertEqual(Image.open(os.path.join(BASE, "map_regions.tga")).size, (2355, 1610))
        self.assertEqual(Image.open(os.path.join(BASE, "map_heights.tga")).size, (4711, 3221))
        t = open(os.path.join(BASE, "descr_terrain.txt"), encoding="latin-1").read()
        self.assertRegex(t, r"(?m)^\s*width\s+2355\s*$")
        self.assertRegex(t, r"(?m)^\s*height\s+1610\s*$")

    def test_text_files_installed(self):
        pairs = staged()
        self.assertGreaterEqual(len(pairs), 15)
        for src, dst in pairs:
            if dst.endswith(("descr_strat.txt", "descr_regions.txt", "descr_events.txt",  # edited after the install (moves, resources, plague)
                             # the split of 2026-12-24 (split_text.py) adds provinces to these
                             "map_regions.tga", "descr_mercenaries.txt", "descr_sounds_music_types.txt", "descr_regions_and_settlement_name_lookup.txt", "settlement_names.txt")):
                continue
            self.assertEqual(open(src, "rb").read(), open(dst, "rb").read(), dst)

    def test_split_map_installed(self):
        split = os.path.join(STAGE, "split_3", "map_regions.tga")      # the last batch, cut from the one before
        self.assertEqual(open(split, "rb").read(), open(os.path.join(BASE, "map_regions.tga"), "rb").read())

    def test_rwm_not_stale(self):
        """No compiled map older than the installed layers (the game rebuilds it from them)."""
        rwm = os.path.join(BASE, "map.rwm")
        if os.path.exists(rwm):
            self.assertGreater(os.path.getmtime(rwm), os.path.getmtime(os.path.join(BASE, "map_regions.tga")))


if __name__ == "__main__":
    unittest.main()
