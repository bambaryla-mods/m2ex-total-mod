"""User 2026-11-25: 'lorien should be galadhrim (the guys living in portugal), noldor (eregion) should be noldor' (shown names; the ids followed on 2026-12-04)."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
NUT = os.path.abspath(os.path.join(HERE, "..", "..", "script", "ss63", "realm_data.nut"))


class TestRealmStems(unittest.TestCase):
    def test_stems(self):
        t = open(NUT, encoding="utf-8").read()
        stem = dict(re.findall(r'(?m)^\s*(\w+) = \{ ruleset = "\w+", stem = "([^"]+)" \}', t))
        self.assertEqual(stem["galadhrim"], "Galadhrim")
        self.assertEqual(stem["noldor"], "Noldor")


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
