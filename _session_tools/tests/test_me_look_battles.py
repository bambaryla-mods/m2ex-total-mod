"""Look-check historical battles (me_build/look_battles.py): every unit is owned by its faction, at most 20 per army,
Arnor's battle pairs each original with its DaC clone."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))


class TestLookBattles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import look_battles as lb
        cls.lb = lb
        cls.B = lb.plan()
        cls.own = lb.ownership()

    def test_battles(self):
        self.assertEqual(len(self.B), 17)
        covered = {f for b in self.B for f, _ in b["sides"]}       # every faction with changed units has a battle
        import json
        P = json.load(open(os.path.join(HERE, "..", "me_build", "roster_plan.json"), encoding="utf-8"))
        changed = {f for f, v in P["factions"].items()
                   if v["replace"] or any(t.startswith("me_") and o[:1] == [f] for t, o in self.own.items())}
        self.assertEqual(sorted(changed - covered), [])
        for b in self.B:
            self.assertEqual(len(b["sides"]), 2, b["name"])
            for fac, units in b["sides"]:
                self.assertTrue(0 < len(units) <= 20, (b["name"], fac, len(units)))
                for t, armour in units:
                    self.assertIn(fac, self.own[t], (b["name"], fac, t))

    def test_no_ships(self):
        """ME_Look_9 crashed: 'Ships not implemented for battlemap battles' (Rohan's dragon boat and longboat)."""
        B = self.lb._blocks()
        ships = [(b["name"], t) for b in self.B for _, us in b["sides"] for t, _ in us
                 if re.search(r"(?m)^category[ \t]+ship", B[t])]
        self.assertEqual(ships, [])

    def test_arnor_pairs(self):
        arnor = [u for b in self.B for fac, us in b["sides"] if fac == "arnor" for u, _ in us]
        for t in arnor:
            if t.endswith(" me"):
                self.assertIn(t[:-3], arnor)

    def test_arnor_shows_every_upgrade_look(self):
        """Each look-check upgrade unit appears once per armour level, at that level."""
        import arnor_lookcheck as al
        arnor = [u for fac, us in self.B[0]["sides"] if fac == "arnor" for u in us]
        for t, looks in al.UPGRADE.items():
            self.assertEqual(len([a for u, a in arnor if u == t]), len(looks), t)
        self.assertRegex(self.lb.descr_battle(self.B[0]), r"(?m)^unit\t+aum Arnor Heavy MAA\t+soldiers \d+ exp 0 armour 5 ")

    def test_text_written_for_each(self):
        for b in self.B:
            self.assertRegex(self.lb.descr_battle(b), rf"(?m)^battle\t+{b['name']}\s*$")


if __name__ == "__main__":
    unittest.main()
