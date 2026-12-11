import sys
import unittest
from pathlib import Path

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))
MODS = TK.parent

from unitlib.modeldb_lenient import read_modeldb  # noqa: E402


def _db(mod):
    for root in (MODS / mod, TK.parent.parent / "UnitLibrary" / mod):
        p = root / "data" / "unit_models" / "battle_models.modeldb"
        if p.is_file():
            return p
    raise unittest.SkipTest(f"{mod} not on disk")


class Lenient(unittest.TestCase):
    def test_strict_file_passthrough(self):
        db, entries, skipped = read_modeldb(_db("DBM"))
        self.assertIsNotNone(db)
        self.assertEqual(skipped, [])
        self.assertEqual(len(entries), len(db.by_name()))

    def test_medm_lenient_entries(self):
        db, entries, skipped = read_modeldb(_db("MEDM_1185"))
        self.assertIsNone(db)
        self.assertIn("scotland_debruce", skipped)
        self.assertLessEqual(len(skipped), 3)
        self.assertGreaterEqual(len(entries), 1466)
        # entries on both sides of the broken one are readable, with files
        names = list(entries)
        self.assertTrue(entries[names[0]].mesh_files())
        self.assertTrue(entries[names[-1]].mesh_files())


if __name__ == "__main__":
    unittest.main()
