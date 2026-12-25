"""ME plan 1, Task 1.1: DaC import library (me_build/dac_import.py)."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))


@need("DAC")
class TestDacImport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import dac_import as di, medm_import as mi
        cls.di, cls.mi = di, mi
        cls.edu = di.dac_edu_text()

    def blocks(self):
        for b in re.split(r"\r?\n(?=type\s)", self.edu):
            m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
            if m:
                yield m.group(1), b

    def test_placeholder_skipped(self):
        self.assertEqual(self.di.dac_unit("Talon Knights")["look_models"][0], "swan_infantry_ug1")

    def test_soldier_used_when_no_ug(self):
        # every DaC unit has armour_ug_models today, so the rule is pinned on a synthetic block
        b = "type             X\nsoldier          my_model, 40, 0, 1\n"
        self.assertEqual(self.di.look_models_of(b), ["my_model"])
        b2 = b + "armour_ug_models        real_look, real_look_ug1, real_look\n"
        self.assertEqual(self.di.look_models_of(b2), ["real_look", "real_look_ug1"])

    def test_first_definition(self):
        u = self.di.dac_unit("Gondor Archers")
        entries, files, warnings = self.di.plan_models("Gondor Archers", "me_gondor_archers", ["gondor"])
        first = self.mi.first_entry(self.di.DAC_MOD, u["look_models"][0])
        self.assertEqual(os.path.basename(entries[0]["lods"][0][0]).lower(), os.path.basename(first["lods"][0][0]).lower())

    def test_texture_slot_fallback(self):
        missing = "me_no_such_slot"                 # DaC models carry rows for every DaC slot, so use a slot none has
        entry = self.di.model_entry("rhunpi", missing, "me_probe_rhunpi", ["rhun"], {}, warn := [])
        self.assertTrue(entry["tex"])
        self.assertTrue(any(f"no {missing} texture" in w for w in warn), warn)

    def test_me_prefix(self):
        entries, _, _ = self.di.plan_models("Gondor Archers", "me_gondor_archers", ["gondor"])
        self.assertTrue(entries and all(e["name"].startswith("me_") for e in entries))
        with self.assertRaises(ValueError):
            self.di.plan_models("Gondor Archers", "gondor_archers", ["gondor"])

    def test_missing_skeleton_raises(self):
        with self.assertRaises(self.di.SkeletonMissing) as cm:
            self.di.check_skeletons({"No_Such_Skeleton_ME"})
        self.assertIn("No_Such_Skeleton_ME", cm.exception.names)

    def test_dotted_skeleton_name(self):
        """Skeleton names may contain dots (Warhammer_wolf_mount_1.1); they must be read whole from skeletons.idx."""
        self.assertIn("warhammer_wolf_mount_1.1", self.di.ss_skeletons())
        self.di.check_skeletons({"Warhammer_wolf_mount_1.1"})          # merged by anim_merge_dac.py: must not raise

    def test_import_model_dotted_skeleton(self):
        """medm_import.import_model must accept a merged skeleton whose name has a dot (the war-goat mount)."""
        e = self.mi.first_entry(self.di.DAC_MOD, "goat_mount")
        self.assertTrue(any("." in q["pskel"] for q in e["mounts"]))
        self.di.model_entry("goat_mount", "slave", "me_goat_mount", ["slave"], {}, [])

    def test_skeleton_case_matches_ss(self):
        """The engine looks skeletons up case-sensitively: imported entries use SS6.3's exact spelling."""
        e = self.di.model_entry("mount_boar", "slave", "me_mount_boar", ["slave"], {}, [])
        self.assertIn("warhammer_boar", [q["pskel"] for q in e["mounts"]])

    def test_installed_me_entries_use_exact_case(self):
        from animdb import SkelIdx
        from modeldb import parse
        idx = SkelIdx(os.path.join(self.mi.SD, "animations", "skeletons.idx"))
        exact = {r["name"].rstrip(b"\x00").decode("latin-1") for r in idx.recs}
        _, _, E = parse(open(os.path.join(self.mi.SD, "unit_models", "battle_models.modeldb"), encoding="latin-1").read())
        bad = [(e["name"], s) for e in E if e["name"].startswith("me_") for q in e["mounts"]
               for s in (q["pskel"], q["sskel"]) if s and s not in exact]
        self.assertEqual(bad, [])

    def test_skeletons_include_soldier_model(self):
        """The soldier line is the skeleton source, so its model's skeletons count too (Goblin King: soldier model
        'scribe' animates on skeleton 'scribe', which its look models don't use)."""
        u = self.di.dac_unit("Goblin King")
        sol = re.search(r"(?m)^soldier\s+([^,\s]+)", u["block"]).group(1)
        e = self.mi.first_entry(self.di.DAC_MOD, sol)
        want = {s for q in e["mounts"] for s in (q["pskel"], q["sskel"]) if s}
        self.assertTrue(want)
        self.assertTrue(want <= u["skeletons"], (want, u["skeletons"]))

    def test_dds_problems(self):
        import tempfile
        d = tempfile.mkdtemp()
        good, bad = os.path.join(d, "a.texture"), os.path.join(d, "b.dds")
        open(good, "wb").write(b"\0" * 48 + b"DDS " + b"\0" * 16)
        open(bad, "wb").write(b"\0\0\x02\0" + b"\0" * 40)            # a TGA renamed .dds
        probs = self.di.dds_problems({good: "x/a.texture", bad: "x/b.dds", os.path.join(d, "m.mesh"): "x/m.mesh"})
        self.assertEqual(len(probs), 1)
        self.assertIn("b.dds", probs[0])

    def test_check_dds(self):
        import tempfile
        p = os.path.join(tempfile.mkdtemp(), "x.texture")
        open(p, "wb").write(b"\0" * 48 + b"NOTDDS")
        self.assertIsNotNone(self.di.check_dds(p))


if __name__ == "__main__":
    unittest.main()
