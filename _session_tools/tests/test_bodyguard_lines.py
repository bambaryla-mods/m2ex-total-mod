"""Bodyguard allegiance plan, Task 2: the hand-written bodyguard grid (bodyguard_lines.py -> script/ss63/bodyguard_lines.nut)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SD = os.path.join(HERE, "..", "..", "data")

ROW = {"Infantry": 0, "Halberd": 1, "Spearmen": 2, "Archer": 3, "Gun": 4, "LightCav": 5, "HeavyCav": 6, "MountedMissile": 7}
ORDERS = ["templar", "hospitaller", "teutonic", "tau", "santiago", "montesa", "lazarus", "eaglewatch", "dawnguard",
          "hunters", "oathkeepers"]


class TestBodyguardLines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import bodyguard_lines as bl
        cls.bl = bl
        edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
        cls.types = set(t.strip() for t in re.findall(r"(?m)^type\s+(.+?)\s*$", edu))

    def cell(self, line, tier, row):
        return self.bl.LINES[line]["cells"][tier - 1][ROW[row]]

    def test_shape(self):
        self.assertEqual(len(self.bl.LINES), 16)
        self.assertEqual(len(self.bl.ROWS), 8)
        self.assertEqual(len(self.bl.TIERS), 4)
        for k, l in self.bl.LINES.items():
            self.assertEqual(len(l["cells"]), 4, k)
            for t in l["cells"]:
                self.assertEqual(len(t), 8, k)

    def test_allegiances(self):
        self.assertEqual(self.bl.ORDER, ["Polonus", "Burgensis", "Romanus", "Britonus", "Apostate", "Hunter"])
        want = {"Polonus": ["polonus", "black_laurel", "lazarus"], "Burgensis": ["burgensis", "teutonic", "tau"],
                "Romanus": ["romanus", "templar", "eaglewatch"], "Britonus": ["britonus", "hospitaller", "montesa"],
                "Apostate": ["oathkeepers", "santiago"], "Hunter": ["dawnguard", "hunters"]}
        for a, lines in want.items():
            self.assertEqual(self.bl.ALLEGIANCES[a]["lines"], lines, a)
            for l in lines:
                self.assertEqual(self.bl.LINES[l]["allegiance"], a, l)
        self.assertEqual(self.bl.ALLEGIANCES["Apostate"]["trait"], "Apostate")
        self.assertEqual(self.bl.ALLEGIANCES["Hunter"]["trait"], "Hunter_of_the_Dark")
        self.assertEqual(self.bl.ALLEGIANCES["Burgensis"]["school"], "burgher")
        self.assertIsNone(self.bl.ALLEGIANCES["Hunter"]["school"])

    def test_epithets(self):
        self.assertEqual(self.bl.LINES["dawnguard"]["epithet"], "of the Dawnguard")
        self.assertEqual(self.bl.LINES["hunters"]["epithet"], "of the Hunters' Order")
        self.assertIsNone(self.bl.LINES["polonus"]["epithet"])

    def test_t1_identical(self):
        want = ["Volunteer Infantry BG", None, "bord spe", "LuchnikiC", None, "carlsson cav", None, "Wolosi"]
        for k, l in self.bl.LINES.items():
            self.assertEqual(l["cells"][0], want, k)

    def test_types_exist(self):
        for k, l in self.bl.LINES.items():
            for t in l["cells"]:
                for u in t:
                    if u is not None:
                        self.assertIn(u, self.types, (k, u))

    def test_order_lines_t2_empty(self):
        for o in ORDERS:
            self.assertEqual(self.bl.LINES[o]["cells"][1], [None] * 8, o)

    def test_spot_cells(self):
        self.assertEqual(self.cell("polonus", 4, "HeavyCav"), "Late Hussars")
        self.assertIsNone(self.cell("burgensis", 2, "Gun"))                      # the old Handgunners were deleted ...
        self.assertIsNone(self.cell("burgensis", 3, "Archer"))
        self.assertEqual(self.cell("burgensis", 3, "Gun"), "Burgher City Handguns")      # ... their line starts here
        self.assertEqual(self.cell("black_laurel", 2, "Infantry"), "Northmen Heavy Infantry A")
        self.assertEqual(self.cell("black_laurel", 2, "Spearmen"), "Elven Heavy Infantry B")
        self.assertEqual(self.cell("black_laurel", 2, "Gun"), "Thunderers")
        self.assertEqual(self.cell("teutonic", 4, "Halberd"), "ord_teutonic_twoh")
        self.assertEqual(self.cell("tau", 4, "Halberd"), "ord_tau_halb")
        self.assertIsNone(self.cell("dawnguard", 3, "Infantry"))
        self.assertEqual(self.cell("dawnguard", 3, "LightCav"), "ord_dawnguard_lcav")
        self.assertEqual(self.cell("romanus", 4, "MountedMissile"), "Roman Medieval Praetorian Cavalry")
        self.assertIsNone(self.cell("burgensis", 4, "Spearmen"))

    def test_halb_alternation(self):
        for o in ["teutonic", "templar", "hospitaller", "lazarus", "oathkeepers", "dawnguard"]:
            self.assertEqual(self.cell(o, 4, "Halberd"), f"ord_{o}_twoh")
        for o in ["tau", "eaglewatch", "montesa", "santiago", "hunters"]:
            self.assertEqual(self.cell(o, 4, "Halberd"), f"ord_{o}_halb")

    def test_no_unit_twice_in_a_line(self):
        for k, l in self.bl.LINES.items():
            us = [u for t in l["cells"] for u in t if u is not None]
            self.assertEqual(len(us), len(set(us)), k)

    def test_emit_roundtrip(self):
        out = self.bl.emit()
        self.assertIn("return {", out)
        gaps = sum(1 for l in self.bl.LINES.values() for t in l["cells"] for u in t if u is None)
        fills = sum(1 for l in self.bl.LINES.values() for t in l["cells"] for u in t if u is not None)
        body = out.split("lines = {", 1)[1]
        self.assertEqual(len(re.findall(r"\bnull\b", body.split("\n  }\n", 1)[0])) >= gaps, True)
        cells_part = re.findall(r"cells = \[(.*?)\]\s*\}", body, re.S)
        self.assertEqual(sum(len(re.findall(r'"[^"]*"', c)) for c in cells_part), fills)
        self.assertEqual(sum(len(re.findall(r"\bnull\b", c)) for c in cells_part), gaps)


if __name__ == "__main__":
    unittest.main()
