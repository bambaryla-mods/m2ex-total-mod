"""ME plan 1, Task 1.2b: import the DaC mount types the planned units need (me_build/mount_import.py)."""
import os, re, sys, json, shutil, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
SD = os.path.join(HERE, "..", "..", "data")


@need("DAC")
class TestMounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import mount_import as mt
        cls.mt = mt
        cls.P = json.load(open(os.path.join(HERE, "..", "me_build", "roster_plan.json"), encoding="utf-8"))
        cls.M = mt.missing_mounts(cls.P, mt.baseline_mounts())    # measured against the pre-import file

    def test_covers_audit(self):
        for m in ("goat mount", "warg_camel_isen", "wild mount", "mount_rhinox", "scythedchariot_sel2", "ox_platform"):
            self.assertIn(m, self.M)
        self.assertEqual(len(self.M), 35)

    def test_blocks_use_me_models(self):
        for typ, (block, model) in self.mt.rewritten_blocks(self.M).items():
            self.assertRegex(block, r"(?m)^model\s+me_")
            self.assertTrue(block.startswith("type"))
            self.assertTrue(model.startswith("me_"))

    def test_append_on_copy(self):
        tmp = tempfile.mkdtemp()
        try:
            p = os.path.join(tmp, "descr_mount.txt")
            shutil.copy2(self.mt.baseline_mounts(), p)                 # the pre-import file
            before = open(p, encoding="latin-1").read()
            self.mt.append_blocks(p, self.mt.rewritten_blocks(self.M))
            after = open(p, encoding="latin-1").read()
            self.assertTrue(after.startswith(before))
            types = [m.group(1) for m in re.finditer(r"(?m)^type\s+([^\r\n;]+?)\s*(;[^\r\n]*)?\r?$", after)]
            self.assertEqual(len(types), len(set(t.lower() for t in types)))
            for m in self.M:
                self.assertIn(m, types)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
