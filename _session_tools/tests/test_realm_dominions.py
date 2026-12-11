"""Dominion ranks, Task 1 (docs/superpowers/plans/2026-12-02-realm-dominions.md): the dominions / continents tables that
gen_realms.py writes into realm_data.nut."""
import os, re, sys, contextlib, io, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "map")]
NUT = os.path.join(ST, "..", "script", "ss63", "realm_data.nut")
PROT = os.path.join(ST, "..", "script", "ss63", "protectorate_data.nut")

CONTINENTS = [("slowianszczyzna", ["rus", "nowogrod", "wolga", "balkany", "czechy"]),
              ("europa", ["francja", "brytania", "hiszpania", "italia", "germania", "skandynawia", "hellada", "bizancjum"]),
              ("wschod", ["kaukaz", "turan", "tarym", "syberia", "indie", "arabia"]),
              ("srodziemie", ["lindon", "noldor", "duergar", "dunland", "anduin", "adunaim", "rhudaur"]),
              ("nowy_swiat", ["svart", "uruks", "yrch", "dominion", "variags"])]
FACTION_SOURCES = {"rus": ["rohan"], "nowogrod": ["dale"], "wolga": ["thorns"], "francja": ["eldar"], "brytania": ["silvan"],
                   "hiszpania": ["arnor", "galadhrim"], "italia": ["gondor"], "germania": ["europa"], "skandynawia": ["norgebor"],
                   "hellada": ["laconum"], "bizancjum": ["amroth"], "kaukaz": ["eriador"], "turan": ["rhun"],
                   "tarym": ["alpenluin"], "syberia": ["ondonti"], "indie": ["goblins"], "arabia": ["harad"],
                   "lindon": ["lindon"], "noldor": ["noldor"], "duergar": ["duergar"], "dunland": ["dunland"],
                   "anduin": ["anduin"], "adunaim": ["adunaim"], "rhudaur": ["rhudaur"], "svart": ["svart"],
                   "uruks": ["uruks"], "yrch": ["yrch"], "dominion": ["dominion"], "variags": ["variags"]}
PURGE = {"indie": "Goblinów", "syberia": "Ondontich", "uruks": "Uruków", "yrch": "Yrchów", "rhudaur": "Rhudaurczyków",
         "dominion": "Angmarczyków", "noldor": "Noldorów", "duergar": "Duergarów", "svart": "Svartalfów"}
CULM = ["Cesarz Słowiańszczyzny", "Augustus Europy", "Imperator Wschodu", "Pan Śródziemia", "Poskromiciel Nowego Świata"]


def strings(s):
    return re.findall(r'"([^"]*)"', s)


def block(t, key):
    s = t.index(f"  {key} = ")
    open_ch = t[s + len(f"  {key} = ")]
    close = "  }" if open_ch == "{" else "  ]"
    return t[s:t.index("\n" + close, s)]


def dominions_of(t):
    out = {}
    for m in re.finditer(r'(?m)^    (\w+) = \{ name = "([^"]*)", gen = "([^"]*)", continent = "(\w+)", kind = "(\w+)", '
                         r'people = "([^"]*)", provinces = \[([^\]]*)\] \}', block(t, "dominions")):
        out[m.group(1)] = dict(name=m.group(2), gen=m.group(3), continent=m.group(4), kind=m.group(5), people=m.group(6),
                               provinces=strings(m.group(7)))
    return out


def continents_of(t):
    return [dict(id=m.group(1), name=m.group(2), gen=m.group(3), culm=m.group(4), ids=strings(m.group(5)))
            for m in re.finditer(r'\{ id = "(\w+)", name = "([^"]*)", gen = "([^"]*)", culm = "([^"]*)", ids = \[([^\]]*)\] \}',
                                 block(t, "continents"))]


def cores_of(t):
    blk = block(t, "cores")
    return {m.group(1): strings(m.group(2)) for m in re.finditer(r"(?m)^    (\w+) = \[([^\]]*)\]", blk)}


def regions_of(t):
    return {m.group(1): strings(m.group(2)) for m in re.finditer(r'\{ id = "([^"]+)", name = "[^"]+", capital = "[^"]+", '
                                                                  r'provinces = \[([^\]]*)\] \}', t)}


class TestRealmDominions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_realms
        with contextlib.redirect_stdout(io.StringIO()):
            cls.text = gen_realms.generate(NUT)
        cls.D = dominions_of(cls.text)
        cls.C = continents_of(cls.text)
        cls.cores = cores_of(cls.text)
        cls.regions = regions_of(cls.text)
        cls.prot = {m.group(1): strings(m.group(2)) for m in re.finditer(
            r'(?m)^    (\w+) = \{ label = "[^"]*", title = "[^"]*", res = "[^"]*", regions = \[([^\]]*)\] \}',
            open(PROT, encoding="utf-8").read())}

    def test_counts(self):
        self.assertEqual(len(self.D), 31)
        self.assertEqual([(c["id"], c["ids"]) for c in self.C], CONTINENTS)
        ids = [i for c in self.C for i in c["ids"]]
        self.assertEqual(sorted(ids), sorted(self.D))
        for c in self.C:
            for i in c["ids"]:
                self.assertEqual(self.D[i]["continent"], c["id"])

    def test_core_sources(self):
        for d, facs in FACTION_SOURCES.items():
            want = list(dict.fromkeys(p for f in facs for p in self.cores[f]))
            self.assertEqual(self.D[d]["provinces"], want, d)

    def test_protectorate_sources(self):
        def provs(nations):
            return list(dict.fromkeys(p for n in nations for r in self.prot[n] for p in self.regions[r]))
        self.assertEqual(self.D["balkany"]["provinces"], provs(["serbia", "bulgaria", "croatia"]))
        self.assertEqual(self.D["czechy"]["provinces"], provs(["bohemia"]))
        self.assertTrue(self.D["balkany"]["provinces"] and self.D["czechy"]["provinces"])

    def test_shared_province_counts_for_both(self):
        self.assertIn("Paris_Province", self.D["francja"]["provinces"])
        self.assertIn("Paris_Province", self.D["germania"]["provinces"])

    def test_purge_kinds(self):
        for d, v in self.D.items():
            if d in PURGE:
                self.assertEqual((v["kind"], v["people"]), ("purge", PURGE[d]), d)
            else:
                self.assertEqual((v["kind"], v["people"]), ("rule", ""), d)

    def test_names(self):
        for d, v in self.D.items():
            self.assertTrue(v["name"] and v["gen"], d)
        self.assertEqual([c["culm"] for c in self.C], CULM)
        self.assertEqual([c["gen"] for c in self.C], ["Słowiańszczyzny", "Europy", "Wschodu", "Śródziemia", "Nowego Świata"])
        # nominative, for the held-lands tooltip and the culmination letter (review finding 6, 2026-12-03)
        self.assertEqual([c["name"] for c in self.C], ["Słowiańszczyzna", "Europa", "Wschód", "Śródziemie", "Nowy Świat"])

    def test_no_clash_with_union_labels(self):
        # the held tooltip lists the union labels too: "Litwa, Ruś, Węgry, Międzymorze, Ruś" (review finding 7)
        for d, v in self.D.items():
            self.assertNotIn(v["name"], {"Litwa", "Ruś", "Węgry", "Międzymorze"}, d)
        self.assertEqual((self.D["rus"]["name"], self.D["rus"]["gen"]), ("Ruś Kijowska", "Rusi Kijowskiej"))


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
