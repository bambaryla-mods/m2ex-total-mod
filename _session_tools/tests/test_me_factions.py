"""ME plan 1, Task 2.1: the 8 new factions (me_build/new_factions.py). Checks the planned texts (idempotent: once applied,
the plan of the live files equals the live files)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
NEW = ["lindon", "noldor", "scros", "duergar", "dunland", "variags", "anduin", "rhudaur"]


class TestFactions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import new_factions as nf
        cls.nf = nf
        cls.T = nf.plan_texts(nf.FILES)

    def test_order_and_declaration(self):
        ids = re.findall(r"(?m)^faction\s+(\w+)", self.T["smf"])
        self.assertEqual(ids[-1], "slave")
        from horde_split.common import NEW as HS   # the horde split (2026-12-11) adds its 10 after them
        self.assertEqual(ids[ids.index("tanarukk") + 1:-1], NEW + HS + ["numeriil", "sudmerigo"])   # the two realms of 2026-12-18 come last
        for n in NEW:
            self.assertRegex(self.T["smf"], rf"(?m)^faction\s+{n}, spawned_on_event")
            # all 8 start with land: plan 4 (place_factions.py) landed 7, Rhudaur holds Hudson Bay since the faction
            # moves (2026-12-18); none is dormant, all stay nonplayable
            dormant = rf"(?ms)^faction\t{n},[^\n]*\n[^\n]*\ndead_until_resurrected"
            self.assertNotRegex(self.T["strat"], dormant)
            nonp = re.search(r"(?ms)^nonplayable\r?\n(.*?)^end", self.T["strat"]).group(1)
            self.assertIn(n, nonp.split())

    def test_max_factions(self):
        from horde_split.common import NEW as HS
        self.assertRegex(self.T["ex"], r"(?m)^max_factions 52\s*$")   # 40 before the horde split (2026-12-11)
        self.assertEqual(len(re.findall(r"(?m)^faction\s+\w+", self.T["smf"])), 41 + len(HS))

    def test_character_and_strat_models(self):
        for n, tpl in self.nf.TEMPLATE.items():
            self.assertEqual(len(re.findall(rf"(?m)^faction[ \t]+{n}\b", self.T["char"])),
                             len(re.findall(rf"(?m)^faction[ \t]+{tpl}\b", self.T["char"])), n)
            # per model block: wherever the template has a texture, the new faction has one too (descr_model_strat
            # already had 4 'texture dunland,' lines from earlier imports, so a file-level check is not enough)
            for blk in re.split(r"(?m)^(?=type\s)", self.T["mstrat"]):
                if re.search(rf"(?m)^texture[ \t]+{tpl},", blk):
                    self.assertRegex(blk, rf"(?m)^texture[ \t]+{n},", (n, blk.split(chr(10))[0]))

    def test_culture_lists(self):
        for line in self.T["edb"].split("\n"):
            if "factions {" in line and "recruit_pool" not in line:
                toks = set(re.search(r"factions\s*\{([^}]*)\}", line).group(1).replace(",", " ").split())
                for n, tpl in self.nf.TEMPLATE.items():
                    if tpl in toks:
                        self.assertIn(n, toks, line.strip()[:80])

    def test_names_and_texts(self):
        for n, tpl in self.nf.TEMPLATE.items():
            self.assertRegex(self.T["dn"], rf"(?m)^faction:\s*{n}\s*$")
            ex_n = re.findall(rf"(?m)^\{{EMT_{n.upper()}_", self.T["exp"])
            ex_t = re.findall(rf"(?m)^\{{EMT_{tpl.upper()}_", self.T["exp"])
            self.assertEqual(len(ex_n), len(ex_t), n)
            self.assertRegex(self.T["exp"], rf"(?m)^\{{{n.upper()}\}}{re.escape(self.nf.NAMES[n])}\r?$")
        self.assertRegex(self.T["exp"], r"(?m)^\{GALADHRIM\}Galadhrim\r?$")

    def test_idempotent(self):
        again = self.nf.plan_texts(self.nf.FILES, texts=self.T)
        for k in self.T:
            self.assertEqual(again[k], self.T[k], k)


class TestApplyAttitudes(unittest.TestCase):
    def test_keeps_watchtowers_and_tail(self):
        """apply_attitudes rewrites the standings section only; the generated WATCHTOWERS section after it survives."""
        sys.path.insert(0, os.path.join(HERE, ".."))
        import apply_attitudes as aa
        strat, _ = aa.build()
        raw = open(aa.P, "rb").read().decode("latin-1")
        wt = raw[raw.index(";;; WATCHTOWERS begin"):]
        self.assertTrue(strat.endswith(wt) or strat.rstrip("\r\n").endswith(wt.rstrip("\r\n")))
        self.assertIn("faction_standings\tlindon,", strat)


class TestAttitudes(unittest.TestCase):
    def test_user_attitudes(self):
        sys.path.insert(0, os.path.join(HERE, ".."))
        import importlib, attitudes
        importlib.reload(attitudes)
        R, NO, _ = attitudes.relations()
        for n in NEW:
            self.assertIn(n, attitudes.FACTIONS)
        self.assertEqual(R[("lindon", "adunaim")], "rival")
        self.assertEqual(R[("adunaim", "lindon")], "rival")
        self.assertEqual(attitudes.PERSONALITY.get("lindon"), "fortified")
        for b in ("gondor", "rohan", "commonwealth", "dale"):
            self.assertEqual(R[("noldor", b)], "hate", b)
        for e in ("eldar", "galadhrim", "silvan", "lindon"):
            self.assertEqual(R[("noldor", e)], "rival", e)
        self.assertEqual(R[("variags", "rhun")], "like")
        self.assertEqual(R[("variags", "harad")], "like")
        self.assertEqual(R[("variags", "gondor")], "cool")
        self.assertEqual(R[("dunland", "noldor")], "hate")
        self.assertEqual(R[("dunland", "adunaim")], "hate")
        self.assertIn("scros", attitudes.ORCS)
        self.assertEqual(R[("scros", "eldar")], R[("yrch", "eldar")])
        for b in ("gondor", "rohan", "norgebor", "harad"):
            self.assertEqual(R[("rhudaur", b)], "hate", b)


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
