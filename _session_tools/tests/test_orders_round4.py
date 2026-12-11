"""Knightly orders round 4 (user 2026-11-29, after the round-3 battles): Hospitaller sergeant light cavalry hold the
shield, the last shield remnants off Templar bowmen and Oathkeeper arquebusiers / crossbowmen, a held shield for
Livonian sergeant spearmen, the Red Cross sergeant spear through the fist, look battles only for these units.
python -m unittest tests.test_orders_round4 (from _session_tools)."""
import os, sys, unittest
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for _p in ("unit_models", "me_build"):
    sys.path.insert(0, os.path.join(HERE, "..", _p))
from orders_build import roster as RS

ASKED = [("hospitaller", "lcav"), ("templar", "bow"), ("livonian", "spear"), ("redcross", "spear"),
         ("oathkeepers", "gun"), ("oathkeepers", "xbow")]


def src(o, slot):
    s = RS.BY_ID[o]["slots"][slot][0]
    return (s[1], s[2]) if s[0] == "conv" else (s[0],) + tuple(x for x in s[1:3] if isinstance(x, str))


class Models:
    @classmethod
    def load(cls):
        import modeldb as mdb, guns_mesh
        from regional_batch import shields as SH
        cls.SH, cls.gm = SH, guns_mesh
        cls.E = {e["name"].lower(): e for e in mdb.parse(open(SH.DB, encoding="latin-1", newline="").read())[2]}

    @classmethod
    def mesh(cls, name):
        return cls.gm.Mesh(cls.SH._p(cls.E[name.lower()]["lods"][0][0]))


class Roster(unittest.TestCase):
    def test_hospitaller_light_cavalry_on_the_shielded_body(self):
        """'hospitaller sergeant light cavalry could get the shield into their left hand?'"""
        self.assertEqual(src("hospitaller", "lcav"), ("rider_spear", "sgs"))

    def test_livonian_spearmen_take_a_held_shield(self):
        """'livonian sergeant spearmen need a shield in hand'"""
        self.assertEqual(src("livonian", "spear"), ("spear", "gsh"))
        donor, cat, hide = RS.BY_ID["livonian"]["shields"]["gsh"]
        self.assertEqual(donor, ("livonian", "dism"))

    def test_pole_weapons_take_the_bodys_grip(self):
        from orders_build import convert as CV
        for r in ("spear", "rider_spear", "rider_lance"):
            self.assertTrue(CV.RECIPES[r][2].get("grip"), r)

    def test_battles_only_for_what_was_asked(self):
        """'remove historical battles existing and new ones only for the things i asked for'"""
        from orders_build import battles as BT
        B = BT.plan()
        got = sorted(u for b in B for _, us in b["sides"] for u, _ in us)
        self.assertEqual(got, sorted(RS.unit_type(o, s) for o, s in ASKED))


class Detection(unittest.TestCase, Models):
    @classmethod
    def setUpClass(cls):
        cls.load()

    def arm_islands_left(self, name, cat):
        """after strip_held: islands of group `cat` still bound (>= 80 %) to the shield arm"""
        from orders_build import shields as OS
        m = self.mesh(name)
        OS.strip_held(m)
        B = np.asarray(m.bone_idx())
        out = []
        for g in m.groups:
            if g.cat == cat and len(g.tris) > 1:
                for tris in self.SH._islands([tuple(t) for t in g.tris]):
                    vs = sorted({i for t in tris for i in t})
                    if np.isin(B[vs, 2], self.SH.SHIELD_BONES).mean() >= 0.8:
                        out.append(len(tris))
        return out

    def test_hild_groups_go_whole(self):
        """MEDM's German 'Hild' (Schild) groups on the Templar sergeants: the bowmen kept straps and boss bits"""
        self.assertEqual(self.arm_islands_left("om_templar_sword_0", "Hild"), [])

    def test_kotc_board_goes_with_its_back_face(self):
        """the Oathkeeper shield is a board inside KOTC_Helm: its 10-vertex back face stayed (baked check wants 12)"""
        self.assertEqual(self.arm_islands_left("tw_knights_of_the_rim", "Head"), [])


class Applied(unittest.TestCase, Models):
    @classmethod
    def setUpClass(cls):
        cls.load()
        from orders_build import units as UN
        cls.P = UN.plan()

    def models(self, oid, slot):
        u = next(u for u in self.P["units"] if u["order"] == oid and u["slot"] == slot)
        return list(dict.fromkeys(u["models"]))

    def test_shields_where_asked(self):
        from orders_build import shields as OS
        for oid, slot in (("hospitaller", "lcav"), ("livonian", "spear")):
            for m in self.models(oid, slot):
                self.assertTrue(OS.held_parts(self.mesh(m)), (oid, slot, m))
        for oid, slot in (("templar", "bow"), ("oathkeepers", "gun"), ("oathkeepers", "xbow")):
            for m in self.models(oid, slot):
                self.assertEqual(OS.held_parts(self.mesh(m)), [], (oid, slot, m))

    def test_hunters_mounted_skirmishers_at_light_cavalry_speed(self):
        """'hunter's mounted skirmishers are freakishly fast': TESTWUP's move_speed_mod 1.6 (ours copy it) -> 1.15, the top
        of the mod's light cavalry"""
        import re
        from orders_build.common import EDU, rd
        edu = rd(EDU)
        for t in ("tw_hunters_order_mounted_skirmishers", "ord_hunters_lcav"):
            b = re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s)" % t, edu).group(0)
            self.assertLessEqual(float(re.search(r"(?m)^move_speed_mod\s+([\d.]+)", b).group(1)), 1.15, t)

    def test_redcross_spear_through_the_fist(self):
        """'red cross sergeant spearmen need the spear a bit back': the shaft passes the hand where the body's own lance
        did (within 1 cm), not 5 cm in front of the fist"""
        import build_gunmen as bg

        def off(name):
            m = self.mesh(name)
            P = m.positions().astype(float)
            g = next(g for g in m.groups if g.cat.lower() == "primaryactive0" and len(g.tris) > 1)
            vs = sorted({i for t in g.tris for i in t})
            c = P[vs].mean(0)
            d = np.linalg.svd(P[vs] - c, full_matrices=False)[2][0]
            v = c - bg.rhand_centroid(m)
            return v - (v @ d) * d
        self.assertLess(np.linalg.norm(off("oc_redcross_spear") - off("om_redcross_kn_0")), 0.01)


if __name__ == "__main__":
    unittest.main()
