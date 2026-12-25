"""ME plan 4, Task 6 (first new-campaign load): descr_strat errors the engine reported (map/strat_fixes.py)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "map"))
sys.path.insert(0, os.path.join(HERE, "..", "map", "world_sat"))


class TestStratFixes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import strat_fixes as sf, place_factions as pf
        cls.sf, cls.pf = sf, pf
        cls.t = pf.rd(pf.STRAT)

    def test_no_orphan_records(self):
        """'The character record Bjorg is neither married, nor has a father and will be ommited from the game'."""
        bad = []
        for fac, s in self.pf.sections(self.t).items():
            rel = " ".join(re.findall(r"(?m)^relative[^\n]*", s))
            for n in re.findall(r"(?m)^character_record\s+([^,]+),", s):
                if not re.search(r"(?<![\w])" + re.escape(n.strip()) + r",", rel):
                    bad.append((fac, n.strip()))
        self.assertEqual(bad, [])

    def test_no_duplicate_records(self):
        for fac, s in self.pf.sections(self.t).items():
            names = [n.strip() for n in re.findall(r"(?m)^character_record\s+([^,]+),", s)]
            self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [], fac)

    def test_one_army_per_settlement(self):
        """'trying to place an army' (CHARACTER::character_arrival_status) x 8: the heir shared the capital with the
        leader. No two characters stand on the same tile, and one standing in a settlement stands in one of its own
        faction's (live owners; since the 2026-12-18 faction moves generals may also stand in the field)."""
        import faction_moves as fm
        own, _ = fm.owners(self.t)
        sett = {xy: p for p, xy in self.pf.settlement_tiles().items()}
        seen, foreign = {}, []
        for fac, s in self.pf.sections(self.t).items():
            for a, b in re.findall(r"(?m)^character\t[^\n]*x (\d+), y (\d+)", s):
                xy = (int(a), int(b))
                self.assertNotIn(xy, seen, (fac, xy, seen.get(xy)))
                seen[xy] = fac
                if xy in sett and own.get(sett[xy][:-len("_Province")]) != fac:
                    foreign.append((fac, xy, sett[xy]))
        self.assertEqual(foreign, [])
        self.assertGreater(len(seen), 100)

    def test_names_file_unique_keys(self):
        """'duplicate key Rhun' in settlement_text_data.nut: a stale {Rhun}Venice next to DaC's {Rhun}Lest."""
        import collections
        t = open(os.path.join(self.pf.SD, "text", "imperial_campaign_regions_and_settlement_names.txt"), encoding="utf-16").read()
        c = collections.Counter(re.findall(r"(?m)^\{([^}]+)\}", t))
        self.assertEqual([k for k, n in c.items() if n > 1], [])

    def test_engine_rejected_towers_gone(self):
        """'watchtower positioned on an invalid tile, skipping' x 19 on the first load."""
        towers = {(int(a), int(b)) for a, b in re.findall(r"(?m)^watchtower\s+(\d+)\s+(\d+)", self.t)}
        self.assertEqual(sorted(towers & set(self.sf.INVALID_TOWERS)), [])


if __name__ == "__main__":
    unittest.main()
