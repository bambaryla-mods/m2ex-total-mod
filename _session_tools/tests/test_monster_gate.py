"""No trolls, Olog-hai or other monsters before turn 85 (monster_gate.py, script/ss63/monster_gate.nut)."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import monster_gate as G
import test_live_units as L


class MonsterGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        L.LiveUnits.setUpClass()
        cls.B = L.LiveUnits.B
        cls.S = G.stand_ins()

    def owners(self, t):
        return set(L.field(self.B[t], "ownership"))

    def hp(self, t):
        return int(L.field(self.B[t], "stat_health")[0])

    def test_files_hold_no_early_monster(self):
        for rel, _old, _new, notes in G.work():
            self.assertEqual(notes, [], rel)

    def test_the_tool_sees_an_open_line(self):
        turns, first = G.event_turns(), G.open_turn()
        line = '        recruit_pool "Snow Trolls"  0   0.05   1  0  requires factions { dominion, }%s\r\n'
        for gate, want in (("", 1), (" and event_counter ESC_ANGMAR 1", 1), (" and event_counter ESC_MORDOR 1", 0),
                           (" and event_counter ESC_DOMINION 1", 0)):
            new, notes = G.edb(line % gate, self.S, turns, first)
            self.assertEqual(len(notes), want, gate)
            self.assertEqual(G.edb(new, self.S, turns, first)[1], [], gate)
        swapped, notes = G.strat("unit\t\tBattle Trolls\t\t\t\texp 1 armour 0 weapon_lvl 0\r\n", self.S)
        self.assertEqual(swapped, "unit\t\t2handed Orcs\t\t\t\texp 1 armour 0 weapon_lvl 0\r\n")
        self.assertEqual(len(notes), 1)

    def test_stand_ins_fit(self):
        """an ordinary unit that every owner of the monster may field"""
        for m, s in self.S.items():
            self.assertIn(m, self.B)
            self.assertIn(s, self.B)
            self.assertNotIn(s, self.S)
            self.assertLess(self.hp(s), 2, s)
            self.assertLessEqual(self.owners(m), self.owners(s), f"{m} -> {s}")

    def test_every_monster_is_listed(self):
        """a new big creature on foot must get a stand-in"""
        left = [t for t in self.B if self.hp(t) >= 3 and L.field(self.B[t], "category")[0] in ("infantry", "monster")
                and self.owners(t) - {"slave"} and t not in self.S]
        self.assertEqual(left, [])

    def test_scripts_use_the_gate(self):
        for f in ("spawn", "castles", "start_garrisons", "start_move"):
            self.assertIn("ss63.monster_gate", G.read(f"script/ss63/{f}.nut"), f)

    def test_invasions_wait(self):
        src = G.read("script/ss63/invasion_rosters.nut")
        for n, rest in re.findall(r'\{ n = "([^"]+)"([^}]*)\}', src):
            if n in self.S:
                d = re.search(r"d = (\d+)", rest)
                self.assertTrue(d and int(d[1]) >= G.open_turn(), n)


if __name__ == "__main__":
    unittest.main()
