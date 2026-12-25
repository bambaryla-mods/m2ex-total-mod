"""Limited Commonwealth rosters of the Middle-earth protectorates (user 2026-12-18), checked on the live files."""
import json, os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import prot_trim as P


class TestProtTrim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.now, cls.rows = P.load()
        cls.cut = P.cut_units()
        cls.edu = P.rd(P.EDU)
        u = P.rd(P.UPGRADES, "utf-8").replace("\r\n", "\n")
        cls.sec = lambda s, n: dict(re.findall(r'(?m)^    "([^"]+)" : "?(.*?)"?$', re.search(r"(?ms)^  %s = \{\n(.*?)^  \}" % n, u)[1]))

    def test_each_protectorate_recruits_its_picks_and_nothing_else(self):
        self.assertEqual({n: sorted(self.now[n]) for n in P.KEEP}, {n: sorted(k) for n, k in P.KEEP.items()})

    def test_one_unit_per_slot(self):
        self.assertEqual(P.check(self.now, self.rows), [])

    def test_cut_units_left_the_commonwealth_only(self):
        self.assertEqual(len(self.cut), 194)          # 151 + 43 of the four legion nations (legion_nations.py, 2026-12-23)
        own = dict(re.findall(r"(?ms)^type[ \t]+([^;\r\n]+?)[ \t]*(?:;[^\r\n]*)?\r?$.*?^ownership[ \t]+([^;\r\n]*)", self.edu))
        self.assertNotIn(P.DELETE, own)
        for t in self.cut - {P.DELETE}:
            self.assertNotIn("commonwealth", own[t], t)
            self.assertTrue({x.strip() for x in own[t].split(",")} - {"", "slave"}, t)
        stored = {r["unit"] for r in json.loads(P.rd(P.STORE))}
        self.assertEqual(stored & self.cut, set())

    def test_upgrades_stay_in_the_roster_and_go_up_a_tier(self):
        nxt, tier, fam = (self.sec(n) for n in ("next", "tier", "family"))
        self.assertEqual((set(nxt) | set(nxt.values()) | set(tier) | set(fam)) & self.cut, set())
        home = {t: n for n, k in P.KEEP.items() for t in k}
        links = [(a, b) for a, b in nxt.items() if a in home]
        self.assertGreater(len(links), 60)
        for a, b in links:
            self.assertEqual(home.get(b), home[a], (a, b))
            if len(P.slot(a, self.rows[a])) > 1:
                self.assertGreater(P.RANK[self.rows[b]["tier"]], P.RANK[self.rows[a]["tier"]], (a, b))


if __name__ == "__main__":
    unittest.main()
