"""ME plan 3, Task 2: the five arrivers are landless at turn 0 (live descr_strat) and their old fixed-turn surges are gone
from campaign_script; the Hell pit is back on Deep_Far_Harad."""
import os, re, sys, json, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "map"))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
CAMP = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign")
ARRIVERS = ["tanarukk", "europa", "imperium", "rhudaur", "hell"]
HOLDERS = {"Kalmar": "slave", "Visby": "slave", "Curland": "slave", "Groningen": "slave", "Munster": "slave",
           "Hamburg": "slave", "Havana": "slave", "Cubanacan": "slave", "Santiago_de_Cuba": "slave",
           "Camaguey": "slave", "Nassau": "slave", "Jerusalem": "undead", "Acre": "undead", "Gaza": "undead",
           "Hamar": "forest", "Elverum": "slave", "Deep_Far_Harad": "slave"}


class TestLandless(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import place_factions as pf
        cls.sections = pf.sections(pf.rd(os.path.join(CAMP, "descr_strat.txt")))
        cls.script = open(os.path.join(CAMP, "campaign_script.txt"), encoding="latin-1").read()
        cls.owner = {}
        for f, s in cls.sections.items():
            for r in re.findall(r"(?m)^[ \t]+region\s+(\S+)_Province", s):
                cls.owner[r] = f

    def test_dormant(self):
        for f in ARRIVERS:
            s = self.sections[f]
            self.assertRegex(s, r"(?m)^dead_until_resurrected", f)
            self.assertNotRegex(s, r"(?m)^[ \t]+region\s", f)
            self.assertNotRegex(s, r"(?m)^character", f)        # no character and no character_record
            self.assertNotRegex(s, r"(?m)^relative", f)

    def test_homes_held(self):
        for sett, f in HOLDERS.items():
            self.assertEqual(self.owner.get(sett), f, sett)

    def test_no_live_surge(self):
        live = "\n".join(l for l in self.script.split("\n") if not l.lstrip().startswith(";"))
        for turn, fac in ((205, "tanarukk"), (350, "europa"), (450, "imperium"), (555, "hell")):
            self.assertNotRegex(live, r"if I_TurnNumber = %d\s*\r?\n\s*and I_NumberOfSettlements %s > 0" % (turn, fac), fac)
        for turn, fac in ((245, "tanarukk"), (390, "europa"), (490, "imperium"), (595, "hell")):
            self.assertNotRegex(live, r"if I_TurnNumber = %d\s*\r?\n\s*and I_NumberOfSettlements %s > 0" % (turn, fac), fac)

    def test_hell_pit(self):
        live = [l for l in self.script.split("\n") if not l.lstrip().startswith(";")]
        txt = "\n".join(live)
        self.assertIn("I_SettlementOwner Deep_Far_Harad = hell", txt)
        self.assertNotIn("Olinda", txt)
        for m in re.finditer(r"create_unit (\w+), ([^,]+),", txt[txt.index("I_SettlementOwner Deep_Far_Harad"):][:800]):
            self.assertEqual(m.group(1), "Deep_Far_Harad")

    def test_rebel_home_garrisons_owned_by_rebels(self):
        """start_garrison_data must not hand a rebel-held home a unit only its future owner may field"""
        import gen_me_arrivals as ga
        own = ga.ownership()
        t = open(os.path.join(SS, "script", "ss63", "start_garrison_data.nut"), encoding="utf-8").read()
        for sett, f in HOLDERS.items():
            m = re.search(r'(?m)^\s*"%s"\s*:\s*(.*?)\s*,?\s*$' % sett, t)
            if not m or f != "slave":
                continue
            units = json.loads(m.group(1)) if m.group(1).startswith("[") else [json.loads(m.group(1))]
            for u in units:
                self.assertIn("slave", own.get(u, ()), (sett, u))

    def test_gen_arrivals_still_reads_retired_surges(self):
        import gen_me_arrivals as ga
        self.assertEqual(sorted(ga.surge_monitors(live_only=False)), ["europa", "hell", "imperium", "tanarukk"])


if __name__ == "__main__":
    unittest.main()
