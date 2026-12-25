"""Task 1 (docs/superpowers/plans/2026-12-07-tier-rebalance.md): the rules table."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tier_rebalance import rules as R


class TestRules(unittest.TestCase):
    def test_every_faction_has_rung_and_size(self):
        self.assertEqual(set(R.RUNG), set(R.SIZE))
        self.assertEqual(len(R.RUNG), 53)          # 49 factions (10 from the horde split, 2 new realms) + 4 people ids

    def test_ladder(self):
        self.assertEqual([R.RUNG[f] for f in ("hell", "tanarukk", "gondor", "rhun", "rohan", "goblins", "undead")],
                         [0.5, 0, -0.5, -1, -1.5, -2, -2.5])

    def test_men_table(self):
        self.assertEqual([R.men(t, 1.0, False) for t in ("militia", "prof", "elite", "royal")], [80, 60, 45, 40])
        self.assertEqual([R.men(t, 1.5, False) for t in ("militia", "prof", "elite", "royal")], [120, 90, 68, 60])
        self.assertEqual([R.men(t, 0.65, False) for t in ("militia", "prof", "elite", "royal")], [52, 39, 29, 26])
        self.assertEqual(R.men("prof", 1.0, True), 39)

    def test_price(self):
        self.assertEqual([R.price(x) for x in (-1.5, 0, 0.5, 1, 2, 3, 4, 4.5)], [150, 150, 200, 300, 1000, 3000, 6000, 8000])

    def test_pool(self):
        self.assertEqual(R.pool("militia", 1.0, 0), (2, 0.5, 4))
        self.assertEqual(R.pool("militia", 1.3, 5), (2, 0.78, 6))
        self.assertEqual(R.pool("elite", 0.65, 0), (1, 0.065, 2))
        self.assertEqual(R.pool("royal", 1.5, 4), (0, 0.09, 1))

    def test_nations(self):
        self.assertEqual(R.NATION_HOME["bohemia"], "commonwealth")
        self.assertEqual(R.NATION_HOME["dorwinion"], "thorns")
        self.assertEqual(R.nation_home("france"), "europa")
        self.assertEqual(len(R.CW_NATIONS), 8)


if __name__ == "__main__":
    unittest.main()
