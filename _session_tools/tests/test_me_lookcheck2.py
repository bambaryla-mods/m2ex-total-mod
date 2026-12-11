"""User gun look-check round 2 (2026-11-25): Thorns' battle captain wore the Polish captain texture; Blue-Crag's cannon
had a mace-orc infantry officer among its crew."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "unit_models"), os.path.join(HERE, "..", "me_build")]
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))


class TestLookCheck2(unittest.TestCase):
    def test_thorns_captain_not_polish(self):
        import modeldb as mdb
        E = {e["name"].lower(): e for e in mdb.parse(open(os.path.join(SD, "unit_models", "battle_models.modeldb"),
                                                         encoding="latin-1", newline="").read())[2]}
        dc = open(os.path.join(SD, "descr_character.txt"), encoding="latin-1").read()
        typ, fac = None, None
        model = {}
        for l in dc.split("\n"):
            m = re.match(r"type\s+(.*?)\s*$", l)
            typ = m.group(1) if m else typ
            m = re.match(r"faction\s+(\S+)", l)
            fac = m.group(1) if m else fac
            m = re.match(r"battle_model\s+(\S+)", l)
            if m:
                model[(typ, fac)] = m.group(1)
        for f in ("thorns", "amroth"):                      # their captains wore Northern_Captain = Polish texture
            e = E[model[("general", f)].lower()]
            row = next(r for r in e["tex"] if r[0] == f)
            self.assertNotIn("poland", row[1].lower(), f)
            self.assertEqual(model[("general", f)], model[("named character", f)], f)

    def test_bluecrag_crew_is_an_orc_not_a_goblin(self):
        """user: 'blue crag cannon was an issue with the animation of the crew, not officer' - goblin meshes on the
        human crew skeleton; the officer stays (NO_CREW_OFFICERS emptied again)"""
        import guns_plan as gpn
        self.assertNotIn("bluecrag", gpn.DAC_CREWS)
        self.assertEqual(gpn.CREW_MODEL["bluecrag"][0], "me_swords_rath")
        self.assertEqual(gpn.NO_CREW_OFFICERS, set())

if __name__ == "__main__":
    unittest.main()
