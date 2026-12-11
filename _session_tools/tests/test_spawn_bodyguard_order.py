"""army.cpp(2702) 'general' (Fable investigation 2026-11-25, reproduced on demand): a spawn_army block for a named character
whose FIRST unit is mercenary cavalry makes the engine skip that unit as the bodyguard, leaving a plain unit in slot 0 in
front of the general; merging another general into such a stack asserts (Camen, Authari, Curuven, Nori at turn 0).
No named-character spawn_army block with more than one unit may start with a mercenary_unit cavalry unit."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SD = os.path.join(HERE, "..", "..", "data")


class TestSpawnBodyguardOrder(unittest.TestCase):
    def test_no_merc_cavalry_first(self):
        import spawn_bodyguard_order as sb
        units = sb.edu_units()
        bad = [(b["line"], b["name"], b["units"][0]) for b in sb.blocks(sb.rd(sb.SCRIPT))
               if len(b["units"]) > 1 and sb.skipped(units, b["units"][0])]
        self.assertEqual(bad, [])

    def test_known_generals_keep_their_bodyguard(self):
        """the reorder keeps today's real bodyguard (the first unit the engine does not skip)"""
        import spawn_bodyguard_order as sb
        want = {"Camen": "Gondor Spearmen", "Authari": "Dalesmen", "Curuven": "Arnor Militia", "Nori": "Kings Shields"}
        got = {b["name"]: b["units"][0] for b in sb.blocks(sb.rd(sb.SCRIPT)) if b["name"] in want}
        self.assertEqual(got, want)

    def test_revert_roundtrip(self):
        import spawn_bodyguard_order as sb
        t = sb.rd(sb.SCRIPT)
        new, man = sb.reorder(t, sb.edu_units())
        self.assertEqual(sb.unreorder(new, man), t)


if __name__ == "__main__":
    unittest.main()
