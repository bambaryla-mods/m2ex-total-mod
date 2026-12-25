"""Names that match the weapon in hand (user, 2026-11-24: 'those swordsmen still have spears so either give them swords
or rename them'), checked on the LIVE text (me_build/weapon_names.py)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
SD = os.path.join(HERE, "..", "..", "data")


class TestWeaponNames(unittest.TestCase):
    def test_renamed(self):
        import weapon_names as wn
        self.assertEqual(wn.NAMES["Dismounted Eored Lancers"], "Eorling Spearmen")
        text = open(os.path.join(SD, "text", "export_units.txt"), encoding="utf-16").read()
        edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
        later = {"Dorwinion Armsmen": None,                                  # deleted (Dorwinion batch, 2026-12-07)
                 "Longbeard Swordsmen": "Altishar Longbeard Spearmen",       # tier naming (2026-12-02)
                 "Silvan Heavy Swordsmen": "Galadhrim Elite Axemen"}
        for t, name in wn.NAMES.items():
            name = later.get(t, name)
            if name is None:
                self.assertNotRegex(edu, r"(?m)^type\s+" + re.escape(t) + r"\s*$")
                continue
            b = re.search(r"(?ms)^type\s+" + re.escape(t) + r"\s*$.*?(?=^type\s|\Z)", edu).group(0)
            dic = re.search(r"(?m)^dictionary[ \t]+([^;\s]+)", b).group(1)
            self.assertRegex(text, r"(?m)^\{" + re.escape(dic) + r"\}" + re.escape(name) + r"\s*$", t)


if __name__ == "__main__":
    unittest.main()
