"""Which outpost pays a unit's upkeep, read from its tags (plan 2026-12-18-outposts, Task 2)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from outposts import classes, rules


class Rules(unittest.TestCase):
    def test_rules(self):
        c = classes.class_of
        self.assertEqual(c({"social": "noble", "kind": "professional"}), "manor")
        self.assertEqual(c({"social": "noble", "kind": "militia"}), "manor")
        self.assertEqual(c({"social": "soldier", "kind": "professional"}), "inn")
        self.assertEqual(c({"social": "soldier", "kind": "oldguard"}), "inn")
        self.assertEqual(c({"social": "peasant", "kind": "militia"}), "village")
        self.assertEqual(c({"social": "peasant", "kind": "none"}), "village")
        self.assertIsNone(c({}))


class Table(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.units, cls.t = classes.units(), classes.table()

    def test_no_generals_ships_or_engines(self):
        self.assertEqual([u for u in self.t if self.units[u]["general"] or self.units[u]["category"] in ("siege", "ship")], [])

    def test_every_unit_we_recruit_has_a_class(self):
        edb = open(classes.EDB, encoding="latin-1").read()
        ours = {m[1] for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\n]*factions \{[^}]*commonwealth', edb)}
        missing = [u for u in ours if u in self.units and not self.units[u]["general"]
                   and self.units[u]["category"] in ("infantry", "cavalry") and u not in self.t]
        self.assertEqual(missing, [])

    def test_what_a_place_raises_it_also_pays_for(self):
        for kind, schools in rules.RECRUITS.items():
            for us in schools.values():
                self.assertEqual({u: self.t.get(u) for u in us}, {u: kind for u in us})

    def test_generated_file_is_current(self):
        self.assertEqual(open(classes.NUT, encoding="utf-8").read(), classes.render())


if __name__ == "__main__":
    unittest.main()
