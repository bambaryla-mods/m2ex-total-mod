"""Task 2 (docs/superpowers/plans/2026-12-07-tier-rebalance.md): byte-safe unit file reader / writer."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tier_rebalance import edu as E

FIX = (
    b"; a header comment\r\n"
    b"type             Alpha Swords\r\n"
    b"dictionary       Alpha_Swords      ; Alpha Swords\r\n"
    b"category         infantry\r\n"
    b"class            heavy\r\n"
    b"soldier          alpha_model, 60, 0, 1\r\n"
    b"attributes       sea_faring, hide_forest, can_withdraw\r\n"
    b"stat_health      1, 0\r\n"
    b"stat_pri         25, 7, no, 0, 0, melee, melee_blade, slashing, sword, 25, 1 ; keep this comment\r\n"
    b"stat_pri_attr    no\r\n"
    b"stat_sec         0, 0, no, 0, 0, no, melee_simple, blunt, none, 25, 1\r\n"
    b"stat_pri_armour  20, 14, 6, metal\r\n"
    b"stat_mental      24, disciplined, trained\r\n"
    b"stat_cost        1, 900, 300, 100, 100, 900, 4, 200\r\n"
    b"ownership        commonwealth, slave\r\n"
    b"\r\n"
    b"type             Mixed Company\n"
    b"dictionary       Mixed_Company\n"
    b"category         infantry        ; a comment;\n"
    b"class            missile\n"
    b"soldiers         50, 0, 1.75\n"
    b"{\n"
    b"    skeleton  some_rifle\n"
    b"}\n"
    b"attributes       sea_faring\n"
    b"stat_health      1, 0\n"
    b"stat_pri         18, 2, musket_bullet, 180, 30, missile, missile_gunpowder, piercing, none, 25, 1\n"
    b"stat_pri_attr    ap\n"
    b"stat_sec         12, 3, no, 0, 0, melee, melee_blade, slashing, sword, 25, 1\n"
    b"stat_pri_armour  8, 9, 0, leather\n"
    b"stat_mental      20, normal, trained\n"
    b"stat_cost        1, 600, 200, 100, 100, 600, 4, 150\n"
    b"ownership        commonwealth\n"
    b"\n"
    b"type             Beta Riders\n"
    b"dictionary       Beta_Riders\n"
    b"category         cavalry;\n"
    b"class            heavy\n"
    b"soldier          beta_model, 30, 0, 1\n"
    b"mount            heavy horse\n"
    b"attributes       sea_faring, general_unit\n"
    b"stat_health      2, 3\n"
    b"stat_pri         15, 29 no, 0, 0, melee, melee_blade, piercing, spear, 60, 1\n"
    b"stat_pri_attr    no\n"
    b"stat_sec         31, 9, no, 0, 0, melee, melee_blade, piercing, sword, 15, 1\n"
    b"stat_pri_armour  13, 12, 34, metal\n"
    b"stat_mental      40, impetuous, highly_trained, lock_morale\n"
    b"stat_cost        1, 0, 0, 100, 100, 0, 4, 0\n"
    b"ownership        undead, slave\n"
)


class TestEdu(unittest.TestCase):
    def test_parse(self):
        us = {u["type"]: u for u in E.units(FIX)}
        self.assertEqual(us["Alpha Swords"]["men"], 60)
        self.assertEqual(us["Mixed Company"]["men"], 50)
        self.assertEqual((us["Alpha Swords"]["pri"]["atk"], us["Alpha Swords"]["arm"], us["Alpha Swords"]["shd"]), (25, 20, 6))
        self.assertTrue(us["Beta Riders"]["lock_morale"])
        self.assertEqual((us["Beta Riders"]["category"], us["Beta Riders"]["hp"], us["Beta Riders"]["pri"]["chg"]), ("cavalry", 2, 29))
        self.assertEqual(us["Mixed Company"]["pri"]["missile"], "musket_bullet")
        self.assertEqual(us["Beta Riders"]["own"], ["undead", "slave"])
        self.assertEqual(E.owned(us["Alpha Swords"]),
                         dict(men=60, hp=1, pri_atk=25, pri_chg=7, sec_atk=0, sec_chg=0, arm=20, dfn=14, shd=6, mor=24,
                              cost=900, upkeep=300, custom=900))

    def test_rewrite_changes_only_named_numbers(self):
        out = E.rewrite(FIX, {"Alpha Swords": {"men": 80, "pri_atk": 18, "cost": 300}})
        us = {u["type"]: u for u in E.units(out)}
        self.assertEqual((us["Alpha Swords"]["men"], us["Alpha Swords"]["pri"]["atk"], us["Alpha Swords"]["cost"]), (80, 18, 300))
        self.assertEqual(us["Alpha Swords"]["pri"]["chg"], 7)
        self.assertEqual(out.count(b"\r\n"), FIX.count(b"\r\n"))
        self.assertIn(b"; keep this comment", out)
        self.assertEqual(E.rewrite(FIX, {}), FIX)

    def test_rewrite_mixed_soldiers_and_every_owned_field(self):
        new = dict(men=39, hp=1, pri_atk=21, pri_chg=3, sec_atk=14, sec_chg=4, arm=9, dfn=10, shd=1, mor=22,
                   cost=1000, upkeep=333, custom=1000)
        out = E.rewrite(FIX, {"Mixed Company": new})
        us = {u["type"]: u for u in E.units(out)}
        self.assertEqual(E.owned(us["Mixed Company"]), new)
        self.assertIn(b"soldiers         39, 0, 1.75\n", out)
        self.assertEqual(E.owned(us["Alpha Swords"]), E.owned({u["type"]: u for u in E.units(FIX)}["Alpha Swords"]))

    def test_live_file_round_trips(self):
        data = E.read()
        self.assertEqual(E.rewrite(data, {}), data)
        us = E.units(data)
        self.assertGreater(len(us), 2100)
        self.assertEqual([u["type"] for u in us if u["men"] <= 0 and u["category"] not in ("ship",)], [])
        same = {u["type"]: E.owned(u) for u in us[:300]}
        self.assertEqual(E.rewrite(data, same), data)          # writing a unit's own values back changes nothing


if __name__ == "__main__":
    unittest.main()
