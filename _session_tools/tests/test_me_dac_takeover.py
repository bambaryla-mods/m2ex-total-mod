"""User 2026-11-25 on the 11 units plan 1 left on their own look (their skeleton could not animate the DaC look): 'use DaC
approach. change it so they work based on DaC and that's it, rename or sth'. Each now IS its DaC counterpart: DaC's
soldier (skeleton) model and looks, weapons, name; its own type id, owners and recruitment stay."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "me_build"), os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))


class TestDacTakeover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import dac_takeover as dt, dac_import as di
        from ep_common import slug
        cls.dt, cls.di, cls.slug = dt, di, staticmethod(slug)
        cls.edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
        cls.txt = open(os.path.join(SD, "text", "export_units.txt"), encoding="utf-16").read()
        import modeldb as mdb
        cls.models = {e["name"].lower() for e in mdb.parse(open(os.path.join(SD, "unit_models", "battle_models.modeldb"),
                                                                 encoding="latin-1", newline="").read())[2]}

    def block(self, t):
        return re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % re.escape(t), self.edu).group(0)

    def test_eleven(self):
        self.assertEqual(len(self.dt.TAKEOVER), 11)

    @need("DAC")
    def test_units_are_their_dac_counterparts(self):
        for ss, dac in self.dt.TAKEOVER.items():
            d = self.di.dac_unit(dac)
            b = self.block(ss)
            sol = re.search(r"(?m)^soldier\s+([^,\s]+)", b).group(1)
            self.assertEqual(sol, "me_" + self.slug(re.search(r"(?m)^soldier\s+([^,\s]+)", d["block"]).group(1)), ss)
            looks = [x.strip() for x in re.search(r"(?m)^armour_ug_models\s+([^\r\n]*)", b).group(1).split(",")]
            self.assertEqual(looks[0], "me_" + self.slug(d["look_models"][0]), ss)
            for m in [sol] + looks:
                self.assertIn(m.lower(), self.models, (ss, m))
            dic = re.search(r"(?m)^dictionary\s+(\S+)", b).group(1)
            self.assertIn("{%s}%s" % (dic, d["name"]), self.txt, ss)

    def test_every_projectile_exists(self):
        """game died at startup 2026-11-25: 'stat_pri statistic refers to non-existant projectile type isengard_bomb'
        (the DaC Nazg Hai on Uruk-Hai Bodyguards); every unit's missile must be one descr_projectile defines"""
        proj = open(os.path.join(SD, "descr_projectile.txt"), encoding="latin-1").read()
        have = {m.lower() for m in re.findall(r"(?m)^projectile\s+(\S+)", proj)}
        bad = []
        for b in re.split(r"\r?\n(?=type\s)", self.edu):
            for k in ("stat_pri", "stat_sec", "stat_ter"):
                m = re.search(r"(?m)^%s[ \t]+([^\r\n;]*)" % k, b)
                v = [x.strip() for x in m.group(1).split(",")] if m else []
                if len(v) > 2 and v[2].lower() not in ("no", "0") and v[2].lower() not in have:
                    bad.append((b.split("\n")[0].strip(), k, v[2]))
        self.assertEqual(bad, [])

    def test_bodyguard_stays_a_general_unit(self):
        self.assertRegex(self.block("Uruk-Hai Bodyguards"), r"(?m)^attributes[^\r\n]*\bgeneral_unit\b")


if __name__ == "__main__":
    unittest.main()
