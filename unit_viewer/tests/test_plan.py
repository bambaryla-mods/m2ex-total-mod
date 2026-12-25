import sys
import unittest
from pathlib import Path

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))

from tests.fixtures import make_mod  # noqa: E402
from unitlib import paths, plan  # noqa: E402


class PathScan(unittest.TestCase):
    def test_modeldb_paths_spaces(self):
        p = "unit_models/a b/final x_diff.texture"
        got = paths.modeldb_paths(f"1 x {len(p)} {p} 0 0")
        self.assertIn("unit_models/a b/final x_diff.texture", got)

    def test_modeldb_paths_ignores_wrong_length(self):
        self.assertEqual(paths.modeldb_paths("5 unit_models/x.mesh"), set())

    def test_modeldb_paths_strip_data_prefix_and_case(self):
        p = "Data\\Unit_Models\\X.MESH"
        self.assertEqual(paths.modeldb_paths(f"{len(p)} {p}"), {"unit_models/x.mesh"})

    def test_text_paths(self):
        got = paths.text_paths("model data/models_engine/ram.cas ; texture foo/bar.texture x.txt")
        self.assertEqual(got, {"models_engine/ram.cas", "foo/bar.texture"})

    def test_norm_strips_mod_prefix(self):
        self.assertEqual(paths.norm("mods/Divide_and_Conquer_EUR/data/models_missile/j.cas"), "models_missile/j.cas")

    def test_text_paths_engine_sidecars(self):
        got = paths.text_paths("bone_map siege_engines/a_bonemap.xml ref siege_engines/a.modelReferencePoints")
        self.assertEqual(got, {"siege_engines/a_bonemap.xml", "siege_engines/a.modelreferencepoints"})


class BuildPlan(unittest.TestCase):
    def setUp(self):
        self.mod = make_mod()
        self.p = plan.build_plan(self.mod)
        self.rels = {i.rel for i in self.p.items}

    def test_named_models_in_orphan_out(self):
        self.assertIn("unit_models/_units/fake/a_lod0.mesh", self.rels)
        self.assertIn("unit_models/_units/fake/b lod0.mesh", self.rels)
        self.assertNotIn("unit_models/_units/fake/orphan_lod0.mesh", self.rels)

    def test_sibling_kept(self):
        self.assertIn("unit_models/_units/fake/textures/a_diff.dds", self.rels)

    def test_named_missing(self):
        self.assertEqual(self.p.named_missing, ["unit_models/_units/fake/textures/missing_norm.texture"])

    def test_whole_files_and_folders(self):
        for rel in ("export_descr_unit.txt", "unit_models/battle_models.modeldb",
                    "text/export_units.txt", "descr_mount.txt",
                    "ui/units/england/#test_unit.tga", "ui/unit_info/england/test_unit_info.tga",
                    "animations/pack.idx", "animations/pack.dat"):
            self.assertIn(rel, self.rels)
        self.assertNotIn("settlements/big.txt", self.rels)

    def test_root_extra(self):
        rels = sorted(p.relative_to(self.mod).as_posix() for p in self.p.root_extra)
        self.assertEqual(rels, ["eopData/resources/EOPunits/variant.txt", "packs/MTW2_axe"])

    def test_engines_projectiles_animals_sprites(self):
        for rel in ("siege_engines/ram.mesh", "siege_engines/textures/ram_tex.texture",
                    "siege_engines/ram_bonemap.xml", "siege_engines/ram_collision.cmi",
                    "models_missile/jav.cas", "models_missile/textures/jav_tex.tga",
                    "descr_animals.txt", "unit_models/_units/fake/fake_sprite.spr",
                    "unit_models/_units/fake/fake_sprite_000.texture",
                    "overlaytextures/dirt_01.texture"):
            self.assertIn(rel, {r.lower() for r in self.rels}, rel)

    def test_texture_named_inside_engine_mesh(self):
        tex = self.mod / "data/unit_models/_Units/fake/textures/ladder.texture"
        tex.write_bytes(b"t")
        (self.mod / "data/siege_engines/ladder.mesh").write_bytes(
            b"\x00\x01unit_models/_Units/fake/textures/ladder.texture\x00")
        rels = {i.rel.lower() for i in plan.build_plan(self.mod).items}
        self.assertIn("unit_models/_units/fake/textures/ladder.texture", rels)

    def test_tga_twin_of_named_texture_kept(self):
        named = next(i.rel for i in self.p.items if i.rel.lower().endswith("a_diff.dds"))
        (self.mod / "data" / named).with_suffix(".tga").write_bytes(b"t")
        rels = {i.rel.lower() for i in plan.build_plan(self.mod).items}
        self.assertIn("unit_models/_units/fake/textures/a_diff.tga", rels)

    def test_items_loose_with_size(self):
        a = next(i for i in self.p.items if i.rel.endswith("a_lod0.mesh"))
        self.assertEqual((a.where, a.size), ("loose", 60))


if __name__ == "__main__":
    unittest.main()
