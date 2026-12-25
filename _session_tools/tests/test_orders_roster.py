"""Knightly orders roster (2026-11-29). python -m unittest tests.test_orders_roster (from _session_tools)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from orders_build import roster as RS, resolve


class Roster(unittest.TestCase):
    def test_ten_orders_ten_slots(self):
        self.assertEqual([o["id"] for o in RS.ORDERS], ["templar", "hospitaller", "teutonic", "tau", "santiago",
                                                        "montesa", "lazarus", "eaglewatch", "dawnguard", "hunters"])
        for o in RS.ORDERS:
            self.assertEqual(sorted(o["slots"]), sorted(RS.SLOT_IDS + [x[0] for x in o.get("extra", [])]), o["id"])

    def test_pools(self):
        self.assertEqual({o["id"]: o["pool"] for o in RS.ORDERS if o["pool"] != 10}, {"teutonic": 20})

    def test_unit_types_unique(self):
        ts = [RS.unit_type(o["id"], s) for o in RS.ORDERS for s in RS.SLOT_IDS]
        self.assertEqual(len(ts), 100)
        self.assertEqual(len(set(ts)), 100)

    def test_warcraft_orders(self):
        """user 2026-12-14: Tau for the Livonians, Eagle Watch for the Red Cross, Teutons, Lazarites and Montesa's knights on
        Warcraft models; archers and crossbowmen as the sergeants; special units for Tau, Eagle Watch and Lazarites"""
        extra = {o["id"]: [x[0] for x in o["extra"]] for o in RS.ORDERS if "extra" in o}
        self.assertEqual(extra, {"teutonic": ["sxbow"], "tau": ["sxbow", "tyr", "silverhand"], "montesa": ["sxbow"],
                                 "lazarus": ["sxbow", "marines", "vanguard", "royalguard"], "eaglewatch": ["sxbow", "paladins"]})
        self.assertEqual(RS.BY_ID["montesa"]["slots"]["sword"], [("ss", "om_montesa_dism_0")])     # the old knights' model
        self.assertEqual(RS.display(RS.BY_ID["tau"], "tyr"), "Knights of Tyr")
        self.assertEqual(RS.display(RS.BY_ID["tau"], "sxbow"), "Tau Sergeant Crossbowmen")
        self.assertEqual(RS.tier(RS.BY_ID["tau"], "sxbow"), "prof")

    @need("MEDM")
    def test_every_slot_resolves(self):
        self.assertEqual(resolve.problems(), [])


if __name__ == "__main__":
    unittest.main()
