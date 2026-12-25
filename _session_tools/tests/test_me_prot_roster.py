"""Plan 4b Task 1 (rev. 2): the Middle-earth protectorates' per-fief rosters (me_build/me_prot_roster.py)."""
import os, sys, json, re, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "me_build"), os.path.join(ST, "unit_models")]

ME_REALMS = ["Anorien", "South_Ithilien", "Lossarnach", "Anfalas", "Belfalas", "Kings_Land", "Fortriu", "Bree", "Tharbad",
             "Emyn_Beraid", "Dale", "Iron_Hills", "East_Moria", "Dorwinion", "Druwaith_Iaur", "High_Pass", "Celebrant",
             "Elven_Mirkwood", "Lower_Anduin_Vale"]


class TestMeProtRoster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import me_prot_roster as pr
        cls.pr = pr
        cls.R = pr.roster()
        cls.by_type = {u["type"]: u for u in cls.R["units"]}

    def test_peoples(self):
        keys = [p["key"] for p in self.pr.PEOPLES]
        self.assertEqual(len([p for p in self.pr.PEOPLES if not p["legion"]]), 11)
        self.assertEqual({p["key"] for p in self.pr.PEOPLES if p["legion"]}, {"lindon", "alpenluin", "numeriil", "sudmerigo"})
        self.assertEqual(len(set(keys)), 15)
        eu = json.load(open(os.path.join(ST, "protectorate_rosters.json"), encoding="utf-8"))["nations"]
        eu_ids = {v["id"] for v in eu.values()}
        self.assertFalse(set(keys) & eu_ids)

    def test_demonym_labels(self):
        L = {p["key"]: p["label"] for p in self.pr.PEOPLES}
        self.assertEqual(self.pr.ENEIDAIN["label"], "Eneidain")
        self.assertEqual(L["dorwinion"], "Thornland")
        self.assertNotIn("Dorwinion", " ".join(L.values()))

    def test_realms_resolve(self):
        ids = [r for n in self.pr.nations() for r in n["regions"]]
        self.assertEqual(sorted(ids), sorted(ME_REALMS))
        import protectorate_build as pb               # the European part alone (the live file has the ME rows too)
        pb.INCLUDE_ME = False
        try:
            prot = pb.protectorate_data({"rosters": json.load(open(os.path.join(ST, "protectorate_rosters.json"),
                                                                     encoding="utf-8"))["nations"]})
        finally:
            pb.INCLUDE_ME = True
        eu_part = prot[prot.index("regionNation"):]
        for r in ME_REALMS:
            self.assertNotIn('["%s"]' % r, eu_part)

    def test_shared_unit_goes_to_first_owner(self):
        """Athala Rangers (ownership dale, thorns; Dale officers) is Dale's only"""
        self.assertEqual([u["nation_id"] for u in self.R["units"] if u["type"] == "Athala Rangers"], ["dale"])

    def test_each_unit_in_one_fief(self):
        types = [u["type"] for u in self.R["units"]]
        self.assertEqual(len(types), len(set(types)))

    def test_fief_assignment(self):
        want = {"eriador": ["Breeland Militia"],
                "enedwaith": ["me_enedwaith_guardsmen", "me_faolan_borderguard"]}
        for key, types in want.items():
            for t in types:
                self.assertIn(t, self.by_type, t)
                self.assertEqual(self.by_type[t]["nation_id"], key, t)
        ex = {e["type"]: e["why"] for e in self.R["excluded"]}
        self.assertIn("not this people's unit", ex.get("me_clan_axemen", ""))

    def test_guns_join_their_people(self):
        G = json.load(open(self.pr.GUNS, encoding="utf-8"))
        for key, types in G.items():
            if key not in {p["key"] for p in self.pr.PEOPLES}:
                continue
            for t in types:
                if t in self.by_type:
                    self.assertEqual(self.by_type[t]["nation_id"], key, t)
        self.assertEqual(self.by_type["gun_anduin_arq"]["nation_id"], "anduin")

    def test_gun_manifest_wins(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({"dale": ["Lumbermen"]}, f)
        try:
            R = self.pr.roster(guns_path=f.name)
            u = next(u for u in R["units"] if u["type"] == "Lumbermen")
            self.assertEqual(u["nation_id"], "dale")
        finally:
            os.remove(f.name)

    def test_exclusions(self):
        import re as _re
        edu = open(os.path.join(ST, "..", "data", "export_descr_unit.txt"), encoding="latin-1").read()
        for u in self.R["units"]:
            b = _re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % _re.escape(u["type"]), edu).group(0)
            attrs = (_re.search(r"(?m)^attributes\s+([^;\r\n]*)", b) or [0, ""])[1]
            self.assertNotIn("general_unit", attrs, u["type"])
            self.assertFalse(u["type"].lower().endswith(" bg"), u["type"])
            self.assertNotEqual(u["cat"], "ship", u["type"])
            if u["cat"] == "siege":
                self.assertEqual(u["me_role"], "gun", u["type"])
        ex = {e["type"] for e in self.R["excluded"]}
        # (Kingsguard BG and Elf Archer1 are deleted; me_woodland_realm_axemen became a levy, bg_swaps.py 2026-12-08)
        for t in ("Durins Guard", "Zenith Guard", "High Paladins", "me_frekkalingir_stalwarts"):
            self.assertIn(t, ex)

    def test_tiers_from_stats(self):
        """no militia floor (user 2026-11-25); artillery is always prof (rev. 2 A8)"""
        for u in self.R["units"]:
            self.assertNotIn("floor", u)
            if u["role"] == "artillery":
                self.assertEqual(u["tier"], "prof", u["type"])
            else:
                self.assertEqual(u["tier"], self.pr.stat_tier(u), u["type"])

    def test_cw_roles_have_templates(self):
        import protectorate_build as pb
        T = pb._templates(open(os.path.join(ST, "..", "data", "export_descr_unit.txt"), encoding="latin-1").read())[0]
        for u in self.R["units"]:
            self.assertTrue(u["role"] == "artillery" or (u["role"], u["tier"]) in T, (u["type"], u["role"], u["tier"]))

    def test_every_people_recruits_its_roster(self):
        """was a fixed count per people, stale after every unit batch; what matters is that the live recruit lines exist"""
        with open(os.path.join(ST, "..", "data", "export_descr_buildings.txt"), encoding="latin-1") as f:
            live = {(m[1], m[2]) for m in re.finditer(r'(?m)^\s*recruit_pool\s+"([^"]+)"[^\r\n]*(?<!not )hidden_resource prot_(\w+)', f.read())}
        missing = {u["type"] for u in self.R["units"] if (u["type"], u["nation_id"]) not in live}
        self.assertEqual(missing, set())
        self.assertEqual({p["key"] for p in self.pr.PEOPLES} - {u["nation_id"] for u in self.R["units"]}, set())


if __name__ == "__main__":
    unittest.main()
