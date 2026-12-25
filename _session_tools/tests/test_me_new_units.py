"""ME plan 1, Tasks 1.6 / 2.2 / 2.3: new DaC units (me_build/build_new_units.plan(kind))."""
import os, re, sys, json, glob, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
SD = os.path.join(HERE, "..", "..", "data")


def get(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def lst(b, k):
    return [x.strip() for x in get(b, k).split(",") if x.strip()]


@need("DAC")
class TestNewUnitsExisting(unittest.TestCase):
    KIND = "existing"

    @classmethod
    def setUpClass(cls):
        import build_new_units as bn, me_stats as ms
        cls.bn, cls.ms = bn, ms
        cls.X = bn.plan(cls.KIND)
        cls.P = json.load(open(os.path.join(HERE, "..", "me_build", "roster_plan.json"), encoding="utf-8"))

    def test_count(self):
        facs = self.bn.factions_for(self.KIND, self.P)
        excluded = set(json.load(open(os.path.join(HERE, "..", "me_build", "excluded_skeletons.json"))))
        want = sum(1 for f in facs for e in self.P["factions"][f]["new"] if e["dac_type"] not in excluded)
        self.assertEqual(len(self.X["units"]), want)

    def test_every_new_unit_has_recruit_line_and_card(self):
        for u in self.X["units"]:
            self.assertTrue(u["recruit_lines"], u["type"])
            for line in u["recruit_lines"]:
                self.assertIn(f'"{u["type"]}"', line)
                self.assertRegex(line, r"factions\s*\{\s*" + re.escape(u["faction"]) + r",\s*\}")
            self.assertTrue(any(d.endswith(f"#{u['dictionary']}.tga") for d in u["cards"]), u["type"])

    def test_owner_only(self):
        for u in self.X["units"]:
            own = lst(u["block"], "ownership")
            self.assertEqual(set(own) - {"slave"}, {u["faction"]}, u["type"])
            self.assertNotRegex(u["block"], r"(?m)^era\s", u["type"])

    def test_stats_from_me_stats(self):
        for u in self.X["units"]:
            s = u["stats"]
            pri, arm, men = lst(u["block"], "stat_pri"), lst(u["block"], "stat_pri_armour"), lst(u["block"], "stat_mental")
            self.assertEqual((int(pri[0]), int(pri[1])), (s["atk"], s["chg"]), u["type"])
            self.assertEqual((int(arm[0]), int(arm[1])), (s["arm"], s["dfn"]), u["type"])
            self.assertEqual(int(men[0]), s["mor"], u["type"])
            self.assertEqual(int(lst(u["block"], "stat_cost")[1]), s["cost"], u["type"])
            if int(lst(u["block"], "stat_health")[0]) < 4:      # big creatures keep DaC's head count (review fix)
                self.assertEqual(int(lst(u["block"], "soldier")[1]), s["men"], u["type"])

    def test_skeleton_and_looks(self):
        """soldier = DaC's skeleton-model (imported as me_), armour_ug_models = the looks, one per armour level."""
        import dac_import as di
        from ep_common import slug
        for u in self.X["units"]:
            d = di.dac_unit(u["dac_type"])
            self.assertEqual(lst(u["block"], "soldier")[0], "me_" + slug(lst(d["block"], "soldier")[0]))
            self.assertEqual(len(lst(u["block"], "armour_ug_models")), len(lst(u["block"], "armour_ug_levels")) or 1)
            self.assertTrue(all(m.startswith("me_") for m in lst(u["block"], "armour_ug_models")))

    def test_projectiles_and_mounts_exist(self):
        proj = set()
        for f in glob.glob(os.path.join(SD, "descr_projectile*.txt")):
            proj |= {m.lower() for m in re.findall(r"(?m)^projectile\s+(\S+)", open(f, encoding="latin-1").read())}
        mounts = {m.strip().lower() for m in re.findall(r"(?m)^type\s+([^\r\n;]+)", open(os.path.join(SD, "descr_mount.txt"), encoding="latin-1").read())}
        for u in self.X["units"]:
            for k in ("stat_pri", "stat_sec", "stat_ter"):
                v = lst(u["block"], k)
                if len(v) > 2 and v[2].lower() != "no":
                    self.assertIn(v[2].lower(), proj, (u["type"], k))
            if get(u["block"], "mount"):
                self.assertIn(get(u["block"], "mount").lower(), mounts, u["type"])

    def test_armour_levels_valid(self):
        """At most 4 distinct armour levels (the engine rejects 'Too many armour upgrade levels'), models to match."""
        for u in self.X["units"]:
            lv = lst(u["block"], "armour_ug_levels")
            if lv:
                self.assertLessEqual(len(lv), 4, u["type"])
                self.assertEqual(len(lv), len(set(lv)), u["type"])
                self.assertEqual(len(lst(u["block"], "armour_ug_models")), len(lv), u["type"])

    def test_missile_range_within_projectile(self):
        """'missile range of 220 is impossible with projectile elite_arrow (max range 215)': ranges are clamped to the
        longest range an existing SS6.3 unit uses with that projectile."""
        cap = self.bn.projectile_range_caps()
        self.assertEqual(cap["elite_arrow"], max(cap["elite_arrow"], 1))
        for u in self.X["units"]:
            for k in ("stat_pri", "stat_sec"):
                v = lst(u["block"], k)
                if len(v) > 3 and v[2].lower() in cap:
                    self.assertLessEqual(int(v[3]), cap[v[2].lower()], (u["type"], k))

    def test_live_matches_plan(self):
        """Applied units in the live EDU are exactly the planned blocks (none applied yet = nothing to compare)."""
        live = {}
        for b in re.split(r"(?=^type\s)", open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1", newline="").read(), flags=re.M):
            m = re.match(r"type\s+(\S+)", b)
            if m and m.group(1).startswith("me_"):
                live[m.group(1)] = b.replace("\r\n", "\n").rstrip("\n")
        for u in self.X["units"]:
            if u["type"] in live:                        # general_unit is added later (general_units.py, ondonti_swap.py)
                added = re.sub(r"(?m)^(attributes[^\n]*?), general_unit$", r"\1", live[u["type"]])
                added = re.sub(r"(?m)^(ownership[^\n;]*?), commonwealth\b", r"\1", added)   # 4b protectorates
                self.assertEqual(added, u["block"].rstrip("\n"), u["type"])

    def test_names_renamed(self):
        for u in self.X["units"]:
            self.assertNotRegex(u["name"], r"D[uú]nedain")
            self.assertTrue(u["type"].startswith("me_"))


@need("DAC")
class TestNewUnitsNewFactions(TestNewUnitsExisting):
    """Task 2.2: the 8 new factions' full rosters (same rules, plus counts, strength targets and every tier recruitable)."""
    KIND = "new"
    COUNTS = {"lindon": 18, "noldor": 31, "scros": 18, "duergar": 14, "dunland": 38, "variags": 22, "anduin": 20, "rhudaur": 19}

    def test_counts(self):
        excluded = set(json.load(open(os.path.join(HERE, "..", "me_build", "excluded_skeletons.json"))))
        for fac, n in self.COUNTS.items():
            want = n - sum(1 for e in self.P["factions"][fac]["new"] if e["dac_type"] in excluded)
            from ep_common import slug
            home = {"me_" + slug(e["dac_type"]): f for f in self.COUNTS for e in self.P["factions"][f]["new"]}
            want += sum(1 for t, f in self.bn.MOVES.items() if f == fac) - sum(1 for t in self.bn.MOVES if home.get(t) == fac)
            self.assertEqual(sum(1 for u in self.X["units"] if u["faction"] == fac), want, fac)

    def test_strength_targets(self):
        by = lambda f: [u for u in self.X["units"] if u["faction"] == f]
        for f in ("lindon", "noldor"):
            for u in by(f):
                base = self.ms.target_stats(None, self.bn.role_of(u), self.bn.tier_of_unit(u), "elves")
                self.assertEqual(u["stats"]["men"], round(base["men"] * 1.25), u["type"])
        dw_elite = [self.ms.target_stats(f, "melee", "elite", None, fallback=False) for f in self.ms.GROUPS["dwarves"]]
        best = max(self.ms.score(m) for m in dw_elite if m)
        duergar_elite = [u for u in by("duergar") if self.bn.tier_of_unit(u) == "elite" and self.bn.role_of(u) == "melee"]
        for u in duergar_elite:
            self.assertGreater(self.ms.score(u["stats"]), best, u["type"])

    def test_no_unknown_mounted_engine(self):
        """'Unrecognised mounted engine type troll_elephant_serpentine': SS6.3 only has the base game's mounted engines,
        so Crag Siege Trolls (a siege engine on a troll) is excluded like DaC's other siege engines - and gone from the EDU."""
        self.assertNotIn("me_crag_siege_trolls", [u["type"] for u in self.X["units"]])
        live = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
        self.assertNotIn("troll_elephant_serpentine", live)
        self.assertNotRegex(live, r"(?m)^type\s+me_crag_siege_trolls\s*$")

    def test_recruitable_every_tier(self):
        for fac in self.COUNTS:
            tiers = {self.bn.tier_of_unit(u) for u in self.X["units"] if u["faction"] == fac}
            # Duergar's only militia were the Teraig orcs, moved to Scros by the user (look-check 2026-11-24)
            self.assertEqual(tiers, {"prof", "elite"} if fac == "duergar" else {"militia", "prof", "elite"}, fac)
            for u in self.X["units"]:
                if u["faction"] == fac:
                    self.assertTrue(u["recruit_lines"], u["type"])


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
