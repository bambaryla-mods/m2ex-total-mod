"""Task 7: European mercenaries spread over Europe with escalation windows (europa_merc_spread.py)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
MER = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt")
NUT = os.path.join(SS, "script", "ss63", "merc_pool_data.nut")
BK = os.path.join(SS, "data", "_backup_europa_merc_spread_2026-11-23")


def original(p):
    b = os.path.join(BK, os.path.basename(p))
    return open(b if os.path.exists(b) else p, encoding="latin-1", newline="").read()


def pools(text):
    """pool name -> (province, [unit line, ...])"""
    out = {}
    for blk in re.split(r"(?m)^pool ", text)[1:]:
        lines = blk.split("\r\n")
        out[lines[0].strip()] = (lines[1].split()[1], [l for l in lines[2:] if l.startswith("\tunit ")])
    return out


def unit_of(line):
    return re.match(r"\tunit (.+?)\s+exp ", line).group(1).strip()


class TestMercSpread(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import europa_merc_spread as s
        cls.s = s
        cls.mer0, cls.nut0 = original(MER), original(NUT)
        cls.europe = s.europe_provinces()
        cls.mer, cls.nut, cls.records = s.spread(cls.mer0, cls.nut0, cls.europe)
        cls.P0, cls.P = pools(cls.mer0), pools(cls.mer)

    def test_deterministic(self):
        self.assertEqual(self.s.spread(self.mer0, self.nut0, self.europe)[0], self.mer)

    def test_pool_count_per_unit_kept(self):
        from europa_mercs import KEPT
        before = {u: sum(1 for _, (pv, ls) in self.P0.items() if any(unit_of(l) == u for l in ls)) for u in KEPT}
        after = {u: sum(1 for _, (pv, ls) in self.P.items() if any(unit_of(l) == u for l in ls)) for u in KEPT}
        for u in KEPT:
            self.assertEqual(after[u], min(before[u], len(self.europe)), u)

    def test_european_entries_only_in_europe(self):
        for name, (prov, ls) in self.P.items():
            if any(unit_of(l).startswith("European ") for l in ls):
                self.assertIn(prov, self.europe, name)

    def test_no_pistoliers_or_guards(self):
        self.assertNotRegex(self.mer, r"\tunit European (Pistoliers|Guard|Knights Guard)\s")

    def test_new_entries_start_switched_off(self):
        for _, (pv, ls) in self.P.items():
            for l in ls:
                if unit_of(l).startswith("European "):
                    self.assertIn("replenish 0.00 - 0.00", l)

    def test_records_match_windows_and_point_at_their_unit(self):
        from europa_mercs import KEPT
        from ep_common import ESC
        self.assertTrue(self.records)
        for r in self.records:
            on, off = KEPT[r["unit"]]
            self.assertEqual(r["on"], ESC[on - 1] if on else None)
            self.assertEqual(r["off"], ESC[off - 1] if off else None)
            self.assertEqual(unit_of(self.P[r["pool"]][1][r["idx"]]), r["unit"])

    def test_records_in_protectorate_regions_carry_the_region(self):
        prot = self.s.protectorate_provinces()           # province -> realm region id of a protectorate region
        self.assertIn("Vidin_Province", prot)
        self.assertEqual(prot["Vidin_Province"], "Vidin")
        tagged = 0
        for r in self.records:
            want = prot.get(self.P[r["pool"]][0])
            self.assertEqual(r.get("prot"), want, r["pool"])
            tagged += want is not None
        self.assertGreater(tagged, 0)
        self.assertIn('prot = "', self.nut)

    def test_ethnic_indexes_still_point_at_their_units(self):
        for m in re.finditer(r'pool = "([^"]+)", idx = (\d+), unit = "([^"]+)"', self.nut.split("europe = [")[0]):
            self.assertEqual(unit_of(self.P[m.group(1)][1][int(m.group(2))]), m.group(3))

    def test_school_block_stays_last(self):
        for name, (prov, ls) in self.P.items():
            sch = [i for i, l in enumerate(ls) if ";school " in l]
            if sch:
                self.assertEqual(sch, list(range(len(ls) - 16, len(ls))), name)


if __name__ == "__main__":
    unittest.main()
