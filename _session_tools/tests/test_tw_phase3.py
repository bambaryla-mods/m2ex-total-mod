"""TESTWUP Phase 3 (docs/superpowers/plans/2026-11-27-testwup-phase3.md), checked on the LIVE files."""
import os, re, sys, json, unittest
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

REGIONS = {"cascadia": ["Sitka", "Vancouver", "Celilo"], "republic": ["Louisville", "Detroit", "Chicago", "New_Orleans"],
           "yrchstomp": ["Pueblo_Bonito", "Wanuskewin", "Omaha"], "ondonti_rem": ["Kurgan", "Ulytau", "Kimak", "Hildorien"]}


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
        self.assertEqual(set(self.G.UNITS), set(self.installed))
        for g, regs in REGIONS.items():
            self.assertEqual(self.G.GROUPS[g]["kind"], "regional", g)
            self.assertEqual(self.G.GROUPS[g]["regions"], regs, g)
            self.assertEqual(self.G.GROUPS[g]["res"], f"prot_{g}", g)
        self.assertEqual(sorted(self.G.of("dawnguard")),
                         ["tw_dawnguard_regiment", "tw_dawnguard_regiment_crossbowmen", "tw_dawnguard_regiment_knights"])

    def test_cw_stats_at_average(self):
        from ep_common import cw_average
        for t, (g, role, tier) in self.G.UNITS.items():
            if g == "draugr":
                continue
            want = cw_average(role, tier)
            self.assertEqual(stats_of(self.B[t]), want, t)

    def test_draugr_prof_undead(self):
        import me_stats as ms
        peers = [u["stats"] for t, u in ms.ss_units().items() if "undead" in u["own"] and u["role"] != "siege"]
        for t in self.G.of("draugr"):
            self.assertEqual(ms.tier_of(stats_of(self.B[t]), peers), "prof", t)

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
        for t, tpl in self.G.DRAUGR_LINES.items():
            mine = [(b, l) for b, u, l in self.L if u == t]
            want = [(b, l.replace(f'"{tpl}"', f'"{t}"', 1)) for b, u, l in self.L
                    if u == tpl and b not in ("castle_keep", "dark_lair")]   # both chains are regenerated by their tools
            self.assertTrue(mine, t)
            self.assertEqual(sorted(mine), sorted(want), t)
            self.assertTrue(all("factions { undead, }" in l for _b, l in mine), t)

    def test_no_other_tw_lines(self):
        for b, u, l in self.L:
            if u.startswith("tw_") and not u.startswith("tw_draugr"):
                self.assertTrue(b == "castle_keep" and "hidden_resource prot_" in l, (b, u))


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

    def test_regional_keep_lines(self):
        first = {"prof": "keep_castle", "elite": "keep_citadel"}
        for t, (g, role, tier) in self.G.UNITS.items():
            if self.G.GROUPS[g]["kind"] != "regional":
                continue
            ls = self.K.get(t, [])
            self.assertTrue(ls, t)
            self.assertEqual(ls[0][0], first[tier], t)
            for _lvl, l in ls:
                self.assertIn(f"hidden_resource prot_{g}", l, t)
                self.assertIn("hidden_resource region_full", l, t)
                self.assertIn("factions { commonwealth, }", l, t)

    def test_protectorate_data_nations(self):
        for g, regs in REGIONS.items():
            row = re.search(r"(?m)^\s*%s = \{[^\n]*\}" % g, self.nut)
            self.assertIsNotNone(row, g)
            self.assertIn(f'res = "prot_{g}"', row.group(0))
            self.assertEqual(re.findall(r'"([^"]+)"', row.group(0).split("regions = ")[1]), regs, g)
            for r in regs:
                self.assertIn(f'["{r}"] = "{g}",', self.nut)
        old = open(os.path.join(BK, "regionals", "protectorate_data.nut"), encoding="utf-8").read()
        # the regional batch (2026-11-29) re-homed HRE/Kipchaks/Venice and handed Munich/Caffa/Zagreb to new nations
        moved = re.compile(r'^\s*(hre|kipchaks|venice) = \{|^\s*\["(Munich|Caffa|Zagreb)"\] = ')
        for l in old.splitlines():
            if moved.match(l):
                continue
            self.assertIn(l, self.nut.splitlines())

    def test_hidden_resources_121(self):
        res = next(l for l in self.edb.splitlines() if l.startswith("hidden_resources")).split()[1:]
        self.assertGreaterEqual(len(res), 121)                  # 135 since the regional batch (14 nations, 2026-11-29)
        self.assertEqual(len(res), len(set(res)))
        for g in REGIONS:
            self.assertIn(f"prot_{g}", res)

    def test_recruit_filter_sees_keep(self):
        t = open(os.path.join(SS, "script", "ss63", "recruit_groups.nut"), encoding="utf-8").read()
        native = re.findall(r'(?m)^\s*\["([^"]+)"\] = \[[^\]]*"native"', t)
        self.assertIn("tw_cascadian_legion_swordsmen", native)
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

    def test_gondor_look_clone_in_amroth_fief(self):
        b = self.B["cw_gondor_militia"]
        g = self.B["gondor light swordsmen"]
        for key in ("soldier", "armour_ug_models"):
            self.assertEqual(re.search(r"(?m)^%s\s+([^\r\n]*)" % key, b).group(1), re.search(r"(?m)^%s\s+([^\r\n]*)" % key, g).group(1))
        self.assertEqual(self.own("cw_gondor_militia"), ["commonwealth"])
        ls = self.K.get("cw_gondor_militia", [])
        self.assertTrue(ls)
        self.assertEqual(ls[0][0], "keep_motte")
        self.assertTrue(all("hidden_resource prot_amroth" in l and "hidden_resource region_full" in l for _v, l in ls))
        self.assertTrue(os.path.exists(os.path.join(SD, "ui", "units", "commonwealth", "#cw_gondor_militia.tga")))

    def test_cavalry_swap(self):
        self.assertNotIn("commonwealth", self.own("Gondor Cavalry Militia"))
        b, g = self.B["cw_gondor_cavalry_militia"], self.B["Gondor Cavalry"]
        for key in ("soldier", "mount", "armour_ug_models"):
            self.assertEqual(re.search(r"(?m)^%s\s+([^\r\n]*)" % key, b).group(1),
                             re.search(r"(?m)^%s\s+([^\r\n]*)" % key, g).group(1))
        ls = self.K.get("cw_gondor_cavalry_militia", [])
        self.assertTrue(ls and all("hidden_resource prot_amroth" in l for _v, l in ls))
        self.assertFalse([l for l in re.findall(r'(?m)^.*recruit_pool\s+"Gondor Cavalry Militia"[^\r\n]*', self.edb)
                          if "commonwealth" in l])


if __name__ == "__main__":
    unittest.main()
