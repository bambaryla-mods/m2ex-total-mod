"""ME plan 4, Task 2: every script coordinate moved +100 rows with the map (map/shift_scripts.py), and descr_strat (shifted
in the stage) was not shifted twice."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "map"))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))


@unittest.skip("retired: the 2026-12-17 satellite map replaced the ME map; its Nov backup and +100-row shift no longer exist")
class TestCoords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import shift_scripts as sh
        cls.sh = sh

    def test_every_script_tile_kept_its_terrain(self):
        """A shifted coordinate (x, y) shows on the new map what (x, y-100) showed on the old one; coordinates that
        stood in a removed province are Task 3's (reported, not judged here)."""
        bad = []
        for where, x, y in self.sh.live_coords():
            verdict, info = self.sh.probe(x, y - self.sh.DY)
            if verdict == "bad":
                bad.append((where, x, y, info))
        self.assertEqual(bad[:5], [], len(bad))

    def test_descr_strat_not_shifted_twice(self):
        """Characters kept from the old world stand exactly 100 rows higher than in the pre-install descr_strat."""
        rd = lambda p: open(p, encoding="latin-1").read()
        camp = os.path.join("world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
        pat = re.compile(r"(?m)^character\s+([^,\r\n]+),[^\r\n]*?x (\d+), y (\d+)")
        import place_factions as pf                       # its newly placed characters are not old ones
        keep = lambda t: "".join(s for f, s in pf.sections(t).items() if f not in pf.PLACEMENT)
        old = {m.group(1): (int(m.group(2)), int(m.group(3)))
               for m in pat.finditer(keep(rd(os.path.join(SS, "_session_tools", "fixtures", "me_map", camp))))}
        new = {m.group(1): (int(m.group(2)), int(m.group(3))) for m in pat.finditer(keep(rd(os.path.join(SS, "data", camp))))}
        both = sorted(set(old) & set(new))[:40]
        self.assertTrue(len(both) >= 20, len(both))
        for n in both:
            self.assertEqual(new[n], (old[n][0], old[n][1] + 100), n)

    def test_state_recorded(self):
        import json
        st = json.load(open(os.path.join(SS, "_session_tools", "fixtures", "me_map", "state.json")))
        self.assertTrue(st.get("scripts_shifted"))


if __name__ == "__main__":
    unittest.main()
