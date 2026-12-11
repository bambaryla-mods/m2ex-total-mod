"""Tasks 5 and 8 (docs/superpowers/plans/2026-12-07-tier-rebalance.md): snapshot, scopes, stats rollout, upgrade costs."""
import os, shutil, statistics, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tier_rebalance import apply as A, edu as E, rules as R, stats as S, table as T


def unit(name, atk=10):
    u = {"type": name, "men": 60, "hp": 1, "pri": {"atk": atk, "chg": 2}, "sec": {"atk": 0, "chg": 0},
         "arm": 5, "dfn": 5, "shd": 0, "mor": 10, "lock_morale": False, "cost": 300, "upkeep": 100, "custom": 300}
    return u


class TestSnapshot(unittest.TestCase):
    def test_snapshot_is_append_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "o.json")
            A.snapshot([unit("X", atk=20)], p)
            b = A.snapshot([unit("X", atk=5), unit("Y", atk=9)], p)   # X changed in the file, Y is new
            self.assertEqual((b["X"]["pri_atk"], b["Y"]["pri_atk"]), (20, 9))
            self.assertEqual(A.snapshot([], p), b)                     # and it is on disk


class TestAnchor(unittest.TestCase):
    def setUp(self):
        from cw_tiers import TIERS
        self.cal = S.load_cal()
        by = {}
        for t, (school, role, _t) in TIERS.items():
            if role == "sword":
                by.setdefault(school, []).append(t)
        (sa, a), (sb, b) = [(s, ts) for s, ts in sorted(by.items()) if len(ts) >= 2][:2]
        self.a1, self.a2, self.b1 = a[0], a[1], b[0]
        base = dict(men=60, hp=1, pri_chg=4, sec_atk=0, sec_chg=0, arm=10, dfn=10, shd=0, mor=20, cost=1, upkeep=1,
                    custom=1, lock_morale=False)
        self.orig = {self.a1: dict(base, pri_atk=20), self.a2: dict(base, pri_atk=30), self.b1: dict(base, pri_atk=40)}
        self.row = lambda tier: dict(skip="", monster=False, home="commonwealth", tier=tier, tier_src="pick", role="sword")
        self.spear = next(t for t, (_s, role, _t) in TIERS.items() if role == "spear")

    def test_schools_weigh_equally(self):
        rows = {self.a1: self.row("prof"), self.a2: self.row("prof"), self.b1: self.row("prof")}
        self.assertAlmostEqual(A.anchor(self.orig, rows, self.cal)["sword"]["m_atk"], 32.5)   # (25 + 40) / 2, not 30

    def test_role_without_professionals_borrows_other_tiers(self):
        b = A.anchor(self.orig, {self.b1: self.row("elite")}, self.cal)["sword"]
        self.assertAlmostEqual(b["m_atk"], 40 - self.cal["step"]["atk"])            # an elite read one tier down
        self.assertAlmostEqual(b["arm"] + b["dfn"] + b.get("shd", 0), 20 - self.cal["step"]["def"])

    def test_only_picked_commonwealth_units_count(self):
        rows = {self.a1: self.row("prof"), self.b1: dict(self.row("prof"), tier_src="derived"),
                self.a2: dict(self.row("prof"), home="eneidain")}
        self.assertAlmostEqual(A.anchor(self.orig, rows, self.cal)["sword"]["m_atk"], 20)

    def test_thrown_weapon_stays_out_of_the_melee_mean(self):
        orig = dict(self.orig, **{self.a2: dict(self.orig[self.a2], pri_atk=10, sec_atk=30, sec_chg=6)})   # pilum, sword
        rows = {self.a1: self.row("prof"), self.a2: dict(self.row("prof"), pri_ranged=True)}
        a = A.anchor(orig, rows, self.cal)["sword"]
        self.assertAlmostEqual(a["m_atk"], 25)                                    # (20 + 30) / 2
        self.assertAlmostEqual(a["m_chg"], 5)                                     # (4 + 6) / 2
        self.assertAlmostEqual(a["r_atk"], 10)
        self.assertNotIn("s_atk", a)

    def test_melee_roles_without_a_thrower_share_the_thrown_value(self):
        orig = dict(self.orig, **{self.a2: dict(self.orig[self.a2], pri_atk=10, sec_atk=30),
                                  self.spear: dict(self.orig[self.a1], pri_atk=18)})
        rows = {self.a2: dict(self.row("prof"), pri_ranged=True), self.spear: dict(self.row("prof"), role="spear")}
        a = A.anchor(orig, rows, self.cal)
        self.assertAlmostEqual(a["spear"]["r_atk"], 10)
        self.assertAlmostEqual(a["spear"]["m_atk"], 18)

    def test_shield_mean_counts_only_units_that_carry_one(self):
        orig = dict(self.orig, **{self.a2: dict(self.orig[self.a2], shd=20)})
        a = A.anchor(orig, {self.a1: self.row("prof"), self.a2: self.row("prof")}, self.cal)["sword"]
        self.assertAlmostEqual(a["shd"], 20)                                      # not (0 + 20) / 2
        self.assertAlmostEqual(a["arm"], 10)

    def test_second_weapon_mean_counts_only_units_that_have_one(self):
        orig = dict(self.orig, **{self.a2: dict(self.orig[self.a2], sec_atk=30, sec_chg=6)})
        rows = {self.a1: self.row("prof"), self.a2: self.row("prof")}
        a = A.anchor(orig, rows, self.cal)["sword"]
        self.assertAlmostEqual(a["s_atk"], 30)                                    # not (0 + 30) / 2
        self.assertAlmostEqual(a["m_atk"], 25)


class TestStatsScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = T.build_live()
        cls.us = A.preview("stats")                                    # type -> owned values after the change

    def test_stats_apply_is_idempotent_on_a_copy(self):
        with tempfile.TemporaryDirectory() as d:
            edu_copy = shutil.copy(E.EDU_PATH, d)
            orig = os.path.join(d, "o.json")
            first = A.run("stats", edu_path=edu_copy, orig_path=orig, apply=True)
            second = A.run("stats", edu_path=edu_copy, orig_path=orig, apply=True)
            self.assertEqual(first, second)                            # run() returns the bytes written
            self.assertNotEqual(first, E.read())

    def test_new_unit_after_the_snapshot_is_rebalanced_too(self):
        with tempfile.TemporaryDirectory() as d:
            edu_copy = shutil.copy(E.EDU_PATH, d)
            orig = os.path.join(d, "o.json")
            import json
            snap = A.snapshot(E.units(E.read()), orig)
            late = next(t for t, r in self.rows.items() if not r["skip"] and not r["monster"] and r["home"] == "rohan")
            del snap[late]                                             # as if another tool added it afterwards
            with open(orig, "w", encoding="utf-8") as f:
                json.dump(snap, f)
            out = {u["type"]: E.owned(u) for u in E.units(A.run("stats", edu_path=edu_copy, orig_path=orig, apply=True))}
            self.assertEqual(out[late]["cost"], R.price(self.rows[late]["level"]))
            self.assertIn(late, A.snapshot([], orig))

    def test_ladder_holds_after_stats(self):
        us, rows = self.us, self.rows
        def power(t):
            return S.canon(us[t], rows[t]["pri_ranged"])["m_atk"] + us[t]["arm"] + us[t]["dfn"] + us[t]["shd"]
        def med(home, tier):
            xs = [power(t) for t, r in rows.items() if not r["skip"] and not r["monster"] and r["home"] == home
                  and r["tier"] == tier and r["role"] == "sword"]
            return statistics.median(xs) if xs else None
        cw = [med("commonwealth", t) for t in ("militia", "prof", "elite", "royal")]
        self.assertEqual(cw, sorted(cw))
        self.assertGreater(cw[0], med("rohan", "prof"))                # CW militia above Northmen professionals
        self.assertGreater(med("gondor", "prof"), med("rohan", "prof"))

    def test_men_follow_size_classes(self):
        us, rows = self.us, self.rows
        t = next(t for t, r in rows.items() if not r["skip"] and r["home"] == "tanarukk" and r["tier"] == "prof"
                 and not r["cavalry"] and not r["monster"])
        self.assertEqual(us[t]["men"], 90)

    def test_skipped_units_do_not_appear(self):
        ch = A.changes("stats")
        self.assertNotIn("Mordor Orcs Super", ch)
        self.assertNotIn("Arnor Bodyguard", ch)
        self.assertNotIn("Minotaurs", ch)                              # a monster keeps everything

    def test_calib_scope_is_the_schools_tanarukk_and_rohan(self):
        ch = A.changes("calib")
        homes = {self.rows[t]["home"] for t in ch}
        self.assertEqual(homes, {"commonwealth", "tanarukk", "rohan"})
        self.assertIn("Dismounted Polish Nobles", ch)
        self.assertFalse(any(t.startswith("ord_") for t in ch))

    def test_a_javelin_professional_keeps_its_sword_at_the_anchor(self):
        t = next(t for t, r in self.rows.items() if r["name"] == "Hastati Maniple")
        before = A.snapshot(E.units(E.read()))[t]
        self.assertLess(abs(self.us[t]["sec_atk"] - before["sec_atk"]), 8)        # was 26 -> 10 when lines were mixed up
        self.assertLess(self.us[t]["pri_atk"], self.us[t]["sec_atk"])             # pilum below the sword, as before

    def test_a_shieldless_professional_keeps_about_its_armour(self):
        t = next(t for t, r in self.rows.items() if r["name"] == "Army Longswords")
        before = A.snapshot(E.units(E.read()))[t]
        self.assertEqual(self.us[t]["shd"], 0)
        self.assertLess(abs(self.us[t]["arm"] - before["arm"]), 6)                # 24 -> 34 when it took a shield's share


class TestScriptTables(unittest.TestCase):
    def test_upgrade_costs_patch(self):
        src = '  cost = {\n    "A" : 200\n    "B" : 300\n  }\n  tier = {\n    "A" : "militia"\n  }\n'
        out = A.upgrade_costs(src, {"A": 1000})
        self.assertIn('"A" : 1000', out)
        self.assertIn('"B" : 300', out)
        self.assertIn('"A" : "militia"', out)
        self.assertEqual(A.upgrade_costs(out, {"A": 1000}), out)

    def test_upgrade_costs_touch_only_the_cost_table(self):
        src = '  next = {\n    "A" : "B"\n  }\n  cost = {\n    "A" : 200\n  }\n  minXp = {\n    "A" : 4\n  }\n'
        self.assertEqual(A.upgrade_costs(src, {"A": 7}), src.replace('"A" : 200', '"A" : 7'))

    def test_chains_out_of_order(self):
        src = '  next = {\n    "A" : "B"\n    "B" : "C"\n    "C" : "D"\n    "X" : "A"\n  }\n  cost = {\n    "A" : 200\n  }\n'
        rows = {"A": dict(skip="", tier="militia"), "B": dict(skip="", tier="prof"), "C": dict(skip="", tier="prof"),
                "D": dict(skip="marked"), "X": dict(skip="", tier="royal")}
        self.assertEqual(A.chains_out_of_order(src, rows), [("B", "C"), ("X", "A")])

    def test_boon_costs_patch(self):
        src = ('    ["Polish Nobles"] = { cats = ["cavalry"], excl = true, cost = 1200 },\n'
               '    ["Other"] = { cats = [], excl = false, cost = 5 },\n  }\n  lines = [\n'
               '    { chain = "barracks", level = 0, name = "town_watch", units = [["Polish Nobles", 0.25, 3.0]] },\n')
        self.assertEqual(A.boon_costs(src, {"Polish Nobles": 1000}), src.replace("cost = 1200", "cost = 1000"))

    def test_every_live_price_matches_its_level(self):
        us, rows = A.preview("stats"), T.build_live()
        bad = [t for t, r in rows.items() if not r["skip"] and not r["monster"] and us[t]["cost"] != R.price(r["level"])]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
