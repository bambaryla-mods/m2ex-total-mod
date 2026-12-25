"""ME plan 1, Task 1.3: stats on our scale for imported units (me_build/me_stats.py)."""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))

S = lambda a, c, r, d, m: {"atk": a, "chg": c, "arm": r, "dfn": d, "mor": m}
PEERS = [S(3, 2, 2, 2, 4), S(6, 4, 5, 4, 8), S(12, 8, 10, 8, 14)]


class TestMeStats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import me_stats as ms
        cls.ms = ms

    def test_tier_not_cost(self):
        # tier_of never sees cost: equal-cost units with different stats land in different tiers
        self.assertEqual(self.ms.tier_of(PEERS[0], PEERS), "militia")
        self.assertEqual(self.ms.tier_of(PEERS[2], PEERS), "elite")
        self.assertEqual(self.ms.tier_of(PEERS[1], PEERS), "prof")

    def test_lindon_more_men(self):
        base = self.ms.target_stats(None, "bow", "elite", "elves")
        r = self.ms.stats_for("lindon", "bow", PEERS[2], PEERS)
        self.assertEqual(r["men"], round(base["men"] * 1.25))
        self.assertEqual(r["cost"], base["cost"])

    def test_duergar_strongest(self):
        r = self.ms.stats_for("duergar", "melee", PEERS[2], PEERS)
        for fac in self.ms.GROUPS["dwarves"]:
            m = self.ms.target_stats(fac, "melee", "elite", None, fallback=False)
            if m:
                self.assertGreater(self.ms.score(r), self.ms.score(m), fac)

    def test_scros_skill_over_armour(self):
        # elite, not prof: the stat generator (2026-12-09) left Yrch professionals with no armour to trade for skill
        y = self.ms.target_stats("yrch", "melee", "elite", "orcs")
        r = self.ms.stats_for("scros", "melee", PEERS[2], PEERS)
        self.assertLess(r["arm"], y["arm"])
        self.assertGreater(r["atk"], y["atk"])
        self.assertLessEqual(abs(self.ms.score(r) - self.ms.score(y)), 1)

    def test_existing_faction_uses_own_median(self):
        g = self.ms.target_stats("gondor", "bow", "prof", "men")
        self.assertEqual(self.ms.stats_for("gondor", "bow", PEERS[1], PEERS), g)

    def test_ignores_imported_types(self):
        self.assertFalse(any(t.startswith("me_") for t in self.ms.ss_units()))


if __name__ == "__main__":
    unittest.main()
