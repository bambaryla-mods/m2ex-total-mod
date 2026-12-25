"""Task 9: Europa's scripted armies / starting armies / garrisons use the new Europa roster."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
CAMP = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign")
BK = os.path.join(SS, "data", "_backup_europa_refs_2026-11-23")
GUARDS = {"European Guard", "European Knights Guard"}


def original(p):
    b = os.path.join(BK, os.path.basename(p))
    return open(b if os.path.exists(b) else p, encoding="latin-1", newline="").read()


def europa_units(text, kind):
    """unit names inside Europa contexts: spawn_army blocks with 'faction europa' / the descr_strat europa section"""
    out = []
    if kind == "script":
        for blk in re.findall(r"(?ms)^\s*spawn_army\s*$(.*?)^\s*end\s*$", text):
            if re.search(r"(?m)^\s*faction europa\s*$", blk):
                out += re.findall(r"(?m)^\s*unit\s+(.+?)\s+exp ", blk)
    else:
        m = re.search(r"(?ms)^faction\s+europa\b.*?(?=^faction\s|\Z)", text)
        out += re.findall(r"(?m)^unit\s+(.+?)\s+exp ", m.group(0))
    return [u.strip() for u in out]


class TestEuropaRefs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import europa_refs as r
        cls.r = r
        cls.s0, cls.d0 = original(os.path.join(CAMP, "campaign_script.txt")), original(os.path.join(CAMP, "descr_strat.txt"))
        cls.g0 = original(os.path.join(SS, "script", "ss63", "start_garrison_data.nut"))
        cls.s, cls.d, cls.g = r.rewrite_script(cls.s0), r.rewrite_strat(cls.d0), r.rewrite_garrisons(cls.g0, r.europa_settlements(cls.d0))
        edu = open(os.path.join(SS, "data", "export_descr_unit.txt"), encoding="latin-1").read()
        cls.types = set(re.findall(r"(?m)^type\s+(.*?)\s*$", edu))

    def test_europa_contexts_use_no_european_units_but_guards(self):
        for text, kind in ((self.s, "script"), (self.d, "strat")):
            for u in europa_units(text, kind):
                self.assertTrue(not u.startswith("European ") or u in GUARDS, (kind, u))

    def test_every_new_name_is_an_edu_type(self):
        self.assertTrue(set(self.r.OLD_TO_NEW.values()) <= self.types, set(self.r.OLD_TO_NEW.values()) - self.types)

    def test_every_european_unit_has_a_mapping_except_guards(self):
        euro = {t for t in self.types if t.startswith("European ")}
        self.assertEqual(euro - set(self.r.OLD_TO_NEW) - GUARDS, set())

    def test_non_europa_spawns_untouched(self):
        strip = lambda t: re.sub(r"(?ms)^\s*spawn_army\s*$.*?^\s*end\s*$", "", t)
        self.assertEqual(strip(self.s), strip(self.s0))
        self.assertEqual(self.s != self.s0, os.path.exists(BK))       # without the backup the live script is the input

    def test_strat_only_europa_section_changes(self):
        cut = lambda t: re.sub(r"(?ms)^faction\s+europa\b.*?(?=^faction\s|\Z)", "", t)
        self.assertEqual(cut(self.d), cut(self.d0))

    def test_garrisons_of_europa_towns(self):
        for town in ("Groningen", "Hamburg", "Munster"):
            row = re.search(r'"%s" : \[([^\]]*)\]' % town, self.g).group(1)
            self.assertNotIn("European ", row)


if __name__ == "__main__":
    unittest.main()
