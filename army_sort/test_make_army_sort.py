"""python -m unittest test_make_army_sort   (from army_sort/)"""
import contextlib
import io
import os
import tempfile
import unittest

import make_army_sort as m


def s(x):
    return f"{len(x)} {x}" if x else "0"


def entry(name, skeleton, second="", first=False):
    """One modeldb entry; the first one in a file carries Boost's extra class numbers."""
    x = "0 0 " if first else ""
    tex = " ".join(s(v) for v in ("england", "a b.texture", "n.texture", "s.spr"))
    return (f"{s(name)} 1.12 {x}1 {x}{s('a b.mesh')} 121 {x}1 {x}{tex} 1 {tex} {x}1 {x}{s('None')} {s(skeleton)} "
            f"{s(second)} {x}1 {s('MTW2_Sword_Primary')} 0 -1 0 0 0 0 0 0 {x}\r\n")


HEAD = "22 serialization::archive 3 0 0 0 0 3 0 0 "
BLANK = "5 blank 0 0 0 1 0 0 0 0 0 0 1 " + "0 " * 9 + "1 " + "0 " * 18 + "\r\n"     # as in Stainless Steel 6
MODELS = entry("Pike_Men", "MTW2_Pike") + entry("jav", "MTW2_Javelin", "MTW2_Swordsman")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def unit(name, category="infantry", cls="light", soldier="x", pri="5, 1, no, 0, 0, melee, melee_blade, piercing, none",
         attr="no"):
    return (f"type             {name}   ; a comment\ncategory         {category}\nclass            {cls}\n"
            f"soldier          {soldier}, 60, 0, 1\nstat_pri         {pri}, 25, 1\nstat_pri_attr    {attr}\n\n")


BOW = "5, 1, arrow, 120, 30, missile, missile_mechanical, piercing, none"


class Modeldb(unittest.TestCase):
    def test_both_layouts(self):
        want = {"pike_men": ("MTW2_Pike", ""), "jav": ("MTW2_Javelin", "MTW2_Swordsman")}
        self.assertEqual(m.load_skeletons(HEAD + "\r\n" + BLANK + MODELS), {"blank": ("", ""), **want})
        self.assertEqual(m.load_skeletons(HEAD + entry("horse", "fs_horse", first=True) + MODELS),
                         {"horse": ("fs_horse", ""), **want})

    def test_broken_file_names_the_spot(self):
        with self.assertRaisesRegex(ValueError, "after 'jav'"):
            m.load_skeletons(HEAD + BLANK + MODELS + "9 broken_xx 1 garbage")


class Classify(unittest.TestCase):
    def cat(self, skeletons=None, **kw):
        ((_, block),) = m.unit_blocks(unit("U", **kw))
        return m.classify(block, skeletons or {})

    def test_cavalry(self):
        self.assertEqual(self.cat(category="cavalry", cls="heavy"), "heavy_cav")
        self.assertEqual(self.cat(category="cavalry", cls="missile", pri=BOW), "missile_cav")
        self.assertEqual(self.cat(category="cavalry", pri="8, 2, javelin, 55, 8, thrown, x, piercing, spear"), "missile_cav")

    def test_shooters(self):
        self.assertEqual(self.cat(pri=BOW), "archer")
        self.assertEqual(self.cat(pri=BOW.replace("arrow", "crossbow_bolt")), "crossbow")
        self.assertEqual(self.cat(pri=BOW.replace("missile_mechanical", "missile_gunpowder")), "gun")

    def test_melee_goes_by_skeleton(self):
        for sk, want in [("MTW2_2HSwordsman", "twohand"), ("MTW2_Halberd_Primary", "halberd"), ("MTW2_Spear", "spear"),
                         ("MTW2_Mace", "sword1h"), ("MTW2_Pike", "spearwall")]:
            self.assertEqual(self.cat({"x": (sk, "")}), want, sk)
        self.assertEqual(self.cat({"x": ("MTW2_Javelin", "MTW2_Swordsman")}), "sword1h")
        self.assertEqual(self.cat({"x": ("MTW2_Mace", "")}, attr="spear, long_pike"), "spearwall")

    def test_not_sorted(self):
        self.assertIsNone(self.cat(category="ship"))
        self.assertEqual(self.cat(category="siege"), "artillery")


class Install(unittest.TestCase):
    def run_tool(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            m.main(list(args))
        return out.getvalue()

    def test_dry_run_install_and_overrides(self):
        with tempfile.TemporaryDirectory() as mod:
            os.makedirs(os.path.join(mod, "data", "unit_models"))
            with open(os.path.join(mod, "data", "export_descr_unit.txt"), "w") as fh:
                fh.write(unit("Pikes", soldier="Pike_Men") + unit("Bows", pri=BOW) + unit("Fleet", category="ship"))
            with open(os.path.join(mod, "data", "unit_models", "battle_models.modeldb"), "w", newline="") as fh:
                fh.write(HEAD + BLANK + MODELS)
            dest = os.path.join(mod, "script", "modules", "army_sort")
            self.assertIn("nothing written", self.run_tool(mod))
            self.assertFalse(os.path.exists(dest))
            self.run_tool(mod, "--apply")
            self.assertEqual(sorted(os.listdir(dest)), ["data.nut", "main.nut"])
            data = read(os.path.join(dest, "data.nut"))
            self.assertIn('["Pikes"] = 4,', data)
            self.assertIn('["Bows"] = 8,', data)
            self.assertNotIn("Fleet", data)

            with open(os.path.join(dest, "overrides.txt"), "w") as fh:
                fh.write("; mine\norder: " + ", ".join(reversed(m.CATS)) + "\nBows = gun\nGone = spear\n")
            self.assertIn("does not have: Gone", self.run_tool(mod, "--apply"))
            data = read(os.path.join(dest, "data.nut"))
            self.assertIn('cats = ["artillery", "gun"', data)
            self.assertIn('["Bows"] = 1,', data)

            with open(os.path.join(dest, "overrides.txt"), "w") as fh:
                fh.write("Bows = bowmen\n")
            with self.assertRaisesRegex(SystemExit, "line 1"):
                self.run_tool(mod)


if __name__ == "__main__":
    unittest.main()
