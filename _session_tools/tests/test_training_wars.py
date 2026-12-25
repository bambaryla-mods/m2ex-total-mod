"""Training grounds and the Chronicle's war ledger (2026-12-24): what the scripts lean on in other files."""
import os, re, unittest
SC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "script"))
nut = lambda n: open(os.path.join(SC, *n.split("/")), encoding="utf-8").read()


class Training(unittest.TestCase):
    def test_every_school_has_its_units(self):
        groups = nut("ss63/recruit_groups.nut")
        ids = set(re.findall(r'\{ id = "(\w+)"', groups))
        renamed = dict(re.findall(r"(\w+) = \"(\w+)\"", re.search(r"let GROUP_OF = \{(.*)\}", nut("ss63/training.nut"))[1]))
        schools = re.findall(r'"(\w+)"', re.search(r"let ORDER = \[(.*)\]", nut("ss63/schools.nut"))[1])
        self.assertEqual(len(schools), 4)
        for s in schools:
            g = renamed.get(s, s)
            self.assertIn(g, ids)
            self.assertGreater(len(re.findall(r'\] = \[[^\]]*"%s"' % g, groups)), 10, g)

    def test_one_order_for_all_grounds(self):
        """2026-12-25: every ground keeps its own plan and one button orders them all; rules live in training.nut"""
        rules, win = nut("ss63/training.nut"), nut("ss63/training_window.nut")
        exported = re.search(r"return \{ ([^}]*) \}\s*$", rules)[1].split(", ")
        for name in set(re.findall(r"T\(\)\.(\w+)", win)):
            self.assertIn(name, exported)
        self.assertIn("T().order(plans)", win)
        self.assertIn("T().fit(plans, stockOf)", win)

    def test_the_grounds_kind_exists(self):
        self.assertIn('id = "muster"', nut("ss63/outpost_rules.nut"))
        self.assertIn('held("muster")', nut("ss63/training.nut"))

    def test_loaded(self):
        ui, core = nut("main.nut").split("CORE_MODULES", 1)
        self.assertIn('"ss63.training_window"', ui)
        for m in ("ss63.training", "ss63.war_ledger"):
            self.assertIn(f'"{m}"', core)

    def test_openers(self):
        self.assertIn('require("ss63.training_window").openWindow()', nut("ss63/army_panel.nut"))
        book = nut("ss63/chronicle_book.nut")
        self.assertIn('tabBtn("wars", "Wars")', book)
        self.assertIn('require("ss63.war_ledger").view()', book)

    def test_titles_fit(self):
        for t in re.findall(r'letter\(\$?"[^"]*", "([^"]+)"', nut("ss63/training.nut")):
            self.assertLessEqual(len(t), 40)


if __name__ == "__main__":
    unittest.main()
