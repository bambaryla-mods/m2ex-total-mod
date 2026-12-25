"""Regional batch Task 1: rosters.json obeys the user's look verdicts (_session_tools/tsardoms/look_verdicts.md)."""
import os, re, sys, json, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))

NEW = ["bohemia", "austria", "bavaria", "romania", "vlach", "albania", "bosnia", "croatia", "genoa", "florence", "naples",
       "papal", "karaman", "tatars"]
SWAP = ["hungary", "serbia", "bulgaria", "aragon", "sicily", "milan", "venice", "lithuania"]
REGIMENT = {"austria": "hre", "bavaria": "portugal", "bohemia": "mongols", "vlach": "siebenbuergen",
            "aragon": "papal_states", "hre": "bayreuth", "denmark": "denmark", "france": "france"}


@need("CRPFR")
class TestRosters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import rules, sources
        cls.rules, cls.sources = rules, sources
        cls.R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))["nations"]
        cls.res = {}                                    # (nation, kind, index) -> resolved source
        for nid, v in cls.R.items():
            for kind in ("slots", "swaps", "regiment"):
                for i, e in enumerate(v.get(kind, [])):
                    if e.get("src"):
                        cls.res[(nid, kind, i)] = sources.resolve(e["src"])

    def _all(self):
        return [(nid, kind, i, r) for (nid, kind, i), r in self.res.items()]

    def test_every_source_resolves(self):
        n = sum(1 for v in self.R.values() for k in ("slots", "swaps", "regiment") for e in v.get(k, []) if e.get("src"))
        self.assertEqual(n, len(self.res))
        for (nid, kind, i), r in self.res.items():
            self.assertTrue(r["models"], (nid, kind, i))

    def test_no_excluded_units(self):
        for nid, kind, i, r in self._all():
            name = r["name"]
            for pat in self.rules.EXCLUDE_ALL:
                self.assertIsNone(re.search(pat, name), (nid, name))
            self.assertNotIn(name, self.rules.EXCLUDE_UNITS.get(r["mod"], []), (nid, name))
            self.assertNotIn(name, self.rules.EXCLUDE_BY_NATION.get(nid, []), (nid, name))

    def test_one_look_per_nation(self):
        owner = {}
        for nid, kind, i, r in self._all():
            key = (r["mod"], r["models"][0].lower(), r["tex_hash"])
            self.assertIn(owner.setdefault(key, nid), (nid,), f"{key} used by {owner[key]} and {nid}")

    def test_regiment_pairs(self):
        have = {nid for nid, v in self.R.items() if v.get("regiment")}
        self.assertEqual(have, set(REGIMENT))
        self.assertNotIn("poland", have)
        for nid, fac in REGIMENT.items():
            regs = self.R[nid]["regiment"]
            self.assertEqual(sorted(e["kind"] for e in regs), ["musket", "pike"], nid)
            for e in regs:
                self.assertEqual(e["src"]["mod"], "1648_2")
                self.assertEqual(e["src"]["faction"], fac)
                self.assertEqual(e["src"]["unit"], {"pike": "Pikeniere", "musket": "Musketiere"}[e["kind"]])

    def test_new_nations_have_slots(self):
        for nid in NEW:
            v = self.R[nid]
            self.assertGreaterEqual(sum(1 for s in v["slots"] if s.get("src")), 6, nid)   # floor 6: ledger rulings 2026-11-28 (template caps, user drops)
            self.assertFalse(v.get("swaps"), nid)

    def test_swap_nations_only_swap(self):
        for nid in SWAP:
            v = self.R[nid]
            self.assertTrue(v.get("swaps"), nid)
            self.assertFalse(v.get("slots"), nid)

    def test_kosezi_in_hungary(self):
        hits = [(nid, kind) for nid, kind, i, r in self._all() if "kosezi" in r["name"].lower()]
        self.assertEqual(hits, [("hungary", "swaps")])

    def test_nations_table(self):
        ids = {n["id"] for n in self.rules.NATIONS}
        self.assertEqual(set(NEW) | set(SWAP) | {"hre", "denmark", "france", "kipchaks"}, ids)
        self.assertEqual(set(self.R), ids - {"kipchaks"})


if __name__ == "__main__":
    unittest.main()
