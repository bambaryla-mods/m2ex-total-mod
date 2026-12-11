"""Task 13: chevron upgrade chains run inside each protectorate nation (gen_unit_upgrades.py output)."""
import os, re, unittest
NUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "script", "ss63", "unit_upgrade_data.nut")


def table(name, text):
    blk = re.search(r"(?ms)^  %s = \{(.*?)^  \}" % name, text).group(1)
    return dict(re.findall(r'"([^"]+)" : "?([^"\r\n]+?)"?\s*$', blk, re.M))


class TestUnitUpgrades(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t = open(NUT, encoding="utf-8").read()
        cls.nxt, cls.fam, cls.tier = table("next", t), table("family", t), table("tier", t)

    def test_serbian_militia_spears_upgrade_within_serbia(self):
        self.assertIn("Serbian Light Spears", self.nxt)
        self.assertTrue(self.nxt["Serbian Light Spears"].startswith("Serbian "), self.nxt["Serbian Light Spears"])

    def test_protectorate_chains_never_cross_nations(self):
        prot = [a for a in self.nxt if self.fam.get(a, "").startswith("protectorate:")]
        self.assertGreater(len(prot), 100)
        for a in prot:
            self.assertEqual(self.fam[a], self.fam[self.nxt[a]], (a, self.nxt[a]))

    def test_protectorate_chains_go_up_a_tier(self):
        order = {"militia": 0, "prof": 1, "elite": 2}
        for a, b in self.nxt.items():
            if self.fam.get(a, "").startswith("protectorate:"):
                self.assertLess(order[self.tier[a]], order[self.tier[b]], (a, b))

    def test_cw_school_chains_kept(self):
        self.assertGreaterEqual(len([a for a in self.nxt if not self.fam.get(a, "").startswith("protectorate:")]), 60)


if __name__ == "__main__":
    unittest.main()
