"""Task 10: Native Protectorate units (protectorate_build.plan(): everything except the model install)."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))


@need("MEDM")
class TestProtectorates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import protectorate_build as pb
        cls.pb = pb
        cls.P = pb.plan()
        cls.U = cls.P["units"]

    def test_28_nations_unique_resources(self):
        ids = {u["nation_id"] for u in self.U}
        self.assertEqual(len(ids), 28)
        self.assertEqual(len(set(self.P["resources"])), 28)
        self.assertTrue(all(r.startswith("prot_") for r in self.P["resources"]))

    def test_every_filled_slot_has_a_unit(self):
        import json
        R = json.load(open(os.path.join(HERE, "..", "protectorate_rosters.json"), encoding="utf-8"))["nations"]
        filled = sum(1 for v in R.values() for s in v["slots"] if s["name"] != "—")
        self.assertEqual(len(self.U), filled)

    def test_three_officers(self):
        from country_flags import PROTECTORATES
        for u in self.U:
            offs = re.findall(r"(?m)^officer\s+(\S+)", u["edu"])
            self.assertEqual(offs, [f"flag_knightfit_{PROTECTORATES[u['nation_id']]}", "banner_europa", "bearer_knight_s_poland"], u["type"])

    def test_stats_are_the_cw_average(self):
        from ep_common import cw_average
        for u in self.U:
            g = lambda k: [x.strip() for x in re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, u["edu"]).group(1).split(",")]
            p, a, m = g("stat_pri"), g("stat_pri_armour"), g("stat_mental")
            self.assertEqual({"atk": int(p[0]), "chg": int(p[1]), "arm": int(a[0]), "dfn": int(a[1]), "mor": int(m[0])},
                             cw_average(u["role"], u["tier"]), u["type"])

    def test_ownership_commonwealth(self):
        for u in self.U:
            self.assertEqual(re.search(r"(?m)^ownership\s+([^;\r\n]*)", u["edu"]).group(1).strip(), "commonwealth, slave")

    def test_recruit_lines_gated_by_nation_and_tier(self):
        from cw_tiers import GATES
        edb = self.P["edb"]
        for u in self.U:
            lines = re.findall(r'(?m)^[ \t]*recruit_pool\s+"%s"[^\r\n]*' % re.escape(u["type"]), edb)
            self.assertTrue(lines, u["type"])
            for l in lines:
                self.assertIn("factions { commonwealth, }", l)
                self.assertIn(f"hidden_resource prot_{u['nation_id']}", l)
                self.assertNotRegex(l, r"hidden_resource school_")
                for gate in GATES[u["tier"]]:
                    self.assertIn(f"hidden_resource {gate}", l, (u["type"], l))

    def test_school_boon_blocks_still_in_step(self):
        self.assertEqual(self.P["boon_mismatches"], 0)

    def test_resources_declared(self):
        hr = re.search(r"(?m)^hidden_resources[^\r\n]*", self.P["edb"]).group(0).split()
        for r in self.P["resources"]:
            self.assertIn(r, hr)

    def test_live_edu_is_whole(self):
        # regression (2026-11-23): main() once opened the EDU for writing before reading it, leaving only the new units
        edu = open(os.path.join(HERE, "..", "..", "data", "export_descr_unit.txt"), encoding="latin-1").read()
        types = set(re.findall(r"(?m)^type\s+(.*?)\s*$", edu))
        from cw_tiers import TIERS
        self.assertTrue(set(TIERS) <= types, set(TIERS) - types)
        for t in ("Europa Knights", "European Mailed Knights", "European Guard", "Serbian Light Spears"):
            self.assertIn(t, types)

    def test_live_edu_type_ids_unique(self):
        # the engine refuses the whole file on a duplicate id (2026-11-23: HRE "Imperial Archers" vs Imperium's)
        edu = open(os.path.join(HERE, "..", "..", "data", "export_descr_unit.txt"), encoding="latin-1").read()
        types = re.findall(r"(?m)^type\s+(.*?)\s*$", edu)      # case-sensitive like the engine ("Knights of Origo"/"origo" load fine)
        self.assertEqual(len(types), len(set(types)), [t for t in set(types) if types.count(t) > 1])

    def test_no_secondary_weapon_without_a_secondary_skeleton(self):
        # 2026-11-23 load test: "Missing skeleton for secondary weapon" when the CW template's stat_sec meets a model
        # whose mount has no secondary skeleton
        from modeldb import parse
        D = os.path.join(HERE, "..", "..", "data")
        E = {e["name"].lower(): e for e in parse(open(os.path.join(D, "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read())[2]}
        edu = open(os.path.join(D, "export_descr_unit.txt"), encoding="latin-1").read().split("; ===== Native Protectorate units")[1]
        for b in re.split(r"\r?\n(?=type\s)", edu):
            if not re.match(r"type\s", b) or re.match(r"type\s+(me|gun|tw)_", b):   # me_/gun_/tw_ = ME imports, plan-2 guns, TESTWUP (own checks)
                continue
            # the engine takes skeletons from the SOLDIER model (2026-11-24, ME import: a DaC look model whose mount has no
            # secondary skeleton loads fine when its soldier model has one); for protectorate units soldier == look 0
            models = [re.search(r"(?m)^soldier\s+([^,\s]+)", b).group(1).lower()]
            nosec = any(E[m]["mounts"] and not E[m]["mounts"][0]["sskel"] for m in models if m in E)
            sec = re.search(r"(?m)^stat_sec\s+([^;\r\n]*)", b).group(1).split(",")
            if nosec:
                self.assertEqual(sec[2].strip(), "no", b.split("\n")[0])
                self.assertEqual(sec[5].strip(), "no", b.split("\n")[0])

    def test_unique_edu_types(self):
        types = [u["type"] for u in self.U]
        self.assertEqual(len(types), len(set(types)))


if __name__ == "__main__":
    unittest.main()
