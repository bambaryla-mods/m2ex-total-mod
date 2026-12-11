"""ME plan 1, Task 0.1: the approved roster proposal as a machine-readable plan (me_roster_proposal.build_plan())."""
import os, re, sys, json, unittest, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
norm = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


class TestMePlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The FROZEN plan is the source of truth once building starts (build_plan() would now see our own changes,
        # e.g. the Arnor clones, in the live files). build_plan() produced it in Task 0.1.
        cls.P = json.load(open(os.path.join(HERE, "..", "me_build", "roster_plan.json"), encoding="utf-8"))
        cls.OV = json.load(open(os.path.join(HERE, "..", "me_roster_overrides.json"), encoding="utf-8"))
        cls.F = cls.P["factions"]

    def test_totals(self):
        self.assertEqual(sum(len(f["replace"]) + len(f["clone_ss"]) for f in self.F.values()), 202)
        self.assertEqual(sum(len(f["new"]) for f in self.F.values()), 396)

    def test_no_new_unit_twice(self):
        seen = {}
        for fac, f in self.F.items():
            for n in f["new"]:
                self.assertNotIn(n["dac_type"], seen, (n["dac_type"], seen.get(n["dac_type"]), fac))
                seen[n["dac_type"]] = fac

    def test_exclusions_absent(self):
        pats = list(self.OV["exclude_dac"]) + [r"^lego_"]
        for f in self.F.values():
            for e in f["new"] + f["replace"]:
                n = norm(e["dac_name"] + " " + e["dac_type"])
                for p in pats:
                    self.assertIsNone(re.search(p, n), (p, e["dac_type"]))
                self.assertNotIn("bodyguard", n)

    def test_arnor_clones(self):
        a = self.F["arnor"]
        self.assertTrue(a["replace"] and all(r["clone"] for r in a["replace"]))
        self.assertEqual({(c["ss_name"], c["from_ss_name"]) for c in a["clone_ss"]},
                         {("Arnorian Heavy Archers", "Sindar Hunters"), ("Arnor Infantry", "Eneidain Swords")})
        self.assertFalse(any(r["clone"] for fac, f in self.F.items() if fac != "arnor" for r in f["replace"]))

    def test_renames(self):
        for fac, f in self.F.items():
            for e in f["new"] + f["rename"]:
                self.assertNotRegex(e["name"], r"D[uú]nedain")
                if fac == "thorns":
                    self.assertNotRegex(e["name"], r"\b(Avari|Elvellyn)\b")

    def test_ships_untouched(self):
        ships = {"Númerrámar", "Palarran", "Alcarondas"}
        for f in self.F.values():
            for r in f["replace"] + f["rename"] + f["top_upgrade"]:
                self.assertNotIn(r.get("ss_name"), ships)

    def test_deletes(self):
        self.assertEqual(set(self.P["delete_types"]), set(self.OV["delete_ss_units"]))
        self.assertEqual(len(self.P["delete_types"]), 8)
        self.assertEqual(set(self.P["drop_everywhere"]), {"Hillmen", "Rhudaur Scouts"})

    def test_dac_types_are_bare(self):
        """EDU types in the plan carry no trailing ';comment' (DaC writes e.g. 'Archer Militia ;Eriador Archer Militia')."""
        for f in self.F.values():
            for e in f["new"] + f["replace"] + f["top_upgrade"]:
                self.assertNotIn(";", e["dac_type"])
                self.assertEqual(e["dac_type"], e["dac_type"].strip())

    def test_new_factions(self):
        self.assertEqual(self.P["new_factions"], ["lindon", "noldor", "scros", "duergar", "dunland", "variags", "anduin", "rhudaur"])
        self.assertEqual(self.P["full_replace"], ["ondonti"])


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
