"""ME plan 1, Task 1.5: drops, deletions and the reference remap (me_build/remap_refs.py)."""
import os, re, sys, json, shutil, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))


class TestRemap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import remap_refs as rr
        cls.rr = rr
        cls.P = json.load(open(os.path.join(HERE, "..", "me_build", "roster_plan.json"), encoding="utf-8"))
        cls.T = rr.build_table(cls.P)

    def test_remap_whole_names_only(self):
        text = "unit\t\tSnaga Band\t\t\texp 1\nunit\t\tSnaga Band Mercs\t\texp 1\n\t\t\tunit\tSnaga Band\texp 3 armour 1\n"
        out = self.rr.rename_unit_lines(text, lambda name, i: "Orc Band" if name == "Snaga Band" else None)
        self.assertEqual(out, "unit\t\tOrc Band\t\t\texp 1\nunit\t\tSnaga Band Mercs\t\texp 1\n\t\t\tunit\tOrc Band\texp 3 armour 1\n")

    def test_table_same_role_and_owner(self):
        from me_roster_proposal import role
        units = self.rr.unit_index()
        for (owner, dropped), rep in self.T.items():
            if rep is None:                             # removed: the owner has nothing of that category
                continue
            self.assertNotIn(rep, self.rr.dropped_types(self.P))
            self.assertIn(owner, units[rep]["own"], (owner, dropped, rep))

    def test_category_kept_no_artillery(self):
        """A replacement keeps the dropped unit's category and is never a siege or gun unit (unless the dropped one was)."""
        units = self.rr.unit_index()
        for (owner, dropped), rep in self.T.items():
            if rep is None:
                continue
            self.assertEqual(units[rep]["cat"], units[dropped]["cat"], (owner, dropped, rep))
            if units[dropped]["role"] not in ("siege", "gun"):
                self.assertNotIn(units[rep]["role"], ("siege", "gun"), (owner, dropped, rep))

    def test_no_dropped_left_and_ranger_volunteers(self):
        tmp = tempfile.mkdtemp()
        try:
            paths = {}
            for k, src in self.rr.FILES.items():
                dst = os.path.join(tmp, os.path.basename(src))
                shutil.copy2(src, dst)
                paths[k] = dst
            self.rr.apply_to(paths, self.T, self.P)
            dropped = self.rr.dropped_types(self.P)
            for k, p in paths.items():
                t = open(p, encoding="latin-1").read()
                for d in dropped:
                    self.assertIsNone(re.search(r'(?<![\w ])' + re.escape(d) + r'(?=\s*(exp|"|,|\]|\t|$))', t, re.M), (k, d))
            blocks = self.rr.edu_blocks(open(paths["edu"], encoding="latin-1").read())
            own = re.search(r"(?m)^ownership[ \t]+([^\r\n]*)", blocks["Ranger Volunteers"]).group(1)
            self.assertEqual([x.strip() for x in own.split(",")], ["slave", "eriador"])
            self.assertRegex(blocks["Ranger Volunteers"], r"(?m)^recruit_priority_offset\s+\d+")
        finally:
            shutil.rmtree(tmp)

    def test_rebel_replacements_not_monsters(self):
        """For rebels (slave), a dropped human unit is not replaced by an undead / beastmen / Hell Host unit."""
        units = self.rr.unit_index()
        for (owner, dropped), rep in self.T.items():
            if owner == "slave" and rep:
                self.assertFalse({"undead", "forest", "hell"} & set(units[rep]["own"]), (dropped, rep))

    def test_unit_line_without_exp(self):
        """descr_rebel_factions.txt lists units as plain 'unit <name>' lines (no exp part)."""
        text = "unit\t\t\t\tRhudaur Scouts\r\nunit\t\t\t\tRhudaur Scouts Extra\r\n"
        out = self.rr.rename_unit_lines(text, lambda n, i: "Hill Raiders" if n == "Rhudaur Scouts" else None)
        self.assertEqual(out, "unit\t\t\t\tHill Raiders\r\nunit\t\t\t\tRhudaur Scouts Extra\r\n")
        self.assertIn("rebels", self.rr.FILES)

    def test_drop_owner_last_in_line(self):
        """Removing the LAST faction on an ownership line must not swallow the line break."""
        b = "type X\nownership        slave, eriador, arnor\nrecruit_priority_offset   15\n"
        self.assertEqual(self.rr.drop_owner(b, "arnor"), "type X\nownership        slave, eriador\nrecruit_priority_offset   15\n")
        b2 = "ownership        arnor, slave\r\nnext\r\n"
        self.assertEqual(self.rr.drop_owner(b2, "arnor"), "ownership        slave\r\nnext\r\n")


if __name__ == "__main__":
    unittest.main()
