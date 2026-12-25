"""Regional batch Task 4: existing nations' units re-pointed at better models; nothing else in their blocks changes."""
import os, re, sys, json, shutil, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()


def blocks(edu):
    return {re.match(r"\s*type\s+(.*?)\s*$", b.split("\n")[0]).group(1): b
            for b in re.split(r"\r?\n(?=\s*type\s)", edu) if re.match(r"\s*type\s", b)}


class TestLive(unittest.TestCase):
    def test_swapped_types_belong_to_their_nation(self):
        R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))
        edb = rd(os.path.join(SD, "export_descr_buildings.txt"))
        types = {sw["type"]: nid for nid, v in R["nations"].items() for sw in v.get("swaps", [])}
        del types["Serbian Archers"]                                        # deleted from the mod since
        self.assertGreater(len(types), 60)
        for t, nid in types.items():
            self.assertRegex(edb, r'recruit_pool "%s"[^\r\n]*hidden_resource prot_%s\b' % (re.escape(t), nid), t)


@need("CRPFR", "data/_backup_regional_batch_2026-11-28")
class TestSwaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import swaps
        cls.s = swaps
        cls.R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))
        cls.edu = swaps.original_edu(SS)
        cls.P = swaps.plan(cls.R, cls.edu)
        cls.retiered = {sw['type'] for sw in cls.P if sw.get('retier')}

    def test_only_model_lines_change(self):
        new = self.s.apply_text(self.edu, self.P)
        a, b = blocks(self.edu), blocks(new)
        self.assertEqual(set(a), set(b))
        changed = 0
        for t in a:
            if a[t] == b[t]:
                continue
            changed += 1
            la, lb = a[t].split("\n"), b[t].split("\n")
            self.assertEqual(len(la), len(lb), t)
            for x, y in zip(la, lb):
                if x != y:
                    self.assertRegex(x, r"^\s*(soldier|armour_ug_models|mount%s)\s" % ("|stat_pri|stat_pri_armour|stat_mental" if t in self.retiered else ""), (t, x))
                    self.assertEqual(x.split()[0], y.split()[0], t)
        self.assertEqual(changed, len(self.P))
        self.assertGreater(changed, 0)

    def test_swapped_cavalry_ride_their_own_horse(self):
        from regional_batch import mounts
        cav = [sw for sw in self.P if re.search(r"(?m)^\s*mount\s", blocks(self.edu)[sw["type"]])]
        self.assertTrue(cav)
        for sw in cav:
            want = mounts.mount_for(sw["src"])
            if want:
                self.assertIn(want, sw.get("new_mount", ""), sw["type"])

    def test_skipped_swaps_are_reported(self):
        listed = sum(len(v.get("swaps", [])) for v in self.R["nations"].values())
        self.assertEqual(len(self.P) + len(self.s.LAST_SKIPPED), listed)

    def test_display_renames_and_retier(self):
        """look gate 2026-11-28: existing units keep their EDU type (save-safe); only the shown name changes, and a
        'retier' sets the CW-average stats of the new tier"""
        from ep_common import cw_average
        root = tempfile.mkdtemp(prefix="rb_swaps_txt_")
        try:
            os.makedirs(os.path.join(root, "data", "text"))
            open(os.path.join(root, "data", "export_descr_unit.txt"), "w", encoding="latin-1", newline="").write(self.edu)
            t0 = self.s.original_text(SS)
            open(os.path.join(root, "data", "text", "export_units.txt"), "w", encoding="utf-16", newline="").write(t0)
            self.s.apply(root, False)
            txt = rd(os.path.join(root, "data", "text", "export_units.txt"), "utf-16")
            edu = rd(os.path.join(root, "data", "export_descr_unit.txt"))
            ren = [sw for sw in self.P if sw.get("display")]
            self.assertTrue(ren)
            for sw in ren:
                self.assertRegex(txt, r"(?m)^\{%s\}%s\r?$" % (re.escape(sw["dic"]), re.escape(sw["display"])))
            for sw in [sw for sw in self.P if sw.get("retier")]:
                st = cw_average(sw["retier"]["role"], sw["retier"]["tier"])
                b = blocks(edu)[sw["type"]]
                pri = [x.strip() for x in re.search(r"(?m)^\s*stat_pri\s+([^\r\n]*)", b).group(1).split(",")]
                self.assertEqual((int(pri[0]), int(pri[1])), (st["atk"], st["chg"]), sw["type"])
            self.s.remove(root)
            self.assertEqual(rd(os.path.join(root, "data", "text", "export_units.txt"), "utf-16"), t0)
            self.assertEqual(rd(os.path.join(root, "data", "export_descr_unit.txt")), self.edu)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_remove_round_trip(self):
        root = tempfile.mkdtemp(prefix="rb_swaps_")
        try:
            os.makedirs(os.path.join(root, "data", "ui", "units", "commonwealth"))
            open(os.path.join(root, "data", "export_descr_unit.txt"), "w", encoding="latin-1", newline="").write(self.edu)
            self.s.apply(root, False)
            self.assertNotEqual(rd(os.path.join(root, "data", "export_descr_unit.txt")), self.edu)
            self.s.remove(root)
            self.assertEqual(rd(os.path.join(root, "data", "export_descr_unit.txt")), self.edu)
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
