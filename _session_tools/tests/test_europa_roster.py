"""Task 8: Europa's own roster (europa_roster.plan(): everything except the model install)."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
SD = os.path.join(HERE, "..", "..", "data")


@need("data/_backup_europa_mercs_2026-11-23")
class TestEuropaRoster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import europa_roster as er
        cls.er = er
        cls.P = er.plan()

    def test_17_units(self):
        self.assertEqual(len(self.P["units"]), 17)

    def test_every_model_resolves(self):
        from medm_import import first_entry
        for u in self.P["units"]:
            for mod, name, slot in u["sources"]:
                self.assertIsNotNone(first_entry(mod, name), (u["type"], name))

    def test_officers_country_flag_no_europa_banner(self):
        mdb = open(os.path.join(SD, "unit_models", "battle_models.modeldb"), encoding="latin-1").read().lower()
        for u in self.P["units"]:
            offs = re.findall(r"(?m)^officer\s+(\S+)", u["edu"])
            self.assertTrue(offs[0].startswith("flag_knightfit_"), u["type"])
            self.assertIn(f"{len(offs[0])} {offs[0].lower()}", mdb, offs[0])
            self.assertNotIn("banner_europa", offs)

    def test_stats_one_step_below_cw_per_role(self):
        from ep_common import cw_average, score
        def sc(b):
            f = lambda k: [x.strip() for x in re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b).group(1).split(",")]
            p, a, m = f("stat_pri"), f("stat_pri_armour"), f("stat_mental")
            return int(p[0]) + int(p[1]) + int(a[0]) + int(a[1]) + int(m[0])
        for u in self.P["units"]:
            mil = score(cw_average(u["role"], "militia"))
            want = {"elite": score(cw_average(u["role"], "prof")), "prof": mil, "militia": round(mil * 40 / 56)}[u["tier"]]
            self.assertLessEqual(abs(sc(u["edu"]) - want), 1, (u["type"], sc(u["edu"]), want))

    def test_ownership_europa_only(self):
        for u in self.P["units"]:
            self.assertEqual(re.search(r"(?m)^ownership\s+([^;\r\n]*)", u["edu"]).group(1).strip(), "europa, slave")

    def test_levels_match_models(self):
        for u in self.P["units"]:
            lv = re.search(r"(?m)^armour_ug_levels\s+([^;\r\n]*)", u["edu"]).group(1).split(",")
            md = re.search(r"(?m)^armour_ug_models\s+([^;\r\n]*)", u["edu"]).group(1).split(",")
            self.assertEqual(len(lv), len(md), u["type"])

    def test_recruit_lines_take_the_pairs_placement(self):
        for u in self.P["units"]:
            n = len(re.findall(r'recruit_pool\s+"%s".*factions \{ europa, \}' % re.escape(u["type"]), self.P["edb"]))
            self.assertEqual(n, u["pair_lines"], u["type"])
            self.assertGreater(n, 0, u["type"])

    def test_live_europa_lines_are_the_planned_ones(self):
        # later tasks add other factions' lines (protectorates), so compare Europa's recruit lines only
        live = open(os.path.join(SD, "export_descr_buildings.txt"), encoding="latin-1", newline="").read()
        eu = lambda t: sorted(l.strip() for l in re.findall(r'(?m)^[ \t]*recruit_pool[^\r\n]*factions \{ europa, \}[^\r\n]*', t))
        self.assertEqual(eu(live), eu(self.P["edb"]))


if __name__ == "__main__":
    unittest.main()
