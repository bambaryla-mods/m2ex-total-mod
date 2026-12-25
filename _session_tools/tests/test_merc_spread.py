"""Task 7: European mercenaries spread over Europe with escalation windows, checked on the live pools. (The spread itself
needs the pools as they were before it, and that backup is deleted, so europa_merc_spread.py cannot run again.)"""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
MER = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt")
NUT = os.path.join(SS, "script", "ss63", "merc_pool_data.nut")


def rd(p):
    with open(p, encoding="latin-1", newline="") as f:
        return f.read()


def europe_records(nut):
    val = lambda v: None if v == "null" else v.strip('"')
    out = []
    for body in re.findall(r"(?m)^    \{ (pool = [^}]*?) \}", nut.split("europe = [")[1].split("\n  ]")[0]):
        r = {k: val(v) for k, v in re.findall(r'(\w+) = ("[^"]*"|[^,\s]+)', body)}
        out.append(dict(r, idx=int(r["idx"])))
    return out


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
        cls.mer, cls.nut = rd(MER), rd(NUT)
        cls.europe = s.europe_provinces()
        cls.records = europe_records(cls.nut)
        cls.P = pools(cls.mer)

    def test_every_kept_unit_stands_in_as_many_pools(self):
        from europa_mercs import KEPT
        n = {u: sum(1 for _, ls in self.P.values() if any(unit_of(l) == u for l in ls)) for u in KEPT}
        self.assertEqual(n.pop("European Landsknecht Pikemen"), 0)        # deleted (batch 5, 2026-12-08)
        self.assertEqual(len(set(n.values())), 1, n)
        self.assertGreater(min(n.values()), 50)
        self.assertEqual(len(self.records), sum(n.values()))              # each entry has its window record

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
            # by NAME, as merc_pools.nut finds it since 2026-12-14 (idx went stale: later tools add and drop pool lines)
            self.assertEqual([unit_of(l) for l in self.P[r["pool"]][1]].count(r["unit"]), 1, r)

    def test_records_in_protectorate_regions_carry_the_region(self):
        """2026-12-18: the 14 nations of the regional batch never got theirs; `europa_merc_spread.py --retag` sets them"""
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

    def test_ethnic_units_stand_in_their_pools_once(self):
        ethnic = re.findall(r'pool = "([^"]+)", idx = \d+, unit = "([^"]+)"', self.nut.split("europe = [")[0])
        self.assertGreater(len(ethnic), 400)
        for pool, unit in ethnic:
            self.assertEqual([unit_of(l) for l in self.P[pool][1]].count(unit), 1, (pool, unit))

    def test_school_block_stays_last(self):
        for name, (prov, ls) in self.P.items():
            sch = [i for i, l in enumerate(ls) if ";school " in l]
            if sch:
                # 15 since Burgher lost Army Crossbows (2026-12-03); school_pools.nut takes the length from the table
                self.assertEqual(sch, list(range(len(ls) - 15, len(ls))), name)


if __name__ == "__main__":
    unittest.main()
