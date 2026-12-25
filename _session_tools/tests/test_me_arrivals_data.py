"""ME plan 3, Task 1: the arrival table (me_build/gen_me_arrivals.py -> script/ss63/arrivals_data.nut)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "map"))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))          # first: me_build/gen_me_arrivals, not the old one
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(SS, "script", "ss63", "arrivals_data.nut")
REGIONS = os.path.join(SS, "data", "world", "maps", "base", "descr_regions.txt")
AIDB = os.path.join(SS, "data", "descr_campaign_ai_db_ex.xml")
STRAT = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
sys.path.insert(0, os.path.join(HERE, "..", "map", "world_sat"))
import faction_moves as fm                                         # homes moved with the faction moves (2026-12-18)
_MOVES = fm.load()
# armies: the full old surge (user 2026-11-25); Rhudaur has none and keeps the 4-army package.
# homes: the arrivers' ARRIVE regions and Rhudaur's realm home (Hudson Bay), from ws_stage/faction_moves.json
WANT = {"tanarukk": (205, _MOVES["arrive"]["tanarukk"], 12, 1000000),
        "europa": (350, _MOVES["arrive"]["europa"], 9, 750000),
        "imperium": (450, _MOVES["arrive"]["imperium"], 14, 1500000),
        "rhudaur": (450, _MOVES["home"]["rhudaur"], 4, 1000000),
        "hell": (555, ["Deep_Far_Harad", "Deep_Haradwaith", "Deep_Far_Desert"], 24, 3000000)}
PRESENT = {"rhudaur"}                                              # holds its homes from turn 0 (2026-12-18)


def settlements():
    out, prov = set(), None
    for l in open(REGIONS, encoding="latin-1"):
        if not l.strip() or l.lstrip().startswith(";"):
            continue
        if not l[0].isspace():
            prov = l.strip(); first = True; continue
        if first and not l.strip().startswith("legion"):
            out.add(l.strip()); first = False
    return out


class TestArrivalsData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_me_arrivals as ga
        cls.ga = ga
        cls.data = ga.read_data(DATA) if os.path.exists(DATA) else None

    def test_file_exists(self):
        self.assertTrue(os.path.exists(DATA), DATA)

    def test_table(self):
        self.assertIsNotNone(self.data)
        self.assertEqual(sorted(self.data), sorted(WANT))
        sett = settlements()
        for f, (turn, homes, armies, money) in WANT.items():
            d = self.data[f]
            self.assertEqual(d["turn"], turn, f)
            self.assertEqual(d["homes"], homes, f)
            self.assertEqual(d["capital"], homes[0], f)
            self.assertEqual(d["armies"], armies, f)
            self.assertEqual(d["money"], money, f)
            for h in homes + d["landings"]:
                self.assertIn(h, sett, (f, h))

    def test_landings(self):
        """every arriver lands in six other places too, none of them a home or landing of another"""
        for f, d in self.data.items():
            self.assertEqual(len(set(d["landings"])), 6, f)
        every = sum((d["landings"] + d["homes"] for d in self.data.values()), [])
        self.assertEqual(len(every), len(set(every)))

    def test_present(self):
        """only Rhudaur holds its homes from turn 0 (descr_strat gives it those settlements); the rest arrive landless"""
        self.assertEqual({f for f, d in self.data.items() if d["present"]}, PRESENT)
        strat = open(STRAT, encoding="latin-1").read()
        for f in WANT:
            sec = re.search(r"(?ms)^faction\t%s,.*?(?=^faction\t|\Z)" % f, strat).group(0)
            held = re.findall(r"(?m)^\s*region\s+(\S+)_Province", sec)
            if f in PRESENT:
                self.assertEqual(sorted(held), sorted(self.data[f]["homes"]), f)
            else:
                self.assertEqual(held, [], f)

    def test_stacks_owned(self):
        own = self.ga.ownership()
        for f, d in self.data.items():
            self.assertLessEqual(len(d["stacks"]), d["armies"], f)
            self.assertTrue(d["top"], f)
            for u in sum(d["stacks"], []) + d["top"]:
                self.assertIn(f, own.get(u, ()), (f, u))
            for st in d["stacks"]:
                self.assertLessEqual(len(st), 20, f)

    def test_surges_folded(self):
        """the four old surges feed their stacks and AI labels; Rhudaur has none"""
        mon = self.ga.surge_monitors(live_only=False)          # retired (commented) by plan 3 Task 2
        self.assertEqual(sorted(mon), ["europa", "hell", "imperium", "tanarukk"])
        for f, m in mon.items():
            self.assertEqual(self.data[f]["stacks"], m["stacks"][:self.data[f]["armies"]], f)
            self.assertEqual(self.data[f]["surgeLabel"], m["label"], f)
            self.assertEqual(self.data[f]["surgeTurns"], m["back"] - self.data[f]["turn"], f)
        self.assertEqual(self.data["rhudaur"]["stacks"], [])

    def test_labels_exist(self):
        xml = open(AIDB, encoding="latin-1").read()
        for f, d in self.data.items():
            for lab in (d["label"], d["surgeLabel"]):
                self.assertIn(f'<faction_ai_label name="{lab}">', xml, (f, lab))

    def test_rhudaur_war_with_all(self):
        d = self.data["rhudaur"]
        self.assertTrue(d["warAll"])
        xml = open(AIDB, encoding="latin-1").read()
        block = re.search(r'<faction_ai_label name="%s">(.*?)</faction_ai_label>' % d["surgeLabel"], xml, re.S).group(1)
        never = set(re.findall(r"<!-- NEVER ALLY (\w+) -->", block))
        self.assertGreaterEqual(len(never), 30, sorted(never))
        for f in WANT:
            if f != "rhudaur":
                self.assertFalse(self.data[f]["warAll"], f)


if __name__ == "__main__":
    unittest.main()
