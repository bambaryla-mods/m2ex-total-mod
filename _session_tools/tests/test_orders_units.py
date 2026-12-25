"""Knightly orders, units area (2026-11-29). python -m unittest tests.test_orders_units (from _session_tools)."""
import os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import missing, need
from orders_build import units as UN, roster as RS
from orders_build.common import EDU, UNITS_TXT, MODDB, rd
from modeldb import parse

P = None if missing("MEDM") else UN.plan()     # the installed units are checked by test_live_units
E = {e["name"].lower(): e for e in parse(rd(MODDB))[2]}
g = lambda b, k: (re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b) or [None, ""])[1].strip()


@need("MEDM")
class Units(unittest.TestCase):
    def test_hundred_unique(self):
        U = P["units"]
        n = sum(len(RS.pool_slots(o)) for o in RS.ALL)   # dropped swordsmen deleted (user 2026-11-29): 107
        self.assertEqual(n, 107)
        self.assertEqual(len(U), n)
        self.assertEqual(len({u["type"] for u in U}), n)
        self.assertEqual(len({u["dic"] for u in U}), n)

    def test_models_installed_and_mounts_fit(self):
        for u in P["units"]:
            b = u["edu"]
            models = [m.strip().lower() for m in g(b, "armour_ug_models").split(",")]
            self.assertEqual(g(b, "soldier").split(",")[0].strip().lower(), models[0])
            for m in models:
                self.assertIn(m, E, (u["type"], m))
                mt = (E[m]["mounts"][0]["type"] or "none").lower()
                self.assertEqual(mt == "horse", bool(g(b, "mount")), (u["type"], m, mt))

    def test_sixty_percent_and_no_shield(self):
        for u in P["units"]:
            self.assertGreaterEqual(u["men"], 6)
            if u["slot"] in RS.NO_SHIELD:
                self.assertEqual(g(u["edu"], "stat_pri_armour").split(",")[2].strip(), "0", u["type"])

    def test_never_recruitable_owned_by_cw(self):
        edb = rd(os.path.join(os.path.dirname(EDU), "export_descr_buildings.txt"))
        for u in P["units"]:
            self.assertEqual(g(u["edu"], "ownership"), "commonwealth, slave")
            self.assertNotIn(f'"{u["type"]}"', edb)

    def test_missile_slots_have_missile_lines(self):
        for u in P["units"]:
            pri = g(u["edu"], "stat_pri").split(",")
            missile = pri[5].strip() == "missile" or (u["order"], u["slot"]) == ("hunters", "lcav")
            self.assertEqual(missile, u["slot"] in ("bow", "gun", "xbow") or (u["order"], u["slot"]) == ("hunters", "lcav"), u["type"])

    def test_strip_round_trips(self):
        edu = rd(EDU)
        base = UN.strip(edu)
        self.assertEqual(UN.strip(base.rstrip("\r\n") + P["edu_block"]).rstrip("\r\n"), base.rstrip("\r\n"))
        t = rd(UNITS_TXT, "utf-16")
        keys = {u["dic"] for u in P["units"]}
        clean = UN._strip_text(t, keys)
        nl = "\r\n" if "\r\n" in clean else "\n"
        added = clean.rstrip("\r\n") + nl + nl.join(UN.text_lines(P["units"])) + nl
        self.assertEqual(UN._strip_text(added, keys).rstrip("\r\n"), clean.rstrip("\r\n"))



@need("MEDM")
class StripKeepsFollowing(unittest.TestCase):
    def test_content_after_our_block_survives(self):
        s = "HEAD\r\nlast line" + P["edu_block"] + "type other\r\n"
        self.assertEqual(UN.strip(s), "HEAD\r\nlast line\r\ntype other\r\n")


if __name__ == "__main__":
    unittest.main()
