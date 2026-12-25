"""ME plan 1, Task 2.3: the Ondonti swap (me_build/ondonti_swap.py), checked on the LIVE files after apply."""
import os, re, sys, json, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
SD = os.path.join(HERE, "..", "..", "data")
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
OLD_ONLY = ["Snaga Band", "Goblin Spears", "Orc Fellers", "Orc Halberd", "Heavy Orcs", "Goblin Trackers", "Angmar Sword Host",
            "Angmar Warlords", "Angmar Axe Host", "Angmar Bow Host", "Angmar Spear Host", "Ondonti Bandolet Host",
            "Ondonti Rocket Launcher"]


def blocks():
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m:
            out[m.group(1)] = b
    return out


def own(b):
    return [x.strip() for x in (re.search(r"(?m)^ownership[ \t]+([^;\r\n]*)", b) or [0, ""])[1].split(",") if x.strip()]


class TestOndonti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.B = blocks()

    def test_snapshot_first(self):
        snap = json.load(open(os.path.join(HERE, "..", "me_build", "ondonti_snapshot.json"), encoding="utf-8"))
        self.assertTrue(snap)
        for k, v in snap.items():
            self.assertRegex(k, r"^[a-z ]+\|(militia|prof|elite)$")
            self.assertEqual(set(v), {"atk", "chg", "arm", "dfn", "mor", "men", "cost"})

    def test_old_units_gone(self):
        for t in OLD_ONLY:
            self.assertNotIn(t, self.B, t)

    def test_pure_orcs(self):
        for t, b in self.B.items():
            if t in ("Mount Gram Marauders", "Mount Gram Raiders"):     # given to the Ondonti by the user (2026-12-02)
                continue
            if "ondonti" in own(b) and len(own(b)) <= 6:
                self.assertTrue(t.startswith(("me_", "gun_")), t)      # gun_ = plan 2 Gundabad gun units (orc crews)
                self.assertNotRegex(b, r"(?i)hillmen|rhudaur", t)
                self.assertNotRegex(b, r"(?m)^soldiers\s", t)        # no mixed human-orc regiment blocks

    def test_shared_kept(self):
        self.assertEqual(own(self.B["Snow Trolls"]), ["dominion"])
        self.assertNotIn("Angmar Bodyguards", self.B)     # deleted 2026-12-02 (comments_batch2.py)
        self.assertNotIn("Heavy Orcs Mercs", self.B)      # Goblin Marauders, deleted 2026-12-08 (rulings6.py)
        self.assertEqual(set(own(self.B["Goblin Spears Mercs"])), {"goblins"})
        self.assertEqual(set(own(self.B["Snaga Band Mercs"])), {"yrch", "goblins"})

    def test_refs_remapped(self):
        files = [os.path.join(CAMP, "descr_strat.txt"), os.path.join(CAMP, "campaign_script.txt"),
                 os.path.join(CAMP, "descr_mercenaries.txt"), os.path.join(SD, "export_descr_buildings.txt"),
                 os.path.join(HERE, "..", "start_garrison_overrides.json")]
        for f in files:
            t = open(f, encoding="latin-1").read()
            for d in OLD_ONLY:
                self.assertIsNone(re.search(r'(?<![\w ])' + re.escape(d) + r'(?=\s*(exp|"|,|\]|\t|\r|$))', t, re.M), (f, d))

    def test_general_is_warg_rider_and_bodyguards_follow(self):
        """The Ondonti general unit is a warg-rider unit (not a wolf pack), and the old bodyguard (Angmar Bodyguards)
        maps to it in start armies."""
        res = json.load(open(os.path.join(SD, "..", "_session_tools", "fixtures", "me_ondonti", "swap_result.json")))
        self.assertIn("warg", res["general_unit"])
        self.assertEqual(res["remap"]["Angmar Bodyguards"], res["general_unit"])

    def test_general_unit_and_tiers(self):
        mine = {t: b for t, b in self.B.items() if t.startswith("me_") and own(b)[:1] == ["ondonti"]}
        self.assertTrue(any("general_unit" in (re.search(r"(?m)^attributes[ \t]+([^;\r\n]*)", b) or [0, ""])[1] for b in mine.values()))
        edb = open(os.path.join(SD, "export_descr_buildings.txt"), encoding="latin-1").read()
        self.assertTrue(all(f'"{t}"' in edb for t in mine), [t for t in mine if f'"{t}"' not in edb][:3])


if __name__ == "__main__":
    unittest.main()
