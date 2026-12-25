"""User, 2026-11-24: 'undead units should belong only to undead, the ones you added should be specifically uruk and not
touch undead' (me_build/undead_split.py), checked on the LIVE files."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
SD = os.path.join(HERE, "..", "..", "data")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def lst(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return [x.strip() for x in m.group(1).split(",") if x.strip()] if m else []


class TestUndeadSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import undead_split as us, build_models as bm
        cls.us, cls.bm = us, bm
        cls.B = bm.ss_blocks(rd(os.path.join(SD, "export_descr_unit.txt")))
        cls.orig = bm.ss_blocks(bm.baseline_edu())
        cls.edb = rd(os.path.join(SD, "export_descr_buildings.txt"))

    def lines(self, t):
        return re.findall(rf'(?m)^[ \t]*recruit_pool[ \t]+"{re.escape(t)}"[^\r\n]*', self.edb)

    def test_undead_units_are_undead_only(self):
        self.assertEqual(len(self.us.UNDEAD), 6)                 # rulings6.py deleted the seventh
        self.assertNotIn("Vampire skeleton khorne warrior", self.B)
        for t in self.us.UNDEAD:
            own = lst(self.B[t], "ownership")
            from horde_split.common import DEAD   # horde split 2026-12-11: a dead domain owns it now
            dead = {o for o in own if o != "slave"}              # shared skeletons have several dead owners
            self.assertTrue(dead and dead <= set(DEAD), (t, own))
            self.assertNotIn("uruks", own, t)
            ls = self.lines(t)
            if t in self.us.REMODELLED:                  # the recruitable three; the other four were spawn-only
                self.assertTrue(ls, t)
            for l in ls:                                         # recruited by exactly the dead factions that own it
                facs = re.search(r"factions\s*\{([^}]*)\}", l).group(1)
                self.assertEqual({x.strip() for x in facs.split(",") if x.strip()}, dead, t)

    def test_original_looks_back(self):
        for t in self.us.REMODELLED:
            self.assertEqual(self.bm._models(self.B[t]), self.bm._models(self.orig[t]), t)

    def test_uruk_copies(self):
        text = open(os.path.join(SD, "text", "export_units.txt"), encoding="utf-16").read()
        for t, name in self.us.REMODELLED.items():
            c = self.B[t + " me"]
            self.assertEqual(lst(c, "ownership")[:1], ["uruks"], t)
            self.assertTrue(self.bm._models(c)[0].startswith("me_"), t)          # the DaC look
            ls = self.lines(t + " me")
            self.assertTrue(ls and all(re.search(r"factions\s*\{\s*uruks,\s*\}", l) for l in ls), t)
            dic = lst(c, "dictionary")[0].split(";")[0]
            self.assertRegex(text, r"(?m)^\{" + re.escape(dic) + r"\}" + re.escape(name) + r"\s*$")


if __name__ == "__main__":
    unittest.main()
