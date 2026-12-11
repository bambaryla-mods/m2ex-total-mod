"""ME plan 4 final-review fixes (2026-11-24 night)."""
import os, re, sys, json, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "map"))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
NUT = os.path.join(SS, "script", "ss63")


def rd(p):
    return open(p, encoding="utf-8").read()


def realms():
    return {m.group(1): (m.group(2), m.group(3), re.findall(r'"([^"]+)"', m.group(4))) for m in re.finditer(
        r'\{ id = "([^"]*)", name = "([^"]*)", capital = "([^"]*)", provinces = \[([^\]]*)\] \}', rd(os.path.join(NUT, "realm_data.nut")))}


def strat():
    import place_factions as pf
    return pf.sections(pf.rd(pf.STRAT))


class TestReviewFixes(unittest.TestCase):
    def test_protectorate_regions_are_realm_ids(self):
        """Important 1: the Almohad protectorate keyed on 'Marrakesh' lost its realm when the id drifted to 'Veracruz'"""
        ids = realms()
        block = re.search(r"regionNation = \{(.*?)\}", rd(os.path.join(NUT, "protectorate_data.nut")), re.S).group(1)
        keys = re.findall(r'\["([^"]+)"\]\s*=', block)
        self.assertTrue(keys)
        for k in keys:
            self.assertIn(k, ids, k)

    def test_morocco_and_tripolitania_keep_their_provinces(self):
        r = realms()
        self.assertEqual(r["Marrakesh"][0], "Morocco")
        self.assertNotIn("Veracruz_Province", r["Marrakesh"][2])
        trip = next(v for v in r.values() if v[0] == "Tripolitania")
        self.assertNotIn("San_Juan_Province", trip[2])

    def test_me_garrisons(self):
        """Important 2: Middle-earth towns held by rebels / undead / beastmen get 3 units of the land's own people"""
        import me_garrisons as mg, gen_me_arrivals as ga
        own = ga.ownership()
        data = rd(os.path.join(NUT, "start_garrison_data.nut"))
        r = realms()
        holder = {}
        for f, s in strat().items():
            for m in re.finditer(r"(?m)^[ \t]+region\s+(\S+)_Province", s):
                holder[m.group(1)] = f
        n = 0
        for realm, people in mg.PEOPLE.items():
            provs = next(v[2] for v in r.values() if v[0] == realm)
            for p in provs:
                sett = p[:-len("_Province")]
                h = holder.get(sett)
                if h not in ("slave", "undead", "forest"):
                    continue
                m = re.search(r'(?m)^\s*"%s"\s*:\s*(\[.*\])\s*$' % re.escape(sett), data)
                self.assertIsNotNone(m, (realm, sett))
                units = json.loads(m.group(1))
                self.assertGreaterEqual(len(units), 3, (realm, sett))
                for u in units:
                    self.assertIn(h, own.get(u, ()), (sett, u))
                    if h == "slave":
                        self.assertIn(people, own.get(u, ()), (sett, u))
                n += 1
        self.assertGreater(n, 100)

    def test_variag_capitals_built(self):
        s = strat()["variags"]

        def level(prov):
            m = re.search(r"(?ms)^settlement[^\n]*\n\{\s*level (\w+)\s*region %s_Province\s(.*?)^\}" % prov, s)
            return m.group(1), len(re.findall(r"(?m)^\s*type ", m.group(2)))
        self.assertEqual(level("Codo")[0], "large_town")
        self.assertGreaterEqual(level("Codo")[1], 3)
        for p in ("Oeiras", "Remanso", "Aracuai", "Belo_Horizonte", "Governador_Valadares", "Ouro_Preto"):
            self.assertEqual(level(p)[0], "town", p)
            self.assertGreaterEqual(level(p)[1], 1, p)


if __name__ == "__main__":
    unittest.main()
