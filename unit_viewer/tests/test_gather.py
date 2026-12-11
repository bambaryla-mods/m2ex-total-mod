import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))

from tests.fixtures import make_mod  # noqa: E402
from unitlib import gather  # noqa: E402


class Gather(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="unitlib_g_"))
        self.mods = self.base / "mods"
        self.mods.mkdir()
        self.mod = make_mod(self.mods, "FakeMod")
        self.lib = self.base / "UnitLibrary"

    def test_gather_fixture_verifies(self):
        s = gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        self.assertTrue(s["verified"])
        out = self.lib / "FakeMod"
        self.assertTrue((out / "data/unit_models/_units/fake/a_lod0.mesh").is_file())
        self.assertFalse((out / "data/unit_models/_units/fake/orphan_lod0.mesh").exists())
        self.assertTrue((out / "data/ui/units/england/#test_unit.tga").is_file())
        self.assertTrue((out / "data/animations/pack.dat").is_file())
        self.assertTrue((out / "packs/MTW2_axe/x.cas").is_file())
        self.assertFalse((out / "data/settlements").exists())
        meta = json.loads((out / "library.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["units"], 2)
        self.assertEqual(meta["source"], "FakeMod")
        self.assertTrue(meta["verified"])
        self.assertEqual(meta["named_missing"], 1)

    def test_regather_replaces_atomically(self):
        gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        marker = self.lib / "FakeMod" / "data" / "export_descr_unit.txt"
        before = marker.read_text(encoding="latin-1")
        bad = lambda plan, root: {"ok": False, "missing": ["x"], "size_mismatch": []}
        s = gather.gather(self.mod, self.lib, log=lambda *a: None, game=None, _verify=bad)
        self.assertFalse(s["verified"])
        self.assertEqual(marker.read_text(encoding="latin-1"), before)
        self.assertEqual([p.name for p in self.lib.iterdir() if p.name.startswith(".")], [])

    def test_regather_good_replaces(self):
        gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        (self.mod / "data" / "export_descr_unit.txt").write_text("type X\n", encoding="latin-1")
        gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        self.assertEqual((self.lib / "FakeMod/data/export_descr_unit.txt").read_text(encoding="latin-1"), "type X\n")

    def test_remove_source_refuses_unverified(self):
        self.assertFalse(gather.remove_source("FakeMod", self.lib, self.mods, ask=lambda _q: "y"))
        self.assertTrue(self.mod.is_dir())

    def test_remove_source_after_verify_and_yes(self):
        gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        self.assertFalse(gather.remove_source("FakeMod", self.lib, self.mods, ask=lambda _q: "n"))
        self.assertTrue(self.mod.is_dir())
        self.assertTrue(gather.remove_source("FakeMod", self.lib, self.mods, ask=lambda _q: "y"))
        self.assertFalse(self.mod.exists())

    def test_audit_catches_plan_omission(self):
        from unitlib import plan as P
        real = P.build_plan

        def leaky(root):
            p = real(root)
            p.items = [i for i in p.items if "ram_tex" not in i.rel]
            return p
        with mock.patch.object(gather, "build_plan", leaky):
            s = gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        self.assertFalse(s["verified"])
        self.assertIn("siege_engines/textures/ram_tex.texture",
                      [r for v in s["audit"].values() for r in v])
        self.assertFalse((self.lib / "FakeMod").exists())

    def test_audit_clean_and_eop_copied(self):
        s = gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        self.assertEqual(s["audit"], {})
        self.assertTrue((self.lib / "FakeMod/eopData/resources/EOPunits/variant.txt").is_file())
        self.assertEqual(s["units"], 2)

    def test_swap_failure_restores_previous(self):
        gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        real = Path.rename
        calls = []

        def flaky(p, target):
            calls.append(p.name)
            if p.name.startswith(".tmp_"):
                raise OSError("disk said no")
            return real(p, target)
        with mock.patch.object(Path, "rename", flaky):
            with self.assertRaises(OSError):
                gather.gather(self.mod, self.lib, log=lambda *a: None, game=None)
        self.assertTrue((self.lib / "FakeMod" / "library.json").is_file())
        self.assertEqual([p.name for p in self.lib.iterdir() if p.name.startswith(".")], [])

    def test_remove_source_never_ss63(self):
        self.assertFalse(gather.remove_source("SS6.3", self.lib, self.mods, ask=lambda _q: "y"))


if __name__ == "__main__":
    unittest.main()
