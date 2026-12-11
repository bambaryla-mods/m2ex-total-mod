"""Task 6 (docs/superpowers/plans/2026-12-07-tier-rebalance.md): the calibration battle presets (live data)."""
import os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tier_rebalance import battles as B, edu as E, table as T


class TestBattles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = B.plan()                               # list of (battle id, title, mine, theirs)
        cls.men = {u["type"]: u["men"] for u in E.units(E.read())}
        cls.rows = T.build_live()

    def test_presets_use_current_head_counts(self):
        self.assertEqual([p[0] for p in self.plan][:1], ["CAL_1"])
        self.assertEqual(len(self.plan[0][2]), 3)
        for _id, _title, mine, theirs in self.plan:
            for t in mine + theirs:
                self.assertIn(t, self.men)

    def test_the_five_matchups(self):
        tiers = lambda ts: [(self.rows[t]["home"], self.rows[t]["tier"]) for t in ts]
        cw = lambda tier, n=1: [("commonwealth", tier)] * n
        got = {bid: (tiers(mine), tiers(theirs)) for bid, _t, mine, theirs in self.plan}
        self.assertEqual(got, {
            "CAL_1": (cw("militia", 3), cw("prof")),
            "CAL_2a": (cw("prof", 2), cw("elite")),
            "CAL_2b": (cw("prof", 3), cw("elite")),
            "CAL_3": (cw("royal"), cw("militia", 4) + cw("prof", 2)),
            "CAL_4a": (cw("prof"), [("tanarukk", "prof")]),
            "CAL_4b": (cw("elite"), [("tanarukk", "prof")]),
            "CAL_5": (cw("militia"), [("rohan", "prof")]),
        })
        for _id, _title, mine, theirs in self.plan:
            self.assertTrue(all(self.rows[t]["role"] == "sword" and not self.rows[t]["cavalry"] for t in mine + theirs))

    def test_soldier_lines_are_the_edu_men_at_the_users_unit_size(self):
        scale = B.unit_scale()
        self.assertGreaterEqual(scale, 1.0)
        for bid, _title, mine, theirs in self.plan:
            lines = re.findall(r"(?m)^unit\t\t([^\t]+)\t+soldiers (\d+) ", B.descr(bid))
            self.assertEqual([t for t, _n in lines], mine + theirs)
            for t, n in lines:
                self.assertEqual(int(n), min(600, round(self.men[t] * scale)))

    def test_sides(self):
        text = B.descr("CAL_1")                           # Commonwealth units on both sides: the rebels field the others
        self.assertIn("playable\n\tcommonwealth\nend", text)
        self.assertIn("faction\tslave", text)
        self.assertIn("faction\ttanarukk", B.descr("CAL_4a"))
        self.assertIn("faction\trohan", B.descr("CAL_5"))
        self.assertIn("battle\t\tCAL_3", B.descr("CAL_3"))

    def test_titles(self):
        titles = dict((p[0], p[1]) for p in self.plan)
        self.assertEqual(titles["CAL_1"], "Calibration 1: 3 militia vs 1 professional")
        self.assertEqual(len(titles), 7)


if __name__ == "__main__":
    unittest.main()
