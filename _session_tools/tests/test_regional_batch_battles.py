"""Regional batch Task 6: all historical battles out, the regional look battles in (checked on a temp copy)."""
import os, sys, shutil, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()
CUSTOM = os.path.join("data", "world", "maps", "battle", "custom")
TXT = os.path.join("data", "text", "battle_descriptions.txt")


def temp_root():
    root = tempfile.mkdtemp(prefix="rb_battles_")
    c = os.path.join(root, CUSTOM)
    os.makedirs(c)
    src = os.path.join(SD, "world", "maps", "battle", "custom", "AlpineRedux")
    if not os.path.isdir(src):                         # after the real --battles --apply it lives in the backup
        src = os.path.join(SD, "..", "_session_tools", "fixtures", "AlpineRedux")
    shutil.copytree(src, os.path.join(c, "AlpineRedux"))
    for name in ("Agincourt", "TW_Look_1"):
        os.makedirs(os.path.join(c, name))
        open(os.path.join(c, name, "descr_battle.txt"), "w").write("x")
    os.makedirs(os.path.join(root, "data", "text"))
    open(os.path.join(root, TXT), "w", encoding="utf-16", newline="").write(
        "¬\r\n{AGINCOURT_TITLE}Agincourt\r\n{AGINCOURT_DESCR}x\r\n{TW_LOOK_1_TITLE}t\r\n{TW_LOOK_1_DESCR}d\r\n{OTHER}keep\r\n")
    return root


TYPES = ["Bohemian Light Spears", "Bohemian Light Swords", "Hungarian Light Spears"] + \
        [f"Bohemian Heavy Lancers"] * 0


class TestBattles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import battles
        cls.b = battles

    def test_only_look_battles_left_and_restore(self):
        root = temp_root()
        try:
            t0 = rd(os.path.join(root, TXT), "utf-16")
            self.b.drop(root)
            self.b.write(root, TYPES)
            left = os.listdir(os.path.join(root, CUSTOM))
            self.assertTrue(left)
            self.assertTrue(all(x.startswith("RB_Look_") for x in left), left)
            txt = rd(os.path.join(root, TXT), "utf-16")
            self.assertNotIn("AGINCOURT", txt)
            self.assertIn("{OTHER}keep", txt)
            self.assertIn("{RB_LOOK_01_TITLE}", txt)
            self.b.restore(root)
            self.assertEqual(sorted(os.listdir(os.path.join(root, CUSTOM))), ["Agincourt", "AlpineRedux", "TW_Look_1"])
            self.assertEqual(rd(os.path.join(root, TXT), "utf-16"), t0)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_other_tools_battles_survive_reapply_and_remove(self):
        """2026-11-29: a re-apply restored battle_descriptions.txt WHOLE from the 11-28 backup and then dropped every
        battle that was not ours - the knightly-orders session's ORD_Look_01..03 and their text lines went with them.
        Re-apply touches only our RB_Look battles/lines; remove brings back only what the first drop moved."""
        root = temp_root()
        try:
            t0 = rd(os.path.join(root, TXT), "utf-16")
            moved = self.b.drop(root)
            self.b.write(root, TYPES)
            c = os.path.join(root, CUSTOM)
            os.makedirs(os.path.join(c, "ORD_Look_01"))
            open(os.path.join(c, "ORD_Look_01", "descr_battle.txt"), "w").write("x")
            p = os.path.join(root, TXT)
            t = rd(p, "utf-16")
            open(p, "w", encoding="utf-16", newline="").write(t + "{ORD_LOOK_01_TITLE}Orders\r\n{ORD_LOOK_01_DESCR}o\r\n")
            self.b.refresh(root, TYPES)
            self.assertIn("ORD_Look_01", os.listdir(c))
            txt = rd(p, "utf-16")
            self.assertIn("{ORD_LOOK_01_TITLE}Orders", txt)
            self.assertEqual(txt.count("{RB_LOOK_01_TITLE}"), 1)
            self.b.undo(root, moved)
            self.assertEqual(sorted(os.listdir(c)), ["Agincourt", "AlpineRedux", "ORD_Look_01", "TW_Look_1"])
            txt = rd(p, "utf-16")
            self.assertIn("{ORD_LOOK_01_TITLE}Orders", txt)
            self.assertNotIn("RB_LOOK", txt)
            for l in t0.splitlines():
                self.assertIn(l, txt.splitlines())
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_flagged_selection(self):
        """user 2026-11-28: remake the look battles with only the units they flagged (look gate edits), the 1648
        Regiments of Foot (head swap) and all cavalry (every horse changed)"""
        import json
        from regional_batch.apply import load_manifest
        M = load_manifest(SS)
        R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))
        sel = self.b.flagged_types(R, M)
        allt = set(M["units"]["types"]) | {s["type"] for s in M["swaps"]["list"]}
        self.assertTrue(set(sel) <= allt)
        self.assertEqual(len(sel), len(set(sel)))
        for must in ("Bohemian Heavy Axes", "Austrian Light Two-Handers", "Florentine Medium Voulges", "Neapolitan Arquebusiers",
                     "Milanese Heavy Swords",          # Regiments of Foot removed 2026-12-03 (late_line)
                     "Serbian Light Swords", "Aragonese Archers"):
            self.assertIn(must, sel)
        self.assertNotIn("Albanian Heavy Archers", sel)            # never flagged, not cavalry
        self.assertLess(len(sel), len(allt))

    def test_battle_has_an_objectives_block(self):
        """in-game check 2026-11-29: without the 'objectives' keyword before the alliance conditions the battle opens
        on an instant 'Draw' results scroll (no fight, no free camera); AlpineRedux, the map's source, has it"""
        import look_battles as lb
        from regional_batch import battles
        bt = battles.plan(["Bavarian Light Spears", "Hungarian Light Spears"])[0]
        L = lb.descr_battle(bt).split("\r\n")
        self.assertIn("objectives", L)
        self.assertEqual(L[L.index("objectives") + 1], "alliance 0")

    def test_every_unit_shown_once(self):
        types = [f"T{i}" for i in range(95)]
        bts = self.b.plan(types)
        shown = [t for bt in bts for _, us in bt["sides"] for t, _ in us]
        self.assertEqual(sorted(shown), sorted(types))
        for bt in bts:
            self.assertEqual([f for f, _ in bt["sides"]], ["commonwealth", "slave"])
            self.assertTrue(all(0 < len(us) <= 20 for _, us in bt["sides"]), bt["name"])


if __name__ == "__main__":
    unittest.main()
