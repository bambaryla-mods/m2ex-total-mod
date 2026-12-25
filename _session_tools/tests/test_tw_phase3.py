"""TESTWUP Phase 3 (docs/superpowers/plans/2026-11-27-testwup-phase3.md), checked on the LIVE files."""
import os, re, sys, json, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build"), os.path.join("..", "tw_build")):
    sys.path.insert(0, os.path.join(HERE, p))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
TB = os.path.join(HERE, "..", "tw_build")
BK = os.path.join(SD, "_backup_tw_phase3_2026-11-27")
rd = lambda p: open(p, encoding="latin-1", newline="").read()
from unlock_morale import UNLOCK as _UNLOCK   # the battle-doctrines morale unlock (2026-11-30)
UNLOCKED = set(_UNLOCK)

REALMS = {"cascadia": "sudmerigo", "republic": "numeriil", "yrchstomp": "numeriil", "ondonti_rem": "sudmerigo", "sejm_levy": "numeriil"}
LEGION = re.compile(r"factions \{ commonwealth, \}.*hidden_resource prot_(?:numeriil|sudmerigo)\b")   # legion_nations.py, 2026-12-23


def blocks(text):
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", text):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m:
            out[m.group(1)] = b.rstrip("\r\n")
    return out


def stats_of(b):
    f = lambda k: [x.strip() for x in re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b).group(1).split(",")]
    pri, arm, men = f("stat_pri"), f("stat_pri_armour"), f("stat_mental")
    return {"atk": int(pri[0]), "chg": int(pri[1]), "arm": int(arm[0]), "dfn": int(arm[1]), "mor": int(men[0])}


class TestStats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tw_groups
        cls.G = tw_groups
        cls.B = blocks(rd(os.path.join(SD, "export_descr_unit.txt")))
        cls.installed = json.load(open(os.path.join(TB, "installed.json")))["types"]

    def test_groups_cover_installed(self):
        from new_realms.units import DROPPED
        self.assertEqual(set(self.G.UNITS), set(self.installed) - set(DROPPED))
        for g, realm in REALMS.items():                         # they arm the two new realms since 2026-12-18
            self.assertEqual((self.G.GROUPS[g]["kind"], self.G.GROUPS[g]["nation"]), ("realm", realm), g)
        self.assertEqual(sorted(self.G.of("dawnguard")),
                         ["tw_dawnguard_regiment", "tw_dawnguard_regiment_crossbowmen", "tw_dawnguard_regiment_knights"])

    def test_stats_are_the_stat_generators(self):
        """the role averages of Phase 3 were replaced by the stat generator on 2026-12-09: its record is the truth now"""
        W = json.load(open(os.path.join(HERE, "..", "stat_generator", "written.json"), encoding="utf-8"))["edu"]
        gone = {t for t in self.G.UNITS if t not in self.B}     # the first three reward groups became orders (2026-11-29)
        self.assertEqual({self.G.UNITS[t][0] for t in gone}, {"dawnguard", "hunters", "oathkeepers"})
        self.assertEqual(len(gone), 11)
        for t in set(self.G.UNITS) - gone:
            w = W[t]
            self.assertEqual(stats_of(self.B[t]), {"atk": w["pri_atk"], "chg": w["pri_chg"], "arm": w["arm"], "dfn": w["dfn"],
                                                   "mor": w["mor"]}, t)

    @need("data/_backup_tw_phase3_2026-11-27")
    def test_other_units_untouched(self):
        old = blocks(rd(os.path.join(BK, "stats", "export_descr_unit.txt")))
        # the regional batch (2026-11-28/29, user: "scale them back to gondor level") later rescaled every regional unit
        # and swapped models: those units are owned by its manifest now
        from regional_batch.apply import load_manifest
        M = load_manifest(SS)
        later = {x["type"] for x in M.get("stats", {}).get("list", [])} | {s["type"] for s in M.get("swaps", {}).get("list", [])}
        # only the lines those areas write may differ (final review minor 2026-11-29: not the whole block); officer =
        # the Bulgarian flag switch (user 2026-11-28)
        owned = re.compile(r"^(stat_pri|stat_pri_armour|stat_mental|stat_sec|soldier|armour_ug_models|mount|officer)\s")
        keep = lambda blk: [l for l in blk.splitlines() if not owned.match(l)]
        for t, b in old.items():
            if t in later:
                self.assertEqual(keep(self.B.get(t, "")), keep(b), t)
                continue
            if not t.startswith("tw_") and t not in ("Gondor Militia", "Gondor Cavalry Militia"):   # its ownership lost commonwealth (TestGondorMilitia)
                if t in UNLOCKED:   # battle doctrines (2026-11-30): only the ', lock_morale' token was removed
                    b = re.sub(r",\s*lock_morale", "", b)
                self.assertEqual(self.B.get(t), b, t)


def edb_lines(edb):
    """[(building, unit, line)] of every recruit_pool line."""
    out, b = [], None
    for l in edb.splitlines():
        m = re.match(r"\s*building\s+(\S+)", l)
        if m:
            b = m.group(1)
        m = re.match(r'\s*recruit_pool\s+"([^"]+)"', l)
        if m:
            out.append((b, m.group(1), l.strip()))
    return out


class TestDraugr(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tw_groups
        cls.G = tw_groups
        cls.L = edb_lines(rd(os.path.join(SD, "export_descr_buildings.txt")))

    def test_draugr_lines(self):
        """they recruit in every building their template does; since the horde split (2026-12-11) the Barrow Dead own them
        alone, at their own rates"""
        for t, tpl in self.G.DRAUGR_LINES.items():
            mine = [(b, l) for b, u, l in self.L if u == t]
            self.assertTrue(mine, t)
            self.assertLessEqual({b for b, u, _l in self.L if u == tpl and b not in ("castle_keep", "dark_lair")},
                                 {b for b, _l in mine}, t)
            self.assertTrue(all("factions { cairndead, }" in l for _b, l in mine), t)   # horde split 2026-12-11

    def test_no_other_tw_lines(self):
        for b, u, l in self.L:
            if u in self.G.UNITS and not u.startswith("tw_draugr") and not LEGION.search(l):
                self.assertIn("factions { %s, }" % REALMS[self.G.UNITS[u][0]], l, (b, u))


def keep_lines(edb):
    """{unit: [(keep level, line)]} inside the castle_keep chain."""
    out, inside, lvl = {}, False, None
    for l in edb.splitlines():
        if re.match(r"\s*building\s+castle_keep\b", l):
            inside = True
        elif re.match(r"\s*building\s+\S+", l):
            inside = False
        if not inside:
            continue
        m = re.match(r"\s*(keep_\w+)\s+castle\s+requires", l)
        if m:
            lvl = m.group(1)
        m = re.match(r'\s*recruit_pool\s+"([^"]+)"', l)
        if m:
            out.setdefault(m.group(1), []).append((lvl, l.strip()))
    return out


class TestRegionals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tw_groups
        cls.G = tw_groups
        cls.edb = rd(os.path.join(SD, "export_descr_buildings.txt"))
        cls.K = keep_lines(cls.edb)
        cls.nut = open(os.path.join(SS, "script", "ss63", "protectorate_data.nut"), encoding="utf-8").read()

    def test_hidden_resources_121(self):
        res = next(l for l in self.edb.splitlines() if l.startswith("hidden_resources")).split()[1:]
        self.assertGreaterEqual(len(res), 121)
        self.assertEqual(len(res), len(set(res)))
        for g in REALMS:
            self.assertNotIn(f"prot_{g}", res)

    def test_recruit_filter_sees_keep(self):
        t = open(os.path.join(SS, "script", "ss63", "recruit_groups.nut"), encoding="utf-8").read()
        native = re.findall(r'(?m)^\s*\["([^"]+)"\] = \[[^\]]*"native"', t)
        self.assertNotIn("tw_sejm_levy_infantry", native)      # Numeriil's, not a legion pick (Cascadian ones are, 2026-12-23)
        self.assertGreater(len(native), 100)


class TestGondorMilitia(unittest.TestCase):
    """User 2026-11-27: the CW's Gondor Militia was Dol Amroth's unit (Dol Amroth look); swap it for a Gondor unit."""
    @classmethod
    def setUpClass(cls):
        cls.B = blocks(rd(os.path.join(SD, "export_descr_unit.txt")))
        cls.edb = rd(os.path.join(SD, "export_descr_buildings.txt"))
        cls.K = keep_lines(cls.edb)

    def own(self, t):
        return [x.strip() for x in re.search(r"(?m)^ownership\s+([^;\r\n]*)", self.B[t]).group(1).split(",")]

    def test_amroth_unit_no_longer_commonwealth(self):
        self.assertNotIn("commonwealth", self.own("Gondor Militia"))
        self.assertFalse([l for l in re.findall(r'(?m)^.*recruit_pool\s+"Gondor Militia"[^\r\n]*', self.edb) if "commonwealth" in l])

    def test_the_militia_clone_is_gone(self):
        """cw_gondor_militia was deleted with the limited protectorate rosters (user 2026-12-18); Dol Amroth keeps its own"""
        self.assertNotIn("cw_gondor_militia", self.B)
        self.assertNotIn("cw_gondor_militia", self.edb)
        self.assertIn("amroth", self.own("Gondor Militia"))


if __name__ == "__main__":
    unittest.main()
