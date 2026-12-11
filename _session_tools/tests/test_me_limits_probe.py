"""ME plan 1, Task 0.2: the limits probe adds exactly its own entries and revert restores the files byte for byte."""
import os, sys, shutil, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
SD = os.path.join(HERE, "..", "..", "data")


class TestLimitsProbe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.files = {}
        for k, rel in (("ex", "descr_ex.txt"), ("edu", "export_descr_unit.txt"), ("edb", "export_descr_buildings.txt")):
            dst = os.path.join(self.tmp, rel)
            shutil.copy2(os.path.join(SD, rel), dst)
            self.files[k] = dst
        self.store = os.path.join(self.tmp, "probe.json")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def read(self, k):
        return open(self.files[k], "rb").read()

    def test_apply_counts(self):
        import limits_probe as lp
        before_types = self.read("edu").count(b"\ntype ")
        lp.apply(self.files, self.store, n_types=520, n_res=18, max_factions=40)
        ex = self.read("ex").decode("latin-1")
        self.assertIn("max_factions 40", ex)
        self.assertEqual(self.read("edu").count(b"\ntype "), before_types + 520)
        line3 = self.read("edb").decode("latin-1").splitlines()[2]
        self.assertEqual(sum(w.startswith("me_probe_res_") for w in line3.split()), 18)

    def test_revert_restores_bytes(self):
        import limits_probe as lp
        orig = {k: self.read(k) for k in self.files}
        lp.apply(self.files, self.store, n_types=520, n_res=18, max_factions=40)
        lp.revert(self.files, self.store)
        for k in self.files:
            self.assertEqual(self.read(k), orig[k], k)
        self.assertFalse(os.path.exists(self.store))


if __name__ == "__main__":
    unittest.main()
