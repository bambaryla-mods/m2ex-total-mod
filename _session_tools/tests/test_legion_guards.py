"""King's Legion review finding 7 (2026-12-03): every script that hands out or takes chevrons outside battle skips legion
units (their experience is the legion's chevron count alone). Static check of the functions that write experience."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", "..", "script", "ss63"))


def body(fname, func):
    t = open(os.path.join(SS, fname), encoding="utf-8").read()
    m = re.search(r"(?m)^function " + func + r"\(.*?^}", t, re.S)
    assert m, (fname, func)
    return m.group(0)


class TestLegionGuards(unittest.TestCase):
    def test_sejm_veterans(self):
        self.assertIn("isLegionType", body("sejm.nut", "veterans"))

    def test_scars_rush(self):
        self.assertIn("isLegionType", body("scars.nut", "rushArmy"))

    def test_honours_award(self):
        self.assertIn("isLegionType", body("honours.nut", "award"))


if __name__ == "__main__":
    unittest.main()
