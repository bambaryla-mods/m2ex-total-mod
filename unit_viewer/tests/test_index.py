import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))
GAME = TK.parent.parent

from tests.fixtures import make_mod  # noqa: E402
from unitlib import index, sources  # noqa: E402


def fake_game() -> Path:
    g = Path(tempfile.mkdtemp(prefix="unitlib_game_"))
    lib = make_mod(g / "UnitLibrary", "FakeMod")
    (lib / "library.json").write_text(json.dumps({"verified": True}), encoding="utf-8")
    make_mod(g / "UnitLibrary", "NotGathered")          # no library.json: ignored
    make_mod(g / "mods", "SS6.3")
    (g / "data").mkdir()
    shutil.copy(lib / "data" / "export_descr_unit.txt", g / "data" / "export_descr_unit.txt")
    return g


class Discover(unittest.TestCase):
    def test_discover_lists_library_live_base(self):
        got = [(s.name, s.kind) for s in sources.discover(fake_game())]
        self.assertEqual(got, [("FakeMod", "library"), ("SS6.3", "live"), ("Vanilla", "base")])


class Index(unittest.TestCase):
    def setUp(self):
        self.tmpcache = Path(tempfile.mkdtemp(prefix="unitlib_cache_"))
        self.p = mock.patch.object(index, "CACHE_DIR", self.tmpcache)
        self.p.start()
        self.src = sources.discover(fake_game())[0]

    def tearDown(self):
        self.p.stop()

    def test_rows(self):
        rows = index.units(self.src)
        self.assertEqual(sorted(r["type"] for r in rows), ["Test Unit", "Test Unit EOP"])
        r = next(r for r in rows if r["type"] == "Test Unit")
        self.assertEqual((r["type"], r["dictionary"], r["name"]), ("Test Unit", "test_unit", "Test Unit"))
        self.assertTrue(r["card"] and r["info"])
        self.assertEqual(r["models"], ["test_model"])
        self.assertFalse(r["model_ok"])          # the fixture modeldb is not a real one

    def test_index_cache_hit(self):
        index.units(self.src)
        with mock.patch.object(index, "_build", side_effect=AssertionError("rebuilt")):
            self.assertEqual(len(index.units(self.src)), 2)

    def test_cache_invalidated_on_edu_change(self):
        index.units(self.src)
        edu = self.src.mod.data / "export_descr_unit.txt"
        edu.write_text(edu.read_text(encoding="latin-1").replace("Test Unit", "Other Unit"), encoding="latin-1")
        self.src = sources.discover(self.src.mod.root.parent.parent)[0]
        self.assertEqual(index.units(self.src)[0]["type"], "Other Unit")

    def test_live_edit_same_source_object(self):
        """The viewer keeps one Source for SS6.3; an edit must show without a restart
        and must not be cached under the new signature with the old rows."""
        with mock.patch.object(index, "THROTTLE", 0):
            index.units(self.src)
            edu = self.src.mod.data / "export_descr_unit.txt"
            edu.write_text(edu.read_text(encoding="latin-1").replace("Test Unit", "Other Unit"),
                           encoding="latin-1")
            self.assertIn("Other Unit", [r["type"] for r in index.units(self.src)])
            fresh = sources.discover(self.src.mod.root.parent.parent)[0]
            self.assertIn("Other Unit", [r["type"] for r in index.units(fresh)])


class RealLibrary(unittest.TestCase):
    """Against the real UnitLibrary, once gathered."""

    def setUp(self):
        self.srcs = {s.name: s for s in sources.discover(GAME)}
        if "DBM" not in self.srcs:
            raise unittest.SkipTest("DBM not gathered yet")

    def test_vanilla_fallback_model_file(self):
        """A library source's model that names base-game art resolves through the game's packs."""
        from unittransfer import gamepack
        hits = []
        for name in ("DBM", "CRPFR", "MEDM_1185", "OiM2_1550"):
            src = self.srcs.get(name)
            if src is None:
                continue
            entries, _skipped, _err = src.models()
            for e in entries.values():
                for rel in e.mesh_files():
                    path, where = gamepack.lookup(rel, src.mod, as_path=False)
                    if where == gamepack.PACK:
                        hits.append((name, rel))
                        break
                if hits:
                    break
            if hits:
                break
        self.assertTrue(hits, "no library model resolved a mesh from the base game packs")

    def test_card_fallback_any_folder(self):
        """A card filed under a faction the unit does not belong to (1648 did
        this) is still found, after the game's own lookup and the base game."""
        from unitlib import cards
        src = sources.discover(fake_game())[0]
        ui = src.mod.data / "ui" / "units"
        (ui / "osmanen").mkdir()
        (ui / "england" / "#test_unit.tga").rename(ui / "osmanen" / "#test_unit.tga")
        cards.forget()
        u = next(u for u in src.mod.edu.units if u.type == "Test Unit")
        self.assertIsNone(src.mod.find_unit_card(u))
        p = cards.find_card(src.mod, u, "card")
        self.assertIsNotNone(p)
        self.assertEqual(Path(p).parent.name, "osmanen")

    def test_base_game_card_for_library_source(self):
        from unitlib import cards
        src = self.srcs.get("CRPFR")
        if src is None:
            raise unittest.SkipTest("CRPFR not gathered")
        u = next(u for u in src.mod.edu.units if u.dictionary.lower() == "dhow")
        p = cards.find_card(src.mod, u, "card")
        self.assertIsNotNone(p)
        self.assertNotIn(src.mod.data, Path(p).parents)

    def test_placeholder_model_resolved_by_name(self):
        """Aurei Imperii points 327 units at Arab_Archer and keeps each real
        model under the unit's own name; the viewer shows that one first."""
        src = self.srcs.get("AI_v17")
        if src is None:
            raise unittest.SkipTest("AI_v17 not gathered")
        rows = {r["type"]: r for r in index.units(src)}
        r = rows["Armenian_Iberian_Spearman"]
        self.assertEqual(r["models"][0], "armenian_iberian_spearman")
        self.assertIn("arab_archer", [m.lower() for m in r["models"]])
        self.assertEqual(r["by_name"], "armenian_iberian_spearman")

    def test_normal_unit_models_unchanged(self):
        rows = {r["type"]: r for r in index.units(self.srcs["DBM"])}
        r = rows["Legionary_Minervia"]
        self.assertEqual(r["models"][0].lower(), "legionary_minervia")
        self.assertFalse(r.get("by_name"))

    def test_armour_upgrade_models_not_overridden_by_name(self):
        """MEDM units share armored_sergeants as soldier but show their own
        armour_ug_models; the by-name rule must leave them alone."""
        src = self.srcs.get("MEDM_1185")
        if src is None:
            raise unittest.SkipTest("MEDM not gathered")
        rows = {r["type"]: r for r in index.units(src)}
        self.assertFalse(rows["EE Spearmen"]["by_name"])
        self.assertIn("armored_sergeants", rows["EE Spearmen"]["models"])

    def test_visual_key_shared_across_mods(self):
        """SS6.3's Europa Town Crossbowmen were copied from MEDM's Crossbow
        Militia model: same mesh bytes, so the same visual key."""
        if "MEDM_1185" not in self.srcs or "SS6.3" not in self.srcs:
            raise unittest.SkipTest("sources missing")
        medm = {r["type"]: r for r in index.units(self.srcs["MEDM_1185"])}
        ss = {r["type"]: r for r in index.units(self.srcs["SS6.3"])}
        a, b = medm["Crossbow Militia"], ss["Europa Town Crossbowmen"]
        self.assertTrue(a["vis"])
        self.assertEqual(a["vis"], b["vis"])

    def test_visible_model_first_and_ships_unmerged(self):
        medm = {r["type"]: r for r in index.units(self.srcs["MEDM_1185"])}
        r = medm["EE Spearmen"]
        self.assertNotEqual(r["models"][0], "armored_sergeants")   # armour_ug model shows
        self.assertIn("armored_sergeants", r["models"])
        ships = [r for r in index.units(self.srcs["DBM"]) if (r["category"] or "").lower() == "ship"]
        self.assertTrue(ships)
        self.assertTrue(all(r["vis"] is None for r in ships))

    def test_medm_models_listed(self):
        if "MEDM_1185" not in self.srcs:
            raise unittest.SkipTest("MEDM not gathered yet")
        rows = index.units(self.srcs["MEDM_1185"])
        self.assertGreater(sum(r["model_ok"] for r in rows), len(rows) * 0.8)


class LiveSources(unittest.TestCase):
    """The general rules of RealLibrary, on the sources every install has (SS6.3 + Vanilla), so they run
    even when the UnitLibrary is empty."""

    def setUp(self):
        self.srcs = {s.name: s for s in sources.discover(GAME)}
        if "SS6.3" not in self.srcs:
            raise unittest.SkipTest("SS6.3 not installed")
        self.rows = {r["type"]: r for r in index.units(self.srcs["SS6.3"])}

    def test_normal_unit_models_unchanged(self):
        r = self.rows["Osgiliath Pikemen"]
        self.assertEqual(r["models"][0].lower(), "osgiliath_pikemen")
        self.assertFalse(r.get("by_name"))

    def test_ships_unmerged(self):
        ships = [r for r in self.rows.values() if (r["category"] or "").lower() == "ship"]
        self.assertTrue(ships)
        self.assertTrue(all(r["vis"] is None for r in ships))

    def test_most_models_listed(self):
        rows = list(self.rows.values())
        self.assertGreater(sum(r["model_ok"] for r in rows), len(rows) * 0.8)


if __name__ == "__main__":
    unittest.main()
