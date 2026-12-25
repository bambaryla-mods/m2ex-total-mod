"""Regional batch Task 3: new units (EDU blocks, text, cards) for the 14 nations + the Regiment of Foot pairs."""
import os, re, sys, json, shutil, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()


def temp_root():
    """A throw-away SS6.3 root with copies of the files the units area writes."""
    from regional_batch import units
    from regional_batch.apply import load_manifest
    root = tempfile.mkdtemp(prefix="rb_units_")
    os.makedirs(os.path.join(root, "data", "text"))
    # the pre-batch state, even after the real SS6.3 got --units --apply
    open(os.path.join(root, "data", "export_descr_unit.txt"), "w", encoding="latin-1", newline="").write(
        units.strip_tail(rd(os.path.join(SD, "export_descr_unit.txt"))))
    t = rd(os.path.join(SD, "text", "export_units.txt"), "utf-16")
    # our {Rg_ lines out (other tools' lines now follow ours, so a recorded length no longer cuts at them - 2026-11-29)
    t = re.sub(r"(?m)^\{Rg_[^\r\n]*(?:\r\n|\n)?", "", t)
    open(os.path.join(root, "data", "text", "export_units.txt"), "w", encoding="utf-16", newline="").write(t)
    return root


@need("CRPFR")
class TestUnits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import units
        cls.u = units
        cls.R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))
        cls.edu = rd(os.path.join(SD, "export_descr_unit.txt"))
        cls.P = units.plan(cls.R, units.strip_tail(cls.edu), have_models=set())

    def test_types_and_dics_unique(self):
        full = self.u.strip_tail(self.edu) + self.P["edu_tail"]
        types = re.findall(r"(?m)^type\s+(.*?)\s*$", full)
        self.assertEqual(len(types), len(set(types)), [t for t in set(types) if types.count(t) > 1][:5])
        # SS6.3 already repeats a few dictionaries (dol_amroth_*, swan_knights: pre-existing); ours must be unique
        # among themselves and must not reuse any existing one
        old = {d.lower() for d in re.findall(r"(?m)^dictionary\s+(\S+)", self.u.strip_tail(self.edu))}
        ours = [u["dic"].lower() for u in self.P["units"]]
        self.assertEqual(len(ours), len(set(ours)))
        self.assertFalse(set(ours) & old, sorted(set(ours) & old)[:5])

    def test_unit_count(self):
        slots = sum(1 for v in self.R["nations"].values() for s in v.get("slots", []) if s.get("src"))
        regs = sum(len(v.get("regiment", [])) for v in self.R["nations"].values())
        self.assertEqual(len(self.P["units"]), slots + regs)
        self.assertEqual(regs, 16)

    def test_text_remove_survives_earlier_renames(self):
        """swaps rename shown names earlier in export_units.txt; removing the units must still cut exactly our lines"""
        root = temp_root()
        try:
            p = os.path.join(root, "data", "text", "export_units.txt")
            t0 = rd(p, "utf-16")
            self.u.apply(root, False)
            t1 = rd(p, "utf-16")
            k = t1.index("{")                                  # rename the first key's shown text: the file gets longer
            j = t1.index("\n", k)
            t1 = t1[:j].rstrip("\r") + " RENAMED" + ("\r" if t1[j - 1] == "\r" else "") + t1[j:]
            open(p, "w", encoding="utf-16", newline="").write(t1)
            self.u.remove(root)
            want = t0[:t0.index("\n", t0.index("{"))].rstrip("\r") + " RENAMED" + \
                ("\r" if t0[t0.index("\n", t0.index("{")) - 1] == "\r" else "") + t0[t0.index("\n", t0.index("{")):]
            self.assertEqual(rd(p, "utf-16"), want)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_cards_found_for_most_units(self):
        miss = [u["type"] for u in self.P["units"] if None in self.u.cards_for(u)]
        self.assertLessEqual(len(miss), 3, miss)              # a source with no card anywhere keeps the placeholder

    def test_slot_label_override(self):
        import copy
        R = copy.deepcopy(self.R)
        s = next(s for s in R["nations"]["austria"]["slots"] if s["slot"] == "Light Swords")
        s["label"] = "Light Two-Handers"
        P = self.u.plan(R, self.u.strip_tail(self.edu), have_models=set())
        self.assertIn("Austrian Light Two-Handers", [u["type"] for u in P["units"]])

    def test_user_labels_in_roster(self):
        types = [u["type"] for u in self.P["units"]]
        for t in ("Austrian Light Two-Handers", "Austrian Medium Two-Handers", "Bohemian Heavy Axes"):
            self.assertIn(t, types)

    def test_officer_lines(self):
        self.assertEqual(self.u.officers("bohemia", set()), ["banner_europa", "bearer_knight_s_poland"])
        self.assertEqual(self.u.officers("bohemia", {"flag_knightfit_bohemia_user"}),
                         ["flag_knightfit_bohemia_user", "banner_europa", "bearer_knight_s_poland"])
        import protectorate_build as pb
        self.assertEqual(self.u.officers("hre", set())[0], f"flag_knightfit_{pb.FLAG_KEY['hre']}")

    def test_regiment_stats(self):
        from ep_common import cw_average
        for u in self.P["units"]:
            if "Regiment of Foot" not in u["type"]:
                continue
            st = cw_average(u["role"], "prof")
            pri = [x.strip() for x in re.search(r"(?m)^stat_pri\s+([^\r\n]*)", u["edu"]).group(1).split(",")]
            arm = [x.strip() for x in re.search(r"(?m)^stat_pri_armour\s+([^\r\n]*)", u["edu"]).group(1).split(",")]
            self.assertEqual((int(pri[0]), int(pri[1]), int(arm[0]), int(arm[1])), (st["atk"], st["chg"], st["arm"], st["dfn"]),
                             u["type"])
            self.assertIn(u["role"], ("spear", "gun"))

    def test_blocks_appended_after_ours_survive(self):
        """cross-note 2026-11-29 (knightly orders session): orders_build appended its EDU block and {Ord_ lines AFTER
        ours; remove/re-apply cut to the end of the file and dropped them. Only our own block and lines may go."""
        root = temp_root()
        try:
            ep = os.path.join(root, "data", "export_descr_unit.txt")
            tp = os.path.join(root, "data", "text", "export_units.txt")
            self.u.apply(root, False)
            e, t = rd(ep), rd(tp, "utf-16")
            nl = "\r\n"
            foreign = nl + nl + "; ===== Knightly orders (orders_build, 2026-11-29) =====" + nl + "type             Foreign Test" + \
                nl + "dictionary       ord_foreign_test" + nl + "; ===== end of knightly orders =====" + nl
            open(ep, "w", encoding="latin-1", newline="").write(e + foreign)
            ftxt = "{Ord_foreign_test}Foreign Test" + nl + "{Ord_foreign_test_descr}x" + nl
            open(tp, "w", encoding="utf-16", newline="").write(t + ftxt)
            self.u.remove(root)
            e2, t2 = rd(ep), rd(tp, "utf-16")
            self.assertNotIn(self.u.MARK, e2)
            self.assertIn("ord_foreign_test", e2)
            self.assertIn("; ===== end of knightly orders =====", e2)
            self.assertFalse(re.search(r"(?m)^\{Rg_", t2))
            self.assertIn(ftxt, t2)
            self.u.apply(root, False)
            e3, t3 = rd(ep), rd(tp, "utf-16")
            self.assertEqual(e3.count(self.u.MARK), 1)
            self.assertIn("ord_foreign_test", e3)
            self.assertIn(ftxt, t3)
            self.assertEqual(len(re.findall(r"(?m)^type\s+Foreign Test", e3)), 1)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_strip_after_the_real_orders_strip(self):
        """final review 2026-11-29 (Critical): orders_build.units.strip leaves ONE line break before our MARK; strip_tail
        looked for two, found nothing, and units.plan then renamed all 164 types '<type> (<slot>)' as duplicates"""
        sys.path.insert(0, os.path.join(HERE, "..", "orders_build"))
        from orders_build import units as ou
        s = ou.strip(self.edu)
        self.assertIn(self.u.MARK, s)
        self.assertNotIn(self.u.MARK, self.u.strip_tail(s))
        P = self.u.plan(self.R, self.u.strip_tail(s), have_models=set())
        self.assertFalse([u["type"] for u in P["units"] if u["type"].endswith(")") and "Regiment" not in u["type"]][:3])

    def test_prefix_untouched_and_remove_round_trip(self):
        root = temp_root()
        try:
            e0, t0 = rd(os.path.join(root, "data", "export_descr_unit.txt")), rd(os.path.join(root, "data", "text", "export_units.txt"), "utf-16")
            self.u.apply(root, False)
            e1 = rd(os.path.join(root, "data", "export_descr_unit.txt"))
            self.assertIn(self.u.MARK, e1)
            self.assertEqual(self.u.strip_tail(e1), e0)
            self.u.remove(root)
            self.assertEqual(rd(os.path.join(root, "data", "export_descr_unit.txt")), e0)
            self.assertEqual(rd(os.path.join(root, "data", "text", "export_units.txt"), "utf-16"), t0)
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
