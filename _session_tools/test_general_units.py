"""Every faction must own a general_unit (else character_comes_of_age asserts "Unable to find suitable general unit").
Run: python _session_tools/test_general_units.py"""
import re, os, sys, unittest

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def edu_units():
    t = open(os.path.join(DATA, "export_descr_unit.txt"), "rb").read().decode("latin-1")
    out = {}
    for b in re.split(r"(?m)^(?=type[ \t])", t):
        m = re.match(r"type[ \t]+([^\r\n]*?)[ \t]*\r?\n", b)
        if not m:
            continue
        g = lambda k: (re.search(r"(?m)^" + k + r"[ \t]+([^\r\n;]*)", b) or [None, ""])[1].strip()
        out[m.group(1)] = {
            "attrs": [a.strip() for a in g("attributes").split(",") if a.strip()],
            "own": [o.strip() for o in g("ownership").split(",") if o.strip()],
            "dict": g("dictionary"),
            "models": [x.strip() for x in g("armour_ug_models").split(",") if x.strip()],
        }
    return out


def factions():
    with open(os.path.join(DATA, "descr_sm_factions.txt"), "rb") as f:
        t = f.read().decode("latin-1")
    return re.findall(r"(?m)^faction[ \t]+(\w+)", t)


def edb_units():
    t = open(os.path.join(DATA, "export_descr_buildings.txt"), "rb").read().decode("latin-1")
    return set(x.strip() for x in re.findall(r'recruit_pool\s+"([^"]+)"', t))


NEW = {"Lorien Archers BG": ("galadhrim", "Elf_Archer1"), "Bardian Archers BG": ("dale", "Bardian_Archers")}


class GeneralUnits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.units = edu_units()

    def test_every_faction_owns_a_general_unit(self):
        facs = factions()
        self.assertGreater(len(facs), 30)
        missing = [f for f in facs
                   if not any("general_unit" in u["attrs"] and f in u["own"] for u in self.units.values())]
        self.assertEqual(missing, [])

    def test_new_general_units_are_bodyguard_only(self):
        recruitable = edb_units()
        for t, (fac, dic) in NEW.items():
            u = self.units.get(t)
            self.assertIsNotNone(u, t)
            self.assertEqual(u["own"], [fac], t)
            self.assertEqual(u["dict"], dic, t)
            for a in ("general_unit", "no_custom"):
                self.assertIn(a, u["attrs"], t)
            self.assertNotIn("mercenary_unit", u["attrs"], t)
            self.assertNotIn(t, recruitable, t)

    def test_new_general_unit_models_exist(self):
        db = open(os.path.join(DATA, "unit_models", "battle_models.modeldb"), "rb").read().decode("latin-1").lower()
        for t in NEW:
            for m in self.units[t]["models"]:
                self.assertIn(" " + m.lower() + " ", db, (t, m))

    def test_new_general_unit_cards_and_text_exist(self):
        txt = open(os.path.join(DATA, "text", "export_units.txt"), "rb").read().decode("utf-16")
        for t, (fac, dic) in NEW.items():
            for k in ("", "_descr", "_descr_short"):
                self.assertIn("{" + dic + k + "}", txt, (t, k))
            self.assertTrue(os.path.exists(os.path.join(DATA, "ui", "units", fac, "#" + dic + ".tga")), t)
            self.assertTrue(os.path.exists(os.path.join(DATA, "ui", "unit_info", fac, dic + "_info.tga")), t)


if __name__ == "__main__":
    unittest.main(verbosity=2)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
