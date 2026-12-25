"""ME plan 1, Task 1.2c: merge DaC skeletons + their clips into SS6.3's compiled animation DB (me_build/anim_merge_dac.py)."""
import os, sys, json, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))

AUDIT = ["DaC_Nazg-hai_no_def_no_knock", "EB_Slinger", "EUR_Dwarf_Flail", "EUR_Troll_Mace_XL", "EUR_Trollmen_Spears",
         "EUR_Yak_Crossbow_riders", "MTW2_Goblin_Fast_Knifeman", "MTW2_Mace_no_stun", "Warhammer_Droyshki",
         "fs_gorgoroth_beast_rider", "Reforged_Drum_Troll_Slow_Mace"]
MOUNT = ["EUR_Heavy_Yak", "EUR_Warg", "EUR_Yak_Crossbowplatform", "MTW2_Wolf", "fs_gorgoroth_beast", "lotr_troll"]


class TestAnimMerge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import anim_merge_dac as am
        cls.am = am
        cls.P = json.load(open(os.path.join(HERE, "..", "me_build", "roster_plan.json"), encoding="utf-8"))

    @need("DAC")
    def test_required_covers_audit(self):
        req = {s.lower() for s in self.am.required_skeletons(self.P)}
        for s in AUDIT + MOUNT:
            self.assertIn(s.lower(), req)

    @need("DAC")
    def test_merge_plan_complete(self):
        mp = self.am.merge_plan(AUDIT + MOUNT)
        self.assertEqual(mp["missing_clips"], [])
        self.assertEqual({s.lower() for s in mp["skeletons"] + mp["already"]}, {s.lower() for s in AUDIT + MOUNT})

    @need("DAC")
    def test_unknown_skeleton(self):
        with self.assertRaises(KeyError):
            self.am.merge_plan(["No_Such_Skeleton_ME"])


if __name__ == "__main__":
    unittest.main()
