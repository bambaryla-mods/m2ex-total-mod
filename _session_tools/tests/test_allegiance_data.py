"""Bodyguard allegiance plan, Task 3: Apostate + Hunter_of_the_Dark traits, their text, Black Laurel unit names."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SD = os.path.join(HERE, "..", "..", "data")
BK = os.path.join(SD, "_backup_allegiance_2026-11-29", "data")


def rd(p, enc):
    with open(p, encoding=enc) as fh:
        return fh.read()


class TestAllegianceData(unittest.TestCase):
    @need("data/_backup_allegiance_2026-11-29")
    def test_traits_appended_last(self):
        now = re.findall(r"(?m)^Trait (\S+)", rd(os.path.join(SD, "export_descr_character_traits.txt"), "latin-1"))
        old = re.findall(r"(?m)^Trait (\S+)", rd(os.path.join(BK, "export_descr_character_traits.txt"), "latin-1"))
        self.assertEqual(now[-2:], ["Apostate", "Hunter_of_the_Dark"])
        self.assertEqual(now[:-2], old)

    def test_traits_have_no_effects(self):
        t = rd(os.path.join(SD, "export_descr_character_traits.txt"), "latin-1")
        for name in ["Apostate", "Hunter_of_the_Dark"]:
            blk = re.search(r"(?ms)^Trait %s\n(.*?)^;-" % name, t).group(1)
            self.assertIn(" Characters family", blk)
            self.assertIn(f" Level {name}_L1", blk)
            self.assertIn("Threshold 1", blk)
            self.assertNotIn("Effect ", blk.replace("EffectsDescription", ""))

    def test_traits_before_triggers(self):
        t = rd(os.path.join(SD, "export_descr_character_traits.txt"), "latin-1")
        self.assertLess(t.index("Trait Hunter_of_the_Dark"), t.index("\nTrigger "))

    def test_trait_text_keys(self):
        v = rd(os.path.join(SD, "text", "export_vnvs.txt"), "utf-16")
        for name in ["Apostate", "Hunter_of_the_Dark"]:
            for suf in ["", "_desc", "_effects_desc"]:
                self.assertIn("{%s_L1%s}" % (name, suf), v)
        self.assertIn("{Apostate_L1}\tApostate", v)
        self.assertIn("{Hunter_of_the_Dark_L1}\tHunter of the Dark", v)

    def test_black_laurel_names(self):
        u = rd(os.path.join(SD, "text", "export_units.txt"), "utf-16")
        want = {"Knights_of_origo": "Foot Knights of the Black Laurel", "Order_Spearmen": "Black Laurel Spearmen",
                "Order_Crossbowmen": "Black Laurel Crossbowmen", "Order_Handgunners": "Black Laurel Handgunners",
                "Kislev_Grifon_legio": "Knights of the Black Laurel"}
        for k, name in want.items():
            self.assertIn("{%s}%s\n" % (k, name), u)
        self.assertIn("{Order_Spearmen_descr}Brothers of the Order", u)   # descr untouched

    def test_refuses_second_run(self):
        import allegiance_data
        self.assertNotEqual(allegiance_data.main(["--apply"]), 0)


if __name__ == "__main__":
    unittest.main()
