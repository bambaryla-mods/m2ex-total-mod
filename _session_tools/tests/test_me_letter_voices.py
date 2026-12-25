"""ME plan 5 Task 4 (rev. 2): letter voices for the Middle-earth factions; the Galadhrim lose the old Noldor forge
theme; the evil Noldor (noldor) are their own DARK group, never 'elven brothers'."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SC = os.path.join(HERE, "..", "..", "script", "ss63")
SD = os.path.join(HERE, "..", "..", "data")
NEW = ["lindon", "noldor", "scros", "duergar", "dunland", "variags", "anduin", "rhudaur"]
# the ten herds and dead domains of the horde split (2026-12-11): letters_voice.nut fills them from court_voice_kin.nut
KIN = {"ratswarm", "ratclans", "marshkin", "lizards", "saurians", "ironbound", "marshknights", "drowned", "cairndead",
       "deadelves"}


def voices():
    """faction -> slot -> the whole text of its pool, from court_voice_near/far/dark.nut (2026-11-25: every slot a pool)"""
    out = {}
    for part in ("near", "far", "dark"):
        with open(os.path.join(SC, f"court_voice_{part}.nut"), encoding="utf-8") as f:
            t = f.read()
        for m in re.finditer(r"(?ms)^    (\w+) = \{[^\n]*\n(.*?)^    \}", t):
            out[m.group(1)] = {k.group(1): k.group(2) for k in
                               re.finditer(r"(?ms)^        (\w+) = (\[.*?\])[ \t]*$", m.group(2))}
    return out


class TestLetterVoices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.voice = open(os.path.join(SC, "letters_voice.nut"), encoding="utf-8").read()
        cls.data = open(os.path.join(SC, "letters_data.nut"), encoding="utf-8").read()
        cls.V = voices()
        cls.facs = re.findall(r"(?m)^faction\s+(\w+)", open(os.path.join(SD, "descr_sm_factions.txt"), encoding="latin-1").read())

    def test_every_faction_has_a_voice(self):
        keys = set(self.V["gondor"])
        lam = {k for k, v in self.V["gondor"].items() if "@(c)" in v}
        self.assertEqual(len(keys), 16)
        self.assertEqual(lam, {"take", "lose", "last", "rise"})
        self.assertEqual({f for f in self.facs if f not in self.V and f != "papal_states"}, KIN)
        self.assertIn('require("ss63.court_voice_kin")', self.voice)
        for f in self.facs:
            if f == "papal_states" or f in KIN:
                continue
            self.assertIn(f, self.V, f)
            self.assertEqual(set(self.V[f]), keys, f)
            for k in lam:
                self.assertEqual(self.V[f][k].count('$"'), self.V[f][k].count("@(c)"), (f, k))

    def test_galadhrim_not_forgers(self):
        b = " ".join(self.V["galadhrim"].values()).lower()
        for w in ("forge", "smith", "craft"):
            self.assertNotIn(w, b)
        self.assertIn("galadhrim", b)

    def test_noldor_never_means_the_galadhrim(self):
        """'Noldor' names the evil noldor faction only (Dunland may hate them); never the Galadhrim or Arnor's allies"""
        for f in ("galadhrim", "arnor", "eldar", "silvan", "lindon"):
            self.assertNotIn("Noldor", " ".join(self.V[f].values()), f)

    def test_noldor_are_dark(self):
        grp = re.search(r'(?m)^    noldor\s*= \{ grp = "(\w+)"', self.data).group(1)
        kin = re.search(r"(?m)^let KIN = \{([^}]*)\}", self.data).group(1)
        dark = re.search(r"(?m)^let DARK = \{([^}]*)\}", self.data).group(1)
        self.assertNotIn(f"{grp} = true", kin)
        self.assertIn(f"{grp} = true", dark)

    def test_voice_matches_people(self):
        short = {m.group(1): m.group(2) for m in re.finditer(r'(?m)^    (\w+)\s*= \{ grp = "\w+",\s*people = "[^"]*", short = "([^"]+)"', self.data)}
        for f in NEW:
            for k in ("take", "war"):
                self.assertIn(short[f].split()[0], self.V[f][k], (f, k))


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
