"""Regional batch stats (user 2026-11-28: regional units had 'absolutely CRAZY stats' - "scale them back to gondor level",
all regional units). Every Rg_ and Prot_ unit: each stat x (Gondor median / Commonwealth median) for its role; shield 0
when the source unit has none."""
import os, re, sys, json, shutil, tempfile, unittest, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()


@need("CRPFR")
class TestStats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import stats
        cls.s = stats
        cls.edu = stats.original_edu(SS)
        cls.P = stats.plan(cls.edu)
        cls.new = stats.apply_text(cls.edu, cls.P)
        cls.rows = {r["type"]: r for r in stats.read_rows(cls.new)}
        cls.old_rows = {r["type"]: r for r in stats.read_rows(cls.edu)}

    def test_covers_every_regional_unit(self):
        regional = [t for t, r in self.old_rows.items() if r["dic"].startswith(("Rg_", "Prot_"))]
        self.assertEqual(sorted(p["type"] for p in self.P), sorted(regional))
        self.assertGreater(len(regional), 600)

    def test_at_gondor_level(self):
        """each slot gets Gondor's stat for its weapon at its tier: per role, the regional median sits at Gondor's
        median (+-20%), and no regional unit beats every other faction's best unit of its class"""
        rows = list(self.rows.values())
        gd = {}
        for r in rows:
            if r["own"][:1] == ["gondor"] and r["cat"] in ("infantry", "cavalry"):
                gd.setdefault(self.s.edu_role(r), []).append(r)
        pools = self.s.gondor_pools(rows)
        for role, pool in pools.items():
            ours = [self.rows[p["type"]] for p in self.P if p["role"] == role and p["tier"] == "prof"]   # tier mix differs per role
            if len(ours) < 5:
                continue
            for k in ("atk", "arm", "mor"):
                g, o = S.median([x[k] for x in pool]), S.median([x[k] for x in ours])
                self.assertLessEqual(o, g * 1.2 + 1, (role, k, o, g))
        others = [r for r in rows if not r["cw"] and r["cat"] in ("infantry", "cavalry")]
        top = {}
        for r in others:
            for k in ("atk", "chg", "arm", "dfn", "shd", "mor"):
                top[(r["cat"], r["cls"], k)] = max(top.get((r["cat"], r["cls"], k), 0), r[k])
        for p in self.P:
            r = self.rows[p["type"]]
            for k in ("atk", "chg", "arm", "dfn", "shd", "mor"):
                if (r["cat"], r["cls"], k) in top:
                    self.assertLessEqual(r[k], top[(r["cat"], r["cls"], k)], (p["type"], k))

    def test_shield_zero_without_source_shield(self):
        n = 0
        for p in self.P:
            if p["src_shield"] == 0:
                n += 1
                self.assertEqual(self.rows[p["type"]]["shd"], 0, p["type"])
        self.assertGreater(n, 50)

    def test_light_medium_heavy_order_kept(self):
        """a nation's Light < Heavy unit of the same weapon stays that way (attack + armour + defence)"""
        power = lambda r: r["atk"] + r["arm"] + r["dfn"]
        for t, r in self.rows.items():
            if not r["dic"].startswith(("Rg_", "Prot_")) or " Light " not in f" {t} ":
                continue
            h = t.replace(" Light ", " Heavy ")
            if h in self.rows and power(self.old_rows[t]) < power(self.old_rows[h]):
                self.assertLessEqual(power(r), power(self.rows[h]), (t, h))

    def test_remove_round_trip(self):
        root = tempfile.mkdtemp(prefix="rb_stats_")
        try:
            os.makedirs(os.path.join(root, "data"))
            open(os.path.join(root, "data", "export_descr_unit.txt"), "w", encoding="latin-1", newline="").write(self.edu)
            self.s.apply(root, False)
            self.assertNotEqual(rd(os.path.join(root, "data", "export_descr_unit.txt")), self.edu)
            self.s.remove(root)
            self.assertEqual(rd(os.path.join(root, "data", "export_descr_unit.txt")), self.edu)
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
