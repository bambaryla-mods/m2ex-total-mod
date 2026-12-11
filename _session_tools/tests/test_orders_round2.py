"""Knightly orders round 2 (user 2026-11-29, after the Templar look battle): tier bodies per order, crusader Templar
knights, Dawnguard / Hunters' Order all knights with no sergeant swordsmen, Oathkeepers as a full unit set.
python -m unittest tests.test_orders_round2 (from _session_tools)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for _p in ("unit_models", "me_build"):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", _p))
from orders_build import roster as RS

SGT = ["spear", "sword", "bow", "lcav", "gun"]
KN = ["knights", "dism", "xbow", "twoh", "halb"]


def src(o, slot):
    """('conv', recipe, source) -> (recipe, source); anything else -> the spec kind"""
    s = RS.BY_ID[o]["slots"][slot][0]
    return (s[1], s[2]) if s[0] == "conv" else (s[0],) + tuple(x for x in s[1:3] if isinstance(x, str))


class Round2(unittest.TestCase):
    def test_templar_crusader_knights_and_swordsman_sergeants(self):
        """'use crusader templar knights (MEDM) models for the KNIGHTs'; 'for SERGEANTS ... Templar Sergeant Swordsmen'"""
        self.assertEqual(src("templar", "knights"), ("imp", "MEDM_1185", "knights_templae"))
        self.assertEqual(src("templar", "dism"), ("imp", "MEDM_1185", "dismounted_knights_templae"))
        for slot, rec in (("xbow", "xbow"), ("twoh", "twoh"), ("halb", "halberd")):
            self.assertEqual(src("templar", slot), (rec, "dism"))
        for slot, rec in (("spear", "spear"), ("bow", "bow_macesec"), ("gun", "musket"), ("lcav", "rider_spear")):
            self.assertEqual(src("templar", slot), (rec, "sword"))

    def test_hospitaller_swapped_bodies(self):
        """sergeants = the Knight Two-handers' model, knights = the Sergeant Spearmen's model"""
        b = RS.BY_ID["hospitaller"]["bodies"]
        self.assertEqual(b["sgt"][0][2], "hospitaller_sergeants")
        self.assertEqual(b["kn"][0][2], "Hospitaller_spearmen")
        for slot in SGT:                                                    # sgs = sgt + a held shield (round 3)
            self.assertIn(src("hospitaller", slot)[1], ("sgt", "sgs"), slot)
        for slot in KN:
            self.assertEqual(src("hospitaller", slot)[1], "kn", slot)
        self.assertEqual(src("hospitaller", "knights")[0], "rider_lance")
        self.assertEqual(src("hospitaller", "dism")[0], "sword")

    def test_sergeant_bodies(self):
        for oid, body in (("livonian", "gun"), ("santiago", "spear"), ("montesa", "sword")):   # Red Cross: round 3
            if oid == "livonian":
                self.assertEqual(src(oid, "spear")[1], "gsh")      # round 4: the same body + a held shield
            for slot in SGT:
                if slot != body and (oid, slot) != ("livonian", "spear"):
                    self.assertEqual(src(oid, slot)[1], body, (oid, slot))

    def test_knight_bodies(self):
        for oid, body, keep in (("santiago", "dism", {"knights"}), ("montesa", "dism", set())):
            for slot in KN:
                if slot != body and slot not in keep:
                    self.assertEqual(src(oid, slot)[1], body, (oid, slot))
        self.assertEqual(src("santiago", "knights")[0], "ss")                 # 'mounted can stay as is'
        self.assertEqual(src("redcross", "twoh")[0], "imp")                   # 'red cross twohanders can stay'

    def test_redcross_sergeants_carry_the_knights_shield(self):
        sh = RS.BY_ID["redcross"]["shields"]["sp"]                         # round 3: now the knights' body
        self.assertEqual((sh[0], sh[2]), (("redcross", "kn"), True))       # knights' shield, own shield hidden

    def test_all_knight_sets(self):
        for oid in ("dawnguard", "hunters", "oathkeepers"):
            o = RS.BY_ID[oid]
            self.assertEqual({RS.tier(o, s) for s in RS.SLOT_IDS}, {"elite"}, oid)   # 'rescaled into knight territory'
            self.assertNotIn("sword", RS.pool_slots(o), oid)                         # 'drop swordsmen'
            self.assertEqual(RS.display(o, "spear"), f"{o['name']} Spearmen")
        self.assertEqual(src("dawnguard", "lcav"), ("rider_spear", "kn"))           # 'a spear instead of a lance'
        self.assertEqual(src("dawnguard", "knights"), ("lance_pl", "kn"))           # Polish lancers' lance (Tsardoms)
        self.assertEqual(RS.BY_ID["dawnguard"]["bodies"]["pl"][0][1:3], ("Tsardoms-3.0", "mounted_sergeants"))
        self.assertEqual(src("hunters", "spear"), ("spear", "spk"))                  # shorter spears ...
        self.assertIn("spk", RS.BY_ID["hunters"]["shields"])                         # ... and shields

    def test_oathkeepers_are_a_set_not_an_order(self):
        self.assertNotIn("oathkeepers", [o["id"] for o in RS.ORDERS])
        self.assertIn("oathkeepers", [o["id"] for o in RS.ALL])
        self.assertEqual(sorted(RS.BY_ID["oathkeepers"]["slots"]), sorted(RS.SLOT_IDS))
        self.assertEqual(RS.wish_units(), [RS.unit_type("oathkeepers", s) for s in RS.pool_slots(RS.BY_ID["oathkeepers"])])

    def test_wish_reward_line(self):
        """the dying-wish reward (chronicle_data WISH_UNITS) draws from the whole Oathkeeper set"""
        from orders_build import script_data as SDA
        t = 'x\n    WISH_UNITS = ["tw_oathkeepers", "tw_oathkeeper_crossbowmen", "tw_oathkeeper_knights"]\ny\n'
        new, old = SDA.wish_text(t)
        self.assertEqual(old, '    WISH_UNITS = ["tw_oathkeepers", "tw_oathkeeper_crossbowmen", "tw_oathkeeper_knights"]')
        want = "    WISH_UNITS = [" + ", ".join(f'"{u}"' for u in RS.wish_units()) + "]"
        self.assertEqual(new, "x\n" + want + "\ny\n")

    def test_ordinary_orders_keep_their_names_and_tiers(self):
        o = RS.BY_ID["templar"]
        self.assertEqual(RS.display(o, "spear"), "Templar Sergeant Spearmen")
        self.assertEqual(RS.tier(o, "spear"), "prof")
        self.assertEqual(RS.pool_slots(o), RS.SLOT_IDS)


# (round-2/3 battle tests removed 2026-11-29: the user replaced those battles - tests.test_orders_round4 pins them)


class Applied(unittest.TestCase):
    """the live files after `python -m orders_build.apply all`"""
    @classmethod
    def setUpClass(cls):
        from orders_build.common import load_manifest
        cls.M = load_manifest()
        if not cls.M.get("shields"):
            raise unittest.SkipTest("orders shields area not applied")

    def test_shielded_bodies_used_by_the_conversions(self):
        from orders_build import models as MD
        n = MD.names()
        self.assertTrue(n[("redcross", "sp")][0].startswith("os_redcross_sp"))
        self.assertTrue(n[("hunters", "spk")][0].startswith("os_hunters_spk"))
        # batch 2 (2026-12-03): the Hospitaller sergeants' body (Dismounted Brothers-in-Arms) keeps its own shield
        self.assertEqual(n[("hospitaller", "sgs")], ["om_hospitaller_sgs_0"])

    def test_redcross_spearmen_wear_only_the_knights_shield(self):
        import re, guns_mesh, modeldb as mdb
        from regional_batch import shields as SH
        E = {e["name"]: e for e in mdb.parse(open(SH.DB, encoding="latin-1", newline="").read())[2]}
        m = guns_mesh.Mesh(SH._p(E[self.M["shields"]["names"]["redcross|sp"][0]]["lods"][0][0]))
        own = [g for g in m.groups if re.fullmatch(SH.SHIELD_RE, g.cat, re.I) and len(g.tris) > 1]
        self.assertEqual(own, [])                                      # their own shield hidden
        from orders_build import models as MD
        base = guns_mesh.Mesh(SH._p(E[MD.plan()["names"][("redcross", "sp")][0]]["lods"][0][0]))
        self.assertGreater(m.N, base.N)                                # the knights' shield added

    def test_riders_on_foot_bodies_have_a_sidearm(self):
        """user 2026-11-29: 'can't we give them a sidearm?' - every rider built on a foot body (rider_lance) carries a
        sword in a secondaryactive group and has the sword skeleton"""
        import guns_mesh, modeldb as mdb
        from regional_batch import shields as SH
        E = {e["name"]: e for e in mdb.parse(open(SH.DB, encoding="latin-1", newline="").read())[2]}
        riders = [(o["id"], s) for o in RS.ALL for s in RS.SLOT_IDS
                  if o["slots"][s][0][:2] in (("conv", "rider_lance"), ("conv", "rider_spear"))]   # + spears (round 3)
        self.assertGreaterEqual(len(riders), 8)
        for oid, s in riders:
            e = E[f"oc_{oid}_{s}"]
            self.assertEqual(e["mounts"][0]["sskel"], "MTW2_HR_Sword", (oid, s))
            m = guns_mesh.Mesh(SH._p(e["lods"][0][0]))
            secs = [g for g in m.groups if g.cat.lower().startswith("secondaryactive") and len(g.tris) > 1]
            pris = [g for g in m.groups if g.cat.lower().startswith("primaryactive") and len(g.tris) > 1]
            self.assertTrue(secs and pris, (oid, s))

    def test_dropped_swordsmen_are_gone(self):
        """user 2026-11-29: 'delete the swordsmen, it should work fine' - no EDU type, no text for a dropped slot"""
        from orders_build.common import EDU, UNITS_TXT, rd
        edu, txt = rd(EDU), rd(UNITS_TXT, "utf-16")
        for oid in ("dawnguard", "hunters", "oathkeepers"):
            self.assertNotRegex(edu, r"(?m)^type\s+ord_%s_sword\s*$" % oid)
            self.assertNotIn("{Ord_%s_sword}" % oid, txt)
        self.assertRegex(edu, r"(?m)^type\s+ord_templar_sword\s*$")

    def test_only_order_look_battles_installed(self):
        from orders_build import battles as BT
        left = sorted(d for d in os.listdir(BT.CUSTOM) if os.path.isdir(os.path.join(BT.CUSTOM, d)))
        self.assertEqual(left, [b["name"] for b in BT.plan()])
        t = open(BT.TXT, encoding="utf-16").read()
        self.assertNotRegex(t, r"\{(RB_LOOK|TL_TEMPLARS)_")

    def test_dying_wish_line(self):
        t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "script", "ss63", "chronicle_data.nut"),
                 encoding="utf-8").read()
        for u in RS.wish_units():
            self.assertIn(f'"{u}"', t)


if __name__ == "__main__":
    unittest.main()
