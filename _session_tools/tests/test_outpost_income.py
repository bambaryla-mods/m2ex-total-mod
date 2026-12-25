"""Outposts that earn, their limits and their lords (2026-12-24)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import outpost_lords as L
from outposts import rules

nut = lambda n: open(os.path.join(L.SS, "script", "ss63", n), encoding="utf-8").read()


class Income(unittest.TestCase):
    def test_rates_cover_every_house_and_match_the_texts(self):
        t = nut("outpost_rules.nut")
        table = lambda n: {k: int(v) for k, v in re.findall(r"(\w+) = (\d+)", re.search(rf"let {n} = \{{(.+?)\}}", t)[1])}
        self.assertEqual(set(table("INN_SHARE")), set(rules.INN_REFILL))
        self.assertEqual(set(table("MANOR_RENT")), set(rules.MANOR))
        self.assertIn("20% to 50%", rules.TEXTS["outpost_inn_site"][1])
        self.assertIn("100 to 300", rules.TEXTS["outpost_manor_site"][1])
        self.assertEqual(int(re.search(r"const LOGGING = (\d+)", t)[1]), rules.LOGGING_PAY)

    def test_limits(self):
        t = re.search(r"let LIMIT = \{(.+?)\}", nut("outpost_rules.nut"))[1]
        self.assertEqual(dict(re.findall(r'(\w+) = "(\w+)"', t)),
                         {"fortress": "province", "foundry": "region", "monastery": "region", "muster": "region"})

    def test_general_pay_is_a_tenth(self):
        self.assertIn("const UPKEEP = 100 ", nut("service.nut"))
        self.assertNotIn("1000 per rank", nut("army_panel.nut"))


class Works(unittest.TestCase):
    def test_turns_by_points(self):
        t = nut("outpost_rules.nut")
        least = int(re.search(r"const WORK_POINTS = (\d+)", t)[1])
        f = re.search(r"let t = (\d+) - \(points - WORK_POINTS\) / (\d+)", t)
        turns = lambda p: 0 if p < least else max(1, int(f[1]) - (p - least) // int(f[2]))
        self.assertEqual([turns(p) for p in (9, 10, 14, 15, 20, 25, 30, 200)], [0, 5, 5, 4, 3, 2, 1, 1])
        self.assertNotIn("BUILD_TURNS", nut("castle_build.nut") + nut("army_panel.nut"))


class Lords(unittest.TestCase):
    def test_script_and_data_name_the_same_traits(self):
        got = dict(re.findall(r'(\w+) = "(CW_Lord_\w+)"', nut("outpost_lords.nut")))
        self.assertEqual(set(got.values()), set(L.LORDS))
        self.assertEqual(set(got), set(rules.MARKERS) | {"fortress"})

    def test_texts_say_what_the_script_does(self):
        t = nut("outpost_rules.nut")
        row = lambda n: tuple(int(x) for x in re.search(rf"let {n} = \[0, ([\d, ]+)\]", t)[1].split(","))
        self.assertEqual(row("LORD_REFILL"), L.LORDS["CW_Lord_Fortress"][6])
        for k in ("Village", "Inn", "Manor"):
            self.assertEqual(row("LORD_PCT"), L.LORDS["CW_Lord_" + k][6])

    def test_installed_and_removable(self):
        e = open(L.EDCT, encoding="latin-1", newline="").read()
        v = open(L.VNVS, encoding="utf-16", newline="").read()
        for t in L.LORDS:
            self.assertEqual(len(re.findall(rf"(?m)^Trait {t}\r$", e)), 1)
        for k in re.findall(r"(?:Level|Description|EffectsDescription) (CW_Lord_\w+)", e):
            self.assertEqual(v.count("{" + k + "}"), 1, k)
        self.assertEqual(L.add(*L.strip(e, v)), (e, v))
        self.assertNotIn("CW_Lord_", "".join(L.strip(e, v)))


if __name__ == "__main__":
    unittest.main()
