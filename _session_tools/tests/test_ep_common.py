"""Task 1 (docs/superpowers/plans/2026-11-23-europa-protectorates.md): shared rules module."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ep_common import ESC, window_open, score, scale_to, merc_cut, cw_average, slug


class TestWindows(unittest.TestCase):
    def test_start_window_open_before_any_escalation(self):
        self.assertTrue(window_open(None, 1, set()))

    def test_start_window_closes_at_its_off_counter(self):
        self.assertFalse(window_open(None, 1, {"ESC_ANGMAR"}))

    def test_late_window_closed_before_its_on_counter(self):
        self.assertFalse(window_open(4, None, {"ESC_ANGMAR"}))

    def test_forever_window_open_once_on_counter_fired(self):
        self.assertTrue(window_open(4, None, set(ESC[:4])))

    def test_ladder_order(self):
        self.assertEqual(ESC, ["ESC_ANGMAR", "ESC_MORDOR", "ESC_LEVIES", "ESC_GOBLINS", "ESC_DOMINION"])


class TestStats(unittest.TestCase):
    def test_merc_cut(self):
        self.assertEqual(merc_cut({"atk": 10, "chg": 1, "arm": 5, "dfn": 0, "mor": 20}),
                         {"atk": 9, "chg": 1, "arm": 4, "dfn": 1, "mor": 18})

    def test_scale_to_hits_target(self):
        self.assertLessEqual(abs(score(scale_to({"atk": 10, "chg": 10, "arm": 10, "dfn": 10, "mor": 16}, 40)) - 40), 1)

    def test_scale_to_keeps_minimum_one(self):
        self.assertTrue(all(v >= 1 for v in scale_to({"atk": 1, "chg": 0, "arm": 20, "dfn": 20, "mor": 20}, 12).values()))

    def test_cw_average_militia_sword_in_range(self):
        a = cw_average("sword", "militia")
        self.assertEqual(set(a), {"atk", "chg", "arm", "dfn", "mor"})
        self.assertTrue(20 <= score(a) <= 60, score(a))      # the stat generator's scale (2026-12-09)

    def test_cw_average_elite_above_militia(self):
        self.assertGreater(score(cw_average("sword", "elite")), score(cw_average("sword", "militia")))

    def test_cw_average_falls_back_for_missing_role(self):
        # halberd has only 2 CW units; every tier must still answer via ROLE_FALLBACK
        for tier in ("militia", "prof", "elite"):
            self.assertGreater(score(cw_average("halberd", tier)), 0)


class TestSlug(unittest.TestCase):
    def test_slug_ascii(self):
        self.assertEqual(slug("León-Castile"), "leon_castile")

    def test_slug_spaces(self):
        self.assertEqual(slug("Volga Bulgharia"), "volga_bulgharia")


if __name__ == "__main__":
    unittest.main()
