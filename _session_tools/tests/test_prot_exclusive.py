"""Task 12: a protectorate region recruits only its nation's units (prot_exclusive.transform)."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
D = os.path.join(HERE, "..", "..", "data")
BK = os.path.join(D, "_backup_prot_exclusive_2026-11-24")


def cw_lines(edb):
    return [l.strip() for l in re.findall(r'(?m)^[ \t]*recruit_pool[^\r\n]*factions \{ commonwealth, \}[^\r\n]*', edb)]


class TestProtExclusive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from prot_exclusive import transform
        p = os.path.join(BK, "export_descr_buildings.txt")
        cls.edb0 = open(p if os.path.exists(p) else os.path.join(D, "export_descr_buildings.txt"), encoding="latin-1", newline="").read()
        cls.edb, cls.report = transform(cls.edb0)

    def test_native_lines_are_protectorate_or_renaissance_only(self):
        # Renaissance (SS63_REN_) lines are retired by Task 14
        for l in cw_lines(self.edb):
            if re.search(r"(?<!not )hidden_resource school_native\b", l):
                self.assertTrue("hidden_resource prot_" in l or "SS63_REN_" in l, l)

    def test_ungated_lines_excluded_from_protectorates(self):
        for l in cw_lines(self.edb):
            if not re.search(r"(?<!not )hidden_resource (school_\w+|prot_\w+|cw_noschool)", l):
                self.assertIn("and not hidden_resource school_native", l)

    def test_protectorate_lines_untouched(self):
        prot = lambda t: [l for l in cw_lines(t) if "hidden_resource prot_" in l]
        self.assertEqual(prot(self.edb), prot(self.edb0))
        self.assertEqual(len(prot(self.edb)), len(prot(self.edb0)))

    @need("data/_backup_prot_exclusive_2026-11-24")
    def test_counts(self):
        self.assertEqual(self.report["removed"], 330)      # +60 lore lines already say "not ... school_native": kept
        self.assertEqual(self.report["excluded"], 21)

    def test_other_factions_untouched(self):
        other = lambda t: [l for l in re.findall(r'(?m)^[ \t]*recruit_pool[^\r\n]*', t) if "factions { commonwealth, }" not in l]
        self.assertEqual(other(self.edb), other(self.edb0))

    def test_idempotent(self):
        from prot_exclusive import transform
        self.assertEqual(transform(self.edb)[0], self.edb)


if __name__ == "__main__":
    unittest.main()
