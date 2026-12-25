"""Task 2: the protectorate roster tables are importable as data (medm_native_tables.build())."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

_D = None


def data():
    global _D
    if _D is None:
        from medm_native_tables import build
        _D = build()
    return _D


class TestRosters(unittest.TestCase):
    @need("MEDM")
    def test_28_nations_poland_parked(self):
        n = data()["nations"]
        self.assertEqual(len(n), 28)
        self.assertNotIn("Poland", n)
        self.assertIn("Pskov", n)

    @need("MEDM")
    def test_only_gap_is_norway_medium_cavalry(self):
        missing = [(n, s["slot"]) for n, v in data()["nations"].items() for s in v["slots"]
                   if not s["optional"] and s["name"] == "—"]
        self.assertEqual(missing, [("Norway", "Medium Cavalry")])

    @need("MEDM")
    def test_generic_bodyguard_is_noble_court(self):
        for n, v in data()["nations"].items():
            for s in v["slots"]:
                if s["medm_source"] == "General's Bodyguard":
                    self.assertEqual(s["name"], f"{v['demonym']} Noble Court")

    @need("MEDM")
    def test_conversions_marked(self):
        for v in data()["nations"].values():
            for s in v["slots"]:
                self.assertEqual(s["convert"] is not None, "given a" in s["note"], s)
                if s["convert"]:
                    self.assertIn(s["convert"], ("halberd", "pike"))

    @need("MEDM")
    def test_nation_fields(self):
        v = data()["nations"]["Serbia"]
        self.assertEqual(v["id"], "serbia")
        self.assertEqual(v["demonym"], "Serbian")
        self.assertEqual(v["regions"], ["Serbia"])
        self.assertEqual(v["medm_slot"], "teutonic_order")

    @need("MEDM")
    def test_pskov_uses_russia_slot(self):
        self.assertEqual(data()["nations"]["Pskov"]["medm_slot"], "russia")

    @need("MEDM")
    def test_build_has_no_side_effects(self):
        import medm_native_tables as m
        self.assertTrue(hasattr(m, "OUT"))
        before = os.path.getmtime(m.OUT)
        m.build()
        self.assertEqual(os.path.getmtime(m.OUT), before)


if __name__ == "__main__":
    unittest.main()
