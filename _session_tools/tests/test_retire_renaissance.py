"""Task 14: the old Renaissance units are retired (retire_renaissance.transform on the pre-Task-14 files)."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import retire_renaissance as R

TYPES = lambda edu: re.findall(r"(?m)^type\s+(.+?)\s*$", edu.replace("\r", ""))


class TestLive(unittest.TestCase):
    """what is still true of the live files"""
    @classmethod
    def setUpClass(cls):
        cls.live = R.read_files(None)

    def test_no_renaissance_lines_left(self):
        self.assertNotIn("SS63_REN_", self.live["edb"])
        self.assertEqual(R.renaissance_types(self.live["edb"]), set())

    def test_garrisons_and_armies_name_living_units(self):
        import json
        edu = {t.split(";")[0].strip() for t in TYPES(self.live["edu"])}
        d = json.loads(self.live["garrisons"])
        self.assertEqual({u for k, v in d.items() if not k.startswith("_") for u in v} - edu, set())
        units = {u.strip() for u in re.findall(r"(?m)^\s*unit\s+(.+?)\s+exp", self.live["strat"])}
        self.assertGreater(len(units), 100)
        self.assertEqual(units - edu, set())


@need("data/_backup_retire_renaissance_2026-11-24")
class TestRetireRenaissance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cur = R.read_files(R.source_dir())
        cls.ren = R.renaissance_types(cls.cur["edb"])
        cls.new, cls.rep = R.transform(cls.cur, cls.ren)

    def test_counts(self):
        self.assertEqual(len(self.ren), 140)
        self.assertEqual(self.rep["removed"] + self.rep["kept"], 140)
        self.assertEqual(self.rep["kept"], 0)          # protectorate_kept_ren.json = [] (Task 10)

    def test_no_renaissance_lines_left(self):
        self.assertNotIn("SS63_REN_", self.new["edb"])

    def test_types_gone_and_rest_whole(self):
        before, after = TYPES(self.cur["edu"]), TYPES(self.new["edu"])
        self.assertFalse(set(after) & self.ren)
        self.assertEqual(len(after), len(before) - 140)
        self.assertEqual(len(after), len(set(after)))
        # every remaining block keeps its full text
        blocks = lambda e: {m.group(1): m.group(0) for m in re.finditer(r"(?ms)^type\s+(.+?)\s*$.*?(?=^\s*$)", e.replace("\r", ""))}
        b0, b1 = blocks(self.cur["edu"]), blocks(self.new["edu"])
        for t in after:
            self.assertEqual(b0[t], b1[t], t)

    def test_comments_kept(self):
        c = lambda e: [l for l in e.replace("\r", "").split("\n") if l.startswith(";")]
        self.assertEqual(c(self.cur["edu"]), c(self.new["edu"]))

    def test_text_keys_gone(self):
        for d in R.dict_keys(self.cur["edu"], self.ren):
            self.assertNotIn("{%s}" % d, self.new["txt"])
            self.assertNotIn("{%s_descr}" % d, self.new["txt"])
        n = lambda t: len(re.findall(r"(?m)^\{", t))
        self.assertEqual(n(self.cur["txt"]) - n(self.new["txt"]), self.rep["text_keys"])

    def test_strat_has_no_renaissance_units(self):
        units = re.findall(r"(?m)^\s*unit\s+(.+?)\s+exp", self.new["strat"])
        self.assertFalse(set(u.strip() for u in units) & self.ren)
        self.assertEqual(len(units), len(re.findall(r"(?m)^\s*unit\s+(.+?)\s+exp", self.cur["strat"])))
        for u in R.STRAT_SWAP.values():
            self.assertIn(u, TYPES(self.new["edu"]))

    def test_garrison_overrides_swapped(self):
        import json
        d = json.loads(self.new["garrisons"])
        used = {u for v in d.values() if isinstance(v, list) for u in v}
        self.assertFalse(used & self.ren)
        edu = set(TYPES(self.new["edu"]))
        self.assertFalse(set(R.GARRISON_SWAP.values()) - edu)
        self.assertEqual(len(json.loads(self.cur["garrisons"])), len(d))

    def test_grep_gate_clean_after_swap(self):
        self.assertEqual(R.offenders(self.new, self.ren, R.read_scripts()), [])

    def test_idempotent(self):
        again, rep = R.transform(self.new, self.ren)
        self.assertEqual(again, self.new)
        self.assertEqual(rep["removed"], 0)


if __name__ == "__main__":
    unittest.main()
