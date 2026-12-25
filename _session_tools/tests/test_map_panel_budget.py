"""The flat map panel (map_overlays.nut) draws ~5000 items a frame at most; past that the names and the legend vanish
(2026-11-13, 2026-12-18 "the displayable maps have the display problem again"). Every fully coloured mode must stay well
under it, and every region's name must be in the picture."""
import collections, os, re, sys, unittest
import numpy as np
from PIL import Image
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rd = lambda p, e="utf-8": open(os.path.join(M, p), encoding=e).read()
LIMIT = 4200


class TestMapPanelBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t = rd("script/ss63/region_map_rects.nut"); cls.block = int(re.search(r"block = (\d+)", t).group(1)); a = t.index("centers = {")
        cls.P = {n: np.array(v.split(","), int).reshape(-1, 4) for n, v in re.findall(r'"(\w[^"]*)" : \[([^\]]*)\]', t[:a]) if n != "Wasteland_Province"}
        cls.H = int(re.search(r"tilesH = (\d+)", t).group(1)); cls.centers = dict(re.findall(r'"([^"]+)" : \[([^\]]*)\]', t[a:]))
        cls.R = rd("script/ss63/realm_data.nut"); cls.regs = re.findall(r'\{ id = "([^"]+)", name = "([^"]*)", capital = "[^"]*", provinces = \[([^\]]*)\]', cls.R)

    def drawn(self, colours):
        by = self.merged(colours); return len(by) * 2 + sum(map(len, by.values()))

    def merged(self, colours):
        """tintWith + mergeStrips of map_overlays.nut: colour -> the rectangles a mode draws"""
        by, tol = collections.defaultdict(list), self.block
        for n, rs in self.P.items():
            c = colours(n)
            for x, y, w, h in rs.tolist() if c else ():
                if len(c) == 1:
                    by[c[0]].append([x, y, w, h])
                else:
                    for q in range(0, h, tol):
                        by[c[(y + q) // tol % len(c)]].append([x, y + q, w, min(tol, h - q)])
        done = {}
        for name, rs in by.items():
            live, out = [], done.setdefault(name, [])
            for r in sorted(rs, key=lambda r: (r[1], r[0])):
                live = [o for o in live if o[1] + o[3] >= r[1]]
                for o in live:
                    if o[1] + o[3] == r[1] and abs(o[0] - r[0]) <= tol and abs(o[0] + o[2] - r[0] - r[2]) <= tol:
                        x = min(o[0], r[0]); o[2] = max(o[0] + o[2], r[0] + r[2]) - x; o[0] = x; o[3] += r[3]; break
                else:
                    live.append(list(r)); out.append(live[-1])
        return done

    def test_modes_fit(self):
        s = rd("youneuoy_data/plugins/lua/start_shuffle/descr_strat_default.txt", "latin-1"); own, f = {}, None
        for m in re.finditer(r"(?m)^faction\t(\w+),|^[ \t]*region[ \t]+(\S+)", s):
            f = m.group(1) or f
            if m.group(2):
                own.setdefault(m.group(2), f)         # the file names every province again at its end
        pal = dict(re.findall(r'"([^"]+)" : (\d+)\n', rd("script/ss63/region_map_colours.nut"))); reg = {p: i for i, _, ps in self.regs for p in re.findall(r'"([^"]+)"', ps)}
        core = collections.defaultdict(list); body = self.R[self.R.index("\n  cores = {"):self.R.index("\n  coreSets = {")]
        for n, ps in re.findall(r"(\w+) = \[([^\]]*)\]", body):
            for p in re.findall(r'"([^"]+)"', ps):
                core[p].append(n)
        k = {"diplomatic": self.drawn(lambda n: [own.get(n, "slave")]), "regions": self.drawn(lambda n: [pal.get(reg.get(n), "x")]), "core": self.drawn(lambda n: core.get(n))}
        self.assertGreater(len(set(own.values())), 40); self.assertGreater(len(set(own) & set(self.P)), 900)
        self.assertEqual({n: v for n, v in k.items() if v > LIMIT}, {}, k)

    def test_zoomed_views(self):
        """map_zoom.nut sends the finest shapes that fit under its MAX_ITEMS, else the coarse ones, which must fit by
        themselves; the zoom buttons must really get the finer shapes"""
        z = rd("script/ss63/map_zoom.nut"); num = lambda n: float(re.search(rf"const {n} = ([\d.]+)", z).group(1))
        self.assertLessEqual(num("MAX_ITEMS"), 4700)
        sets = {s: {n: np.array(v.split(","), int).reshape(-1, 4) for n, v in re.findall(r'"(\w[^"]*)" : \[([^\]]*)\]', rd(f"script/ss63/region_map_rects_{s}.nut"))} for s in ("mid", "fine")}
        W, H = 2355, self.H; flat = {s: np.concatenate(list(d.values())) for s, d in sets.items()}
        for s, d in sets.items():
            self.assertEqual(set(self.P) - set(d), set(), s)
            self.assertAlmostEqual(flat[s][:, 2:].prod(1).sum() / flat["fine"][:, 2:].prod(1).sum(), 1, delta=.06)   # the same land
        # merged inside each province only; the game also merges across provinces of one colour, so this is an upper bound
        flat["coarse"] = np.array(sum(self.merged(lambda n: [n]).values(), [])); C = np.array([[int(v) for v in c.split(",")] for c in self.centers.values()])
        count = lambda r, x, y, w, h: int(((r[:, 0] <= x + w) & (r[:, 1] <= y + h) & (r[:, 0] + r[:, 2] >= x) & (r[:, 1] + r[:, 3] >= y)).sum())
        named = lambda x, y, w, h: 5 * int(((C[:, 0] > x) & (C[:, 0] < x + w) & (C[:, 1] > y) & (C[:, 1] < y + h)).sum())      # with their dark copies
        k = {}
        for zoom in (1.2, num("NAMES_FROM"), num("FINE_FROM")):
            w, h = W / zoom, H / zoom; names = zoom >= num("NAMES_FROM")
            k[zoom] = max(count(flat["coarse"], x, y, w, h) + (named(x, y, w, h) if names else 0)
                          for x in np.arange(0, W - w + 1, 60) for y in np.arange(0, H - h + 1, 60))
        self.assertEqual({n: v for n, v in k.items() if v > LIMIT}, {}, k)
        views = re.findall(r'\["([^"]+)", (\d+), (\d+), (\d+), (\d+)\]', rd("script/ss63/map_views.nut")); self.assertEqual(len(views), 7)
        for name, *box in views:
            x0, y0, x1, y1 = map(int, box); zoom = min(W / (x1 - x0), H / (y1 - y0)); w, h = W / zoom, H / zoom
            x, y = min(max((x0 + x1 - w) / 2, 0), W - w), min(max((y0 + y1 - h) / 2, 0), H - h)
            fits = [s for s, z0 in (("fine", num("FINE_FROM")), ("mid", num("MID_FROM"))) if zoom >= z0 and count(flat[s], x, y, w, h) + (named(x, y, w, h) if zoom >= num("NAMES_FROM") else 0) < num("MAX_ITEMS") - 100]
            self.assertTrue(fits, (name, zoom)); print("  ", name, round(zoom, 2), fits[0])

    def test_names_picture(self):
        a = np.array(Image.open(os.path.join(M, "data/ui/ss63/region_map_names.png"))); h, w = a.shape[:2]; ink = (a[..., 3] == 255) & (a[..., 0] > 200)
        self.assertEqual(set(self.centers), {r[0] for r in self.regs})
        k = h / self.H; bare = []
        for i, c in self.centers.items():
            x, y = (int((int(v) + .5) * k) for v in c.split(","))
            if not ink[max(0, y - 40):y + 40, max(0, x - 80):x + 80].any():
                bare.append(i)
        self.assertEqual(bare, [])
        nut = rd("script/ss63/map_overlays.nut"); self.assertIn("names = mapNames", nut); self.assertIn("region_map_names.png", nut)


if __name__ == "__main__":
    unittest.main()
