"""Regional batch shields (user 2026-11-28: "We could just give them shields" / "Decoration only if on the back" /
"Your renders dont show the back" / "do all of them"): the 30 generic-look regional units read as national through
their shields. Shieldless ones get a shield (on the back = decoration; held by lancers that only had a strap), and
every shield carries the nation's flag, laid on like a decal (upright, not mirrored, whole). Replaces the cloth repaint."""
import os, sys, json, re, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models"), os.path.join(HERE, "..", "me_build")]

HELD_MODELS = {"rg_tsar_condottieri_genoa"}
# render check 2026-11-29: these lancers' shields are BAKED into their 'Body' groups (left-hand islands, bone 15) -
# adding a held shield doubled them; they are painted like any other own shield
BAKED = {"rg_tsar_serbian_knights_ug0_serbia", "rg_tsar_serbian_knights_ug1_serbia",
         "rg_tsar_catalan_knights_ug0_trinacria", "rg_tsar_catalan_knights_ug1_trinacria"}


def _bands(vertical):
    """a test flag: red / blue halves (vertical=True: left blue, right red; else top red, bottom blue)"""
    a = np.zeros((40, 60, 3), np.uint8)
    if vertical:
        a[:, :30] = (0, 0, 255); a[:, 30:] = (255, 0, 0)
    else:
        a[:20] = (255, 0, 0); a[20:] = (0, 0, 255)
    return Image.fromarray(a, "RGB")


class TestSheetIslands(unittest.TestCase):
    """final review minor 2026-11-29: islands() merged rectangles of BOTH sheets; a piece using the body sheet and one
    using the attachment sheet at overlapping texel boxes would merge, and all its vertices get one sheet's UVs"""
    def test_sheets_never_merge(self):
        from regional_batch import shields
        rects = [[0, 0, 10, 10, {0, 1, 2}, 0], [2, 2, 12, 12, {3, 4, 5}, 1], [5, 5, 15, 15, {6, 7, 8}, 1]]
        out = shields.sheet_islands(rects)
        halves = sorted(h for _, h in out)
        self.assertEqual(halves, [0, 1])                  # the two attachment boxes merge, the body box stays apart
        att = next(r for r, h in out if h == 1)
        self.assertEqual(att[4], {3, 4, 5, 6, 7, 8})

    def test_vertex_on_both_sheets_is_refused(self):
        from regional_batch import shields
        with self.assertRaises(ValueError):
            shields.sheet_islands([[0, 0, 4, 4, {0, 1, 2}, 0], [50, 50, 60, 60, {2, 3, 4}, 1]])


class TestBleed(unittest.TestCase):
    """final review minor 2026-11-29: the 1-texel bleed past a shield's edge could paint a tightly packed neighbouring
    island (cloth) in paint mode. Protected texels (other groups' islands) are painted only when truly inside."""
    def _run(self, protect):
        from regional_batch import shields
        W = H = 20
        img = Image.fromarray(np.full((H, W, 4), (128, 128, 128, 255), np.uint8), "RGBA")
        px = [(0, 0), (10, 0), (10, 10), (0, 10)]                       # a 10x10 shield island at the left
        uv = [(0.5 + x / (2 * W), y / H) for x, y in px]
        pos = [(x, -y, 0.0) for x, y in px]
        tris = [(0, 1, 2), (0, 2, 3)]
        flag = Image.new("RGB", (8, 8), (255, 0, 0))
        shields.paint_projected(img, tris, uv, pos, flag, 1, out=(0, 0, -1), protect=protect)
        return np.asarray(img.convert("RGB")).astype(int)

    def test_bleed_stops_at_protected_texels(self):
        free = self._run(None)
        self.assertGreater(free[2:8, 10, 0].min(), 200)                 # column 10 = 0.5 texel past the edge: bleeds
        prot = np.zeros((20, 20), bool)
        prot[:, 10:] = True                                              # a neighbouring island starts at column 10
        got = self._run(prot)
        self.assertTrue((got[:, 10:] == 128).all())
        self.assertGreater(got[2:8, 2:8, 0].min(), 200)                  # the shield itself is painted


class TestModeldbRoundTrip(unittest.TestCase):
    """final review minor 2026-11-29: no round-trip test of the modeldb splice. Entries re-pointed by apply come back
    byte for byte on remove (done on the live modeldb text, in memory)."""
    def test_splice_and_restore(self):
        import copy
        import modeldb as mdb
        from regional_batch import shields
        db0 = open(shields.DB, encoding="latin-1", newline="").read()
        E = {e["name"]: e for e in mdb.parse(db0)[2]}
        names = ["rg_tsar_condottieri_genoa", "rg_tsar_hungarian_spear_militia_hungary", "rg_tsar_croatian_crossbow_militia_croatia"]
        ents = {}
        for n in names:
            ne = copy.deepcopy(E[n])
            ne["lods"] = [(p.replace(".mesh", "_sh_test.mesh"), d) for p, d in ne["lods"]]
            ne["tex"] = [(f, d.replace(".texture", "_sh_test.texture"), nm, s) for f, d, nm, s in ne["tex"]]
            ents[n] = ne
        db1, originals = shields.splice_entries(db0, ents)
        c, _, E1 = mdb.parse(db1)
        self.assertEqual(len(E1) + 1, c)
        E1 = {e["name"]: e for e in E1}
        for n in names:
            self.assertIn("_sh_test", E1[n]["lods"][0][0])
        self.assertEqual(sorted(originals), sorted(names))
        self.assertEqual(shields.restore_entries(db1, originals), db0)


@need("CRPFR")
class TestShields(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import shields, repaint
        import modeldb as mdb
        cls.s = shields
        cls.R = json.load(open(os.path.join(HERE, "..", "regional_batch", "rosters.json"), encoding="utf-8"))
        cls.J = shields.jobs(cls.R)
        cls.E = shields.original_entries()
        cls.T = repaint.targets(cls.R)

    def test_every_generic_model_has_a_job(self):
        models = {m for t in self.T for m in t["models"]}
        self.assertEqual({j["model"] for j in self.J}, models)
        self.assertGreaterEqual(len({j["unit"] for j in self.J}), 28)

    def test_modes(self):
        by = {j["model"]: j for j in self.J}
        for m in HELD_MODELS:
            self.assertEqual(by[m]["mode"], "held", m)
        self.assertEqual(by["rg_tsar_croatian_crossbow_militia_croatia"]["mode"], "back")
        self.assertEqual(by["rg_tsar_armas_guards_wallachia"]["mode"], "back")
        self.assertEqual(by["rg_tsar_varangian_guard_wallachia"]["mode"], "paint")   # round shield in 'atachement'
        self.assertEqual(by["rg_tsar_hungarian_spear_militia_hungary"]["mode"], "paint")
        for j in self.J:                       # a model with its own shield is painted, never given a second one
            has = bool(self.s.own_shields(self.E[j["model"]]))
            self.assertEqual(j["mode"] == "paint", has, j["model"])

    def _added(self, model, flag):
        j = next(x for x in self.J if x["model"] == model)
        tm, (A, _), _, _ = self.s.add_shield(self.E, j["model"], j["donor"], j["donor_cat"], flag, j["mode"])
        import guns_mesh
        n0 = guns_mesh.Mesh(self.s._p(self.E[model]["lods"][0][0])).N
        P = tm.positions()
        UV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
        tris = [t for g in self.s.body_groups(tm) for t in g.tris if min(t) >= n0]
        return tm, A, P, UV, tris, n0

    def _colour_at(self, A, UV, t):
        W, H = A.size
        u, v = UV[list(t)].mean(0)
        return np.asarray(A.convert("RGB")).astype(int)[min(H - 1, int(v * H)), min(W - 1, int((2 * u - 1) * W))]

    def test_back_shield_is_the_donors_own_back_group(self):
        """user 2026-11-29: 'croatian crossbows pavises are reversed (back to back instead of back to front) - seems most
        of shields on the back have this problem'. A back shield is now the donor's OWN back-slung group (artist's
        orientation), only moved in depth: every added vertex = donor vertex + one (0, 0, dz)."""
        import guns_mesh
        for j in [x for x in self.J if x["mode"] == "back"]:
            self.assertRegex(j["donor_cat"], r"(?i)shieldactive", j["model"])
            tm, A, P, UV, tris, n0 = self._added(j["model"], _bands(False))
            sm = guns_mesh.Mesh(self.s._p(self.E[j["donor"]]["lods"][0][0]))
            g = self.s.shield_groups(sm, j["donor_cat"])[0]
            need = sorted({i for t in g.tris for i in t})
            S = sm.positions()[need].astype(float)
            O = P[n0:n0 + len(need)].astype(float)
            d = O - S
            self.assertLess(np.abs(d - d.mean(0)).max(), 1e-4, j["model"])
            self.assertLess(np.abs(d.mean(0)[:2]).max(), 1e-4, j["model"])
            self.assertTrue((np.asarray(tm.bone_idx())[n0:, 2] == self.s.CHEST).all(), j["model"])
            self.assertTrue((UV[n0:, 0] >= 0.5).all(), j["model"])

    def test_sheets_are_upscaled(self):
        """user 2026-11-29: 'most of those shields are VERY crunchy. previously we were increasing the texture size' -
        every sheet the area writes is 2x its source (capped at 4096), so the flags are painted at twice the texels"""
        import texio
        m = "rg_tsar_hungarian_spear_militia_hungary"
        for rel, (img, _) in self.s.paint_existing(self.E, m, self.s.SHIELD_RE, _bands(True)).items():
            w, h = texio.load(self.s._p(rel))[0].size
            self.assertEqual(img.size, (min(2 * w, 4096), min(2 * h, 4096)) if max(w, h) <= 2048 else (w, h), rel)
        j = next(x for x in self.J if x["mode"] == "back")
        tm, (A, _), (N, _), _ = self.s.add_shield(self.E, j["model"], j["donor"], j["donor_cat"], _bands(True), j["mode"])
        w, h = texio.load(self.s._p(self.E[j["model"]]["att"][0][1]))[0].size
        if max(w, h) <= 2048:
            self.assertEqual(A.size, (2 * w, 2 * h))

    def test_own_back_shields_pulled_in(self):
        """user 2026-11-29: Genoese Light Crossbows' own pavise 'just need to be a bit closer' (it stood ~6 cm off):
        a model's own back shield standing off by more than 2 cm is moved in depth only, to touch"""
        import guns_mesh
        moved = {}
        for j in [x for x in self.J if x["mode"] == "paint"]:
            tm = guns_mesh.Mesh(self.s._p(self.E[j["model"]]["lods"][0][0]))
            P0 = tm.positions().astype(float).copy()
            moved[j["model"]] = self.s.snug_own_back(tm)
            P = tm.positions().astype(float)
            self.assertTrue(np.allclose(P[:, :2], P0[:, :2]), j["model"])      # x/y never change
            body = sorted({i for g in self.s.body_groups(tm) for t in g.tris for i in t})
            B = np.asarray(tm.bone_idx())
            for g in self.s.all_shields(tm):
                vs = sorted({i for t in g.tris for i in t})
                if self.s.shield_hints(P, B, vs)[0] is not None:
                    self.assertLessEqual(self.s.back_gap(P, body, vs), 0.02 + 1e-6, (j["model"], g.cat))
        self.assertGreater(moved["rg_tsar_italian_pavise_crossbowmen_genoa"], 0)

    def test_back_shields_sit_snug(self):
        """user 2026-11-29: 'croatian light archers are very far from their shield', 'genoese pikes ... just need to be a
        bit closer': the bulk of a back shield (90th percentile of its depth) touches the body surface behind which it
        hangs (10th percentile of the torso there), never standing off, never buried"""
        for j in [x for x in self.J if x["mode"] == "back"]:
            tm, A, P, UV, tris, n0 = self._added(j["model"], _bands(False))
            body = sorted({i for g in self.s.body_groups(tm) for t in g.tris for i in t if i < n0})
            gap = self.s.back_gap(P, body, list(range(n0, tm.N)))
            self.assertLessEqual(gap, 0.005, j["model"])
            self.assertGreaterEqual(gap, -0.06, j["model"])

    def test_flag_upright_on_a_back_shield(self):
        _, A, P, UV, tris, _ = self._added("rg_tsar_croatian_crossbow_militia_croatia", _bands(False))
        ys = [P[list(t), 1].mean() for t in tris]
        red = [self._colour_at(A, UV, t)[0] - self._colour_at(A, UV, t)[2] for t in tris]
        self.assertGreater(np.corrcoef(ys, red)[0, 1], 0.5)              # top half red

    def test_flag_not_mirrored_seen_from_behind(self):
        """seen from behind, the viewer's right is the soldier's right = +x: hoist (blue) left, fly (red) right"""
        _, A, P, UV, tris, _ = self._added("rg_tsar_croatian_crossbow_militia_croatia", _bands(True))
        xs = [P[list(t), 0].mean() for t in tris]
        red = [self._colour_at(A, UV, t)[0] - self._colour_at(A, UV, t)[2] for t in tris]
        self.assertGreater(np.corrcoef(xs, red)[0, 1], 0.5)

    def test_held_shield_keeps_the_hand_binding(self):
        tm, A, P, UV, tris, n0 = self._added("rg_tsar_condottieri_genoa", _bands(False))
        vs = sorted({i for t in tris for i in t})
        self.assertTrue(vs)
        self.assertLess(P[vs, 0].mean(), -0.4)                           # on the left (shield) arm
        self.assertTrue(np.isin(np.asarray(tm.bone_idx())[vs, 2], (15, 16)).mean() > 0.9)

    def test_existing_shield_painted_only_inside_its_islands(self):
        j = next(x for x in self.J if x["model"] == "rg_tsar_hungarian_spear_militia_hungary")
        import texio, guns_mesh
        res = self.s.paint_existing(self.E, j["model"], self.s.SHIELD_RE, self.s.flag_image("hungary"))
        self.assertTrue(res)
        e = self.E[j["model"]]
        tm = guns_mesh.Mesh(self.s._p(e["lods"][0][0]))
        UV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
        for rel, (img, _) in res.items():
            old = np.asarray(self.s.upscale(texio.load(self.s._p(rel))[0]).convert("RGB")).astype(int)   # sheets are 2x
            new = np.asarray(img.convert("RGB")).astype(int)
            ch = np.abs(old - new).sum(2) > 0
            self.assertGreater(ch.sum(), 200, rel)
            W, H = img.size
            half = 1 if rel == e["att"][0][1] else 0
            from PIL import ImageDraw
            m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
            for g in self.s.shield_groups(tm, self.s.SHIELD_RE):
                for t in g.tris:
                    uv = UV[list(t)]
                    if ((uv[:, 0] >= 0.5).all()) == bool(half):
                        d.polygon([((2 * u - half) * W, v * H) for u, v in uv], fill=255, outline=255)
            from scipy import ndimage
            inside = ndimage.binary_dilation(np.asarray(m) > 0, iterations=2)
            self.assertFalse((ch & ~inside).any(), rel)

    def test_arm_shields_point_up_forward(self):
        """user 2026-11-29: 'Albanian heavy lancers have upside down logo', 'papal heavy lancers' shields are sideways'.
        Arm shields lie flat in the rest pose; every one whose top is certain (kites, upright heraldry) has its up along
        +z (forward). The flag's up must point forward on all of them, along the long axis of a long shield."""
        import guns_mesh
        bad = []
        for j in [x for x in self.J if x["mode"] in ("paint", "held")]:
            m = j["donor"] if j["mode"] == "held" else j["model"]
            tm = guns_mesh.Mesh(self.s._p(self.E[m]["lods"][0][0]))
            P = tm.positions().astype(float)
            UV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
            B = np.asarray(tm.bone_idx())
            for g in self.s.all_shields(tm):
                vs = sorted({i for t in g.tris for i in t})
                c = P[vs].mean(0)
                if abs(c[0]) < 0.35 and c[2] < -0.05:
                    continue                                    # worn on the back: model y is up
                out, up = self.s.shield_hints(P, B, vs)
                _, a1, _, _ = self.s.shield_frame(g.tris, UV, P, out, up)
                arm = np.isin(B[vs, 2], self.s.SHIELD_BONES).mean() >= 0.5
                if (arm and a1[2] < 0.5) or (not arm and a1[1] < 0.5):   # hip shields (Hajduks, bone 0): y is up
                    bad.append((m, g.cat, len(vs), tuple(np.round(a1, 2))))
        self.assertFalse(sorted(set(bad))[:8], len(set(bad)))

    def test_paint_never_touches_other_parts(self):
        """final review minor 2026-11-29: texels used ONLY by non-shield parts of a painted model stay as they were"""
        import guns_mesh, texio
        from PIL import ImageDraw
        hits = {}
        for j in [x for x in self.J if x["mode"] == "paint"]:
            e = self.E[j["model"]]
            res = self.s.paint_existing(self.E, j["model"], self.s.SHIELD_RE, _bands(True))
            tm = guns_mesh.Mesh(self.s._p(e["lods"][0][0]))
            UV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
            sh = {tuple(t) for g in self.s.all_shields(tm) for t in g.tris}
            for rel, (img, _) in res.items():
                half = 1 if rel == e["att"][0][1] else 0
                W, H = img.size
                own, other = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
                do, dt = ImageDraw.Draw(own), ImageDraw.Draw(other)
                for g in tm.groups:
                    for t in g.tris:
                        uv = UV[list(t)]
                        if ((uv[:, 0] >= 0.5).all()) != bool(half):
                            continue
                        poly = [((2 * u - half) * W, v * H) for u, v in uv]
                        if tuple(t) in sh:
                            do.polygon(poly, fill=255, outline=255)
                        else:
                            dt.polygon(poly, fill=255)
                own_c = np.zeros((H, W), bool)             # the painter's own rule: texel CENTRE inside a shield triangle
                for t in sh:                               # (parts may share texels - a lance and a shield - and then
                    uv = UV[list(t)]                       #  painting the shield there is right; only the bleed is not)
                    if ((uv[:, 0] >= 0.5).all()) != bool(half):
                        continue
                    q = np.array([((2 * u - half) * W, v * H) for u, v in uv])
                    x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0)
                    x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int), [W - 1, H - 1])
                    if x1 < x0 or y1 < y0:
                        continue
                    ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
                    px, py = xs + 0.5, ys + 0.5
                    d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
                    if abs(d) < 1e-9:
                        continue
                    l1 = ((q[1, 1] - q[2, 1]) * (px - q[2, 0]) + (q[2, 0] - q[1, 0]) * (py - q[2, 1])) / d
                    l2 = ((q[2, 1] - q[0, 1]) * (px - q[2, 0]) + (q[0, 0] - q[2, 0]) * (py - q[2, 1])) / d
                    own_c[ys, xs] |= (l1 >= 0) & (l2 >= 0) & (1 - l1 - l2 >= 0)
                only_other = (np.asarray(other) > 0) & ~(np.asarray(own) > 0) & ~own_c
                old = np.asarray(self.s.upscale(texio.load(self.s._p(rel))[0]).convert("RGB")).astype(int)   # sheets are 2x
                ch = np.abs(old - np.asarray(img.convert("RGB")).astype(int)).sum(2) > 0
                n = int((ch & only_other).sum())
                if n:
                    hits[(j["model"], rel)] = n
        self.assertFalse(hits, sorted(hits.items(), key=lambda x: -x[1])[:5])

    def test_flag_upright_on_a_shield_already_worn_on_the_back(self):
        """render check 2026-11-28: the Albanian archers' own back pavise came out tilted (it followed its artwork):
        a shield modelled behind the torso takes the flag upright (model y)"""
        import guns_mesh
        m = "rg_tsar_albanian_archers_albania"
        res = self.s.paint_existing(self.E, m, self.s.SHIELD_RE, _bands(False))
        tm = guns_mesh.Mesh(self.s._p(self.E[m]["lods"][0][0]))
        UV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
        P = tm.positions()
        def behind(g):                          # names lie ('shieldactive0' is the back one here): pick by position
            c = P[sorted({i for t in g.tris for i in t})].mean(0)
            return abs(c[0]) < 0.35 and c[2] < -0.05
        A = res[self.E[m]["att"][0][1]][0]
        def face(t):                            # the outward (-z) face, not the rim or the inside
            p = P[list(t)].astype(float)
            n = np.cross(p[1] - p[0], p[2] - p[0])
            return np.linalg.norm(n) > 1e-9 and abs(n[2]) / np.linalg.norm(n) > 0.5
        # its 7 variants differ slightly in shape but share ONE texture island (the last painted decides), so
        # judge them together: the upper part red, the lower part blue on (nearly) all of them
        hits = []
        for g in [g for g in self.s.shield_groups(tm, self.s.SHIELD_RE) if behind(g)]:
            tris = [t for t in g.tris if (UV[list(t)][:, 0] >= 0.5).all() and face(t)]
            gy = P[sorted({i for t in g.tris for i in t}), 1]
            top = (gy.min() + gy.max()) / 2                                   # the flag splits at mid-height
            for t in tris:
                y, c = P[list(t), 1].mean(), self._colour_at(A, UV, t)
                if abs(y - top) > 0.04:
                    hits.append(c[0] > c[2] if y > top else c[2] > c[0])
        self.assertGreater(len(hits), 100)
        self.assertGreater(np.mean(hits), 0.8)

    def test_kite_shield_flag_top_at_the_wide_end(self):
        """render check 2026-11-28: the Croatian militia kite (diagonal-stripe art, no 'up' in it) got its flag upside
        down - red at the point. A long shield's top is its WIDE end."""
        import guns_mesh
        m = "rg_tsar_croatian_spear_militia_croatia"
        res = self.s.paint_existing(self.E, m, self.s.SHIELD_RE, _bands(False))
        tm = guns_mesh.Mesh(self.s._p(self.E[m]["lods"][0][0]))
        UV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
        P = tm.positions().astype(float)
        hits = []
        for g in self.s.shield_groups(tm, self.s.SHIELD_RE):
            vs = sorted({i for t in g.tris for i in t})
            Q = P[vs] - P[vs].mean(0)
            _, _, vt = np.linalg.svd(Q, full_matrices=False)
            a, b = Q @ vt[0], Q @ vt[1]
            L = np.ptp(a)
            hi_w, lo_w = np.ptp(b[a >= a.max() - 0.15 * L]), np.ptp(b[a <= a.min() + 0.15 * L])
            if max(hi_w, lo_w) < 1.3 * min(hi_w, lo_w):
                continue                                            # oval/rectangle: no wide end (art decides)
            wide = 1 if hi_w > lo_w else -1                         # +a end is the wide one?
            for t in g.tris:
                uv = UV[list(t)]
                half = 1 if (uv[:, 0] >= 0.5).all() else 0
                rel = self.E[m]["att"][0][1] if half else self.E[m]["tex"][0][1]
                if rel not in res:
                    continue
                A = res[rel][0]; W, H = A.size
                u, v = uv.mean(0)
                c = np.asarray(A.convert("RGB")).astype(int)[min(H - 1, int(v * H)), min(W - 1, int((2 * u - half) * W))]
                pa = ((P[list(t)] - P[vs].mean(0)) @ vt[0]).mean() * wide
                if abs(pa) > 0.25 * np.ptp(a):
                    hits.append(c[0] > c[2] if pa > 0 else c[2] > c[0])
        self.assertGreater(len(hits), 20)
        self.assertGreater(np.mean(hits), 0.8)

    def test_shields_baked_into_body_groups_are_found_and_painted(self):
        import guns_mesh, texio
        by = {j["model"]: j for j in self.J}
        for m in BAKED:
            self.assertEqual(by[m]["mode"], "paint", m)
            found = self.s.own_shields(self.E[m])
            self.assertTrue(found, m)
            tm = guns_mesh.Mesh(self.s._p(self.E[m]["lods"][0][0]))
            P = tm.positions()
            for g in found:
                vs = sorted({i for t in g.tris for i in t})
                self.assertLess(P[vs, 0].mean(), -0.4, m)               # on the shield arm, not the saddle/cloth
        m = "rg_tsar_serbian_knights_ug0_serbia"
        res = self.s.paint_existing(self.E, m, self.s.SHIELD_RE, self.s.flag_image("serbia"))
        self.assertTrue(res)
        for rel, (img, _) in res.items():
            old = np.asarray(self.s.upscale(texio.load(self.s._p(rel))[0]).convert("RGB")).astype(int)   # sheets are 2x
            self.assertGreater((np.abs(old - np.asarray(img.convert("RGB")).astype(int)).sum(2) > 0).sum(), 200, rel)

    def test_held_types_follow_the_shields_manifest(self):
        """final review minor 2026-11-29: held_types read the rosters, so with shields removed the Genoese Heavy
        Lancers kept a shield stat with no shield; it now reads what the shields area actually applied"""
        self.assertEqual(self.s.held_types(self.R, {}), [])
        M = {"shields": {"jobs": [{"model": "rg_tsar_condottieri_genoa", "mode": "held"}]}}
        from regional_batch.apply import load_manifest
        M["units"] = load_manifest(self.s.SS).get("units", {})
        self.assertEqual(self.s.held_types(self.R, M), ["Genoese Heavy Lancers"])

    def test_held_units_keep_a_shield_stat(self):
        from regional_batch import stats
        held = self.s.held_types(self.R)
        self.assertGreaterEqual(len(held), 1)
        edu = open(os.path.join(self.s.SS, "data", "export_descr_unit.txt"), encoding="latin-1", newline="").read()
        out = stats.source_shields(stats.read_rows(edu), self.s.SS)
        for t in held:
            self.assertNotEqual(out.get(t), 0, t)

    def test_look_battle_shows_the_shielded_units(self):
        from regional_batch.apply import load_manifest
        from regional_batch import battles, repaint
        M = load_manifest(self.s.SS)
        types = repaint.unit_types(self.R, M)
        self.assertEqual(battles.selected_types(dict(self.R, look_battles="shields"), M), types)


if __name__ == "__main__":
    unittest.main()
