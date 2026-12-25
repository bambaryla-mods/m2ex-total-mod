"""Task 6: the European units become mercenaries (pure transform over the live EDU/EDB/text)."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BACKUP = "data/_backup_europa_mercs_2026-11-23"       # without it the live files are the input: already transformed
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")


def blocks(edu):
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", edu):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        if m:
            out[m.group(1)] = b
    return out


class TestEuropaMercs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from europa_mercs import transform, KEPT, DROPPED, GUARDS
        cls.KEPT, cls.DROPPED, cls.GUARDS = KEPT, DROPPED, GUARDS
        # the originals: the backup once europa_mercs.py has been applied, else the live files
        BK = os.path.join(D, "_backup_europa_mercs_2026-11-23")
        src = lambda p: os.path.join(BK, os.path.basename(p)) if os.path.exists(os.path.join(BK, os.path.basename(p))) else os.path.join(D, p)
        rd = lambda p, e="latin-1": open(src(p), encoding=e, newline="").read()
        cls.edu0, cls.edb0, cls.txt0 = rd("export_descr_unit.txt"), rd("export_descr_buildings.txt"), rd("text/export_units.txt", "utf-16")
        cls.edu, cls.edb, cls.txt = transform(cls.edu0, cls.edb0, cls.txt0)
        cls.B0, cls.B = blocks(cls.edu0), blocks(cls.edu)

    def test_26_kept_with_ladder_windows(self):
        self.assertEqual(len(self.KEPT), 26)
        self.assertEqual(self.KEPT["European Mailed Knights"], (None, 1))
        self.assertEqual(self.KEPT["European Late Arquebusiers"], (5, None))
        self.assertEqual(self.DROPPED, ["European Pistoliers"])
        self.assertEqual(self.GUARDS, ["European Guard", "European Knights Guard"])

    def test_europa_ownership_gone_from_mercs_and_pistoliers(self):
        for t in list(self.KEPT) + self.DROPPED:
            if t not in self.B:                 # deleted since (European Landsknecht Pikemen, batch 5 2026-12-08)
                continue
            own = re.search(r"(?m)^ownership\s+([^;\r\n]*)", self.B[t]).group(1)
            self.assertNotIn("europa", own, t)
            self.assertIn("commonwealth", own, t)

    def test_guards_untouched(self):
        for t in self.GUARDS:
            self.assertEqual(self.B[t], self.B0[t])

    @need(BACKUP)
    def test_merc_cut_on_kept_stats(self):
        from ep_common import merc_cut
        def stats(b):
            f = lambda k: [x.strip() for x in re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b).group(1).split(",")]
            p, a, m = f("stat_pri"), f("stat_pri_armour"), f("stat_mental")
            return {"atk": int(p[0]), "chg": int(p[1]), "arm": int(a[0]), "dfn": int(a[1]), "mor": int(m[0])}
        for t in self.KEPT:
            self.assertEqual(stats(self.B[t]), merc_cut(stats(self.B0[t])), t)

    def test_no_europa_recruit_lines_for_european_units(self):
        self.assertFalse(re.search(r'recruit_pool\s+"European [^"]+".*europa', self.edb))

    def test_mercenary_display_names(self):
        self.assertIn("{European_Mailed_Knights}Mercenary Mailed Knights", self.txt)
        self.assertNotIn("{European_Mailed_Knights}European Mailed Knights", self.txt)
        self.assertIn("{European_Guard}European Guard", self.txt)       # guards keep their name

    def test_live_european_blocks_are_the_transform_of_the_originals(self):
        # later tasks append units (Task 8), so compare the European blocks, not the whole file
        live = blocks(open(os.path.join(D, "export_descr_unit.txt"), encoding="latin-1", newline="").read())
        for t in list(self.KEPT) + self.DROPPED + self.GUARDS:
            if t not in live:                   # deleted since (European Landsknecht Pikemen, batch 5 2026-12-08)
                continue
            self.assertEqual(live[t].rstrip(), self.B[t].rstrip(), t)

    def test_idempotent(self):
        from europa_mercs import transform
        self.assertEqual(transform(self.edu, self.edb, self.txt), (self.edu, self.edb, self.txt))


if __name__ == "__main__":
    unittest.main()
