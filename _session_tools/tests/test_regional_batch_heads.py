"""Regional batch look gate (user 2026-11-28): every imported 1648 model gets the head (face, not the helmet) of the
Austrian Medium Halberds (Tsardoms Landsknecht Halberdiers, austria texture)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models"), os.path.join(HERE, "..", "me_build")]


@need("data/unit_models/_Units/regional/new_Units/kroaten/textures/kroaten.texture")     # the pre-swap sheets were cleaned up
class TestHeads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import heads
        cls.h = heads
        cls.P = heads.plan()

    def test_targets_are_all_1648_models(self):
        from regional_batch.apply import load_manifest
        names = [n for n in load_manifest(self.h.SS)["models"]["names"] if n.startswith("rg_1648_")]
        riders = [n for n in names if n not in self.P["skipped"]]       # 1648 horses have no heads
        self.assertEqual(sorted(self.P["entries"]), sorted(riders))
        self.assertTrue(all("horse" in n or "pony" in n for n in self.P["skipped"]), self.P["skipped"])
        self.assertGreaterEqual(len(riders), 26)

    def test_head_groups_take_the_donor_head(self):
        dv = set(self.P["donor_group_verts"])                     # 4 donor head variants, taken in rotation
        for mesh_rel, mp in self.P["meshes"].items():
            m = mp["mesh"]
            heads = [g for g in m.groups if g.cat.lower() == "head" and len(g.tris) > 1]
            self.assertTrue(heads, mesh_rel)
            for g in heads:
                self.assertIn(len({i for t in g.tris for i in t}), dv, mesh_rel)
                self.assertTrue(all(i >= mp["first_new_vertex"] for t in g.tris for i in t), mesh_rel)

    def test_new_face_on_body_half_in_free_space(self):
        for mesh_rel, mp in self.P["meshes"].items():
            m = mp["mesh"]
            UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
            new = sorted({i for g in m.groups if g.cat.lower() == "head" for t in g.tris for i in t})
            self.assertTrue((UV[new, 0] < 0.5).all(), mesh_rel)
            self.assertTrue((UV[new, 0] >= 0).all() and (UV[new, 1] >= 0).all() and (UV[new, 1] <= 1).all(), mesh_rel)
            self.assertTrue(mp["placed_in_free"], mesh_rel)

    def test_head_tops_line_up(self):
        """user 2026-11-28: the pasted heads sat too high - the new crown must not rise above the old one"""
        import guns_mesh
        for mesh_rel, mp in self.P["meshes"].items():
            old = guns_mesh.Mesh(self.h._p(mesh_rel))
            hv = lambda m: sorted({i for g in m.groups if g.cat.lower() == "head" for t in g.tris for i in t})
            top_old = old.positions()[hv(old), 1].max()
            top_new = mp["mesh"].positions()[hv(mp["mesh"]), 1].max()
            self.assertAlmostEqual(float(top_new), float(top_old), places=3, msg=mesh_rel)

    def test_helmets_and_hats_untouched(self):
        import guns_mesh
        for mesh_rel, mp in self.P["meshes"].items():
            old = guns_mesh.Mesh(self.h._p(mesh_rel))
            keep = lambda m: [(g.cat, list(g.tris)) for g in m.groups if g.cat.lower() != "head"]
            self.assertEqual(keep(old), keep(mp["mesh"]), mesh_rel)

    def test_entries_point_at_new_files(self):
        for name, e in self.P["new_entries"].items():
            self.assertTrue(e["lods"][0][0].endswith("_hs.mesh"), name)
            for row in e["tex"]:
                self.assertTrue(row[1].endswith("_hs.texture"), (name, row))
                self.assertIn(row[1], self.P["textures"], (name, row[1]))


if __name__ == "__main__":
    unittest.main()
