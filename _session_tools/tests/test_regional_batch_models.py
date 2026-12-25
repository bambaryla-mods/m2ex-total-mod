"""Regional batch Task 2: every source model imports cleanly (names, files, skeletons)."""
import os, sys, json, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))


@need("CRPFR")
class TestModels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import models
        cls.m = models
        cls.R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))
        cls.P = models.plan(cls.R)

    def test_names_unique_and_short(self):
        from modeldb import parse
        have = {e["name"].lower() for e in parse(open(os.path.join(SD, "unit_models", "battle_models.modeldb"),
                                                       encoding="latin-1", newline="").read())[2]}
        names = [e["name"] for e in self.P["entries"]]
        self.assertEqual(len(names), len(set(n.lower() for n in names)))
        for n in names:
            self.assertLessEqual(len(n), 60, n)
            if not self.m.installed(n):                     # after --apply the names are ours, already present
                self.assertNotIn(n.lower(), have, n)

    def test_model_name_shape(self):
        n = self.m.model_name("Tsardoms-3.0", "hussite_pavise_crossbowmen", "bohemia")
        self.assertTrue(n.startswith("rg_tsar_"), n)
        self.assertLessEqual(len(self.m.model_name("Tsardoms-3.0", "x" * 80, "papal_states")), 60)

    def test_every_file_exists(self):
        copied = set(v.replace("\\", "/").lower() for v in self.P["files"].values())
        for src in self.P["files"]:
            self.assertTrue(os.path.exists(src), src)
        for e in self.P["entries"]:
            paths = [p for p, _ in e["lods"]] + [x for t in e["tex"] for x in t[1:]] + [x for t in e["att"] for x in t[1:3]]
            for p in paths:
                if not p:
                    continue
                q = p.replace("\\", "/").lower()
                self.assertNotIn("missing", q, (e["name"], p))
                self.assertTrue(q in copied or os.path.exists(os.path.join(SD, q)) or self.m.pack_served(q, e["_mod"]), (e["name"], p))

    def test_strip_removes_only_ours(self):
        """--remove takes out our entries wherever they sit (other tools append after them: the user's flag officers)
        and leaves every other entry byte-identical"""
        from modeldb import parse
        bk = os.path.join(SD, "_backup_regional_batch_2026-11-28", "models", "battle_models.modeldb")
        if not os.path.exists(bk):
            self.skipTest("models not applied yet")
        rd = lambda p: open(p, encoding="latin-1", newline="").read()
        mm = self.m._manifest()["models"]
        cur = rd(os.path.join(SD, "unit_models", "battle_models.modeldb"))
        out = self.m.strip_entries(cur, mm["names"], mm["tail_added"])
        c, _, E = parse(out)
        self.assertEqual(len(E) + 1, c)
        ours = set(mm["names"])
        _, _, Ec = parse(cur)
        keep = [cur[e["span"][0]:e["span"][1]] for e in Ec if e["name"] not in ours]
        self.assertEqual([out[e["span"][0]:e["span"][1]] for e in E], keep)
        _, _, Eb = parse(rd(bk))
        self.assertTrue({e["name"] for e in Eb} <= {e["name"] for e in E})

    def test_skeletons_known(self):
        import medm_import as mi
        sk = mi._skeletons()
        for e in self.P["entries"]:
            for q in e["mounts"]:
                for k in ("pskel", "sskel"):
                    if q[k]:
                        self.assertIn(q[k].lower(), sk, (e["name"], q[k]))


if __name__ == "__main__":
    unittest.main()
