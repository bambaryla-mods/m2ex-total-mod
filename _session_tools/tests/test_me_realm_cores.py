"""ME plan 5 Task 1 (rev. 2): realm cores for the Middle-earth factions + the title branches that read them.
Rulings: core = start provinces + the realms they lie in, no filler; anduin = the Anduin Vale realm; adunaim = Dol Amroth +
Lamedon & Anfalas realms; variags = the 12 northernmost steppe provinces; rhudaur = the Uplands realm (Hamar, Elverum);
Ceara keeps realm id Crateus (CAPITALS pin).
Faction moves (2026-12-18, map/world_sat/faction_moves.py): a moved faction's core = its home realm region + the whole realm
regions around it, nearest first, 8-12 provinces (noldor, adunaim, variags, rhudaur among them)."""
import os, re, sys, contextlib, io, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "map"), os.path.join(ST, "map", "world_sat")]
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
        import faction_moves as fm
        cls.fm = fm
        own, _ = fm.owners(pf.rd(pf.STRAT))
        cls.own = own                                                                      # live start provinces

    def held(self, f):
        return sorted(s + "_Province" for s, o in self.own.items() if o == f)

    def realm_of(self, prov):
        return next(name for name, (_, ps) in self.R.items() if prov in ps)

    def test_new_factions_have_cores(self):
        for f in ("lindon", "noldor", "duergar", "dunland", "variags", "anduin", "rhudaur", "adunaim"):
            c = self.C.get(f, [])
            self.assertTrue(1 <= len(c) <= 12, (f, len(c)))
            self.assertEqual(len(c), len(set(c)), f)
            self.assertTrue(all(re.search(r'"%s" : \{' % re.escape(p), self.text) for p in c), f)

    def test_cores_rule(self):
        def union(provs):
            return sorted({p for s in provs for p in self.R[self.realm_of(s)][1]})
        for f in ("lindon", "dunland", "duergar"):                  # not moved: start provinces + their realms
            self.assertTrue(self.held(f), f)
            self.assertEqual(sorted(self.C[f]), union(self.held(f)), f)
        self.assertEqual(sorted(self.C["anduin"]), sorted(self.R["Anduin Vale"][1]))
        self.assertFalse(set(self.C["adunaim"]) & {s + "_Province" for s in OLD_ADUNAIM})
        for f, home in self.fm.HOMES.items():                      # moved: home realm first, then whole realms around it
            c = self.C[f]
            homes = home if isinstance(home, tuple) else (home,)                     # the Thorns hold two regions
            first = [q for h in homes for q in self.R[self.realm_of(h + "_Province")][1]]
            self.assertEqual(c[:len(first)], first, f)
            self.assertTrue(8 <= len(c) <= 12, (f, len(c)))
            for name in {self.realm_of(p) for p in c}:
                self.assertTrue(set(self.R[name][1]) <= set(c), (f, name))
            self.assertTrue(set(self.held(f)) <= set(c), f)       # it starts inside its core
        self.assertIn("Kitchi_Province", self.C["rhudaur"])
        self.assertIn("Mistrand_Province", self.C["variags"])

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
