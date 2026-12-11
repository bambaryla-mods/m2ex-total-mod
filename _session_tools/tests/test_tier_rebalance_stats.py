"""Task 3 (docs/superpowers/plans/2026-12-07-tier-rebalance.md): level table, lean, men, hit points, price.

Anchors and targets name a weapon by what it is, not by its line in the unit file:
m_* the main melee weapon, r_atk the ranged weapon, s_* the second melee weapon."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tier_rebalance import stats as S

ANCHOR = {"sword": dict(m_atk=26, m_chg=10, r_atk=17, arm=20, dfn=14, shd=8, mor=24),
          "spear": dict(m_atk=20, m_chg=10, arm=20, dfn=14, shd=8, mor=24),
          "bow":   dict(m_atk=14, m_chg=4, r_atk=12, arm=10, dfn=10, shd=0, mor=20),
          "cav":   dict(m_atk=16, m_chg=26, s_atk=22, s_chg=8, arm=14, dfn=15, shd=17, mor=22)}
CAL = {"step": {"atk": 7, "missile": 3, "chg": 2, "def": 7, "mor": 3}, "lean_cap": 0.15, "royal_hp": 1}
PEER = {"m_atk": 26, "def": 42}


def row(role="sword", tier="prof", level=2, size=1.0, cavalry=False, pri_ranged=False, **kw):
    return dict(dict(skip="", monster=False, hp_drop=False, tier=tier, level=level, size=size, cavalry=cavalry,
                     role=role, pri_ranged=pri_ranged), **kw)


def orig(pri=(26, 10), sec=(0, 0), dfn=(20, 14, 8), **kw):
    return dict(dict(men=60, hp=1, pri_atk=pri[0], pri_chg=pri[1], sec_atk=sec[0], sec_chg=sec[1], arm=dfn[0],
                     dfn=dfn[1], shd=dfn[2], mor=20, cost=900, upkeep=300, custom=900, lock_morale=False), **kw)


def total_def(out):
    return out["arm"] + out["dfn"] + out["shd"]


class TestTarget(unittest.TestCase):
    def test_anchor_level_is_identity(self):
        for role in ANCHOR:
            t = S.target(ANCHOR, role, 2, CAL)
            self.assertEqual({k: t[k] for k in ANCHOR[role]}, ANCHOR[role])

    def test_one_tier_up_and_down(self):
        up, dn = S.target(ANCHOR, "sword", 3, CAL), S.target(ANCHOR, "sword", 1, CAL)
        self.assertEqual((up["m_atk"], up["mor"], total_def(up)), (33, 27, 49))
        self.assertEqual((dn["m_atk"], dn["mor"], total_def(dn)), (19, 21, 35))

    def test_missile_step_and_melee_sidearm(self):
        up = S.target(ANCHOR, "bow", 3, CAL)
        self.assertEqual((up["r_atk"], up["m_atk"]), (15, 21))

    def test_floor(self):
        low = S.target(ANCHOR, "sword", -1.5, CAL)
        self.assertEqual(low["m_atk"], 2)                   # 26 - 3.5 * 7 = 1.5, rounded half up
        self.assertEqual(S.target(ANCHOR, "sword", -4, CAL)["m_atk"], 1)
        self.assertGreaterEqual(min(low["arm"], low["dfn"], low["shd"]), 0)

    def test_second_weapon_follows_the_main_one_when_the_role_has_no_anchor_for_it(self):
        t = S.target(ANCHOR, "sword", 3, CAL)
        self.assertEqual((t["s_atk"], t["s_chg"]), (33, 12))
        self.assertEqual(S.target(ANCHOR, "cav", 3, CAL)["s_atk"], 29)

    def test_role_without_a_thrown_anchor_has_no_ranged_target(self):
        self.assertNotIn("r_atk", S.target(ANCHOR, "spear", 2, CAL))


class TestLayout(unittest.TestCase):
    def test_which_line_holds_what(self):
        self.assertEqual(S.layout(orig(), False), {"m": "pri", "r": None, "s": None})
        self.assertEqual(S.layout(orig(sec=(12, 3)), False), {"m": "pri", "r": None, "s": "sec"})      # lance + sword
        self.assertEqual(S.layout(orig(sec=(12, 3)), True), {"m": "sec", "r": "pri", "s": None})       # bow or javelin
        self.assertEqual(S.layout(orig(), True), {"m": None, "r": "pri", "s": None})                   # no sidearm
        self.assertEqual(S.layout(orig(pri=(0, 0), sec=(8, 0)), False), {"m": "sec", "r": None, "s": None})

    def test_canon(self):
        c = S.canon(orig(pri=(15, 4), sec=(26, 5)), True)
        self.assertEqual((c["m_atk"], c["m_chg"], c["r_atk"]), (26, 5, 15))
        self.assertNotIn("s_atk", c)
        self.assertNotIn("m_atk", S.canon(orig(), True))
        self.assertEqual(c["def"], 42)
        self.assertNotIn("shd", S.canon(orig(dfn=(5, 5, 0)), False))             # no shield: nothing to average


class TestPlanUnit(unittest.TestCase):
    def test_lean_keeps_total_and_respects_cap(self):
        out = S.plan_unit(orig(pri=(40, 10), dfn=(10, 5, 0)), row(), ANCHOR, PEER, CAL)
        self.assertEqual(out["pri_atk"] + total_def(out), 26 + 34)                # no shield: armour + skill share only
        self.assertEqual(out["pri_atk"], 30)                # +15% of min(26, 34) = 3.9 -> 30
        self.assertEqual(out["shd"], 0)                     # shieldless stays shieldless
        self.assertEqual((out["men"], out["cost"], out["upkeep"]), (60, 1000, 333))
        self.assertNotIn("sec_atk", out)                    # no sidearm: the secondary line is left alone

    def test_a_unit_without_a_shield_gets_no_shield_share(self):
        bare = S.plan_unit(orig(dfn=(24, 17, 0)), row(), ANCHOR, PEER, CAL)
        self.assertEqual((bare["pri_atk"], bare["arm"], bare["dfn"], bare["shd"]), (26, 20, 14, 0))   # 34 of the 42
        self.assertEqual(total_def(S.plan_unit(orig(), row(), ANCHOR, PEER, CAL)), 42)

    def test_defence_shape_moves_only_lean_cap_away_from_the_roles(self):
        out = S.plan_unit(orig(dfn=(30, 3, 3)), row(), ANCHOR, PEER, CAL)        # nearly all armour today
        self.assertEqual(out["pri_atk"] + total_def(out), 26 + 42)
        # role shares .476/.333/.190, the unit's .833/.083/.083: each share moves 0.15 at most, then they are rescaled
        self.assertEqual((out["pri_atk"], out["arm"], out["dfn"], out["shd"]), (28, 28, 8, 4))
        even = S.plan_unit(orig(dfn=(0, 8, 2)), row(), ANCHOR, PEER, CAL)        # no armour at all today
        self.assertGreater(even["arm"], 0)

    def test_degenerate_originals(self):
        o = orig(pri=(0, 0), dfn=(0, 0, 0), men=80, mor=1, cost=0, upkeep=0, custom=0, lock_morale=True)
        out = S.plan_unit(o, row(tier="militia", level=-1.5, size=1.3), ANCHOR, {"m_atk": 0, "def": 0}, CAL)
        self.assertEqual((out["men"], out["cost"], out["pri_atk"]), (104, 150, 2))
        self.assertNotIn("mor", out)

    def test_monster_and_skip(self):
        self.assertEqual(S.plan_unit({}, row(tier="royal", level=4, skip="siege"), ANCHOR, {}, CAL), {})
        self.assertEqual(S.plan_unit({}, row(tier="royal", level=4, monster=True), ANCHOR, {}, CAL), {})

    def test_tanarukk_hit_points(self):
        out = S.plan_unit(orig(pri=(34, 21), dfn=(15, 19, 0), hp=2, men=35), row(size=1.5, hp_drop=True), ANCHOR,
                          {"m_atk": 34, "def": 34}, CAL)
        self.assertEqual((out["hp"], out["men"]), (1, 90))

    def test_royal_lever_and_untouched_hit_points(self):
        o, r = orig(hp=2), row(tier="royal", level=4)
        self.assertNotIn("hp", S.plan_unit(o, r, ANCHOR, PEER, CAL))                 # nobody said to drop it
        self.assertEqual(S.plan_unit(o, r, ANCHOR, PEER, dict(CAL, royal_hp=2))["hp"], 2)

    def test_missile_unit_leans_on_its_sidearm(self):
        o = orig(pri=(11, 2), sec=(30, 4), dfn=(5, 5, 0), cost=600, upkeep=600, custom=600)
        out = S.plan_unit(o, row("bow", pri_ranged=True), ANCHOR, {"m_atk": 14, "def": 20}, CAL)
        self.assertEqual(out["pri_atk"], 12)                # the bow itself is not leaned
        self.assertNotIn("pri_chg", out)                    # a ranged line's charge is not ours
        self.assertEqual(out["sec_atk"] + total_def(out), 14 + 20)
        self.assertEqual(out["sec_atk"], 16)                # +15% of min(14, 20) = 2.1 -> 16
        self.assertEqual(out["sec_chg"], 4)
        self.assertEqual(out["upkeep"], 1000)               # upkeep share capped at 1.0

    def test_missile_unit_without_a_sidearm(self):
        out = S.plan_unit(orig(pri=(11, 2), dfn=(5, 5, 0)), row("bow", pri_ranged=True), ANCHOR, {}, CAL)
        self.assertEqual((out["pri_atk"], total_def(out)), (12, 20))
        self.assertNotIn("sec_atk", out)

    def test_unit_without_a_primary_weapon_keeps_that_line(self):
        o = orig(pri=(0, 0), sec=(8, 0), dfn=(5, 5, 0))                           # "stat_pri no": spiders
        out = S.plan_unit(o, row(tier="royal", level=3, size=1.3, cavalry=True), ANCHOR, PEER, CAL)
        self.assertNotIn("pri_atk", out)
        self.assertNotIn("pri_chg", out)
        self.assertEqual(out["sec_atk"] + total_def(out), 73)   # the sword target (33 + 49 * 34/42), on its only weapon

    def test_javelin_thrower_fights_with_its_second_line(self):
        o = orig(pri=(15, 4), sec=(26, 4), dfn=(22, 13, 20))                      # Hastati: pilum, then sword
        out = S.plan_unit(o, row(pri_ranged=True), ANCHOR, PEER, CAL)
        self.assertEqual(out["sec_atk"] + total_def(out), 26 + 42)                # the sword carries the melee target
        self.assertEqual(out["sec_atk"], 23)                # leans to defence: -0.118 * 26 = -3.07
        self.assertEqual(out["sec_chg"], 10)
        self.assertEqual(out["pri_atk"], 17)                # the pilum takes the thrown-weapon target
        self.assertNotIn("pri_chg", out)

    def test_thrower_in_a_role_with_no_thrown_anchor_keeps_its_missile(self):
        o = orig(pri=(15, 4), sec=(20, 4))
        out = S.plan_unit(o, row("spear", pri_ranged=True), ANCHOR, {"m_atk": 20, "def": 42}, CAL)
        self.assertNotIn("pri_atk", out)
        self.assertEqual(out["sec_atk"] + total_def(out), 20 + 42)

    def test_lance_and_sword(self):
        o = orig(pri=(15, 29), sec=(31, 9), dfn=(14, 15, 17))
        out = S.plan_unit(o, row("cav", tier="elite", level=3, cavalry=True), ANCHOR,
                          {"m_atk": 15, "def": 46}, CAL)
        self.assertEqual((out["pri_atk"], out["pri_chg"]), (23, 28))              # 16 + 7, 26 + 2; no lean (ratio 1)
        self.assertEqual((out["sec_atk"], out["sec_chg"]), (29, 10))              # 22 + 7, 8 + 2
        self.assertEqual(total_def(out), 46 + 7)
        self.assertEqual(out["men"], 29)

    def test_second_melee_weapon_in_a_role_with_no_anchor_for_it(self):
        out = S.plan_unit(orig(pri=(19, 7), sec=(12, 3)), row("spear"), ANCHOR, {"m_atk": 19, "def": 42}, CAL)
        self.assertEqual((out["sec_atk"], out["sec_chg"]), (20, 10))              # as the main weapon's target


if __name__ == "__main__":
    unittest.main()
