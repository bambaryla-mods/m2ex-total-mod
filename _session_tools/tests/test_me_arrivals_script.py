"""ME plan 3, Task 4 (static): arrivals.nut is loaded as a CORE module and uses the proven revival technique.
The compile check is the next launch's log (Task 6)."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.abspath(os.path.join(HERE, "..", "..", "script"))


class TestArrivalsScript(unittest.TestCase):
    def setUp(self):
        self.src = open(os.path.join(SCRIPT, "ss63", "arrivals.nut"), encoding="utf-8").read()

    def test_core_module(self):
        main = open(os.path.join(SCRIPT, "main.nut"), encoding="utf-8").read()
        core = re.search(r"const CORE_MODULES = \[(.*?)\]", main, re.S).group(1)
        self.assertIn('"ss63.arrivals"', core)

    def test_technique(self):
        for k in ("Spawn.spawnNear", "Spawn.fill", "isHorde = true", "isHorde = false", "changeOwner", "aiLabel",
                  "setLeader", 'require("ss63.arrivals_data")', 'U.saved("arrivals"', "canEndTurn", "lastRun",
                  'require("ss63.tanarukk_fix").apply()', "createGarrisonArmy", "garrison(s, d)",
                  'require("ss63.forest_war").apply('):
            self.assertIn(k, self.src, k)

    def test_rise_and_settle_on_separate_turns(self):
        self.assertRegex(self.src, r"else if \(turn > job\.at\)\s*\n\s*settle\(")

    def test_full_surge_spawn_fallback(self):
        """24 Hell stacks / 12 Tanarukk stacks: a crowded home falls back to a wider ring around the capital"""
        self.assertRegex(self.src, r"if \(army == null && fallback != at\)[^\n]*\n\s*army = Spawn\.spawnNear\(f, fallback\.tileX, fallback\.tileY, gen, \{[^}]*radius = 12")

    def test_the_engine_wakes_an_arriver(self):
        """2026-12-21 crash: a sleeping faction woken by hand (status = 0) has no AI; only a spawn while it sleeps makes one"""
        rise = re.search(r"\nfunction rise\(.*?\n}", self.src.replace("\r", ""), re.S).group(0)
        self.assertNotRegex(rise, r"f\.status = ")
        self.assertIn("f.ai == null", rise)

    def test_old_saves_get_their_ai(self):
        heal = re.search(r"\nfunction healAI\(.*?\n}", self.src.replace("\r", ""), re.S).group(0)
        self.assertLess(heal.index("f.status = 3"), heal.index("Spawn.spawnNear"))
        self.assertIn('U.onMapReady("arrivals_ai", healAI)', self.src)

    def test_no_backspace(self):
        self.assertNotIn(chr(8), self.src)


if __name__ == "__main__":
    unittest.main()
