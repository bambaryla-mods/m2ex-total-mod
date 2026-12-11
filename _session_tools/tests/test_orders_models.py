"""Knightly orders, models area (2026-11-29). python -m unittest tests.test_orders_models (from _session_tools)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from orders_build import models, roster as RS
from orders_build.common import SD, MODDB, rd
from modeldb import parse, emit
from regional_batch.models import strip_entries

P = models.plan()


class Models(unittest.TestCase):
    def test_every_non_conv_slot_has_models(self):
        for o in RS.ORDERS:
            for s in RS.SLOT_IDS:
                n = sum(1 for sp in o["slots"][s] if sp[0] != "conv")
                self.assertEqual(len(P["names"][(o["id"], s)]), n, (o["id"], s))

    def test_rows_are_ours(self):
        for e in P["entries"]:
            self.assertEqual([r[0] for r in e["tex"]], ["commonwealth", "slave", "merc"], e["name"])

    def test_copied_sources_exist(self):
        for src in P["files"]:
            self.assertTrue(os.path.exists(src), src)

    def test_coats_applied(self):
        # round 2 (user 2026-11-29): the Templar light cavalry and Red Cross swordsmen became weapon swaps on their tier
        # bodies; the coats still in use are checked instead
        e = next(x for x in P["entries"] if x["name"] == "om_montesa_sword_0")
        self.assertTrue(e["tex"][0][1].lower().endswith("en_lmail_hmail_montesa.texture"))
        self.assertTrue(e["att"][0][1].lower().endswith("final heater_montesa_diff.texture"))
        e = next(x for x in P["entries"] if x["name"] == "om_redcross_twoh_0")
        self.assertTrue(e["tex"][0][1].lower().endswith("mtw2_en_pplate_redcross.texture"), e["tex"][0][1])
        self.assertTrue(e["tex"][0][1].startswith("unit_models/_Units/orders/"), e["tex"][0][1])

    def test_install_then_strip_is_exact(self):
        st = rd(MODDB)
        names = [e["name"] for e in P["entries"] if e["name"].lower() not in {x["name"].lower() for x in parse(st)[2]}]
        if not names:
            self.skipTest("already installed")
        count, (c0, c1), _E = parse(st)
        new = [e for e in P["entries"] if e["name"] in names]
        body = st[:c0] + str(count + len(new)) + st[c1:]
        tail = not body.endswith("\r\n")
        if tail:
            body += " \r\n"
        body += "".join(emit(e) for e in new)
        self.assertEqual(strip_entries(body, names, tail), st)



class Installed(unittest.TestCase):
    """After `models` + `convert` are applied."""
    @classmethod
    def setUpClass(cls):
        from orders_build import coatfit
        cls.cf = coatfit
        cls.E = {e["name"]: e for e in parse(rd(MODDB))[2]}

    def test_coats_do_not_render_black(self):
        bad = []
        for o in RS.ORDERS:
            for s in RS.SLOT_IDS:
                for k, sp in enumerate(o["slots"][s]):
                    coat = sp[2] if sp[0] == "clone" else sp[4] if sp[0] == "imp" else None
                    if not coat:
                        continue
                    e = self.E[models.model_name(o["id"], s, k)]
                    mesh = os.path.join(SD, e["lods"][0][0])
                    b = self.cf.black_share(mesh, os.path.join(SD, e["tex"][0][1]))
                    if sp[0] == "clone":           # the body in its own sheet: dark armour reads black too
                        native = os.path.join(SD, self.E[sp[1]]["tex"][0][1])
                    else:
                        import medm_import as mi
                        row = mi.pick_rows(mi.first_entry(sp[1], sp[2]), sp[3])[0][1]
                        native = os.path.join(mi.MODS, sp[1], "data", row)
                        native = native if os.path.exists(native) else os.path.join(SD, row)
                    b0 = self.cf.black_share(mesh, native) if os.path.exists(native) else 0.0
                    if b > max(0.13, b0 + 0.03):
                        bad.append((e["name"], round(b, 2), round(b0, 2)))
        self.assertEqual(bad, [])

    def test_every_conversion_installed(self):
        from orders_build import convert
        want = {t[0] for t in convert.targets()}
        self.assertEqual(want - set(self.E), set())


if __name__ == "__main__":
    unittest.main()
