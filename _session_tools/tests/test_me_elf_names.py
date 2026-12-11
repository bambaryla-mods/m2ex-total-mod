"""Plain elf unit names (user, 2026-11-24: 'just Noldor Spearmen, guardsmen, knights etc'), checked on the LIVE text."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
SD = os.path.join(HERE, "..", "..", "data")


class TestElfNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import elf_names as en
        cls.en = en
        cls.text = open(os.path.join(SD, "text", "export_units.txt"), encoding="utf-16").read()
        edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
        cls.dic, cls.own = {}, {}
        for b in re.split(r"\r?\n(?=type\s)", edu):
            m = re.match(r"type\s+(\S+)", b)
            if m:
                cls.dic[m.group(1)] = re.search(r"(?m)^dictionary[ \t]+([^;\s]+)", b).group(1)
                o = re.search(r"(?m)^ownership[ \t]+([^;\r\n]*)", b)
                cls.own[m.group(1)] = [x.strip() for x in o.group(1).split(",")] if o else []

    def test_every_elf_unit_named(self):
        """Every Lindon / Noldor (noldor) me_ unit has a plain '<Faction> <words>' name, all distinct."""
        for fac, word in (("lindon", "Lindon"), ("noldor", "Noldor")):
            mine = [t for t, o in self.own.items() if t.startswith("me_") and o[:1] == [fac]]
            names = [self.en.NAMES[t] for t in mine]
            self.assertTrue(all(n.startswith(word + " ") for n in names), fac)
            self.assertEqual(len(set(names)), len(names), fac)

    def test_live_text(self):
        for t, name in self.en.NAMES.items():
            self.assertRegex(self.text, r"(?m)^\{" + re.escape(self.dic[t]) + r"\}" + re.escape(name) + r"\s*$", t)


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
