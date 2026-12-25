"""wtw_light.py: the light data of the Warcraft meshes (normals, tangents, binormals, normal-map axes).
python -m unittest tests.test_wtw_light (from _session_tools). Writes no game file."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from unittest import mock

from PIL import Image

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import wtw_light as W  # noqa: E402


class Fake:
    """the part of m2mesh.Mesh that rebuild() uses"""

    def __init__(self, P, UV, tris, N, cat="body"):
        self.N, self.strides, self.path = len(P), list(W.Mesh.array.__globals__["STRIDES"]), "fake"
        P, UV, N = np.array(P, "<f4"), np.array(UV, "<f4"), np.array(N, "f8")
        z = np.zeros((self.N, 4), "u1").tobytes()
        arr = [UV.tobytes(), bytes(8 * self.N), P.tobytes(), z, W.encode(N, z), W.encode(np.tile([1., 0, 0], (self.N, 1)), z), z]
        self.rest, self.arr_offs = b"", []
        for a in arr:
            self.arr_offs.append(len(self.rest))
            self.rest += self.N.to_bytes(4, "little") + a
        self.count_offs = list(self.arr_offs)
        self.groups = [W.Mesh.array.__globals__["Group"](cat, cat + "_0", b"", tris, b"")]

    narr = W.Mesh.narr
    array, positions, vertex_bytes, append_vertices = W.Mesh.array, W.Mesh.positions, W.Mesh.vertex_bytes, W.Mesh.append_vertices


def frames(m):
    return [W.decode(m.array(i)) for i in (4, 5, 6)]


def flat_pair():
    """a wall facing +z; its left half wears the art mirrored, and the halves share the two middle points"""
    P = [(-1, 0, 0), (0, 0, 0), (1, 0, 0), (-1, 1, 0), (0, 1, 0), (1, 1, 0)]
    UV = [(.3, .4), (.1, .4), (.3, .4), (.3, .2), (.1, .2), (.3, .2)]               # v grows downwards
    T = [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)]
    return Fake(P, UV, T, [(0, 0, 1)] * 6)


def roof(deg):
    """two long faces (a tent over the z axis, 20 x 2 triangles so it is no gem) meeting at deg"""
    a = np.radians(deg / 2)
    P, T, N = [], [], []
    for s in (-1, 1):
        base = len(P)
        for i in range(11):
            for j in range(2):
                P.append((s * j * np.cos(a), -j * np.sin(a), i))
                N.append((s * np.sin(a), np.cos(a), 0))
        for i in range(10):
            q = base + 2 * i
            T += [(q, q + 3, q + 1), (q, q + 2, q + 3)] if s > 0 else [(q, q + 1, q + 3), (q, q + 3, q + 2)]
    UV = [(.2 + .1 * p[0], .3 + .02 * p[2]) for p in P]
    return Fake(P, UV, T, N)


def ridge(m, only=None):
    n, P = frames(m)[0], m.positions()
    pick = np.abs(P[:, 0]) < 1e-6
    if only is not None:
        pick &= np.isin(np.arange(len(P)), only)
    return n[pick] @ [0, 1, 0]


def paint():
    rng = np.random.default_rng(3)
    h = np.asarray(Image.fromarray((rng.random((32, 32)) * 255).astype("u1")).resize((256, 256), 3)).astype("f4")
    gy, gx = np.gradient(h)
    return h, gx, gy


BOTH = {0: (1, 1), 1: (1, 1)}


class Light(unittest.TestCase):
    def test_tangent_and_binormal_follow_the_art_on_both_sides(self):
        for r, g in ((1, 1), (1, -1), (-1, -1)):
            m = flat_pair()
            self.assertEqual((W.rebuild(m, {0: (r, g), 1: (r, g)}), m.N), (2, 8))    # the two middle points doubled
            n, t, b = frames(m)
            for tri in m.groups[0].tris:
                left = m.positions()[list(tri), 0].mean() < 0
                for v in tri:
                    self.assertGreater(n[v] @ [0, 0, 1], .99)
                    self.assertGreater(t[v] @ [(-1 if left else 1) * r, 0, 0], .99)
                    self.assertGreater(b[v] @ [0, -g, 0], .99)                       # v grows downwards on both halves

    def test_the_game_rebuilds_the_same_binormal(self):
        """the shader keeps only the sign: cross(N, T) * sign must be the stored binormal"""
        m = flat_pair()
        W.rebuild(m, {0: (1, -1), 1: (1, -1)})
        n, t, b = frames(m)
        c = np.cross(n, t)
        self.assertTrue(((c * np.sign((c * b).sum(1))[:, None] * b).sum(1) > .99).all())

    def test_body_and_kit_sheets_have_their_own_axes(self):
        for u, want in ((.1, 1), (.6, -1)):
            m = flat_pair()
            uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2).copy()
            uv[:, 0] += u - .1
            W.set_array(m, 0, uv.tobytes())
            W.rebuild(m, {0: (1, 1), 1: (-1, 1)})
            right = [v for t in m.groups[0].tris[2:] for v in t]
            self.assertTrue((frames(m)[1][right] @ [want, 0, 0] > .99).all())

    def test_soft_edges_blend_and_hard_edges_stay(self):
        for deg, soft in ((30, True), (61, True), (63, False), (90, False)):
            m = roof(deg)
            W.rebuild(m, BOTH)
            self.assertEqual(bool((ridge(m) > .999).all()), soft, deg)

    def test_an_edge_the_artist_rounded_stays_round(self):
        m = roof(90)
        n = W.decode(m.array(4))
        n[np.abs(m.positions()[:, 0]) < 1e-6] = 0, 1, 0
        W.set_array(m, 4, W.encode(n, m.array(4)))
        W.rebuild(m, BOTH)
        self.assertTrue((ridge(m) > .999).all())

    def test_weapons_keep_ridges_a_body_would_lose(self):
        for cat, round_ in (("body", True), ("primaryactive0", False), ("shield", False)):
            m = roof(45)
            m.groups[0].cat = m.groups[0].name = cat
            W.rebuild(m, BOTH)
            self.assertEqual(bool((ridge(m) > .999).all()), round_, cat)

    def test_a_ridge_stays_crisp_at_its_end_too(self):
        """a blade whose ridge runs out into three flat steps of 20 degrees: the way round must not round it off"""
        P, N, T = [], [], []
        ring = [(-1, -.577, 1), (-1, -.577, -1), (-.35, -.45, -1.2), (.35, -.45, -1.2), (1, -.577, -1), (1, -.577, 1), (0, 0, 1)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            f = W.unit(np.cross(np.subtract(b, (0, 0, 0)), np.subtract(a, (0, 0, 0))))
            f = f if f[1] > 0 else -f
            if np.linalg.norm(np.cross(a, b)) < 1e-6:
                continue
            T.append((len(P), len(P) + 1, len(P) + 2))
            P += [(0, 0, 0), b, a]
            N += [f] * 3
        with mock.patch.object(W, "GEM", 0):
            for crisp in (False, True):
                cl, _ = W.smooth(np.array(P, "f8"), np.array(N, "f8"), np.array(T), 45, crisp)
                at0 = [cl[3 * i] for i in range(len(T))]
                self.assertEqual(at0[-1] == at0[-2], not crisp)

    def test_no_face_mixes_signs_even_without_art(self):
        m = flat_pair()
        m.groups[0].tris.append((0, 2, 1))                                           # its art is a line
        W.rebuild(m, BOTH)
        n, t, b = frames(m)
        side = np.sign((np.cross(n, t) * b).sum(1))
        self.assertTrue(all(len({side[v] for v in tri}) == 1 for tri in m.groups[0].tris))

    def test_decide(self):
        faint, clear = ((1, 1), (.01, .03, .43)), ((-1, -1), (.4, .5, .4))
        self.assertEqual(W.decide([faint, clear]), (-1, -1))                         # a default never outvotes evidence
        self.assertEqual(W.decide([((1, 1), (0, 0, 0)), ((1, -1), (0, 0, -.5))]), (1, -1))
        self.assertEqual(W.decide([]), (1, 1))
        with self.assertRaises(AssertionError):
            W.decide([clear, ((1, 1), (-.4, -.5, .4))])

    def test_red_too_faint_is_read_from_green(self):
        h, gx, gy = paint()
        n = W.unit(np.stack([gx * .1, gy * .1, np.ones_like(h)], -1))
        with mock.patch.object(W, "_along", side_effect=[.05, .4, .3]):
            ax, _ = W.map_axes(Image.fromarray(h.astype("u1")), Image.fromarray(((n + 1) * 127.5).round().astype("u1")))
        self.assertEqual(ax, (-1, -1))

    def test_real_meshes(self):
        """a footman, a man whose red leans left and a mount without tangents: parse back, same shape, second run = same light"""
        D = W.DATA / "unit_models/_Units"
        for rel, narr in (("wtw_orders/teutonic_dism_2.mesh", 7), ("tanarukk_wtw/tan_general.mesh", 7), ("pitlord_wtw/pit_lord_mount.mesh", 5)):
            f = W.KEEP / "unit_models/_units" / rel
            f = f if f.exists() else D / rel
            if not f.exists():
                self.skipTest(rel)
            with tempfile.TemporaryDirectory() as td:
                a, p = W.Mesh(str(f)), Path(td) / "x.mesh"
                m = W.Mesh(str(f))
                self.assertEqual(m.tobytes(), f.read_bytes())
                added = W.rebuild(m, {0: (-1, 1), 1: (1, 1)})
                m.save(str(p))
                b = W.Mesh(str(p))
                self.assertEqual((b.narr, b.N), (narr, a.N + added))
                self.assertEqual(added > 0, narr == 7)
                i, j = (np.array([t for g in q.groups for t in g.tris]).ravel() for q in (a, b))
                for k in range(4):
                    x, y = (np.frombuffer(q.array(k), "u1").reshape(q.N, -1) for q in (a, b))
                    self.assertTrue((x[i] == y[j]).all(), (rel, k))
                self.assertEqual(W.rebuild(b, {0: (-1, 1), 1: (1, 1)}), 0)           # no new twins
                again = W.Mesh(str(p))
                for k in range(4, narr):
                    turn = (W.decode(b.array(k)) * W.decode(again.array(k))).sum(1)
                    self.assertGreater(np.percentile(turn[j], .1), .99, (rel, k))

    def test_a_crash_leaves_whole_files(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "a"
            f.write_bytes(b"old")
            with mock.patch.object(W.os, "replace", side_effect=OSError), self.assertRaises(OSError):
                W.write(f, b"new")
            self.assertEqual(f.read_bytes(), b"old")

    def test_gems_keep_their_cut(self):
        m = roof(40)
        m.groups[0].tris = m.groups[0].tris[:8] + m.groups[0].tris[20:28]            # 16 faces
        W.rebuild(m, BOTH)
        self.assertTrue((ridge(m, [v for t in m.groups[0].tris for v in t]) < .95).all())

    def test_weapons_do_not_blend_into_the_body(self):
        for cat, blend in (("arms", True), ("primaryactive0", False)):
            m = roof(40)
            G = type(m.groups[0])
            m.groups = [G("body", "body1", b"", m.groups[0].tris[:20], b""), G(cat, cat, b"", m.groups[0].tris[20:], b"")]
            W.rebuild(m, BOTH)
            self.assertEqual(bool((ridge(m) > .999).all()), blend, cat)

    def test_shape_art_weights_and_triangles_stay(self):
        m = flat_pair()
        arm = [type(m.groups[0])("primaryactive0", "sword", b"", m.groups[0].tris[2:], b"")]
        m.groups = arm + [type(m.groups[0])("body", "body1", b"", m.groups[0].tris[:2], b"")]
        before, tris = [m.array(i) for i in range(4)], [[m.positions()[list(t)].tolist() for t in g.tris] for g in m.groups]
        W.rebuild(m, BOTH)
        for i, b in enumerate(before):
            self.assertEqual(m.array(i)[:len(b)], b)
        self.assertEqual([[m.positions()[list(t)].tolist() for t in g.tris] for g in m.groups], tris)

    def test_map_axes(self):
        h, gx, gy = paint()
        for r, g in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            n = W.unit(np.stack([-r * gx * .1, -g * gy * .1, np.ones_like(h)], -1))
            ax, _ = W.map_axes(Image.fromarray(h.astype("u1")), Image.fromarray(((n + 1) * 127.5).round().astype("u1")))
            self.assertEqual(ax, (r, g))

    def test_holes_become_flat_and_real_relief_stays(self):
        a = np.zeros((8, 8, 4), "u1")
        a[:4] = 90, 140, 240, 7
        out, share = W.fill_holes(Image.fromarray(a))
        out = np.asarray(out)
        self.assertEqual(share, .5)
        self.assertTrue((out[:4] == a[:4]).all() and (out[4:, :, :3] == [128, 128, 255]).all())

    def test_undo_and_rerun(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            with mock.patch.multiple(W, DATA=td, KEEP=td / "keep", STATE=td / "keep" / "state.json"):
                f = td / "a.mesh"
                f.write_bytes(b"old")
                w = W.Files()
                self.assertTrue(w.put("a.mesh", w.original("a.mesh"), b"new"))
                self.assertEqual(f.read_bytes(), b"new")
                w = W.Files()
                self.assertEqual(w.original("a.mesh"), b"old")                       # second run: same source, no change
                self.assertFalse(w.put("a.mesh", b"old", b"new"))
                f.write_bytes(b"reinstalled")                                        # an installer ran: new original
                w = W.Files()
                self.assertEqual(w.original("a.mesh"), b"reinstalled")
                self.assertEqual(list(w.remove()), ["a.mesh"])
                self.assertEqual(f.read_bytes(), b"reinstalled")
                w.put("a.mesh", b"reinstalled", b"new2")
                self.assertEqual((W.Files().remove(), f.read_bytes()), ({}, b"reinstalled"))


if __name__ == "__main__":
    unittest.main()
