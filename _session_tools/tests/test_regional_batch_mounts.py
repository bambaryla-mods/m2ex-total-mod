"""Regional batch look gate (user 2026-11-28: "I don't like that all the horsemen you default to the barded horse"):
every cavalry source rides its own mod's horse (descr_mount entry + horse model, in the nation's faction colours)."""
import os, re, sys, json, shutil, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()


@need("CRPFR")
class TestMounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import mounts, models, sources, units
        cls.mo, cls.models, cls.sources, cls.units = mounts, models, sources, units
        cls.R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))
        cls.P = mounts.plan(cls.R)

    def test_every_cavalry_source_rides_its_own_horse(self):
        n = 0
        for nid, kind, i, src in self.models.each_source(self.R):
            r = self.sources.resolve(src)
            if not self.mo._usable(src, r):
                self.assertIn(self.mo.mount_for(src), [None] + list(self.mo.FALLBACK.values())); continue
            n += 1
            want = self.mo.mount_name(r["mount"], src["faction"])
            self.assertEqual(self.mo.mount_for(src), want)
            self.assertIn(want, self.P["blocks"])
        self.assertGreater(n, 20)

    def test_blocks_point_at_planned_horse_models(self):
        planned = {e["name"] for e in self.models.plan(self.R)["entries"]}
        for t, b in self.P["blocks"].items():
            self.assertRegex(b, r"(?m)^type\s+%s\s*$" % re.escape(t))
            model = re.search(r"(?m)^model\s+(\S+)", b).group(1)
            self.assertIn(model, planned, t)

    def test_new_cavalry_units_use_their_mounts(self):
        edu = self.units.strip_tail(rd(os.path.join(SD, "export_descr_unit.txt")))
        P = self.units.plan(self.R, edu, have_models=set())
        cav = [u for u in P["units"] if re.search(r"(?m)^category\s+cavalry", u["edu"])]
        self.assertTrue(cav)
        for u in cav:
            m = re.search(r"(?m)^mount\s+(.+?)\s*$", u["edu"]).group(1)
            self.assertTrue(m.startswith("rg ") or m in self.mo.FALLBACK.values(), (u["type"], m))

    def test_descr_mount_round_trip(self):
        root = tempfile.mkdtemp(prefix="rb_mounts_")
        try:
            os.makedirs(os.path.join(root, "data"))
            shutil.copy2(os.path.join(SD, "_backup_regional_batch_2026-11-28", "mounts", "descr_mount.txt")
                         if os.path.exists(os.path.join(SD, "_backup_regional_batch_2026-11-28", "mounts", "descr_mount.txt"))
                         else os.path.join(SD, "descr_mount.txt"), os.path.join(root, "data", "descr_mount.txt"))
            t0 = rd(os.path.join(root, "data", "descr_mount.txt"))
            self.mo.apply(root, False)
            t1 = rd(os.path.join(root, "data", "descr_mount.txt"))
            self.assertTrue(t1.startswith(t0))
            for t in self.P["blocks"]:
                self.assertRegex(t1, r"(?m)^type\s+%s\s*$" % re.escape(t))
            self.mo.remove(root)
            self.assertEqual(rd(os.path.join(root, "data", "descr_mount.txt")), t0)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_every_mount_has_a_commonwealth_texture(self):
        """full-suite check 2026-11-29: the pony fallback 'eastern horse' (mount_eastern_horse) has texture rows only for
        harad/rhun/slave/merc - the Commonwealth's Vlach Heavy Horse would ride an untextured horse"""
        import modeldb as mdb
        E = {e["name"].lower(): e for e in mdb.parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
        dm = rd(os.path.join(SD, "descr_mount.txt"))
        model_of = {m.group(1).strip().lower(): m.group(2).strip().lower()
                    for m in re.finditer(r"(?m)^type\s+([^\r\n;]+?)\s*(?:;[^\r\n]*)?\r?\n(?:[^\r\n]*\r?\n)*?model\s+(\S+)", dm)}
        from regional_batch import units
        edu = rd(os.path.join(SD, "export_descr_unit.txt"))
        P = units.plan(self.R, units.strip_tail(edu), set())
        for u in P["units"]:
            m = re.search(r"(?m)^mount\s+([^\r\n]+?)\s*$", u["edu"])
            if not m:
                continue
            model = model_of.get(m.group(1).lower())
            mounts_planned = {k.lower(): v for k, v in self.P["blocks"].items()}
            if model is None and m.group(1).lower() in mounts_planned:
                continue                                    # our own rg mounts: checked by the models area
            self.assertIsNotNone(model, (u["type"], m.group(1)))
            facs = {r[0].lower() for r in E[model]["tex"]}
            self.assertIn("commonwealth", facs, (u["type"], m.group(1), model))

    def test_mounts_appended_after_ours_survive(self):
        """cross-note 2026-11-29: other tools append after our blocks; remove/re-apply may only drop our own block"""
        root = tempfile.mkdtemp(prefix="rb_mounts_")
        try:
            os.makedirs(os.path.join(root, "data"))
            p = os.path.join(root, "data", "descr_mount.txt")
            shutil.copy2(os.path.join(SD, "descr_mount.txt"), p)
            self.mo.remove(root)
            self.mo.apply(root, False)
            t = rd(p)                                       # read BEFORE opening for write (truncates)
            nl = "\r\n" if "\r\n" in t else "\n"
            foreign = nl + nl + ";===== Someone else (2026-11-29) =====" + nl + "type             foreign horse" + nl
            open(p, "w", encoding="latin-1", newline="").write(t + foreign)
            self.mo.remove(root)
            self.assertIn("type             foreign horse", rd(p))
            self.assertNotIn(self.mo.MARK, rd(p))
            self.mo.apply(root, False)
            t = rd(p)
            self.assertEqual(t.count(self.mo.MARK), 1)
            self.assertEqual(t.count("type             foreign horse"), 1)
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
