"""Knightly orders round 3 (user 2026-11-29, after the ORD_Look battles): shields off missile / two-hander / halberd
units, held shields for Hospitaller sergeants, light cavalry on spears (and a weapon that actually shows), Red Cross
sergeants and knights swapped, Hunters' halberdiers without shields, far LOD of the shielded bodies, weapon badges on
the order unit cards.  python -m unittest tests.test_orders_round3 (from _session_tools)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for _p in ("unit_models", "me_build"):
    sys.path.insert(0, os.path.join(HERE, "..", _p))
from orders_build import roster as RS

SGT = ["spear", "sword", "bow", "lcav", "gun"]


def src(o, slot):
    s = RS.BY_ID[o]["slots"][slot][0]
    return (s[1], s[2]) if s[0] == "conv" else (s[0],) + tuple(x for x in s[1:3] if isinstance(x, str))


class Roster(unittest.TestCase):
    def test_light_cavalry_on_spears(self):
        """'Light cavalries shouldn't have lances but spears' (Hunters' javelin skirmishers and Teutonic spear riders stay)"""
        for o in RS.ALL:
            s = o["slots"]["lcav"][0]
            if s[0] == "conv":
                self.assertEqual(s[1], "rider_spear", o["id"])
        self.assertEqual(src("lazarus", "lcav")[0], "rider_spear")

    def test_rider_spear_recipe(self):
        """the Oathkeeper light cavalry showed no weapon: 'MTW2_HR_Spear_Primary' is not the engine's name
        ('MTW2_HR_spear_Primary'); the spear donor also brings a sword for the sidearm"""
        from orders_build import convert as CV
        key, donor, opts = CV.RECIPES["rider_spear"]
        self.assertEqual(donor["mount"]["pri"][0], "MTW2_HR_spear_Primary")
        self.assertTrue(donor.get("sec_group"))
        self.assertTrue(opts.get("sidearm"))

    def test_redcross_sergeants_and_knights_swapped(self):
        """'the sergeants should be swapped with knight models (aside from two handers)'"""
        for slot in SGT:
            self.assertEqual(src("redcross", slot)[1], "kn", slot)
        for slot in ("knights", "dism", "xbow", "halb"):
            self.assertEqual(src("redcross", slot)[1], "sp", slot)
        self.assertEqual(src("redcross", "twoh")[0], "imp")
        sh = RS.BY_ID["redcross"]["shields"]
        self.assertEqual(list(sh), ["sp"])
        self.assertEqual(sh["sp"][0], ("redcross", "kn"))

    def test_hunters_halberdiers_on_the_plain_body(self):
        self.assertEqual(src("hunters", "halb"), ("halberd", "pk"))
        self.assertEqual(src("hunters", "spear"), ("spear", "spk"))
        self.assertEqual(list(RS.BY_ID["hunters"]["shields"]), ["spk"])

    def test_hospitaller_sergeants_take_a_held_shield(self):
        """'hospitaller sergeant spearmen and swordsmen only have shields on their backs, instead of in hand'"""
        self.assertEqual(src("hospitaller", "spear"), ("spear", "sgs"))
        self.assertEqual(src("hospitaller", "sword"), ("sword", "sgs"))
        # batch 2 (user 2026-12-03): the body is Tsardoms' Dismounted Brothers-in-Arms with its own (held) shield
        self.assertEqual(RS.BY_ID["hospitaller"]["bodies"]["sgs"][0][2], "dismounted_brothers")
        self.assertNotIn("shields", RS.BY_ID["hospitaller"])

    def test_badge_tool_leaves_order_cards_to_the_orders_tool(self):
        import card_weapon_icons as cw
        self.assertTrue(cw.skipped("Ord_templar_spear"))
        self.assertFalse(cw.skipped("Polish_Spearmen"))


class Applied(unittest.TestCase):
    """the live files after `python -m orders_build.apply all`"""
    @classmethod
    def setUpClass(cls):
        import modeldb as mdb, guns_mesh
        from regional_batch import shields as SH
        from orders_build import units as UN
        cls.SH, cls.gm = SH, guns_mesh
        cls.L = mdb.parse(open(SH.DB, encoding="latin-1", newline="").read())[2]
        cls.E = {e["name"].lower(): e for e in cls.L}
        cls.P = UN.plan()

    def mesh(self, name):
        return self.gm.Mesh(self.SH._p(self.E[name.lower()]["lods"][0][0]))

    def unit_models(self, oid, slot):
        u = next(u for u in self.P["units"] if u["order"] == oid and u["slot"] == slot)
        return list(dict.fromkeys(u["models"]))

    def test_attachment_names_are_the_engines(self):
        """every weapon / skeleton name on our entries is spelled the way most foreign entries spell it (case-sensitive:
        4 foreign entries share the 'MTW2_HR_Spear_Primary' typo, 265 use 'MTW2_HR_spear_Primary')"""
        import collections
        ours = lambda n: n.startswith(("oc_", "om_", "os_"))
        c = collections.Counter(x for e in self.L if not ours(e["name"]) for m in e.get("mounts", [])
                                for x in m["pri"] + m["sec"] + [m["pskel"], m["sskel"]] if x)
        best = {}
        for x, n in c.items():
            if n > c.get(best.get(x.lower(), ""), 0):
                best[x.lower()] = x
        bad = sorted({(e["name"], x) for e in self.L if ours(e["name"]) for m in e.get("mounts", [])
                      for x in m["pri"] + m["sec"] + [m["pskel"], m["sskel"]] if x and best.get(x.lower()) != x})
        self.assertEqual(bad, [])

    def test_no_held_shield_in_no_shield_slots(self):
        """'crossbowmen and twohanders and halberdiers shouldnt have shields' (Templar, Oathkeepers, Hunters' ...):
        every order unit whose EDU has no shield holds none (back-slung ones may stay, as decoration)"""
        from orders_build import shields as OS
        bad = [(u["type"], m) for u in self.P["units"] if u["slot"] in RS.NO_SHIELD
               for m in dict.fromkeys(u["models"]) if OS.held_parts(self.mesh(m))]
        self.assertEqual(bad, [])

    def test_hospitaller_sergeants_hold_a_shield(self):
        from orders_build import shields as OS
        for slot in ("spear", "sword"):
            for m in self.unit_models("hospitaller", slot):
                mm = self.mesh(m)
                self.assertTrue(OS.held_parts(mm), (slot, m))   # batch 2: the brothers' own shield, in hand

    def test_light_cavalry_hold_no_lance(self):
        for o in RS.ALL:
            for m in self.unit_models(o["id"], "lcav"):
                self.assertNotEqual(self.E[m.lower()]["mounts"][0]["pskel"], "MTW2_HR_Lance", (o["id"], m))

    def test_shielded_bodies_keep_the_far_lod(self):
        """Red Cross spearmen turned into white blobs at a distance: the shielded copy kept lod0's 121 m and nothing
        after it, so the engine drew sprites from 121 m on"""
        from orders_build.common import load_manifest
        names = [n for v in load_manifest().get("shields", {}).get("names", {}).values() for n in v]
        self.assertTrue(names)
        for n in names:
            self.assertGreaterEqual(self.E[n.lower()]["lods"][-1][1], 1000, n)

    def test_order_cards_have_a_weapon_badge(self):
        """'the unit cards (small ones) should get the icon like the other units we have'; 2026-11-30: eggshell
        background + badge on the right edge, built from the CLEAN source card (never stacked on a styled one)"""
        from PIL import Image, ImageChops
        from orders_build.common import SD
        from orders_build.units import cards_for
        import card_weapon_icons as cw
        cw.SKEL.update(cw.load_skeletons())
        miss = []
        for u in self.P["units"]:
            p = os.path.join(SD, "ui", "units", "commonwealth", f"#{u['dic']}.tga")
            # the source write_cards uses: the card rendered from the unit's own model (2026-12-01) wins over the copy
            src = os.path.join(SD, "..", "_session_tools", "unit_cards", "installed", "data", "ui", "units",
                               "commonwealth", f"#{u['dic']}.png")
            if not os.path.exists(src):
                s0 = cards_for(RS.BY_ID[u["order"]], u["slot"])[0]
                if s0 is None:    # Santiago: its prot_ source units left SS6.3 (native rework); installed cards stay
                    continue
                src = cw.clean_source(s0)
            want = cw.style(Image.open(src).convert("RGBA"), cw.weapon(u["edu"]), "orders")
            if ImageChops.difference(Image.open(p).convert("RGBA"), want).getbbox():
                miss.append(u["type"])
        self.assertEqual(miss, [])


if __name__ == "__main__":
    unittest.main()
