import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))

from unittransfer import modeldb as mdb  # noqa: E402
from unitlib import marks, samefix  # noqa: E402
from tests.test_yeet import _two_entry_db  # noqa: E402

EDU = ("type             Up Unit\r\n"
       "dictionary       up_unit\r\n"
       "category         infantry\r\n"
       "class            heavy\r\n"
       "soldier          model_keep, 40, 0, 1\r\n"
       "armour_ug_levels 0, 2\r\n"
       "armour_ug_models model_keep, model_yeet\r\n"
       "ownership        england\r\n")


class SameMarks(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="unitlib_same_"))
        self.p = mock.patch.object(marks, "SAME_FILE", self.tmp / "same_models.json")
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def test_mark_and_unmark(self):
        marks.set_same("SS6.3", "Up Unit", 1, "model_yeet", "model_keep", True)
        d = marks.load_same()["same"]
        self.assertEqual([(m["type"], m["index"], m["model"], m["same_as"]) for m in d],
                         [("Up Unit", 1, "model_yeet", "model_keep")])
        marks.set_same("SS6.3", "Up Unit", 1, "model_yeet", "model_keep", False)
        self.assertEqual(marks.load_same()["same"], [])


class ApplySame(unittest.TestCase):
    def setUp(self):
        self.mod = Path(tempfile.mkdtemp(prefix="unitlib_samefix_")) / "SS6.3"
        d = self.mod / "data"
        (d / "unit_models").mkdir(parents=True)
        (d / "export_descr_unit.txt").write_bytes(EDU.encode("latin-1"))
        text = _two_entry_db()
        (d / "unit_models" / "battle_models.modeldb").write_text(text, encoding=mdb.ENCODING)
        self.owners = {}
        for e in mdb.parse_text(text).entries:
            for rel in e.mesh_files() + e.texture_files():
                p = d / rel.replace("\\", "/")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"x")
                self.owners.setdefault(rel.replace("\\", "/").lower(), set()).add(e.name)

    def test_level_reuses_previous_model_and_drops_the_copy(self):
        res = samefix.apply(self.mod, [{"type": "Up Unit", "index": 1, "model": "model_yeet",
                                        "same_as": "model_keep"}], backup_tag="test")
        d = self.mod / "data"
        edu = (d / "export_descr_unit.txt").read_bytes()
        self.assertIn(b"armour_ug_models model_keep, model_keep\r\n", edu)
        self.assertIn(b"armour_ug_levels 0, 2\r\n", edu)                 # levels kept (M2TW armour rules)
        names = [e.name for e in mdb.parse_text((d / "unit_models/battle_models.modeldb")
                                                .read_text(encoding=mdb.ENCODING)).entries]
        self.assertNotIn("model_yeet", names)
        self.assertEqual(res["dropped"], ["model_yeet"])
        for rel, owners in self.owners.items():
            if owners == {"model_yeet"}:
                self.assertFalse((d / rel).exists(), rel)
                self.assertTrue((self.mod / "_backup_same_test" / "files" / rel).exists(), rel)
        self.assertTrue((self.mod / "_backup_same_test" / "export_descr_unit.txt").exists())

    def test_model_still_used_elsewhere_is_kept(self):
        d = self.mod / "data"
        extra = ("\r\ntype             Other Unit\r\ndictionary       other_unit\r\n"
                 "soldier          model_yeet, 40, 0, 1\r\nownership        england\r\n")
        (d / "export_descr_unit.txt").write_bytes(EDU.encode("latin-1") + extra.encode("latin-1"))
        res = samefix.apply(self.mod, [{"type": "Up Unit", "index": 1, "model": "model_yeet",
                                        "same_as": "model_keep"}], backup_tag="test2")
        self.assertEqual(res["dropped"], [])
        self.assertIn(b"armour_ug_models model_keep, model_keep\r\n", (d / "export_descr_unit.txt").read_bytes())

    def test_stale_mark_is_skipped(self):
        res = samefix.apply(self.mod, [{"type": "Up Unit", "index": 1, "model": "something_else",
                                        "same_as": "model_keep"}], backup_tag="test3")
        self.assertEqual(res["changed"], 0)
        self.assertTrue(res["skipped"])

    def _edu(self, levels, models):
        text = EDU.replace("armour_ug_levels 0, 2", "armour_ug_levels " + levels).replace("armour_ug_models model_keep, model_yeet", "armour_ug_models " + models)
        (self.mod / "data" / "export_descr_unit.txt").write_bytes(text.encode("latin-1"))

    def test_chained_marks_follow_the_first(self):
        # L1 = L0 and L2 = L1 (L2 already named like L1): all three end on L0's model
        self._edu("0, 1, 2", "model_keep, model_yeet, model_yeet")
        res = samefix.apply(self.mod, [
            {"type": "Up Unit", "index": 2, "model": "model_yeet", "same_as": "model_yeet"},
            {"type": "Up Unit", "index": 1, "model": "model_yeet", "same_as": "model_keep"}], backup_tag="t4")
        edu = (self.mod / "data" / "export_descr_unit.txt").read_bytes()
        self.assertIn(b"armour_ug_models model_keep, model_keep, model_keep\r\n", edu)
        self.assertIn(b"armour_ug_levels 0, 1, 2\r\n", edu)
        self.assertEqual(res["changed"], 1)              # the L1 mark rewrites its whole run (L1-L2)
        self.assertEqual(res["skipped"], [])
        self.assertEqual(res["dropped"], ["model_yeet"])

    def test_pair_that_moved_is_found(self):
        # the mark was made at index 1; a later edit put a new level 0 in front
        self._edu("0, 1, 2", "model_new, model_keep, model_yeet")
        res = samefix.apply(self.mod, [{"type": "Up Unit", "index": 1, "model": "model_yeet",
                                        "same_as": "model_keep"}], backup_tag="t5")
        edu = (self.mod / "data" / "export_descr_unit.txt").read_bytes()
        self.assertIn(b"armour_ug_models model_new, model_keep, model_keep\r\n", edu)
        self.assertIn(b"armour_ug_levels 0, 1, 2\r\n", edu)
        self.assertEqual(res["changed"], 1)

    def test_mark_covers_the_whole_run(self):
        # the viewer shows L1-L2 (one model) as one; marking it = previous changes both levels
        self._edu("0, 1, 2", "model_keep, model_yeet, model_yeet")
        res = samefix.apply(self.mod, [{"type": "Up Unit", "index": 1, "model": "model_yeet",
                                        "same_as": "model_keep"}], backup_tag="t7")
        edu = (self.mod / "data" / "export_descr_unit.txt").read_bytes()
        self.assertIn(b"armour_ug_models model_keep, model_keep, model_keep\r\n", edu)
        self.assertIn(b"armour_ug_levels 0, 1, 2\r\n", edu)
        self.assertEqual(res["dropped"], ["model_yeet"])

    def test_remove_first_model_soldier_line_follows_a_fitting_skeleton(self):
        # melee unit: model_yeet's sword skeleton suits it, so the soldier line follows the new first look
        res = samefix.apply(self.mod, [{"type": "Up Unit", "index": 0, "model": "model_keep",
                                        "same_as": "model_yeet", "action": "remove"}], backup_tag="t8b")
        edu = (self.mod / "data" / "export_descr_unit.txt").read_bytes()
        self.assertIn(b"armour_ug_models model_yeet, model_yeet\r\n", edu)
        self.assertIn(b"soldier          model_yeet, 40, 0, 1\r\n", edu)
        self.assertEqual(res["dropped"], ["model_keep"])

    def test_remove_first_model_hands_its_levels_to_the_next_but_keeps_a_foreign_skeleton(self):
        # the soldier line is the unit's skeleton source: model_keep throws pila (missile primary + sword
        # secondary), model_yeet only has a sword skeleton -> it does not suit a missile unit, so the
        # soldier line - and with it model_keep - stays (2026-12-02)
        text = EDU.replace("class            heavy\r\n", "class            heavy\r\n"
                           "stat_pri         12, 2, pilum, 35, 2, thrown, missile_mechanical, piercing, spear, 0, 1\r\n"
                           "stat_sec         10, 3, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1\r\n")
        (self.mod / "data" / "export_descr_unit.txt").write_bytes(text.encode("latin-1"))
        res = samefix.apply(self.mod, [{"type": "Up Unit", "index": 0, "model": "model_keep",
                                        "same_as": "model_yeet", "action": "remove"}], backup_tag="t8")
        edu = (self.mod / "data" / "export_descr_unit.txt").read_bytes()
        self.assertIn(b"armour_ug_models model_yeet, model_yeet\r\n", edu)
        self.assertIn(b"armour_ug_levels 0, 2\r\n", edu)
        self.assertIn(b"soldier          model_keep, 40, 0, 1\r\n", edu)
        self.assertEqual(res["dropped"], [])
        self.assertTrue(any("skeleton differs" in why for _u, why in res.get("unchanged", [])))

    def test_remove_later_model_reuses_the_previous(self):
        samefix.apply(self.mod, [{"type": "Up Unit", "index": 1, "model": "model_yeet",
                                  "same_as": "model_keep", "action": "remove"}], backup_tag="t9")
        edu = (self.mod / "data" / "export_descr_unit.txt").read_bytes()
        self.assertIn(b"armour_ug_models model_keep, model_keep\r\n", edu)
        self.assertIn(b"soldier          model_keep, 40, 0, 1\r\n", edu)

    def test_remove_first_two_models(self):
        self._edu("0, 1, 2", "model_new, model_keep, model_yeet")
        samefix.apply(self.mod, [
            {"type": "Up Unit", "index": 0, "model": "model_new", "same_as": "model_keep", "action": "remove"},
            {"type": "Up Unit", "index": 1, "model": "model_keep", "same_as": "model_new", "action": "remove"}],
            backup_tag="t10")
        self.assertIn(b"armour_ug_models model_yeet, model_yeet, model_yeet\r\n",
                      (self.mod / "data" / "export_descr_unit.txt").read_bytes())

    def test_unit_keeps_its_last_model(self):
        before = (self.mod / "data" / "export_descr_unit.txt").read_bytes()
        res = samefix.apply(self.mod, [
            {"type": "Up Unit", "index": 0, "model": "model_keep", "same_as": "model_yeet", "action": "remove"},
            {"type": "Up Unit", "index": 1, "model": "model_yeet", "same_as": "model_keep", "action": "remove"}],
            backup_tag="t11")
        self.assertEqual(res["changed"], 0)
        self.assertIn("would remove every model", res["skipped"][0][1])
        self.assertEqual((self.mod / "data" / "export_descr_unit.txt").read_bytes(), before)

    def test_dry_run_writes_nothing(self):
        before = (self.mod / "data" / "export_descr_unit.txt").read_bytes()
        res = samefix.apply(self.mod, [{"type": "Up Unit", "index": 1, "model": "model_yeet",
                                        "same_as": "model_keep"}], backup_tag="t6", dry_run=True)
        self.assertEqual(res["changed"], 1)
        self.assertEqual(res["dropped"], ["model_yeet"])
        self.assertEqual((self.mod / "data" / "export_descr_unit.txt").read_bytes(), before)
        self.assertFalse((self.mod / "_backup_same_t6").exists())


if __name__ == "__main__":
    unittest.main()
