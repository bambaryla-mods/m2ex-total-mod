"""Army sort plan Task 11: classify every EDU type into the 12 sort categories (gen_army_sort.py)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))


class TestArmySort(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_army_sort as g
        cls.g = g
        cls.table = g.build()

    def cat(self, t):
        return self.g.CATS[self.table[t]]

    def test_cats(self):
        self.assertEqual(self.g.CATS, ["heavy_cav", "light_cav", "missile_cav", "spear", "spearwall", "halberd", "sword1h",
                                      "twohand", "archer", "crossbow", "gun", "artillery"])

    def test_spearwall(self):
        for t in ["Noble Pikemen", "Polish Knight Halberdiers", "European Pikemen"]:
            self.assertEqual(self.cat(t), "spearwall", t)

    def test_melee(self):
        self.assertEqual(self.cat("Gondor Spearmen"), "spear")
        self.assertEqual(self.cat("Albanian Heavy Spears"), "spear")       # long pike taken away (brace-assert sweeps)
        self.assertEqual(self.cat("European Halberdiers"), "halberd")
        self.assertEqual(self.cat("Dale Swordmasters"), "twohand")
        self.assertEqual(self.cat("ord_eaglewatch_twoh"), "twohand")
        self.assertEqual(self.cat("Polish Swordsmen of Empire"), "sword1h")

    def test_cavalry(self):
        self.assertEqual(self.cat("Polish Knights"), "heavy_cav")
        self.assertEqual(self.cat("Polish Nobles"), "light_cav")
        self.assertEqual(self.cat("Wolosi"), "missile_cav")

    def test_missile(self):
        self.assertEqual(self.cat("Polish Empire archers"), "archer")
        self.assertEqual(self.cat("European Crossbowmen"), "crossbow")
        self.assertEqual(self.cat("Piechota"), "gun")

    def test_artillery(self):
        edu = open(os.path.join(HERE, "..", "..", "data", "export_descr_unit.txt"), encoding="latin-1").read()
        sieges = [re.match(r"type\s+(.+?)\s*$", b.split("\n")[0]).group(1) for b in re.split(r"\n(?=type\s)", edu)
                  if b.startswith("type") and re.search(r"(?m)^category\s+siege", b)]
        self.assertTrue(sieges)
        for t in sieges:
            self.assertEqual(self.cat(t), "artillery", t)

    def test_ranks_in_range(self):
        self.assertGreater(len(self.table), 1000)
        for t, r in self.table.items():
            self.assertTrue(0 <= r <= 11, t)

    def test_emit(self):
        out = self.g.emit(self.table)
        self.assertIn("return {", out)
        self.assertIn('["Polish Knights"] = 0,', out)
        # Quirrel needs a comma after every [exp] = exp slot ("cannot break deref" otherwise)
        for line in out.splitlines():
            if line.strip().startswith('["'):
                self.assertTrue(line.rstrip().endswith(","), line)


if __name__ == "__main__":
    unittest.main()
