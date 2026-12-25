"""Foreign legion agreements (2026-12-14): each nation's unit list for the Research window's choice page."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gen_agreement_data as G


class TestAgreementData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.units = G.nation_units(G.rd(G.EDB), G.nations())
        cls.faith = G.unit_faith(G.rd(G.EDB))

    def test_every_nation_has_units(self):
        self.assertEqual(len(self.units), 59)          # one Eneidain nation, no TESTWUP ones (2026-12-18); + Lindon,
        # Altishar-Luin, Numeriil, Sudmerigo (legion_nations.py, 2026-12-23)
        self.assertFalse([n for n, t in self.units.items() if not sum(t.values(), [])])

    def test_lithuania_tiers(self):
        u = self.units["lithuania"]
        self.assertIn("Lithuanian Light Archers", u["militia"])
        self.assertIn("Lithuanian Medium Swords", u["prof"])
        self.assertIn("Lithuanian Heavy Swords", u["elite"])
        self.assertEqual(len(sum(u.values(), [])), 16)

    def test_a_unit_is_listed_once(self):
        for n, t in self.units.items():
            flat = sum(t.values(), [])
            self.assertEqual(len(flat), len(set(flat)), n)

    def test_faith(self):
        self.assertEqual(self.faith["Albanian Light Archers"], 20)
        self.assertEqual(self.faith["me_enedwaith_guardsmen"], 80)
        self.assertNotIn("Lebennin Guardsmen", self.faith)

    def test_faith_keys_have_commas(self):
        """Quirrel refuses ["a"] = 1 followed by ["b"] = 2 without a comma"""
        rows = [l for l in G.render(self.units, self.faith).split("\n") if l.startswith('    ["')]
        self.assertEqual(len(rows), len(self.faith))
        self.assertFalse([l for l in rows if not l.endswith(",")])

    def test_file_is_current(self):
        self.assertEqual(open(G.OUT, encoding="utf-8").read(), G.render(self.units, self.faith))


if __name__ == "__main__":
    unittest.main()
