"""model_twins.py: which unit models share a body (user 2026-12-08: "all hunters' order units share the same base
model/textureset, they just differ in weapons ... so i end up setting up the same relations over and over")."""
import json, os, sys, unittest
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import model_twins as M


def mesh(*groups):
    """(uv, pos, [triangles per group]) from groups of (sheet, [x of each vertex]): sheet "body" = u < 0.5"""
    uv, pos, tris = [], [], []
    for sheet, xs in groups:
        first = len(uv)
        for x in xs:
            uv.append((0.1 if sheet == "body" else 0.8, x / 100.0))
            pos.append((x, 2.0 * x, 0.5))
        tris.append([(first + i, first + i + 1, first + i + 2) for i in range(len(xs) - 2)])
    return np.array(uv, "<f4"), np.array(pos, "<f4"), tris


TORSO, HEAD, SWORD, SPEAR = [1, 2, 3, 4, 5], [11, 12, 13, 14], [21, 22, 23, 24], [31, 32, 33, 34, 35]


class TestBodyHash(unittest.TestCase):
    def test_the_weapon_does_not_count(self):
        a = M.body_hash(*mesh(("body", TORSO), ("body", HEAD), ("attachment", SWORD)))
        b = M.body_hash(*mesh(("body", TORSO), ("body", HEAD), ("attachment", SPEAR)))
        self.assertEqual(a, b)
        self.assertTrue(a)

    def test_another_body_is_another_hash(self):
        a = M.body_hash(*mesh(("body", TORSO), ("body", HEAD)))
        b = M.body_hash(*mesh(("body", TORSO), ("body", [11, 12, 13, 15])))
        self.assertNotEqual(a, b)

    def test_group_and_vertex_order_do_not_count(self):
        a = M.body_hash(*mesh(("body", TORSO), ("attachment", SWORD), ("body", HEAD)))
        b = M.body_hash(*mesh(("body", HEAD[::-1]), ("body", TORSO[::-1])))
        self.assertEqual(a, b)

    def test_an_add_on_merged_into_the_body_group_does_not_count(self):
        # oc_hunters_spear: the knight body group with 53 vertices of a strap on the attachment sheet in it
        uv, pos, tris = mesh(("body", TORSO), ("body", HEAD), ("attachment", SWORD))
        tris = [tris[0] + tris[2], tris[1]]
        self.assertEqual(M.body_hash(uv, pos, tris), M.body_hash(*mesh(("body", TORSO), ("body", HEAD))))

    def test_vertices_no_triangle_uses_do_not_count(self):
        # equipment is dropped by leaving one degenerate triangle in its group (editing-unit-models skill)
        uv, pos, tris = mesh(("body", TORSO), ("body", HEAD), ("body", [41, 42, 43, 44]))
        tris[2] = [(0, 0, 0)]
        self.assertEqual(M.body_hash(uv, pos, tris), M.body_hash(*mesh(("body", TORSO), ("body", HEAD))))

    def test_no_body_no_hash(self):
        self.assertEqual(M.body_hash(*mesh(("attachment", SWORD))), "")


class TestTwins(unittest.TestCase):
    def test_same_body_and_a_shared_texture(self):
        models = {"gun": (["hunters.texture"], "h1"), "halberd": (["hunters.texture"], "h1"),
                  "recolour": (["hunters_pl.texture"], "h1"), "other": (["hunters.texture"], "h3"),
                  "two factions": (["x.texture", "hunters.texture"], "h1"), "no mesh": (["hunters.texture"], "")}
        twin = M.twins(models)
        self.assertEqual(sorted(twin), ["gun", "halberd", "two factions"])
        self.assertEqual(len(set(twin.values())), 1)

    def test_ids_do_not_depend_on_the_other_models(self):
        pair = {"a": (["t.texture"], "h1"), "b": (["t.texture"], "h1")}
        more = dict(pair, c=(["u.texture"], "h9"), d=(["u.texture"], "h9"))
        self.assertEqual(M.twins(pair)["a"], M.twins(more)["a"])
        self.assertNotEqual(M.twins(more)["a"], M.twins(more)["c"])


class TestFamilies(unittest.TestCase):
    """the list for the user ("which ones did you match?"): units, not models"""
    RUNS = {"gun": [{"idx": 0, "model": "G0"}, {"idx": 1, "model": "g1"}],
            "halberd": [{"idx": 0, "model": "h0"}, {"idx": 1, "model": "h1"}],
            "pike": [{"idx": 0, "model": "h0"}],
            "solo": [{"idx": 0, "model": "x"}, {"idx": 1, "model": "x_upg"}],
            "gone": [{"idx": 0, "model": "g0"}]}
    TWIN = {"g0": "b1", "h0": "b1", "g1": "b2", "h1": "b2", "x": "b3", "x_upg": "b3"}

    def test_units_that_share_a_body_most_units_first(self):
        fam = M.families(self.TWIN, self.RUNS, skip={"gone"})
        self.assertEqual(fam, [(("gun", "halberd", "pike"), 1), (("gun", "halberd"), 1)])

    def test_the_same_units_on_several_levels_are_one_family(self):
        runs = dict(self.RUNS, pike=[{"idx": 0, "model": "h0"}, {"idx": 2, "model": "h1"}])
        self.assertEqual(M.families(self.TWIN, runs, skip={"gone"}), [(("gun", "halberd", "pike"), 2)])

    def test_report_names_the_units(self):
        text = M.report(M.families(self.TWIN, self.RUNS, skip={"gone"}), {"gun": "Hunters Gunners", "pike": "Pikes"})
        self.assertIn("Hunters Gunners", text)
        self.assertIn("halberd", text)                       # no display name known: the type
        self.assertNotIn("solo", text)                       # one unit alone: nothing is shared with anybody
        self.assertNotIn("gone", text)


class TestLive(unittest.TestCase):
    """the installed mod and the file the viewer reads"""

    @classmethod
    def setUpClass(cls):
        with open(M.OUT, encoding="utf-8") as f:
            cls.doc = json.load(f)
        cls.twin = cls.doc["twin"]

    def test_the_hunters_order_is_one_body(self):
        ids = {self.twin[m] for m in ("oc_hunters_gun", "oc_hunters_halb", "oc_hunters_spear", "oc_hunters_twoh",
                                      "oc_hunters_xbow")}
        self.assertEqual(len(ids), 1)

    def test_pospolite_weapon_variants_share_a_body_and_the_three_bodies_differ(self):
        self.assertEqual(self.twin["pospolite_swords1"], self.twin["d3_pos_swords1_pike"])
        self.assertEqual(self.twin["pospolite_swords2"], self.twin["d3_pos_swords2_twoh"])
        self.assertNotEqual(self.twin["pospolite_swords1"], self.twin["pospolite_swords2"])

    def test_the_file_is_for_ss63_and_holds_only_shared_bodies(self):
        self.assertEqual(self.doc["source"], "SS6.3")
        count = {}
        for body in self.twin.values():
            count[body] = count.get(body, 0) + 1
        self.assertGreater(len(count), 300)
        self.assertGreaterEqual(min(count.values()), 2)
        self.assertTrue(all(m == m.lower() for m in self.twin))


if __name__ == "__main__":
    unittest.main()
