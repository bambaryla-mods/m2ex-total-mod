"""stat_generator: fighting numbers on the vanilla scale from a unit's tags (2026-12-08, dry run)."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from stat_generator import tables as TB, model as M

TABLES = TB.load()


def tags(**kw):
    t = dict(armour="none", helmet="cap", social="citizen", kind="militia", level="recruit", homeland="rural",
             species="europeans", nation="Europa")
    t.update(kw)
    return t


def facts(**kw):
    f = dict(pri="spear", pri_missile="", sec="", sec_missile="", shield="large", mount="none", cavalry=False,
             levels=[0])
    f.update(kw)
    return f


def gen(t=None, f=None):
    return M.generate(f or facts(), t or tags(), TABLES)


def defence(s):
    return s["arm"] + s["dfn"] + s["shd"]


class TestAnchors(unittest.TestCase):
    """the three plain men land on vanilla Town Militia, Armored Sergeants, Dismounted Chivalric Knights"""

    def test_plain_militia_is_town_militia(self):
        s = gen(tags(homeland="grasslands"))       # grasslands does not fit a spear
        self.assertEqual((s["pri_atk"], s["pri_chg"], s["arm"], s["dfn"], s["shd"], s["mor"]), (5, 2, 0, 1, 6, 3))
        self.assertEqual(defence(s), 7)

    def test_plain_professional_is_armored_sergeants(self):
        s = gen(tags(armour="chainmail", helmet="full", social="soldier", kind="professional", level="professional",
                     homeland="grasslands"))
        self.assertEqual((s["pri_atk"], s["pri_chg"], s["arm"], s["dfn"], s["shd"], s["mor"]), (7, 3, 5, 3, 6, 5))

    def test_plain_noble_is_dismounted_chivalric_knights(self):
        s = gen(tags(armour="halfplate", helmet="full", social="noble", kind="professional", level="veteran",
                     homeland="riverside"), facts(pri="sword"))
        self.assertEqual((s["pri_atk"], s["pri_chg"], s["arm"], s["dfn"], s["shd"], s["mor"]), (13, 3, 8, 8, 6, 9))


class TestRules(unittest.TestCase):
    def test_homeland_counts_only_with_fitting_gear(self):
        self.assertEqual(gen(tags(homeland="rural"))["pri_atk"], 6)          # rural fits spears
        self.assertEqual(gen(tags(homeland="grasslands"))["pri_atk"], 5)     # grasslands does not

    def test_light_and_heavy_armour_fit_homelands(self):
        self.assertEqual(gen(tags(homeland="hills"), facts(pri="sword"))["pri_atk"], 6)            # none = light
        self.assertEqual(gen(tags(homeland="hills", armour="plate"), facts(pri="sword"))["pri_atk"], 5)
        self.assertEqual(gen(tags(homeland="mountains", armour="plate"), facts(pri="sword"))["pri_atk"], 6)

    def test_species_and_nation_add_up(self):
        base = gen()["pri_atk"]
        orc, nat = TABLES["species"]["orcs"]["attack"], TABLES["nation"]
        self.assertEqual(gen(tags(species="orcs", nation="Rath"))["pri_atk"], base + orc + nat["Rath"]["attack"])
        self.assertEqual(gen(tags(species="orcs", nation="Snaga"))["pri_atk"], base + orc + nat["Snaga"]["attack"])

    def test_unknown_nation_is_zero_but_unknown_tag_value_fails(self):
        self.assertEqual(gen(tags(nation="Nowhere"))["pri_atk"], gen()["pri_atk"])
        with self.assertRaises(KeyError):
            gen(tags(social="wizard"))

    def test_missile_slot(self):
        s = gen(tags(kind="professional", level="veteran"),
                facts(pri="", pri_missile="bow", sec="sword", shield="none"))
        self.assertEqual(s["pri_atk"], 5 + 1 + 2)        # bow + kind + level missile columns
        self.assertEqual(s["pri_chg"], 1)
        self.assertEqual(s["sec_atk"], 5 + 3)             # the melee formula for the side arm
        self.assertEqual(s["shd"], 0)

    def test_mount_goes_into_charge_never_rider_armour_or_shield(self):
        foot = gen(tags(armour="chainmail"), facts(pri="sword"))
        horse = gen(tags(armour="chainmail"), facts(pri="sword", mount="barded", cavalry=True))
        self.assertEqual(horse["pri_chg"] - foot["pri_chg"], TABLES["mount"]["barded"]["charge"])
        self.assertEqual(horse["arm"], foot["arm"])        # user 2026-12-08: a horse adds no armour to its rider
        beast = gen(tags(armour="chainmail"), facts(pri="sword", mount="beast", cavalry=True))
        self.assertEqual(beast["arm"], foot["arm"])
        self.assertEqual(beast["mount_arm"], TABLES["mount"]["beast"]["armour"])   # the animal's own line
        self.assertEqual(horse["shd"], 4)                 # large shield, mounted: vanilla 4
        self.assertEqual(foot["shd"], 6)

    def test_lance(self):
        s = gen(tags(), facts(pri="lance", mount="horse", cavalry=True))
        self.assertEqual(s["pri_chg"], 2 + 2 + TABLES["mount"]["horse"]["charge"])

    def test_armour_per_level(self):
        t = tags(armour="chainmail", helmet="half", **{"armour@2": "lamellar", "helmet@2": "full"})
        s = gen(t, facts(levels=[0, 2]))
        self.assertEqual(s["levels"], [(0, 4), (2, 7)])
        self.assertEqual(s["arm"], 4)

    def test_big_beast(self):
        s = gen(tags(species="orcs", nation="Big Beast", armour="leather", social="slave"), facts(pri="none"))
        self.assertTrue(s["beast"])
        self.assertEqual((s["hp"], s["pri_atk"], s["pri_chg"], s["arm"], s["dfn"], s["mor"]), (8, 18, 14, 11, 3, 10))
        self.assertEqual(gen()["hp"], 1)

    def test_floors(self):
        s = gen(tags(species="undead", nation="Snaga", social="slave", kind="none", level="none"),
                facts(pri="knife"))
        self.assertGreaterEqual(s["pri_atk"], 1)
        self.assertGreaterEqual(s["mor"], 1)
        self.assertGreaterEqual(s["dfn"], 0)

    def test_breakdown_explains_the_number(self):
        s = gen(tags(species="orcs", nation="Rath"))
        why = dict(s["why"]["pri_atk"])
        self.assertEqual(why["nation Rath"], TABLES["nation"]["Rath"]["attack"])
        self.assertEqual(sum(why.values()), s["pri_atk"])


class TestTables(unittest.TestCase):
    def test_bad_number_in_a_table_fails_loudly(self):
        with tempfile.TemporaryDirectory() as d:
            for name in os.listdir(TB.FOLDER):
                with open(os.path.join(TB.FOLDER, name), encoding="utf-8") as f:
                    text = f.read()
                if name == "social.csv":
                    text = text.replace("slave,-1", "slave,x")
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(text)
            with self.assertRaises(ValueError):
                TB.load(d)


class TestMen(unittest.TestCase):
    """the rule, on a fixed table (men.json itself is the user's to change)"""
    MEN = {"base": 60, "cavalry": 0.5, "min": 4, "max": 150,
           "species": {"europeans": 1.0, "orcs": 1.5, "elves": 0.5},
           "social": {"citizen": 1.0, "slave": 1.5, "noble": 0.5},
           "beast_men": {"default": 12, "orcs": 16}}

    def men(self, t=None, f=None, beast=False):
        tb = dict(TABLES, men=self.MEN)
        return M.men(f or facts(), t or tags(), tb, beast)[0]

    def test_species_social_cavalry_multiply(self):
        self.assertEqual(self.men(), 60)
        self.assertEqual(self.men(tags(species="elves", social="noble")), 15)
        self.assertEqual(self.men(tags(species="orcs", social="slave", nation="Other")), 135)
        self.assertEqual(self.men(f=facts(cavalry=True)), 30)

    def test_nation_counts_only_through_the_override(self):
        tb = dict(TABLES, men=self.MEN, override={})
        self.assertEqual(M.men(facts(), tags(species="orcs", social="slave", nation="Snaga"), tb)[0], 135)

    def test_clamped_to_max(self):
        self.MEN = dict(self.MEN, max=100)
        self.assertEqual(self.men(tags(species="orcs", social="slave")), 100)

    def test_beasts_take_their_own_count(self):
        self.assertEqual(self.men(tags(species="orcs", social="slave"), beast=True), 16)
        self.assertEqual(self.men(tags(species="elves"), beast=True), 12)

    def test_unknown_species_or_social_fails_loudly(self):
        with self.assertRaises(KeyError):
            self.men(tags(species="dragons"))
        with self.assertRaises(KeyError):
            self.men(tags(social="emperor"))

    def test_generate_carries_men(self):
        self.assertIn("men", gen())
        self.assertTrue(gen()["why_men"])

    def test_one_unit_can_have_its_own_count(self):
        """men.json "units" (2026-12-12, user: "ushabti great bows need nerfing the count"): 125 stone giants with
        ballista bolts, because the rule takes them for common undead"""
        tb = dict(TABLES, men=dict(TABLES["men"], units={"giant archers": 14}))
        t = tags(species="undead", social="slave")
        n, why = M.men(facts(type="Giant Archers"), t, tb)
        self.assertEqual((n, why), (14, [("unit", 14)]))
        self.assertEqual(M.men(facts(type="Giant Archers Guard"), t, tb)[0], M.men(facts(), t, tb)[0])
        self.assertIn(("men", "units|giant archers"), M.uses(facts(type="Giant Archers"), t, tb))

    def test_one_unit_can_have_its_own_hit_points(self):
        """men.json "unit_hp" (2026-12-12, user: "keep counts restore hitpoints")"""
        tb = dict(TABLES, men=dict(TABLES["men"], unit_hp={"giant archers": 3}))
        s = M.generate(facts(type="Giant Archers"), tags(), tb)
        self.assertEqual((s["hp"], s["men"]), (3, gen()["men"]))
        self.assertEqual(M.generate(facts(type="Other"), tags(), tb)["hp"], 1)
        self.assertIn(("men", "unit_hp|giant archers"), M.uses(facts(type="Giant Archers"), tags(), tb))

    def test_men_json_reads_single_units_in_any_case(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "men.json"), "w", encoding="utf-8") as f:
                json.dump(dict(self.MEN, units={"Giant Archers": 14}, unit_hp={"Giant Archers": 3}), f)
            got = TB.load_men(d)
            self.assertEqual((got["units"], got["unit_hp"]), ({"giant archers": 14}, {"giant archers": 3}))

    def test_men_json_rejects_a_word(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(TB.FOLDER, "men.json"), encoding="utf-8") as f:
                text = f.read()
            with open(os.path.join(d, "men.json"), "w", encoding="utf-8") as f:
                f.write(text.replace('"base": 60', '"base": "sixty"'))
            with self.assertRaises(ValueError):
                TB.load_men(d)


if __name__ == "__main__":
    unittest.main()


from stat_generator import facts as F

BLOCK = """type             %(type)s
dictionary       %(dic)s
category         %(cat)s
class            %(cls)s
soldier          x, %(men)d, 0, 1
%(mount)sattributes       sea_faring, hide_forest
stat_health      %(hp)d, 0
stat_pri         %(pri)s
stat_pri_attr    %(pattr)s
stat_sec         %(sec)s
stat_sec_attr    %(sattr)s
stat_pri_armour  4, 3, %(shd)d, metal
stat_mental      5, normal, trained
armour_ug_levels 0, 1
armour_ug_models a, b
"""


def block(**kw):
    d = dict(type="T", dic="t", cat="infantry", cls="heavy", men=60, mount="", hp=1,
             pri="9, 3, no, 0, 0, melee, melee_blade, piercing, sword, 25, 1", pattr="no",
             sec="0, 0, no, 0, 0, no, melee_simple, blunt, none, 25, 1", sattr="no", shd=6)
    d.update(kw)
    if d["mount"]:
        d["mount"] = "mount            %s\n" % d["mount"]
    return BLOCK % d


def one(name="T", **kw):
    u = F.parse(block(**kw))[0]
    return F.classify(u, TABLES, name)


class TestFacts(unittest.TestCase):
    def test_parse_reads_today_numbers(self):
        u = F.parse(block(type="Swords", men=48))[0]
        self.assertEqual((u["type"], u["men"], u["pri"]["atk"], u["arm"], u["dfn"], u["shd"], u["mor"]),
                         ("Swords", 48, 9, 4, 3, 6, 5))

    def test_sword_with_large_shield(self):
        f = one()
        self.assertEqual((f["pri"], f["pri_missile"], f["sec"], f["shield"], f["mount"]), ("sword", "", "", "large", "none"))

    def test_small_and_no_shield(self):
        self.assertEqual(one(shd=3)["shield"], "small")
        self.assertEqual(one(shd=0)["shield"], "none")

    def test_spear_pike_lance(self):
        spear = "7, 3, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1"
        self.assertEqual(one(pri=spear, pattr="spear, spear_bonus_8")["pri"], "spear")
        self.assertEqual(one(pri=spear, pattr="spear, long_pike")["pri"], "pike")
        self.assertEqual(one(pri=spear, cat="cavalry", mount="heavy horse")["pri"], "lance")

    def test_polearm_and_twohand_by_name_or_shape(self):
        axe = "9, 3, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1"
        self.assertEqual(one("Halberd Militia", pri=axe, pattr="ap")["pri"], "polearm")
        self.assertEqual(one("Bills", pri=axe, pattr="ap")["pri"], "polearm")
        self.assertEqual(one("Axemen", pri=axe, pattr="ap", shd=0)["pri"], "twohand")
        self.assertEqual(one("Axemen", pri=axe, pattr="ap", shd=6)["pri"], "axe")
        self.assertEqual(one("Greatswords")["pri"], "twohand")
        self.assertEqual(one("Imperial Doublehanders")["pri"], "twohand")

    def test_missile_slots(self):
        bow = "8, 2, quality_arrow, 120, 30, missile, missile_mechanical, piercing, none, 25, 1"
        f = one(pri=bow, sec="5, 1, no, 0, 0, melee, melee_blade, piercing, sword, 25, 1")
        self.assertEqual((f["pri"], f["pri_missile"], f["sec"]), ("", "bow", "sword"))
        gun = "14, 1, musket_bullet, 180, 20, missile, missile_gunpowder, piercing, none, 25, 1"
        self.assertEqual(one(pri=gun)["pri_missile"], "musket")
        jav = "6, 3, javelin, 35, 3, thrown, missile_mechanical, piercing, spear, 25, 1"
        self.assertEqual(one(pri=jav)["pri_missile"], "javelin")
        self.assertEqual(one(pri="4, 1, crossbow_bolt, 120, 30, missile, missile_mechanical, piercing, none")
                         ["pri_missile"], "xbow")

    def test_missing_comma_is_read(self):
        f = one(pri="9 3, no, 0, 0, melee, melee_blade, piercing, sword, 25, 1")
        self.assertEqual(f["pri"], "sword")

    def test_mount_kind_from_words(self):
        self.assertEqual(one(cat="cavalry", mount="barded horse3")["mount"], "barded")
        self.assertEqual(one(cat="cavalry", mount="fast pony")["mount"], "light")
        self.assertEqual(one(cat="cavalry", mount="warg_camel_isen")["mount"], "warg")
        self.assertEqual(one(cat="cavalry", mount="eorlingas horse")["mount"], "horse")
        self.assertTrue(one(cat="cavalry", mount="eorlingas horse")["cavalry"])

    def test_obtainable(self):
        named = F.named_in(edb='recruit_pool "Swords"  1  0.5  2  0  requires factions { x, }\n',
                           strat="\tunit\t\tBows\t\t\t\texp 1 armour 0 weapon_lvl 0\n",
                           mercs="\tunit Spears\t\t\texp 1 cost 205\n", script="",
                           givers={"a.nut": 'local x = ["Axes", "Other"]'})
        self.assertEqual(named, {"swords", "bows", "spears", "axes", "other"})

    def test_handed_out_by_engine_or_legion_script(self):
        u = F.parse(block(type="Swan Knights"))[0]
        self.assertFalse(F.handed_out(u, set()))
        u["attributes"].append("general_unit")
        self.assertTrue(F.handed_out(u, set()))                       # the engine gives it to generals
        self.assertTrue(F.handed_out(F.parse(block(type="Romanus Elite Legion Archers"))[0], set()))
        self.assertTrue(F.handed_out(F.parse(block(type="Swords"))[0], {"swords"}))


from stat_generator import tagsrc as S


class TestTagSources(unittest.TestCase):
    RUNS = [{"idx": 0, "level": 0, "model": "a"}, {"idx": 2, "level": 2, "model": "b"}]

    def test_pick_beats_body_beats_guess_and_levels_step_up(self):
        base = {"armour": "chainmail", "helmet": "half", "social": "soldier", "kind": "militia", "level": "recruit",
                "homeland": "hills", "species": "northmen", "nation": "Rohan"}
        shared = {"guess": {"social": "noble"}, "from": {"social": "Royal Guard"}}
        eff, src = S.sources(self.RUNS, {"kind": "professional"}, base, shared, unsure=["homeland"])
        self.assertEqual(eff["kind"], "professional")
        self.assertEqual(src["kind"], "pick")
        self.assertEqual(eff["social"], "noble")
        self.assertEqual(src["social"], "body: Royal Guard")
        self.assertEqual(src["homeland"], "UNSURE")
        self.assertEqual(src["nation"], "guess")
        self.assertEqual(eff["armour@2"], "scaled")              # one step up the ladder from chainmail
        self.assertEqual(src["armour@2"], "step")

    def test_body_settles_an_unsure_row(self):
        base = {"armour": "chainmail"}
        shared = {"guess": {"armour": "plate"}, "from": {"armour": "X"}}
        _eff, src = S.sources(self.RUNS[:1], {}, base, shared, unsure=["armour"])
        self.assertEqual(src["armour"], "body: X")


from stat_generator import report as RP


class TestReport(unittest.TestCase):
    def side(self, atk, arm, dfn, shd, men, hp=1):
        return dict(atk=atk, arm=arm, dfn=dfn, shd=shd, men=men, hp=hp)

    def test_lanchester_equal_sides_is_one(self):
        a = self.side(7, 5, 3, 6, 60)
        self.assertAlmostEqual(RP.lanchester(a, a), 1.0)

    def test_lanchester_men_count_squared(self):
        a, b = self.side(7, 5, 3, 6, 120), self.side(7, 5, 3, 6, 60)
        self.assertAlmostEqual(RP.lanchester(a, b), 4.0)

    def test_lanchester_one_point_is_ten_percent(self):
        a, b = self.side(8, 5, 3, 6, 60), self.side(7, 5, 3, 6, 60)
        self.assertAlmostEqual(RP.lanchester(a, b), 1.1)

    def test_lanchester_hit_points(self):
        a, b = self.side(7, 5, 3, 6, 60, hp=2), self.side(7, 5, 3, 6, 60)
        self.assertAlmostEqual(RP.lanchester(a, b), 2.0)

    def test_linear_law_counts_men_once(self):
        a, b = self.side(7, 5, 3, 6, 120), self.side(7, 5, 3, 6, 60)
        self.assertAlmostEqual(RP.linear(a, b), 2.0)
        a, b = self.side(8, 5, 3, 6, 60), self.side(7, 5, 3, 6, 60)
        self.assertAlmostEqual(RP.linear(a, b), 1.1)

    def test_identical_groups(self):
        rows = [dict(type="A", key=(1, 2)), dict(type="B", key=(1, 2)), dict(type="C", key=(3, 4))]
        self.assertEqual(RP.identical(rows, lambda r: r["key"]), [["A", "B"]])


class TestReviewFixes(unittest.TestCase):
    """findings of the 2026-12-08 review"""

    def test_halberd_with_pike_formation_is_a_polearm(self):
        axe = "32, 18, no, 0, 0, melee, melee_blade, piercing, axe, 25, 1"
        self.assertEqual(one("Templar Knight Halberdiers", pri=axe, pattr="ap, long_pike, spear_bonus_4")["pri"],
                         "polearm")

    def test_archers_hatchet_is_not_two_handed(self):
        bow = "8, 2, arrow, 120, 30, missile, missile_mechanical, piercing, none, 25, 1"
        f = one(pri=bow, sec="18, 12, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1", sattr="ap", shd=0)
        self.assertEqual(f["sec"], "axe")

    def test_horse_archers_spear_is_not_a_lance(self):
        bow = "8, 2, arrow, 120, 30, missile, missile_mechanical, piercing, none, 25, 1"
        f = one(cat="cavalry", mount="fast pony", pri=bow,
                sec="7, 3, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1", sattr="light_spear")
        self.assertEqual(f["sec"], "spear")

    def test_missile_kinds(self):
        fire = "20, 1, greek_fire, 60, 10, missile, missile_gunpowder, fire, none, 25, 1"
        self.assertEqual(one(pri=fire)["pri_missile"], "bomb")
        bal = "14, 1, ballista, 200, 20, missile, missile_mechanical, piercing, none, 25, 1"
        self.assertEqual(one(pri=bal)["pri_missile"], "ballista")

    def test_mount_words(self):
        self.assertEqual(one(cat="cavalry", mount="rg medium horse lancer and ha serbia")["mount"], "horse")
        self.assertEqual(one(cat="cavalry", mount="mixed imperial imperial wolf knights")["mount"], "barded")
        self.assertEqual(one(cat="cavalry", mount="mount_rhinox")["mount"], "beast")
        self.assertEqual(one(cat="cavalry", mount="caragor")["mount"], "warg")
        self.assertEqual(one(cat="cavalry", mount="ox_platform")["mount"], "beast")

    def test_rebel_armies_and_create_unit_count(self):
        named = F.named_in(edb="", strat="", mercs="", givers={},
                           script="\tcreate_unit Deep_Far_Harad, Hell Nurglings, num 1, exp 0\n",
                           rebels="unit\t\t\t\tMordor Archers Invasion\n")
        self.assertEqual(named, {"hell nurglings", "mordor archers invasion"})

    def test_chronicle_wish_units_count(self):
        named = F.named_in(edb="", strat="", mercs="", script="",
                           givers={"chronicle_data.nut": 'WISH_UNITS = ["ord_oathkeepers_halb"]'})
        self.assertIn("ord_oathkeepers_halb", named)

    def test_missing_armour_tag_is_a_key_error(self):
        t = tags()
        del t["armour"]
        with self.assertRaises(KeyError):
            gen(t)

    def test_beast_on_a_beast_mount_is_not_counted_twice(self):
        t = tags(species="orcs", nation="Big Beast", armour="none")
        foot = gen(t, facts(pri="none"))
        mounted = gen(t, facts(pri="none", mount="beast", cavalry=True))
        self.assertEqual((mounted["pri_atk"], mounted["pri_chg"], mounted["arm"]),
                         (foot["pri_atk"], foot["pri_chg"], foot["arm"]))

    def test_rep_uses_each_units_total_defence(self):
        def r(arm, dfn, shd):
            s = dict(pri_atk=10, pri_chg=2, arm=arm, dfn=dfn, shd=shd, mor=5, hp=1)
            return {"stats": s, "now": dict(s, men=60), "size_men": 60}
        side = RP.rep([r(10, 0, 0), r(0, 10, 0), r(0, 0, 10)])
        self.assertEqual(side["def"], 10)        # the sum of the per-stat medians would be 0

    def test_breakdown_label_keeps_spaces(self):
        self.assertEqual(RP._why([("nation Pale Orcs", 2), ("base", 5)]), "nation Pale Orcs +2; base +5")


class TestSpeciality(unittest.TestCase):
    """gear specialities, on a fixed table (speciality.csv itself is the user's to change)"""
    SPEC = {"europeans": {"sword": {"attack": 1, "charge": 0, "missile": 0},
                          "bow": {"attack": 0, "charge": 0, "missile": 1}},
            "Europa": {"sword": {"attack": 2, "charge": 1, "missile": 0},
                       "mounted": {"attack": 0, "charge": 3, "missile": 0}}}

    def run_(self, f, t=None):
        return M.generate(f, t or tags(), dict(TABLES, speciality=self.SPEC))

    def plain(self, f, t=None):
        return M.generate(f, t or tags(), dict(TABLES, speciality={}))

    def test_species_and_nation_stack_on_the_slot_with_that_weapon_only(self):
        f = facts(pri="sword", sec="spear")
        got, was = self.run_(f), self.plain(f)
        self.assertEqual(got["pri_atk"] - was["pri_atk"], 3)
        self.assertEqual(got["pri_chg"] - was["pri_chg"], 1)
        self.assertEqual(got["sec_atk"], was["sec_atk"])

    def test_missile_speciality_adds_to_the_missile_slot(self):
        f = facts(pri="", pri_missile="bow", sec="sword")
        got, was = self.run_(f), self.plain(f)
        self.assertEqual(got["pri_atk"] - was["pri_atk"], 1)

    def test_mounted_adds_charge_only_when_ridden(self):
        foot = facts(pri="spear")
        self.assertEqual(self.run_(foot)["pri_chg"], self.plain(foot)["pri_chg"])
        horse = facts(pri="spear", mount="horse", cavalry=True)
        self.assertEqual(self.run_(horse)["pri_chg"] - self.plain(horse)["pri_chg"], 3)

    def test_other_people_get_nothing(self):
        f = facts(pri="sword")
        t = tags(species="elves", nation="Silvan")
        self.assertEqual(self.run_(f, t)["pri_atk"], self.plain(f, t)["pri_atk"])

    def write(self, d, text):
        for name in os.listdir(TB.FOLDER):
            if name != "speciality.csv":
                with open(os.path.join(TB.FOLDER, name), encoding="utf-8") as src, \
                        open(os.path.join(d, name), "w", encoding="utf-8") as dst:
                    dst.write(src.read())
        with open(os.path.join(d, "speciality.csv"), "w", encoding="utf-8") as f:
            f.write("who,gear,attack,charge,missile,note\n" + text)

    def test_csv_rejects_unknown_gear_and_doubles(self):
        for text in ("Polish,banana,1,0,0,\n", "Polish,lance,1,0,0,\nPolish,lance,2,0,0,\n"):
            with tempfile.TemporaryDirectory() as d:
                self.write(d, text)
                with self.assertRaises(ValueError):
                    TB.load(d)

    def test_real_table_loads(self):
        self.assertIn("lance", TABLES["speciality"]["Polish"])


class TestOverride(unittest.TestCase):
    """override.csv, on a fixed table (override.csv itself is the user's to change)"""
    FAC = {"many": dict({c: 0 for c in TB.COLS}, men=1.5),
           "good": dict({c: 0 for c in TB.COLS}, men=1.0, attack=1, skill=1, morale=1),
           "Fewfolk": dict({c: 0 for c in TB.COLS}, men=0.5)}

    def tb(self):
        return dict(TABLES, override=self.FAC)

    def test_men_multiplier(self):
        t = tags(species="elves", social="citizen")                 # TestMen table: 60 x 0.5 x 1.0 = 30
        tb = dict(self.tb(), men=TestMen.MEN)
        self.assertEqual(M.men(facts(), t, tb)[0], 30)
        self.assertEqual(M.men(facts(faction="many"), t, tb)[0], 45)
        self.assertEqual(M.men(facts(faction="good"), t, tb)[0], 30)

    def test_a_nation_row_counts_too_and_stacks_with_the_home(self):
        tb = dict(self.tb(), men=TestMen.MEN)
        t = tags(species="elves", social="citizen", nation="Fewfolk")
        self.assertEqual(M.men(facts(), t, tb)[0], 15)
        self.assertEqual(M.men(facts(faction="many"), t, tb)[0], 23)        # 30 x 1.5 x 0.5 = 22.5 -> 23

    def test_stats_lean_for_that_home_only(self):
        was = M.generate(facts(), tags(), self.tb())
        got = M.generate(facts(faction="good"), tags(), self.tb())
        self.assertEqual(got["pri_atk"] - was["pri_atk"], 1)
        self.assertEqual(got["dfn"] - was["dfn"], 1)
        self.assertEqual(got["mor"] - was["mor"], 1)
        other = M.generate(facts(faction="nobody"), tags(), self.tb())
        self.assertEqual(other["pri_atk"], was["pri_atk"])

    def write(self, d, text):
        for name in os.listdir(TB.FOLDER):
            if name != "override.csv":
                with open(os.path.join(TB.FOLDER, name), encoding="utf-8") as src, \
                        open(os.path.join(d, name), "w", encoding="utf-8") as dst:
                    dst.write(src.read())
        with open(os.path.join(d, "override.csv"), "w", encoding="utf-8") as f:
            f.write("who,men,attack,charge,armour,skill,morale,missile,note\n" + text)

    def test_csv_rejects_bad_men_and_doubles(self):
        for text in ("noldor,lots,,,,,,,\n", "noldor,0,,,,,,,\n", "noldor,1.5,,,,,,,\nnoldor,2,,,,,,,\n"):
            with tempfile.TemporaryDirectory() as d:
                self.write(d, text)
                with self.assertRaises(ValueError):
                    TB.load(d)

    def test_real_table_loads(self):
        self.assertEqual(TABLES["override"]["noldor"]["men"], 1.5)


def copy_tables(d, skip, name, text):
    for n in os.listdir(TB.FOLDER):
        if n != skip:
            with open(os.path.join(TB.FOLDER, n), encoding="utf-8") as src, \
                    open(os.path.join(d, n), "w", encoding="utf-8") as dst:
                dst.write(src.read())
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        f.write(text)


NATION_HEAD = "value,attack,charge,armour,skill,morale,missile,like,discipline,speed,hp,note\n"


class TestNationStories(unittest.TestCase):
    """nation.csv like / discipline / speed / hp, the school row of refugees (2026-12-09)"""
    TEXT = (NATION_HEAD + "Polish,0,1,0,0,1,0,,,,,\n"
            "Roman,0,0,0,1,1,0,,disciplined,,,\n"
            "Albanian,1,,,,,,Polish,,,,\n"
            "Chain,,,,,,,Albanian,,1.1,,\n"
            "Elves,,,,,,,school,,,,\n"
            "Tin,0,0,0,3,0,0,,,0.9,2,\n"
            "Liked,,,,,,,good,impetuous,,,\n")

    def load(self, text=None, override="who,men,attack,charge,armour,skill,morale,missile,note\ngood,1,1,,1,,,,\n"):
        with tempfile.TemporaryDirectory() as d:
            copy_tables(d, "nation.csv", "nation.csv", text or self.TEXT)
            with open(os.path.join(d, "override.csv"), "w", encoding="utf-8") as f:
                f.write(override)
            return TB.load(d)

    def test_like_copies_the_leans_and_adds_its_own(self):
        n = self.load()["nation"]
        self.assertEqual((n["Albanian"]["attack"], n["Albanian"]["charge"], n["Albanian"]["morale"]), (1, 1, 1))
        self.assertEqual((n["Chain"]["attack"], n["Chain"]["charge"], n["Chain"]["speed"]), (1, 1, 1.1))
        self.assertEqual((n["Liked"]["attack"], n["Liked"]["armour"], n["Liked"]["discipline"]), (1, 1, "impetuous"))
        self.assertEqual(n["Polish"]["speed"], 1.0)

    def test_like_mistakes_fail_loudly(self):
        for bad in ("Loop,,,,,,,Loop,,,,\n", "A,,,,,,,B,,,,\nB,,,,,,,A,,,,\n", "X,,,,,,,Nowhere,,,,\n",
                    "X,,,,,,,,brave,,,\n", "X,,,,,,,,,0,,\n", "X,,,,,,,,,,-1,\n", "X,,,,,,,,,,,\nX,,,,,,,,,,,\n"):
            with self.assertRaises(ValueError):
                self.load(NATION_HEAD + bad)

    def test_discipline_speed_hp(self):
        tb = self.load()
        s = M.generate(facts(), tags(nation="Roman"), tb)
        self.assertEqual((s["disc"], s["speed"], s["hp"]), ("disciplined", 1.0, 1))
        s = M.generate(facts(), tags(nation="Tin"), tb)
        self.assertEqual((s["disc"], s["speed"], s["hp"]), ("", 0.9, 2))
        s = M.generate(facts(), tags(nation="Nowhere"), tb)
        self.assertEqual((s["disc"], s["speed"], s["hp"]), ("", 1.0, 1))

    def test_refugees_take_their_school_row_natives_do_not(self):
        tb = self.load()
        native = M.generate(facts(), tags(nation="Elves"), tb)
        red = M.generate(facts(school="Roman"), tags(nation="Elves"), tb)
        self.assertEqual(red["dfn"] - native["dfn"], 1)
        self.assertEqual(red["mor"] - native["mor"], 1)
        self.assertEqual((native["disc"], red["disc"]), ("", "disciplined"))
        other = M.generate(facts(school="Roman"), tags(nation="Polish"), tb)        # only a 'school' row reads it
        self.assertEqual(other["dfn"], M.generate(facts(), tags(nation="Polish"), tb)["dfn"])

    def test_school_of_needs_a_refugee_gate_and_one_school(self):
        from stat_generator.__main__ import school_of
        self.assertEqual(school_of({"REFUGEE_ELF", "school_romanus"}), "Roman")
        self.assertEqual(school_of({"lore_elven", "school_romanus"}), "")
        self.assertEqual(school_of({"REFUGEE_ELF", "school_romanus", "school_polonus"}), "")

    def test_an_override_copied_by_like_is_not_added_again(self):
        tb = self.load()
        liked = M.generate(facts(), tags(nation="Liked"), tb)
        home_too = M.generate(facts(faction="good"), tags(nation="Liked"), tb)
        self.assertEqual(home_too["pri_atk"], liked["pri_atk"])
        self.assertEqual(home_too["arm"], liked["arm"])
        plain = M.generate(facts(faction="good"), tags(nation="Polish"), tb)        # no like: the home row counts
        self.assertEqual(plain["pri_atk"] - M.generate(facts(), tags(nation="Polish"), tb)["pri_atk"], 1)

    def test_real_table_loads(self):
        self.assertTrue(TABLES["nation"]["Elves"]["school"])
        self.assertEqual(TABLES["nation"]["Automatons"]["hp"], 2)


class TestClassSpecialities(unittest.TestCase):
    """speciality.csv class lines lean the whole unit of that class (2026-12-09)"""
    SPEC = {"Europa": {"heavy_inf": dict(attack=0, charge=0, missile=0, armour=1, skill=1, morale=0),
                       "cav": dict(attack=1, charge=2, missile=0, armour=0, skill=0, morale=0),
                       "shooters": dict(attack=0, charge=0, missile=1, armour=0, skill=0, morale=1)}}

    def run_(self, f, t=None, spec=None):
        return M.generate(f, t or tags(), dict(TABLES, speciality=self.SPEC if spec is None else spec))

    def diff(self, f, t=None):
        got, was = self.run_(f, t), self.run_(f, t, {})
        return {k: got[k] - was[k] for k in ("pri_atk", "pri_chg", "sec_atk", "arm", "dfn", "mor")}

    def test_heavy_infantry_only_with_heavy_armour(self):
        self.assertEqual(self.diff(facts(), tags(armour="chainmail"))["arm"], 1)
        self.assertEqual(self.diff(facts(), tags(armour="chainmail"))["dfn"], 1)
        self.assertEqual(set(self.diff(facts(), tags(armour="leather")).values()), {0})

    def test_cavalry_line_reaches_every_melee_slot(self):
        d = self.diff(facts(pri="lance", sec="sword", mount="horse", cavalry=True))
        self.assertEqual((d["pri_atk"], d["pri_chg"], d["sec_atk"]), (1, 2, 1))

    def test_hit_point_list_skips_units_the_tables_give_hp(self):
        from stat_generator import report as R
        self.assertIn('r["stats"]["hp"] == 1', open(R.__file__, encoding="utf-8").read())

    def test_shooters_get_missile_and_morale(self):
        d = self.diff(facts(pri="", pri_missile="bow", sec="sword"))
        self.assertEqual((d["pri_atk"], d["mor"], d["arm"]), (1, 1, 0))

    def test_classes(self):
        self.assertEqual(M._classes(facts(), tags(armour="plate")), {"inf", "heavy_inf"})
        self.assertEqual(M._classes(facts(cavalry=True), tags()), {"cav", "light_cav"})
        self.assertEqual(M._classes(facts(pri="", pri_missile="bow"), tags()), {"inf", "shooters"})
        for thrown in ("javelin", "throwaxe", "bomb", "pistol"):        # thrown missiles and pistols stay melee foot
            self.assertEqual(M._classes(facts(pri="", pri_missile=thrown), tags(armour="plate")),
                             {"inf", "heavy_inf"})

    def test_armour_skill_morale_only_on_class_lines(self):
        head = "who,gear,attack,charge,missile,armour,skill,morale,note\n"
        with tempfile.TemporaryDirectory() as d:
            copy_tables(d, "speciality.csv", "speciality.csv", head + "Polish,lance,1,0,0,1,0,0,\n")
            with self.assertRaises(ValueError):
                TB.load(d)
        with tempfile.TemporaryDirectory() as d:
            copy_tables(d, "speciality.csv", "speciality.csv", head + "Polish,heavy_inf,0,0,0,1,1,1,\n")
            self.assertEqual(TB.load(d)["speciality"]["Polish"]["heavy_inf"]["armour"], 1)


class TestSoldiersLine(unittest.TestCase):
    def test_m2ex_soldiers_line_gives_today_men(self):
        from stat_generator import facts as F
        u = F.parse("type             Mix\ndictionary       Mix\ncategory         infantry\nclass            heavy\n"
                    "soldiers         35, 0, 2.83\nstat_mental      5, low, trained\nmove_speed_mod   0.9\n")[0]
        self.assertEqual((u["men"], u["disc"], u["speed"]), (35, "low", 0.9))


class TestMountBeastReview(unittest.TestCase):
    """homeland / mount / beast review with the user (2026-12-09)"""
    NOBLE = dict(armour="halfplate", helmet="full", social="noble", kind="professional", level="veteran",
                 homeland="riverside")

    def test_barded_noble_lancer_is_chivalric_knights(self):
        s = gen(tags(**self.NOBLE), facts(pri="lance", sec="sword", mount="barded", cavalry=True))
        self.assertEqual((s["pri_atk"], s["pri_chg"], s["sec_atk"], s["sec_chg"], s["dfn"], s["mor"]),
                         (13, 8, 13, 4, 5, 11))      # vanilla Chivalric Knights 13/8, 14/4, skill 5, morale 11

    def test_lancers_sidearm_gets_one_for_riding_not_the_horse(self):
        foot = gen(tags(**self.NOBLE), facts(pri="sword"))
        for mount, extra in (("barded", 1), ("heavy", 1), ("light", 0)):     # light horse charge is 0
            s = gen(tags(**self.NOBLE), facts(pri="lance", sec="sword", mount=mount, cavalry=True))
            self.assertEqual(s["sec_chg"] - foot["pri_chg"], extra, mount)
        sword_cav = gen(tags(**self.NOBLE), facts(pri="sword", mount="barded", cavalry=True))
        self.assertEqual(sword_cav["pri_chg"] - foot["pri_chg"], TABLES["mount"]["barded"]["charge"])

    def test_animal_attack_comes_from_its_table_not_the_crew(self):
        f = facts(pri="", pri_missile="bow", sec="animal", animal="elephant", mount="beast", cavalry=True)
        row = TABLES["ridden"]["elephant"]
        for t in (tags(**self.NOBLE), tags(social="slave", kind="none", level="none")):
            s = gen(t, f)
            self.assertEqual((s["sec_atk"], s["sec_chg"]), (row["attack"], row["charge"]))
        spider = gen(tags(), facts(pri="", sec="animal", animal="spider", mount="beast", cavalry=True))
        self.assertEqual(spider["sec_atk"], TABLES["ridden"]["spider"]["attack"])

    def test_crewed_beasts_keep_today_men(self):
        f = facts(pri="lance", mount="beast", cavalry=True, crew=5)
        self.assertEqual(gen(tags(), f)["men"], 5)
        self.assertEqual(gen(tags(species="orcs", nation="Uruks"), f)["men"], 5)     # no override multiplier either
        self.assertNotEqual(gen(tags(), facts(pri="lance", mount="horse", cavalry=True, crew=5))["men"], 5)

    def test_crewed_beasts_keep_today_hit_points(self):
        self.assertEqual(gen(tags(), facts(pri="lance", mount="beast", cavalry=True, crew=20, crew_hp=4))["hp"], 4)
        self.assertEqual(gen(tags(), facts(pri="lance", mount="horse", cavalry=True))["hp"], 1)

    def test_half_trolls_have_a_bigger_count_than_trolls(self):
        t = tags(species="orcs", nation="Big Beast", social="slave")
        troll = gen(t, facts(pri="mace", words="uruk mountain trolls mountain trolls"))["men"]
        half = gen(t, facts(pri="mace", words="yrch half-trolls me_isengard_half_trolls"))["men"]
        self.assertEqual(troll, TABLES["men"]["beast_men"]["orcs"])
        self.assertGreater(half, troll)


class TestRiddenFacts(unittest.TestCase):
    def test_animal_slot_and_crew_from_the_unit_file(self):
        f = one("Mumakil", cat="cavalry", mount="elephant_cannon", men=25,
                pri="6, 2, mumakil_arrow, 200, 60, missile, missile_mechanical, piercing, none, 0, 1",
                sec="60, 20, no, 0, 0, melee, melee_simple, piercing, none, 100, 1")
        self.assertEqual((f["mount"], f["sec"], f["animal"], f["crew"]), ("beast", "animal", "elephant", 25))
        self.assertEqual(one(cat="cavalry", mount="ox_platform", hp=3)["crew_hp"], 3)
        f = one("Spiders", cat="cavalry", mount="black_spidersA", men=32, pri="0, 0, no, 0, 0, no, melee_simple, blunt, none, 25, 1",
                sec="8, 4, no, 0, 0, melee, melee_simple, piercing, none, 25, 1")
        self.assertEqual((f["sec"], f["animal"]), ("animal", "spider"))

    def test_rider_weapons_on_a_beast_stay_weapons(self):
        f = one("Fylani War Wagons", cat="cavalry", mount="wildmen_chariot", men=28,
                sec="19, 17, no, 0, 0, melee, melee_simple, blunt, mace, 25, 1")
        self.assertEqual((f["mount"], f["sec"]), ("beast", "mace"))
        self.assertEqual(one(cat="cavalry", mount="heavy horse", men=30).get("crew"), None)

    def test_words_carry_name_and_type(self):
        self.assertIn("half-trolls", one("Yrch Half-Trolls", type="me_isengard_half_trolls")["words"])


class TestTrainingSpectrum(unittest.TestCase):
    """user 2026-12-09: 'make it more of a spectrum across training type and training level' (tables/training.csv)"""
    def test_kind_and_level_points_pick_the_word(self):
        for kind, level, word in (("none", "none", "untrained"), ("militia", "recruit", "untrained"),
                                  ("militia", "professional", "trained"), ("militia", "veteran", "trained"),
                                  ("professional", "professional", "trained"), ("professional", "veteran", "trained"),
                                  ("professional", "elite", "highly_trained"), ("oldguard", "professional", "trained"),
                                  ("oldguard", "veteran", "highly_trained"), ("oldguard", "elite", "highly_trained")):
            s = gen(tags(kind=kind, level=level))
            self.assertEqual(s["training"], word, (kind, level))
        self.assertEqual(gen(tags(kind="militia", level="veteran"))["why_training"],
                         [("kind militia", 1), ("level veteran", 2)])

    def test_bands_must_start_at_zero_and_name_the_three_words(self):
        import shutil
        d = tempfile.mkdtemp()
        for f in os.listdir(TB.FOLDER):
            shutil.copy2(os.path.join(TB.FOLDER, f), d)
        path = os.path.join(d, "training.csv")
        good = open(path, encoding="utf-8").read()
        for bad in (good.replace("band,untrained,0", "band,untrained,1"), good.replace("band,trained,", "band,drilled,")):
            open(path, "w", encoding="utf-8").write(bad)
            with self.assertRaises(ValueError):
                TB.load(d)


class TestTagTier(unittest.TestCase):
    """feedback-tiers-from-tags: the ladder and matchups group by the tier the tags give, never the viewer's marks"""
    def test_tier_from_kind(self):
        self.assertEqual(RP.tag_tier({"kind": "none"}), "volunteer")
        self.assertEqual(RP.tag_tier({"kind": "militia"}), "militia")
        self.assertEqual(RP.tag_tier({"kind": "professional"}), "prof")
        self.assertEqual(RP.tag_tier({"kind": "oldguard", "social": "soldier"}), "elite")
        self.assertEqual(RP.tag_tier({"kind": "oldguard", "social": "noble"}), "royal")

    def test_ladder_ignores_tier_marks(self):
        row = {"type": "A", "name": "A", "home": "gondor", "tier": "royal", "tags": {"kind": "militia", "social": "citizen"},
               "facts": {"cavalry": False, "pri": "spear"},
               "stats": {"beast": False, "pri_atk": 5, "arm": 0, "dfn": 1, "shd": 0, "mor": 3, "hp": 1, "men": 60},
               "now": {"pri_atk": 5, "arm": 0, "dfn": 1, "shd": 0, "mor": 3, "hp": 1, "men": 60}}
        ladder = RP.ladder_groups([row])
        self.assertIn(("Eneidain", "militia"), ladder)
        self.assertNotIn(("Eneidain", "royal"), ladder)


class TestCommand(unittest.TestCase):
    """python -m stat_generator: dry run / --write / --undo (2026-12-09)"""

    def test_dry_run_changes_no_game_file_and_prices_every_row(self):
        import hashlib, shutil, tempfile, csv as _csv
        import stat_generator.__main__ as GM
        from stat_generator import mercs as MC, baseline as BL
        from tier_rebalance import edu as E
        digest = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None
        before = [digest(p) for p in (E.EDU_PATH, MC.PATH, BL.PATH)]
        d, out = tempfile.mkdtemp(), GM.OUT
        GM.OUT = d
        try:
            self.assertEqual(GM.main([]), 0)
            with open(os.path.join(d, "sheet.csv"), encoding="utf-8-sig") as f:
                rows = list(_csv.DictReader(f))
            self.assertTrue({"now_cost", "new_cost", "now_upkeep", "new_upkeep"} <= set(rows[0]))
            priced = [r for r in rows if r["new_men"]]
            self.assertTrue(priced and all(r["new_cost"] for r in priced))
            self.assertTrue(all(r["new_training"] in ("untrained", "trained", "highly_trained") and r["now_training"]
                                and r["why_training"] for r in priced))
            self.assertTrue(os.path.exists(os.path.join(d, "spot_checks.md")))
            self.assertIn("dry run", open(os.path.join(d, "armour_levels.md"), encoding="utf-8").read())
            text = open(os.path.join(d, "analysis.md"), encoding="utf-8").read()
            self.assertIn("## 11. Prices", text)
            self.assertIn("## 12. Write status", text)
        finally:
            GM.OUT = out
            shutil.rmtree(d)
        self.assertEqual([digest(p) for p in (E.EDU_PATH, MC.PATH, BL.PATH)], before)

    def _sandbox(self):
        """every path the writer touches -> a temp folder holding copies of the game files (review 2026-12-09: these
        tests ran main() against the real unit file, guarded only by the manifest check)"""
        import shutil, tempfile
        from stat_generator import write as W
        d = tempfile.mkdtemp()
        names = ("EDU_PATH", "MERC_PATH", "WRITTEN", "BASELINE", "BACKUP_ROOT", "BATTLE_MANIFEST", "NOTES")
        saved = {n: getattr(W, n) for n in names}
        shutil.copy2(W.EDU_PATH, os.path.join(d, "edu.txt"))
        shutil.copy2(W.MERC_PATH, os.path.join(d, "merc.txt"))
        W.EDU_PATH, W.MERC_PATH = os.path.join(d, "edu.txt"), os.path.join(d, "merc.txt")
        W.WRITTEN, W.BASELINE = os.path.join(d, "written.json"), os.path.join(d, "baseline.json")
        W.BACKUP_ROOT, W.NOTES = d, os.path.join(d, "notes.md")
        W.BATTLE_MANIFEST = os.path.join(d, "battle_manifest.json")

        def undo():
            for n, v in saved.items():
                setattr(W, n, v)
            shutil.rmtree(d, ignore_errors=True)
        self.addCleanup(undo)
        return W, d

    def test_write_refuses_while_the_test_battle_is_applied(self):
        """the battle's temporary values must not be frozen into the baseline"""
        import stat_generator.__main__ as GM
        W, d = self._sandbox()
        open(W.BATTLE_MANIFEST, "w").write("{}")
        before = open(W.EDU_PATH, "rb").read()
        self.assertEqual(GM.main(["--write"]), 3)
        self.assertEqual(GM.main(["--undo"]), 3)
        self.assertEqual(open(W.EDU_PATH, "rb").read(), before)
        self.assertFalse(os.path.exists(W.BASELINE))

    def test_undo_without_a_write_exits_nonzero(self):
        import stat_generator.__main__ as GM
        self._sandbox()
        self.assertNotEqual(GM.main(["--undo"]), 0)

    def test_bad_flags_are_refused(self):
        import stat_generator.__main__ as GM
        self._sandbox()
        for argv in (["--wirte"], ["--force"], ["--write", "--undo"], ["--write", "--write"], ["--tables"],
                     ["--preview-json", "--write"], ["--undo", "--tables", "x"], ["--preview-json", "--force"],
                     ["--write", "--tables", "x"]):
            self.assertEqual(GM.main(argv), 64, argv)

    def _preview(self, edit=None):
        """run the real generator's --preview-json on a temp copy of the tables (as the viewer does)"""
        import hashlib, io, json, shutil, subprocess
        from stat_generator import tables as T, write as W
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        tables = os.path.join(d, "tables")
        shutil.copytree(T.FOLDER, tables)
        if edit:
            edit(tables)
        out_dir = os.path.join(os.path.dirname(T.FOLDER), "out")
        watch = [W.EDU_PATH, W.MERC_PATH, W.BASELINE, W.WRITTEN] + [os.path.join(out_dir, n) for n in
                                                                    sorted(os.listdir(out_dir))]
        digest = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None
        before = [digest(p) for p in watch]
        r = subprocess.run([sys.executable, "-m", "stat_generator", "--tables", tables, "--preview-json"],
                           cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace")[-2000:])
        self.assertEqual([digest(p) for p in watch], before)               # no file written, out/ included
        return json.loads(r.stdout.decode("utf-8"))

    def test_preview_json_writes_nothing(self):
        p = self._preview()
        self.assertTrue({"units", "unit_count", "mercs", "checks", "notes", "errors", "reach", "drift",
                         "table_units", "blocked"} <= set(p))
        self.assertEqual(p["blocked"], "")
        self.assertGreater(p["reach"]["species"]["europeans"], 100)
        self.assertEqual(len(p["checks"]), 3)

    def test_tables_dir_is_used(self):
        def snaga(folder):
            path = os.path.join(folder, "nation.csv")
            text = open(path, encoding="utf-8", newline="").read()
            open(path, "w", encoding="utf-8", newline="").write(text.replace("Snaga,2,1,", "Snaga,7,1,", 1))
        p = self._preview(snaga)
        # a unit whose tag changed since the last --write moves on its own (the Dismounted Sejmguard, retagged 2026-12-18)
        waiting = {u["type"] for u in self._preview()["units"] if "pri_atk" in u["changes"]}
        moved = [u for u in p["units"] if "pri_atk" in u["changes"] and u["type"] not in waiting]
        self.assertTrue(moved)
        self.assertTrue(all(new - old == 5 for u in moved for old, new in [u["changes"]["pri_atk"]]
                            if old is not None and new is not None and old > 1))


class TestUses(unittest.TestCase):
    """reach in the viewer's stat tables tab (2026-12-09): every row that APPLIES to a unit, zero rows included"""

    def test_zero_rows_count(self):
        u = M.uses(facts(), tags(), TABLES)
        for want in (("species", "europeans"), ("kind", "militia"), ("weapon", "spear"), ("base", "base"),
                     ("armour", "none"), ("helmet", "cap"), ("social", "citizen"), ("level", "recruit"),
                     ("shield", "large"), ("mount", "none"), ("training", "kind|militia"),
                     ("training", "level|recruit"), ("men", "species|europeans"), ("men", "social|citizen"),
                     ("homeland", "rural")):
            self.assertIn(want, u)

    def test_homeland_only_when_it_fits(self):
        self.assertNotIn(("homeland", "steppes"), M.uses(facts(), tags(homeland="steppes"), TABLES))

    def test_like_chain_counts(self):
        u = M.uses(facts(), tags(species="orcs", social="slave", nation="Pale Orcs"), TABLES)
        self.assertIn(("nation", "Pale Orcs"), u)
        self.assertIn(("nation", "Uruks"), u)

    def test_levels_and_mount(self):
        f = facts(levels=[0, 1], mount="light", cavalry=True, mount_word="pony", pri="lance", sec="sword")
        u = M.uses(f, tags(**{"armour@1": "chainmail", "helmet@1": "full"}), TABLES)
        for want in (("armour", "chainmail"), ("helmet", "full"), ("mount", "light"), ("mount_words", "pony"),
                     ("weapon", "lance"), ("weapon", "sword")):
            self.assertIn(want, u)

    def test_beast(self):
        u = M.uses(facts(), tags(species="orcs", social="slave", nation="Big Beast"), TABLES)
        self.assertIn(("beast", "orcs"), u)
        self.assertIn(("men", "beast_men|orcs"), u)
        self.assertNotIn(("base", "base"), u)

    def test_specialities_and_animal(self):
        u = M.uses(facts(pri="sword"), tags(species="elves", social="soldier", nation="Lindon"), TABLES)
        self.assertIn(("speciality", "elves|sword"), u)
        f = facts(mount="beast", cavalry=True, sec="animal", animal="elephant")
        self.assertIn(("ridden", "elephant"), M.uses(f, tags(), TABLES))

    def test_missing_row_does_not_raise(self):
        self.assertIn(("nation", "Nobody"), M.uses(facts(), tags(nation="Nobody"), TABLES))

    def test_classify_names_the_mount_word(self):
        self.assertEqual(one(mount="pony_brown")["mount_word"], "pony")
        self.assertEqual(one()["mount_word"], "")


class TestTabReview(unittest.TestCase):
    """final review of the stat tables tab (2026-12-09): the loader refuses what the tab could save by mistake"""

    def _copy(self):
        import shutil
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        for f in os.listdir(TB.FOLDER):
            shutil.copy2(os.path.join(TB.FOLDER, f), d)
        return d

    def _append(self, d, name, line):
        path = os.path.join(d, name)
        text = open(path, encoding="utf-8", newline="").read()
        nl = "\r\n" if "\r\n" in text else "\n"
        open(path, "w", encoding="utf-8", newline="").write(text.rstrip("\r\n") + nl + line + nl)

    def _refused(self, name, line, words):
        d = self._copy()
        self._append(d, name, line)
        with self.assertRaises(ValueError) as e:
            TB.load(d)
        for w in words:
            self.assertIn(w, str(e.exception), (name, line))

    def test_an_empty_key_is_refused_in_every_table(self):
        for name in ("base", "armour", "helmet", "social", "kind", "level", "homeland", "species", "weapon",
                     "missile", "mount", "shield", "beast", "mount_words", "ridden", "nation", "override",
                     "speciality", "training"):
            self._refused(name + ".csv", ",1,1,1", [name + ".csv", "no"])

    def test_a_repeated_key_is_refused_in_every_table(self):
        for name, line in (("species.csv", "orcs,1"), ("armour.csv", "none,1"), ("weapon.csv", " sword ,1"),
                           ("shield.csv", "none,1"), ("beast.csv", "default,1"), ("mount_words.csv", "PONY,light"),
                           ("training.csv", "kind,militia,1"), ("social.csv", "slave,1")):
            self._refused(name, line, [name, "twice"])

    def test_negative_training_points_are_refused(self):
        d = self._copy()
        path = os.path.join(d, "training.csv")
        text = open(path, encoding="utf-8", newline="").read()
        open(path, "w", encoding="utf-8", newline="").write(text.replace("kind,militia,1", "kind,militia,-3"))
        with self.assertRaises(ValueError) as e:
            TB.load(d)
        self.assertIn("training.csv", str(e.exception))

    def test_training_band_rows_have_reach(self):
        self.assertIn(("training", "band|untrained"), M.uses(facts(), tags(kind="militia", level="recruit"), TABLES))
        self.assertIn(("training", "band|highly_trained"),
                      M.uses(facts(), tags(kind="oldguard", level="elite"), TABLES))

    def test_big_beasts_use_no_class_specialities(self):
        tb = dict(TABLES, speciality={"orcs": {"inf": {c: 1 for c in TB.SPEC_COLS}}})
        self.assertIn(("speciality", "orcs|inf"), M.uses(facts(), tags(species="orcs", social="slave"), tb))
        self.assertNotIn(("speciality", "orcs|inf"),
                         M.uses(facts(), tags(species="orcs", social="slave", nation="Big Beast"), tb))
