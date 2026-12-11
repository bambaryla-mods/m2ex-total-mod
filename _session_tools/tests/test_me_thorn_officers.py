"""User look-check 2026-11-25 (pic: a Thorns officer holding a sword and a bare pole): DaC's dorwin_flag bearer has a
pole and no flag cloth (DaC's own file is identical). No unit may carry it; Thorn units carry banner_thorns instead."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
EDU = os.path.abspath(os.path.join(HERE, "..", "..", "data", "export_descr_unit.txt"))


class TestThornOfficers(unittest.TestCase):
    def test_no_flagless_bearer(self):
        edu = open(EDU, encoding="latin-1").read()
        users = []
        for b in re.split(r"\n(?=type\s)", edu):
            m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
            if m and re.search(r"(?m)^officer[ \t]+dorwin_flag\s*$", b):
                users.append(m.group(1))
        self.assertEqual(users, [])

    def test_thorn_units_keep_a_bearer(self):
        edu = open(EDU, encoding="latin-1").read()
        for b in re.split(r"\n(?=type\s)", edu):
            m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
            if m and m.group(1) in ("Thorn Guard", "Regent Bowguard", "Vineyard Levies"):
                self.assertRegex(b, r"(?m)^officer[ \t]+banner_thorns\s*$", m.group(1))


if __name__ == "__main__":
    unittest.main()
