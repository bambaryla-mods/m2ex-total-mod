"""ME plan 4, Task 4: factions placed on the Middle-earth map (map/place_factions.py), checked on the LIVE descr_strat."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join("..", "map"), "..", os.path.join("..", "me_build"), os.path.join("..", "unit_models")):
    sys.path.insert(0, os.path.join(HERE, p))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))


class TestPlacement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import place_factions as pf
        cls.pf = pf
        cls.sections = pf.sections(pf.rd(pf.STRAT))
        cls.tiles = pf.settlement_tiles()

    def owned(self, fac):
        return [m.group(1) for m in re.finditer(r"(?m)^\s*region\s+(\S+)", self.sections[fac])]

    def test_holdings(self):
        for fac, provs in self.pf.PLACEMENT.items():
            self.assertEqual(sorted(self.owned(fac)), sorted(provs), fac)
            self.assertEqual(self.owned(fac)[0], provs[0], fac)          # capital first

    def test_leftover(self):
        for fac, provs in self.pf.leftover().items():
            mine = set(self.owned(fac))
            self.assertEqual(sorted(set(provs) - mine), [], fac)

    def test_alive_at_start(self):
        for fac in self.pf.PLACEMENT:
            s = self.sections[fac]
            self.assertRegex(s, r"(?m)^character\t[^\r\n]*named character, male, leader,", fac)
            self.assertRegex(s, r"(?m)^character\t[^\r\n]*named character, male, heir,", fac)
            self.assertNotRegex(s, r"(?m)^dead_until_resurrected", fac)
        for fac in ("rhudaur", "hell"):
            self.assertRegex(self.sections[fac], r"(?m)^dead_until_resurrected", fac)
            self.assertEqual(self.owned(fac), [], fac)

    def test_characters_in_own_settlements(self):
        for fac, provs in self.pf.PLACEMENT.items():
            mine = {self.tiles[p] for p in provs}
            for m in re.finditer(r"(?m)^character\t[^\r\n]*x (\d+), y (\d+)", self.sections[fac]):
                self.assertIn((int(m.group(1)), int(m.group(2))), mine, (fac, m.group(0)[:60]))

    def test_army_units_owned(self):
        import look_battles as lb
        own = lb.ownership()
        for fac in self.pf.PLACEMENT:
            for t in re.findall(r"(?m)^unit\t+(.+?)\t+exp", self.sections[fac]):
                self.assertIn(fac, own.get(t.strip(), []), (fac, t))

    def test_adunaim_surge_home(self):
        """The turn-280 Adunaim surge spawns on passable land of the Adunaim's new provinces."""
        xy = self.pf.adunaim_surge_coords()
        self.assertTrue(xy)
        land = self.pf.passable_tiles(self.pf.PLACEMENT["adunaim"])
        self.assertEqual([p for p in xy if p not in land], [])


if __name__ == "__main__":
    unittest.main()
