"""Every mainland town can be reached on foot (2026-12-18: the satellite map's first passes only touched at the corners).
Armies move side to side, never diagonally between two blocked tiles, and not through a town."""
import os, sys, unittest
import numpy as np
from scipy import ndimage
MOD = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(MOD, "_session_tools", "map"))
import worldlib as wl
B = os.path.join(MOD, "data", "world", "maps", "base")


class Reach(unittest.TestCase):
    def test_towns(self):
        rd = lambda f: wl.tga_read(os.path.join(B, f))[0]; is_ = wl.is_
        reg, fea, g, h = rd("map_regions.tga"), rd("map_features.tga"), rd("map_ground_types.tga")[1::2, 1::2], rd("map_heights.tga")[1::2, 1::2]
        sea = (h[..., 0] == 0) & (h[..., 1] == 0); town, port = is_(reg, wl.SETTLE), is_(reg, wl.PORT)
        land = ~sea & ~is_(reg, wl.SEA_R) & ~is_(reg, wl.WASTE)
        go = land & ~port & ~town & ~np.any([is_(g, c) for c in wl.IMPG], 0) & ~is_(fea, wl.RIVER) & ~is_(fea, wl.SOURCE)
        body, _ = ndimage.label(land, structure=np.ones((3, 3))); lab, _ = ndimage.label(go); size = np.bincount(lab.ravel()); size[0] = 0
        best = {}; towns = [(int(y), int(x)) for y, x in np.argwhere(town)]
        for y, x in towns:
            k = max((lab[y + a, x + b] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))), key=lambda q: size[q]); best[y, x] = int(k)
        main = {}
        for q, k in best.items():
            main.setdefault(int(body[q]), []).append(k)
        main = {b: max(set(v), key=v.count) for b, v in main.items()}
        bad = [(x, y) for (y, x), k in best.items() if k == 0 or k != main[int(body[y, x])]]
        self.assertGreater(len(towns), 900); self.assertEqual(bad, [], f"{len(bad)} towns cannot be reached (x, row)")


if __name__ == "__main__":
    unittest.main()
