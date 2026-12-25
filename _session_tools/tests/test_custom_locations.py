"""User 2026-12-18: "the custom battle map positions point at sea now": every custom battle location and every historical
battle is on open land of the installed map (map/custom_locations.py --apply puts them there)."""
import glob, os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "map"))
import custom_locations as C


class TestCustomLocations(unittest.TestCase):
    def test_on_land(self):
        m = C.Map()
        with open(C.FILE, encoding="latin-1", newline="") as f:
            spots = {n: p for n, p in C.locations(f.read()).items()}
        self.assertEqual(set(spots), set(C.PLACES))
        for p in glob.glob(C.BATTLES):
            with open(p, encoding="latin-1") as f:
                q = re.search(r"(?m)^battle[ \t]+(\d+),[ \t]*(\d+)", f.read())
            spots[os.path.basename(os.path.dirname(p))] = (int(q[1]), int(q[2]))
        self.assertEqual({n: p for n, p in spots.items() if not m.legal(*p)}, {})


if __name__ == "__main__":
    unittest.main()
