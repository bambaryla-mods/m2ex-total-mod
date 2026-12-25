"""Task 4: spear -> halberd / pike conversion (wraps build_gunmen with two polearm donors)."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
UM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "unit_models")
sys.path.insert(0, UM)
from m2mesh import Mesh

TARGET = "medm_nspear_milit16"      # an MEDM spear-militia model SS6.3 already has (Britonus Support Spearmen)
OUT = os.path.join(tempfile.gettempdir(), "ss63_polearm_test")


# both donor meshes went with the unused models (model cleanup, 2026-12-05): nothing can be converted without them
@need("data/unit_models/_Units/crpfr_halberds/_Units/LN_Peasant_Padded/halberd_militia_lod0.mesh",
      "data/unit_models/_Units/LN_Peasant_Padded/pike_militia_lod0.mesh")
class TestPolearmSwap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from polearm_swap import convert
        cls.res = {w: convert(TARGET, w, f"test_{w}_conv", OUT, faction="commonwealth") for w in ("halberd", "pike")}

    def _mesh(self, w):
        return Mesh(os.path.join(OUT, f"test_{w}_conv_lod0.mesh"))

    def test_mesh_round_trips(self):
        for w in ("halberd", "pike"):
            p = os.path.join(OUT, f"test_{w}_conv_lod0.mesh")
            self.assertEqual(Mesh(p).tobytes(), open(p, "rb").read())

    def test_primary_groups_hold_the_new_weapon(self):
        for w in ("halberd", "pike"):
            prim = [g for g in self._mesh(w).groups if g.cat.startswith("primaryactive")]
            self.assertTrue(prim and all(len(g.tris) > 1 for g in prim), w)

    def test_no_shield_left(self):
        for w in ("halberd", "pike"):
            self.assertFalse([g for g in self._mesh(w).groups if g.cat.startswith("shield") and len(g.tris) > 1], w)

    def test_pike_sidearm_is_the_donor_sword_not_the_old_spear(self):
        from modeldb import parse
        t = open(os.path.join(UM, "..", "..", "data", "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read()
        E = {e["name"]: e for e in parse(t)[2]}
        src = Mesh(os.path.join(UM, "..", "..", "data", E[TARGET]["lods"][0][0]))
        old_spear = {len(g.tris) for g in src.groups if g.cat.startswith("primaryactive")}
        secs = [g for g in self._mesh("pike").groups if g.cat.startswith("secondaryactive") and len(g.tris) > 1]
        self.assertTrue(secs)
        self.assertFalse({len(g.tris) for g in secs} & old_spear)

    def test_pike_on_a_target_without_shield_or_sidearm_slots(self):
        # MEDM Sergeant Spearmen (eur_sergeant_spearmen_hre, imported by europa_roster) has neither
        from polearm_swap import convert
        r = convert("eur_sergeant_spearmen_hre", "pike", "test_pike_noslot", OUT, faction="europa")
        self.assertEqual(r["mount"]["pskel"], "MTW2_Pike")
        self.assertEqual(r["mount"]["sskel"], "")
        self.assertEqual(r["mount"]["sec"], [])
        prim = [g for g in Mesh(os.path.join(OUT, "test_pike_noslot_lod0.mesh")).groups if g.cat.startswith("primaryactive")]
        self.assertTrue(prim and all(len(g.tris) > 1 for g in prim))

    def test_mounts(self):
        self.assertEqual(self.res["pike"]["mount"]["pskel"], "MTW2_Pike")
        self.assertEqual(self.res["pike"]["mount"]["pri"], ["MTW2_Pike_primary"])
        self.assertEqual(self.res["halberd"]["mount"]["pskel"], "MTW2_Halberd_Primary")
        self.assertEqual(self.res["halberd"]["mount"]["sskel"], "MTW2_Halberd_Secondary")


if __name__ == "__main__":
    unittest.main()
