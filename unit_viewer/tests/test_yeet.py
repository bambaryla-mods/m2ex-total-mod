import json
import sys
import tempfile
import unittest
from pathlib import Path

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))
GAME = TK.parent.parent

from unittransfer import modeldb as mdb  # noqa: E402
from unitlib import yeet  # noqa: E402

EDU = """;
; a header comment\r
type             Keep Unit\r
dictionary       keep_unit\r
category         infantry\r
class            heavy\r
soldier          model_keep, 40, 0, 1\r
ownership        england\r
\r
; Yeet Unit's comment\r
type             Yeet Unit\r
dictionary       yeet_unit\r
category         infantry\r
class            heavy\r
soldier          model_yeet, 40, 0, 1\r
armour_ug_models model_yeet\r
ownership        england\r
"""


def _two_entry_db() -> str:
    """Two real DBM entries renamed model_keep / model_yeet, sharing nothing
    but whatever the originals share."""
    src = GAME / "UnitLibrary" / "DBM" / "data" / "unit_models" / "battle_models.modeldb"
    if not src.is_file():
        raise unittest.SkipTest("DBM library not present")
    db = mdb.parse_text(src.read_text(encoding=mdb.ENCODING))
    by = db.by_name()
    a, b = by["legionary_minervia"], by["roman_imperial_centurion"]
    a_raw = mdb.rename_entry_raw(a.raw, "model_keep")
    b_raw = mdb.rename_entry_raw(b.raw, "model_yeet")
    # the file's own first entry stays first (a file without a "blank"
    # entry pads its first entry), as an unused filler
    first = db.entries[0]
    small = mdb.ModelDb(db.header_ints, db.blank_raw, [], db.body_start, db.trailing, "")
    small.entries = [first, mdb.parse_entry_text(a_raw), mdb.parse_entry_text(b_raw)]
    small.entries[1].raw, small.entries[2].raw = a_raw, b_raw
    return small.to_text()


class Yeet(unittest.TestCase):
    def setUp(self):
        self.lib = Path(tempfile.mkdtemp(prefix="unitlib_yeet_")) / "Lib"
        d = self.lib / "data"
        (d / "unit_models").mkdir(parents=True)
        (d / "export_descr_unit.txt").write_bytes(EDU.replace("\r\n", "\n").replace("\n", "\r\n").encode("latin-1"))
        text = _two_entry_db()
        (d / "unit_models" / "battle_models.modeldb").write_text(text, encoding=mdb.ENCODING)
        db = mdb.parse_text(text)
        self.files = {}
        for e in db.entries:
            for rel in e.mesh_files() + e.texture_files():
                p = d / rel.replace("\\", "/")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"x")
                self.files.setdefault(rel.replace("\\", "/").lower(), set()).add(e.name)
        for kind, stem in (("units", "#{}"), ("unit_info", "{}_info")):
            for dic in ("keep_unit", "yeet_unit"):
                p = d / "ui" / kind / "england" / (stem.format(dic) + ".tga")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"card")
        (self.lib / "library.json").write_text(json.dumps({"verified": True}), encoding="utf-8")

    def test_yeet_removes_unit_cards_and_only_its_files(self):
        s = yeet.yeet_library(self.lib, {"yeet unit"})
        d = self.lib / "data"
        edu = (d / "export_descr_unit.txt").read_bytes()
        self.assertNotIn(b"type             Yeet Unit", edu)
        self.assertNotIn(b"dictionary       yeet_unit", edu)
        self.assertIn(b"type             Keep Unit\r\n", edu)          # CRLF kept
        self.assertNotIn(b"\r\r", edu)
        self.assertFalse((d / "ui/units/england/#yeet_unit.tga").exists())
        self.assertFalse((d / "ui/unit_info/england/yeet_unit_info.tga").exists())
        self.assertTrue((d / "ui/units/england/#keep_unit.tga").exists())
        db = mdb.parse_text((d / "unit_models" / "battle_models.modeldb").read_text(encoding=mdb.ENCODING))
        self.assertEqual([e.name for e in db.entries][1:], ["model_keep"])
        for rel, owners in self.files.items():
            exists = (d / rel).exists()
            if owners - {"model_yeet"}:
                self.assertTrue(exists, f"shared/kept file deleted: {rel}")
            else:
                self.assertFalse(exists, f"yeet-only file kept: {rel}")
        self.assertEqual(s["units"], 1)
        meta = json.loads((self.lib / "library.json").read_text(encoding="utf-8"))
        self.assertEqual([y["type"] for y in meta["yeeted"]], ["Yeet Unit"])

    def test_unknown_type_changes_nothing(self):
        before = (self.lib / "data" / "export_descr_unit.txt").read_bytes()
        s = yeet.yeet_library(self.lib, {"no such unit"})
        self.assertEqual(s["units"], 0)
        self.assertEqual((self.lib / "data" / "export_descr_unit.txt").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
