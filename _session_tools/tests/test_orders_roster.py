"""Knightly orders roster (2026-11-29). python -m unittest tests.test_orders_roster (from _session_tools)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from orders_build import roster as RS, resolve


class Roster(unittest.TestCase):
    def test_ten_orders_ten_slots(self):
        self.assertEqual([o["id"] for o in RS.ORDERS], ["templar", "hospitaller", "teutonic", "livonian", "santiago",
                                                        "montesa", "lazarus", "redcross", "dawnguard", "hunters"])
        for o in RS.ORDERS:
            self.assertEqual(sorted(o["slots"]), sorted(RS.SLOT_IDS), o["id"])

    def test_pools(self):
        self.assertEqual({o["id"]: o["pool"] for o in RS.ORDERS if o["pool"] != 10}, {"teutonic": 20})

    def test_unit_types_unique(self):
        ts = [RS.unit_type(o["id"], s) for o in RS.ORDERS for s in RS.SLOT_IDS]
        self.assertEqual(len(ts), 100)
        self.assertEqual(len(set(ts)), 100)

    def test_every_slot_resolves(self):
        self.assertEqual(resolve.problems(), [])


if __name__ == "__main__":
    unittest.main()
