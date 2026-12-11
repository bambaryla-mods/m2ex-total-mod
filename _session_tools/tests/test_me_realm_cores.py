"""ME plan 5 Task 1 (rev. 2): realm cores for the Middle-earth factions + the title branches that read them.
Rulings: core = start provinces + the realms they lie in, no filler; anduin = the Anduin Vale realm; adunaim = Dol Amroth +
Lamedon & Anfalas realms; variags = the 12 northernmost steppe provinces; rhudaur = the Uplands realm (Hamar, Elverum);
Ceara keeps realm id Crateus (CAPITALS pin)."""
import os, re, sys, contextlib, io, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "map")]
NUT = os.path.join(ST, "..", "script", "ss63", "realm_data.nut")
OLD_ADUNAIM = ["Melilla", "Oran", "Algiers", "Beleb_el_Anab", "Tunis", "Al-Mahdiya", "Tripoli", "Sirte", "Benghazi",
               "Tobruk", "Alexandria", "Damietta"]


def cut_cores(t):
    s = t.index("  cores = {")
    e = t.index("  }", s) + 3
    return t[:s] + t[e:]


def cores_of(t):
    blk = t[t.index("  cores = {"):]
    blk = blk[:blk.index("  }")]
    return {m.group(1): re.findall(r'"([^"]+)"', m.group(2)) for m in re.finditer(r"(?m)^    (\w+) = \[([^\]]*)\]", blk)}


def realms(t):
    return {m.group(2): (m.group(1), re.findall(r'"([^"]+)"', m.group(3)))
            for m in re.finditer(r'\{ id = "([^"]+)", name = "([^"]+)", capital = "[^"]+", provinces = \[([^\]]*)\]', t)}


class TestRealmCores(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_realms
        with contextlib.redirect_stdout(io.StringIO()):
            cls.text = gen_realms.generate(NUT)
        cls.live = open(NUT, encoding="utf-8").read()
        cls.C = cores_of(cls.text)
        cls.R = realms(cls.text)
        import place_factions as pf
        cls.PL = pf.PLACEMENT

    def realm_of(self, prov):
        return next(name for name, (_, ps) in self.R.items() if prov in ps)

    def test_new_factions_have_cores(self):
        for f in ("lindon", "noldor", "duergar", "dunland", "variags", "anduin", "rhudaur", "adunaim"):
            c = self.C.get(f, [])
            self.assertTrue(1 <= len(c) <= 12, (f, len(c)))
            self.assertEqual(len(c), len(set(c)), f)
            self.assertTrue(all(re.search(r'"%s" : \{' % re.escape(p), self.text) for p in c), f)

    def test_cores_rule(self):
        def union(f):
            return sorted({p for s in self.PL[f] for p in self.R[self.realm_of(s if s.endswith("_Province") else s + "_Province")][1]})
        for f, n in (("lindon", 6), ("noldor", 6), ("dunland", 3), ("duergar", 9)):
            self.assertEqual(sorted(self.C[f]), union(f), f)
            self.assertEqual(len(self.C[f]), n, f)
        self.assertEqual(sorted(self.C["anduin"]), sorted(self.R["Anduin Vale"][1]))
        self.assertEqual(sorted(self.C["adunaim"]), sorted(self.R["Dol Amroth"][1] + self.R["Lamedon & Anfalas"][1]))
        self.assertIn("Belfalas_Province", self.C["adunaim"])
        self.assertFalse(set(self.C["adunaim"]) & {s + "_Province" for s in OLD_ADUNAIM})
        self.assertTrue({"Hamar_Province", "Elverum_Province"} <= set(self.C["rhudaur"]))
        v = [p if p.endswith("_Province") else p + "_Province" for p in self.PL["variags"]][:12]
        self.assertEqual(sorted(self.C["variags"]), sorted(v))

    def test_live_cores_are_generated(self):
        """final review: the live realm_data.nut carries the generated cores (not only the generator)"""
        self.assertEqual(cores_of(self.live), self.C)

    def test_realms_unchanged_but_cores(self):
        self.assertEqual(cut_cores(self.text), cut_cores(self.live))
        self.assertIn('id = "Crateus", name = "Ceara"', self.text)

    def test_own_ladders(self):
        """user 2026-11-25: 'Noldor should be fascisty-naming and dunland like tribes, confederation style, while khand like
        golden horde kind of names'"""
        rs = dict(re.findall(r'(?m)^\s*(\w+) = \{ ruleset = "(\w+)", stem = "[^"]+" \}', self.live))
        self.assertEqual((rs["noldor"], rs["dunland"], rs["variags"], rs["rhudaur"]), ("noldor", "tribes", "horde", "norse"))
        t = open(os.path.join(ST, "..", "script", "ss63", "realm_titles.nut"), encoding="utf-8").read()
        ladders = re.search(r"let ladders = \{([^}]*)\}", t).group(1)
        for fn, words in (("noldor", ["Vanguard", "Front", "Supreme Leader", "Thousand-Year"]),
                          ("tribes", ["Clan", "Confederation", "Chief of Chiefs"]),
                          ("horde", ["Ulus", "Khanate", "Golden Horde", "Khagan"]),
                          ("norse", ["Hersir", "Jarl", "Konung", "Overking"])):   # user: Rhudaur = Northmen, a Norse ladder
            self.assertIn(fn, ladders, fn)
            body = t[t.index(f"function {fn}(c)"):]
            body = body[:body.index("\n}\n")]
            for w in words:
                self.assertIn(w, body, (fn, w))
            self.assertIn("coreHeld(c.owned, c.fname)", body, fn)
        el = t[t.index("function elves(c)"):t.index("function dwarves(c)")]
        self.assertNotIn('"noldor"', el)            # the Noldor left the elven ladder

    def test_titles_use_cores(self):
        t = open(os.path.join(ST, "..", "script", "ss63", "realm_titles.nut"), encoding="utf-8").read()
        self.assertRegex(t, r'let ELVES = \[[^\]]*"lindon"')
        # (the Noldor's own-core rule now lives in their own ladder: test_own_ladders)
        du = t[t.index("function dunedain(c)"):t.index("function northmen(c)")]
        self.assertIn('"adunaim"', du)
        self.assertIn("coreHeld(c.owned, c.fname)", du)


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
