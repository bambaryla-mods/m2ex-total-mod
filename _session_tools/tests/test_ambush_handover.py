"""Assert 'Battle instigation, attacking character faction differs from attacking army faction' (battle.cpp 501, from
GENERAL_AMBUSH::update): evil_marches spawned each ambush stack for the undead/beastmen and handed only the ARMY to the
rebels, so its general stayed undead/beastmen. Now nothing is handed over (2026-11-25)."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
NUT = os.path.abspath(os.path.join(HERE, "..", "..", "script", "ss63", "evil_marches.nut"))


class TestAmbushHandover(unittest.TestCase):
    def test_ambushers_keep_their_own_faction(self):
        """switchFaction to the rebels CRASHES (FACTION::army_swap_faction, report 2026-11-25), like spawnArmy for them;
        so no hand-over at all: the stack and its general stay undead/beastmen (at war with everyone anyway, and pinned
        at their own turn start)"""
        t = open(NUT, encoding="utf-8").read()
        body = t[t.index("function placeAmbushes()"):t.index("function characterOf(")]
        self.assertNotRegex(body, r"\.switchFaction\(")          # (the comment may name it; no call)
        self.assertNotIn("army.faction = rebels", body)

if __name__ == "__main__":
    unittest.main()
