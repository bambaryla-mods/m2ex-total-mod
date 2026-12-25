"""The scripts next to the outposts' building lines (plan 2026-12-18-outposts, Task 9)."""
import glob, os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from outposts import edb, rules

SS = os.path.dirname(os.path.dirname(HERE))
SC = os.path.join(SS, "script", "ss63")
nut = lambda n: open(os.path.join(SC, n), encoding="utf-8").read()
RECRUIT = re.compile(r'^\s*recruit_pool\s+"([^"]+)"\s+\S+\s+([\d.]+)\s+([\d.]+)')


def levels():
    """(chain, level index) -> (level name, its Commonwealth recruit lines in order)"""
    out, chain, names, cur = {}, None, [], None
    for l in edb.read().replace("\r", "").split("\n"):
        if m := re.match(r"building\s+(\S+)", l):
            chain, names, cur = m[1], [], None
        elif (m := re.match(r"\s+levels\s+(.+)", l)) and not names:
            names = m[1].split()
        elif (m := re.match(r"\s+(\S+)\s+(?:city|castle|requires)\b", l)) and m[1] in names:
            cur = (chain, names.index(m[1])); out[cur] = (m[1], [])
        elif cur and (m := RECRUIT.match(l)) and re.search(r"factions \{[^}]*commonwealth", l):
            out[cur][1].append((m[1], float(m[2]), float(m[3])))
    return out


class Boons(unittest.TestCase):
    def test_every_entry_matches_the_building_file(self):
        lv = levels()
        rows = re.findall(r'chain = "(\w+)", level = (\d+), name = "([\w+]+)", units = \[(.*)\] \}', nut("school_boon_data.nut"))
        self.assertGreater(len(rows), 10)
        for chain, i, name, units in rows:
            self.assertIn((chain, int(i)), lv, chain)
            got, lines = lv[(chain, int(i))]
            self.assertEqual(got, name)
            want = [(u, float(r), float(m)) for u, r, m in re.findall(r'\["([^"]+)", ([\d.]+), ([\d.]+)\]', units)]
            self.assertTrue(want and [x[0] for x in lines[-len(want):]] == [x[0] for x in want], name)

    def test_artillery_boons_point_at_the_foundry(self):
        chains = set(re.findall(r'chain = "(\w+)"', nut("school_boon_data.nut")))
        self.assertFalse(chains & {"siege", "castle_siege", "cannon", "castle_cannon"})
        self.assertIn("foundry_siege", chains)


class Scripts(unittest.TestCase):
    def test_old_menu_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(SC, "castle_build_ui.nut")))
        main = open(os.path.join(SS, "script", "main.nut"), encoding="utf-8").read()
        for t in [main] + [open(p, encoding="utf-8").read() for p in glob.glob(SC + "/*.nut")]:
            self.assertNotIn("castle_build_ui", t)
        order = [main.index(f'"ss63.{m}"') for m in ("castles", "outposts", "castle_build", "outpost_turn", "outpost_retrain")]
        self.assertEqual(order, sorted(order))

    def test_rules_agree_with_the_tools(self):
        t = nut("outpost_rules.nut")
        refill = dict(re.findall(r"(\w+) = (\d+)", re.search(r"let REFILL = \{(.+?)\}", t)[1]))
        want = dict(rules.INN_REFILL, m_hamlet=2, m_manor=5, m_palace_complex=10)
        self.assertEqual({k: int(v) for k, v in refill.items()}, want)
        kinds = {m[0]: m[1] for m in re.findall(r'id = "(\w+)".*?upkeep = "([^"]+)"', t)}
        self.assertEqual({k: (0 if v == "none" else int(v.replace(",", ""))) for k, v in kinds.items() if k != "fortress"},
                         {k: v[0] for k, v in rules.MARKERS.items()})
        for k in rules.MARKERS:
            self.assertIn(f'marker = "outpost_{k}_site"', t)

    def test_every_kind_has_a_name(self):
        t = nut("outpost_names.nut")
        places = set(re.findall(r"(\w+) = \[", re.search(r"let WORDS = \{(.+?)\}", t, re.S)[1]))
        kinds = set(re.findall(r'\{ id = "(\w+)"', nut("outpost_rules.nut")))
        self.assertEqual(kinds - places, {"inn", "manor"})   # these two take a surname
        for f in ("build_menu.nut", "castle_build.nut"):
            self.assertIn('require("ss63.outpost_names").proposals(', nut(f), f)

    def test_town_pickers_skip_open_outposts(self):
        for f, n in (("posting.nut", 1), ("reigns.nut", 3), ("taint.nut", 3), ("reward_units.nut", 1), ("sejm.nut", 1), ("hunters.nut", 1), ("fort_recruit.nut", 1)):
            self.assertEqual(nut(f).count('require("ss63.outposts").isOpen(s)'), n, f)
        self.assertRegex(nut("scars.nut"), r"function onEvilTaken[\s\S]{0,200}isMinorSettlement")


if __name__ == "__main__":
    unittest.main()
