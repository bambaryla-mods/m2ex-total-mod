"""User 2026-11-25: 'drop that unit' (the Uruks' 'Farrhun Mercenaries' = EDU 'Vampire skeleton spears me': a vampire
skeleton spear copy wearing DaC's Farrhun look, skeleton stats). Gone everywhere, and undead_split.py no longer makes it."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "me_build"), os.path.join(HERE, "..")]
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
DROPPED = ["Vampire skeleton spears me"]


class TestDroppedUnits(unittest.TestCase):
    def test_gone_everywhere(self):
        for p in (os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "export_descr_buildings.txt"),
                  os.path.join(SD, "descr_rebel_factions.txt"), os.path.join(CAMP, "descr_mercenaries.txt"),
                  os.path.join(CAMP, "descr_strat.txt"), os.path.join(CAMP, "campaign_script.txt")):
            t = open(p, encoding="latin-1").read()
            for u in DROPPED:
                self.assertIsNone(re.search(r"(?m)^\s*(type|unit|recruit_pool)\s+\"?%s\"?(\s|$|,)" % re.escape(u), t), (p, u))

    def test_undead_split_does_not_recreate(self):
        import undead_split as us
        self.assertNotIn("Vampire skeleton spears", us.REMODELLED)


if __name__ == "__main__":
    unittest.main()
