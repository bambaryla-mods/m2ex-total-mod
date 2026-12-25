"""Task 3: MEDM/CRPFR import library (reads the real mod files)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "unit_models"))
from medm_import import first_entry, pick_rows, import_model, card_paths


class TestMedmImport(unittest.TestCase):
    @need("MEDM")
    def test_first_entry_is_a_mesh_entry(self):
        e = first_entry("MEDM_1185", "Dismounted_Feudal_Knights")
        self.assertTrue(e["lods"][0][0].lower().endswith("_lod0.mesh"))

    @need("MEDM")
    def test_first_entry_unknown_is_none(self):
        self.assertIsNone(first_entry("MEDM_1185", "No_Such_Model_xyz"))

    @need("MEDM")
    def test_pick_rows_uses_the_slot(self):
        t, a = pick_rows(first_entry("MEDM_1185", "Dismounted_Feudal_Knights"), "spain")
        self.assertEqual(t[0], "spain")

    @need("MEDM")
    def test_pick_rows_falls_back_slave_then_merc_then_first(self):
        for name in ("Noble_Swordsmen", "Dismounted_Feudal_Knights", "Feudal_Knights"):
            e = first_entry("MEDM_1185", name)
            facs = [r[0] for r in e["tex"]]
            want = "slave" if "slave" in facs else "merc" if "merc" in facs else facs[0]
            self.assertEqual(pick_rows(e, "no_such_slot")[0][0], want, (name, facs))

    @need("MEDM")
    def test_import_model_rows_files_and_skeletons(self):
        files, warn = {}, []
        e = import_model("MEDM_1185", "Dismounted_Feudal_Knights", "spain", "eu_test_dfk", ["europa", "slave", "merc"],
                         "unit_models/_Units/europa_roster", files, warn)
        self.assertEqual(e["name"], "eu_test_dfk")
        self.assertEqual([t[0] for t in e["tex"]], ["europa", "slave", "merc"])
        self.assertTrue(all(t[1] == e["tex"][0][1] for t in e["tex"]))
        copied = [d for d in files.values() if d.startswith("unit_models/_Units/europa_roster/")]
        self.assertTrue(copied, files)
        skel = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "animations",
                                 "skeletons.idx"), encoding="latin-1").read().lower()
        for m in e["mounts"]:
            for k in ("pskel", "sskel"):
                self.assertTrue(not m[k] or m[k].lower() in skel, m[k])

    @need("MEDM")
    def test_card_paths_slot_case_insensitive(self):
        u, i = card_paths("MEDM_1185", "Dismounted_Feudal_Knights", "spain")
        self.assertTrue(u and u.lower().endswith("#dismounted_feudal_knights.tga"), u)
        self.assertTrue(i and i.lower().endswith("dismounted_feudal_knights_info.tga"), i)


if __name__ == "__main__":
    unittest.main()
