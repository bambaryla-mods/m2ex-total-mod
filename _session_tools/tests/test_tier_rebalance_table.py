"""Task 4 (docs/superpowers/plans/2026-12-07-tier-rebalance.md): who goes where (live data)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tier_rebalance import table as T, stats as S


class TestTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = T.build_live()          # reads the live EDU, EDB, viewer picks and marks

    def row(self, t):
        return self.rows[t]

    def test_orders(self):
        self.assertEqual((self.row("ord_templar_spear")["tier"], self.row("ord_templar_knights")["tier"]), ("prof", "elite"))
        self.assertEqual({self.row(f"ord_{o}_bow")["tier"] for o in ("dawnguard", "hunters", "oathkeepers")}, {"royal"})
        self.assertEqual((self.row("ord_templar_spear")["rung"], self.row("ord_templar_spear")["size"]), (0, 1.0))

    def test_factions(self):
        r = self.row("Gondor Infantry")
        self.assertEqual((r["home"], r["rung"], r["size"]), ("gondor", -0.5, 0.85))
        self.assertEqual(self.row("Gondor Infantry")["tier_src"], "pick")

    def test_nations(self):
        fr = next(r for t, r in self.rows.items() if t.startswith("French ") and not r["skip"])
        bo = next(r for t, r in self.rows.items() if t.startswith("Bohemian ") and not r["skip"])
        self.assertEqual((fr["home"], fr["rung"], fr["size"]), ("europa", -1, 0.85))
        self.assertEqual((bo["home"], bo["rung"], bo["size"]), ("commonwealth", 0, 1.0))

    def test_refugees_and_mercs(self):
        self.assertEqual(self.row("ene_ref_swordsmen")["home"], "eneidain")
        self.assertEqual(self.row("sud_elf_archers")["home"], "sudmerigo")
        self.assertEqual(self.row("Elven Rifle Company")["home"], "elves")
        self.assertEqual(self.row("Thunderers")["home"], "dwarves")
        self.assertEqual(self.row("Romanus Equites")["home"], "commonwealth")
        self.assertEqual(self.row("European Men-at-Arms")["home"], "europa")

    def test_the_new_realms(self):
        for t, tier in (("tw_sejm_levy_infantry", "militia"), ("tw_yrch_stompers", "prof"), ("num_rep_halberdiers", "elite")):
            self.assertEqual((self.row(t)["tier"], self.row(t)["home"]), (tier, "numeriil"), t)

    def test_skips(self):
        # the viewer's marks are emptied whenever a comment batch applies them (batch 5, 2026-12-08), so one live
        # unit is marked here on top of whatever is marked today
        real = T.load_marks
        self.assertEqual(self.row("Gondor Infantry")["skip"], "")
        T.load_marks = lambda: set(real()) | {"Gondor Infantry"}
        try:
            rows = T.build_live()
        finally:
            T.load_marks = real
        self.assertEqual(rows["Gondor Infantry"]["skip"], "marked")
        self.assertTrue(all(self.rows[m]["skip"] == "marked" for m in real() if m in self.rows))
        self.assertEqual(self.row("Mordor Orcs Super")["skip"], "never")
        self.assertEqual(self.row("Arnor Bodyguard")["skip"], "general")
        # no recruit line by design: these only rise on the battlefield (risen_kin.nut, 2026-12-13)
        self.assertEqual({t for t, r in self.rows.items() if r["skip"] == "no_tier"},
                         {"orc_skeletons", "skel_archers", "risen_elf_swords", "risen_elf_riders"})

    def test_levels(self):
        self.assertTrue(all(-1.5 <= r["level"] <= 4.5 for r in self.rows.values() if not r["skip"]))
        self.assertTrue(all(r["role"] in S.ROLES for r in self.rows.values() if not r["skip"]))

    def test_review_never_lists_marked_units(self):
        text = T.review_text(self.rows)
        self.assertNotIn("Half-trolls", text)       # Ondonti Half-trolls is marked for deletion

    def test_hit_point_drop_and_monsters(self):
        tan = [r for r in self.rows.values() if not r["skip"] and r["home"] == "tanarukk"]
        self.assertTrue(tan and all(r["hp_drop"] for r in tan))
        self.assertTrue(self.row("Minotaurs")["monster"])
        self.assertFalse(self.row("Gondor Infantry")["monster"])

    def test_volunteers_and_cavalry(self):
        self.assertEqual((self.row("Outlaw Infantry")["tier"], self.row("Outlaw Infantry")["level"]), ("volunteer", 0.5))
        self.assertTrue(self.row("Polish Nobles")["cavalry"])
        self.assertEqual(self.row("Polish Nobles")["role"], "cav")

    def test_ranged_primary_is_marked(self):
        by_name = lambda n: next(r for r in self.rows.values() if not r["skip"] and r["name"] == n)
        self.assertTrue(by_name("Hastati Maniple")["pri_ranged"])           # sword role, but a pilum comes first
        self.assertTrue(by_name("Noble Archers")["pri_ranged"])
        self.assertFalse(self.row("Gondor Infantry")["pri_ranged"])
        self.assertFalse(self.row("Polish Nobles")["pri_ranged"])           # lance, then sword

    def test_review_lists_upgrade_chains_out_of_order(self):
        self.assertNotIn("Upgrade chains", T.review_text(self.rows))
        text = T.review_text(self.rows, [("Gondor Infantry", "Polish Nobles")])
        self.assertIn("## Upgrade chains out of tier order", text)
        self.assertIn("| %s | %s | %s | %s |" % (self.row("Gondor Infantry")["name"],
                                                T.TIER_LABEL[self.row("Gondor Infantry")["tier"]],
                                                self.row("Polish Nobles")["name"],
                                                T.TIER_LABEL[self.row("Polish Nobles")["tier"]]), text)

    def test_rebel_only_units_follow_the_people_in_their_name(self):
        def home(name):
            return next(r for r in self.rows.values() if not r["skip"] and r["name"] == name
                        and "rebel-only unit" in r["call"])["home"]
        self.assertEqual(home("Vault Wardens"), "dwarves")           # several of the old examples were deleted or
        self.assertEqual(home("Dwarven Miners"), "dwarves")          # handed back on 2026-12-08 (rulings6.py)
        self.assertEqual(home("Dunland Spearmen"), "northmen")

    def test_regional_swaps_keep_the_tier_of_their_keep_line(self):
        """the viewer derives these from the stale tier table of unit_upgrade_data.nut (found 2026-12-07)"""
        want = {"Aragonese Light Swords": "elite", "Aragonese Archers": "elite", "Khwarazmian Medium Swords": "elite",
                "Norse Heavy Archers": "militia", "Danish Heavy Lancers": "prof", "French Heavy Crossbows": "prof",
                "Aragonese Light Crossbows": "prof", "Aragonese Light Horse": "prof",
                "Khwarazmian Light Halberds": "prof", "me_fylani_war_wagons": "prof"}
        self.assertEqual({t: self.row(t)["tier"] for t in want}, want)
        # (the war wagons' tier in unit_upgrade_data.nut was put right on 2026-12-18, so they need no Keep line any more)
        self.assertEqual({self.row(t)["tier_src"] for t in want if t != "me_fylani_war_wagons"}, {"keep"})
        self.assertEqual(self.row("Merchants")["tier"], "prof")             # Eriador's own lines had it professional


def unit(t, **kw):
    u = {"type": t, "dictionary": t, "category": "infantry", "cls": "light", "own": ["commonwealth", "slave"],
         "attributes": [], "mount": "", "men": 60, "hp": 1, "pri": {"missile": "no", "wtype": "melee", "tech": "melee_blade"}}
    return dict(u, **kw)


class TestTierSources(unittest.TestCase):
    def build(self, meta_tier="militia", picks=None, keep=None):
        meta = {"u": {"tier": meta_tier, "regions": ["aragon"], "groups": []}}
        return T.build([unit("U")], meta, picks or {}, set(), {}, {"U": "Unit U"}, keep or {})

    def test_keep_store_beats_the_viewers_derived_tier(self):
        r = self.build(keep={"U": "elite"})["U"]
        self.assertEqual((r["tier"], r["tier_src"]), ("elite", "keep"))
        self.assertIn("tier from the Keep store", r["call"])

    def test_keep_store_that_agrees_is_not_a_call(self):
        r = self.build(keep={"U": "militia"})["U"]
        self.assertEqual((r["tier"], r["tier_src"]), ("militia", "derived"))
        self.assertNotIn("tier from the Keep store", r["call"])

    def test_pick_beats_the_keep_store(self):
        r = self.build(picks={"u": "royal"}, keep={"U": "elite"})["U"]
        self.assertEqual((r["tier"], r["tier_src"]), ("royal", "pick"))

    def test_review_lists_keep_store_tiers(self):
        self.assertNotIn("Keep line", T.review_text(self.build()))
        text = T.review_text(self.build(keep={"U": "elite"}))
        self.assertIn("## Tier from the Keep line, not the viewer", text)
        self.assertIn("| Unit U | Elite |", text)

    def role(self, missile, cls="skirmish", category="infantry"):
        u = unit("U", cls=cls, category=category, pri={"missile": missile, "wtype": "missile", "tech": "missile_mechanical"})
        return T.build([u], {"u": {"tier": "prof", "regions": [], "groups": []}}, {}, set(), {}, {"U": "Unit U"})["U"]["role"]

    def test_a_skirmish_class_shooter_gets_a_missile_role(self):
        """found 2026-12-07: Pavise Crossbowmen (class skirmish) were swords and would have got a sword's melee"""
        self.assertEqual(self.role("quality_heavy_crossbow_bolt"), "xbow")
        self.assertEqual(self.role("peasant_arrow"), "bow")
        self.assertEqual(self.role("stone"), "bow")
        self.assertEqual(self.role("quality_arquebus_bullet"), "gun")
        self.assertEqual(self.role("elite_elven_arrow", cls="heavy", category="cavalry"), "cav_missile")
        self.assertEqual(self.role("cav_light_crossbow_bolt", category="cavalry"), "cav_missile")

    def test_thrown_weapons_and_pistols_stay_melee(self):
        for missile in ("javelin", "quality_thrown_axe", "nahptha_bomb", "quality_pistol_bullet"):
            self.assertEqual(self.role(missile), "sword", missile)
        self.assertEqual(self.role("quality_cav_javelin", category="cavalry"), "cav")
        self.assertEqual(self.role("quality_pistol_bullet", category="cavalry"), "cav")
        self.assertEqual(self.role("quality_pistol_bullet", cls="missile"), "gun")          # a pistol unit proper

    def test_live_skirmish_class_shooters(self):
        rows = T.build_live()
        self.assertEqual({t: rows[t]["role"] for t in ("European Pavise Crossbowmen", "Erebor Axethrowers", "me_carinquar_riders",
                                                       "European Late Arquebusiers")},
                         {"European Pavise Crossbowmen": "xbow", "Erebor Axethrowers": "bow", "me_carinquar_riders": "cav_missile",
                          "European Late Arquebusiers": "gun"})
        self.assertEqual(rows["dismounted Reiksguard"]["role"], "sword")                   # the school table still rules

    def test_load_keep_tiers_takes_the_commonest_tier(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "k.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump([{"unit": "U", "tier": "elite"}, {"unit": "U", "tier": "elite"}, {"unit": "U", "tier": "prof"},
                           {"unit": "V"}, {"unit": "W", "tier": "militia"}], f)
            self.assertEqual(T.load_keep_tiers(p), {"U": "elite", "W": "militia"})
            self.assertEqual(T.load_keep_tiers(os.path.join(d, "missing.json")), {})


if __name__ == "__main__":
    unittest.main()
