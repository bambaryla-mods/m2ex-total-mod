"""Smooth light on the Warcraft (WTW) units of SS6.3 (user 2026-12-14: "I see shapes on them in battle where light applies").

    python wtw_light.py            what would change
    python wtw_light.py --apply    do it (game closed). Re-run after wtw_orders/install.py or any other Warcraft installer
    python wtw_light.py --remove   the meshes as they were

How M2EX lights a man (disassembled from M2EX.exe, unit vertex + pixel shader): light normal = R*T + G*B + Blue*N, with
B = cross(N, T) * sign(dot(cross(N, T), stored binormal)), one sign per vertex. Three faults in the Warcraft meshes:
1. the binormal sign is the same everywhere, although half of every body wears mirrored art: relief upside down there;
2. their normal maps are drawn for T = the way u grows, the meshes store the opposite (Medieval's own maps want that);
   G points down on some sheets and up on others, so it is measured per sheet (map_axes);
3. hard edges between nearly parallel faces, left in parts that wtw_polish.py skipped (it only smooths parts that are
   25 % flat): the light breaks into facets.
Rebuilt here: normals, tangents, binormals. Shape, weights, art and triangles stay; a point that mirrored and unmirrored
art share is doubled, because the two sides need different tangents.
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "unit_models")]
import texio  # noqa: E402
from m2mesh import Mesh  # noqa: E402
from modeldb import parse  # noqa: E402

DATA = HERE.parent / "data"
MODDB = DATA / "unit_models" / "battle_models.modeldb"
KEEP = DATA / "_backup_wtw_light_2026-12-14"
STATE = KEEP / "state.json"
EDGE = 62                       # faces meeting at less than this many degrees are one rounded surface
EDGE_ARMS = 32                  # weapons and shields: blade ridges and hammer faces stay crisp
GEM = 16                        # a loose piece of this few faces (clasps, studs) is cut like a gem: only EDGE_GEM
EDGE_GEM = 10
SAME = np.cos(np.radians(2))     # old normals this close at one point = the artist already rounded that edge
ARMS = ("primary", "secondary", "shield")


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def decode(raw):
    """4-byte vectors (xyz stored back to front, 0..255) -> n x 3"""
    return unit(np.frombuffer(raw, "u1").reshape(-1, 4)[:, [2, 1, 0]].astype("f8") / 127.5 - 1)


def encode(v, raw):
    out = np.frombuffer(raw, "u1").reshape(-1, 4).copy()
    out[:, [2, 1, 0]] = np.clip(np.rint((unit(v) + 1) * 127.5), 0, 255).astype("u1")
    return out.tobytes()


def find(up, i):
    while up[i] != i:
        up[i] = up[up[i]]
        i = up[i]
    return i


def set_array(m, i, data):
    a = m.arr_offs[i] + 4
    assert len(data) == m.strides[i] * m.N
    m.rest = m.rest[:a] + data + m.rest[a + len(data):]


def faces(P, T):
    """outward face normals (the game draws a face from the side its points run round; length = 2 x area), corner angles"""
    e = [P[T[:, k]] for k in range(3)]
    F = np.cross(e[1] - e[0], e[2] - e[0])
    ang = np.stack([np.arccos(np.clip((unit(e[(k + 1) % 3] - e[k]) * unit(e[(k + 2) % 3] - e[k])).sum(1), -1, 1))
                    for k in range(3)], 1)
    return F, ang


def smooth(P, N, T, edge=EDGE, crisp=False):
    """(corner clusters, cluster normals): corners of one cluster are one rounded surface at one point.

    Two faces are joined at a point when they share an edge there and meet at less than `edge` degrees, or when their
    old normals there are the same. Walking over edges keeps a surface whole: no corner falls between two averages.
    crisp (weapons): a sharper edge the artist left hard is not rounded by the way round its end either.
    """
    _, at = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    at = at.ravel()
    F, ang = faces(P, T)
    U = unit(F)
    n = len(T)
    Q = at[T]
    byedge = {}
    for k in range(3):
        for t, (a, b) in enumerate(zip(Q[:, k].tolist(), Q[:, (k + 1) % 3].tolist())):
            if a != b:
                byedge.setdefault((a, b) if a < b else (b, a), []).append((t, k, (k + 1) % 3))
    piece = list(range(n))
    for hit in byedge.values():
        for h in hit[1:]:
            piece[find(piece, h[0])] = find(piece, hit[0][0])
    root = np.array([find(piece, t) for t in range(n)], int)
    gem = np.bincount(root, minlength=n)[root] <= GEM
    up = list(range(3 * n))
    first = {}
    for t in range(n):                                   # corners that already share one light stay together
        for k in range(3):
            here = first.setdefault(int(Q[t, k]), [])
            for c, light in here:
                if light @ N[T[t, k]] > SAME:
                    up[find(up, 3 * t + k)] = find(up, c)
                    break
            else:
                here.append((3 * t + k, N[T[t, k]]))
    soft, hard = np.cos(np.radians(edge)), np.cos(np.radians(min(edge, EDGE_GEM)))
    links, apart, held = [], {}, {}
    for hit in byedge.values():
        for i, (t, k0, k1) in enumerate(hit):
            for s, j0, j1 in hit[i + 1:]:
                if Q[t, k0] != Q[s, j0]:
                    j0, j1 = j1, j0
                pairs = (3 * t + k0, 3 * s + j0), (3 * t + k1, 3 * s + j1)
                near = U[t] @ U[s]
                if near > (hard if gem[t] else soft):
                    links += [(-near, *p) for p in pairs]
                elif crisp:
                    for x, y in pairs:
                        if N[T[x // 3, x % 3]] @ N[T[y // 3, y % 3]] <= SAME:
                            apart.setdefault(x, set()).add(y)
                            apart.setdefault(y, set()).add(x)
    if crisp:
        for c in range(3 * n):
            held.setdefault(find(up, c), set()).add(c)
    for _, x, y in sorted(links) if crisp else links:                        # the flattest joints first
        x, y = find(up, x), find(up, y)
        if x == y:
            continue
        if crisp:
            if any(apart.get(c, set()) & held[y] for c in held[x]):
                continue
            held[y] |= held.pop(x)
        up[x] = y
    cl = np.array([find(up, c) for c in range(3 * n)], int)
    S = np.zeros((3 * n, 3))
    np.add.at(S, cl, np.repeat(U, 3, 0) * ang.reshape(-1, 1))
    return cl, S


def rebuild(m, axes, edge=EDGE):
    """New normals, tangents, binormals for a Mesh, in place. axes = {0: (r, g), 1: (r, g)} per sheet (0 = body,
    u < 0.5; 1 = weapons and shields): r = +1 when red leans the way u grows, g = +1 when green leans the way v grows."""
    P = m.positions().astype("f8")
    N = decode(m.array(4))
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2).astype("f8")
    new = N.copy()
    part, tri, base = [], [], 0
    sets = [[t for t in g.tris if len(set(t)) == 3] for g in m.groups]
    arm = [g.cat.lower().startswith(ARMS) or g.name.lower().startswith(ARMS) for g in m.groups]
    # the body's parts are one skin (neck, sleeves, belt meet edge to edge); every weapon and shield is its own thing
    one = [[t for s, a in zip(sets, arm) if not a for t in s]] + [s for s, a in zip(sets, arm) if a]
    for i, T in enumerate(one):
        T = np.array(T, int).reshape(-1, 3)
        if not len(T):
            continue
        cl, S = smooth(P, N, T, edge if i == 0 else min(edge, EDGE_ARMS), i > 0)
        v = T.ravel()
        ok = np.linalg.norm(S[cl], axis=1) > 1e-9
        new[v[ok]] = unit(S[cl[ok]])
        tri.append(T)
        part.append(cl + base)
        base += 3 * len(T)
    set_array(m, 4, encode(new, m.array(4)))
    if m.narr < 7:                                       # some mounts carry no tangents: the engine has no relief there
        return 0
    T, cl = np.vstack(tri), np.concatenate(part)
    e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
    d1, d2 = UV[T[:, 1]] - UV[T[:, 0]], UV[T[:, 2]] - UV[T[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    _, ang = faces(P, T)
    # +1 = the art lies as drawn, seen from outside; -1 = mirrored; 0 = the art is a line or a dot
    hand = np.where(np.abs(det) > 1e-12, np.sign(det), 0).astype(int)
    du = unit((e1 * d2[:, 1:] - e2 * d1[:, 1:]) * np.sign(det)[:, None]) * (hand != 0)[:, None]
    v, h = T.ravel(), np.repeat(hand, 3)
    # a vertex used by both kinds gets a twin for the mirrored side
    plus, minus = np.zeros(m.N, bool), np.zeros(m.N, bool)
    plus[v[h > 0]] = minus[v[h < 0]] = True
    # a face whose art is a line or a dot goes with most of its corners, so that no face mixes the two signs
    lean = (plus[T].astype(int) - minus[T]).sum(1)
    h = np.repeat(np.where(hand != 0, hand, np.where(lean < 0, -1, 1)), 3)
    plus[v[h > 0]] = minus[v[h < 0]] = True
    both = np.flatnonzero(plus & minus)
    if len(both):
        rows = [b"".join(x) for x in zip(*(m.vertex_bytes(int(i)) for i in both))]
        twin = dict(zip(both.tolist(), range(m.N, m.N + len(both))))
        assert m.N + len(both) < 65536, m.path
        m.append_vertices(rows, len(both))
        w = np.array([twin.get(int(i), int(i)) if s < 0 else int(i) for i, s in zip(v, h)])
        k = iter(w.reshape(-1, 3).tolist())
        for g, _ in sorted(zip(m.groups, arm), key=lambda x: x[1]):               # the order of `one`
            g.tris = [tuple(next(k)) if len(set(t)) == 3 else t for t in g.tris]
        v, new, UV = w, np.vstack([new, new[both]]), np.vstack([UV, UV[both]])
    side = np.zeros(m.N, int)
    side[v[h > 0]], side[v[h < 0]] = 1, -1
    # tangents averaged over one rounded surface where the art runs on unbroken (same uv, same side)
    q = np.round(UV[v] * 8192).astype(int)
    _, same = np.unique(np.column_stack([cl, q, side[v]]), axis=0, return_inverse=True)
    same = same.ravel()
    S = np.zeros((same.max() + 1, 3))
    np.add.at(S, same, np.repeat(du, 3, 0) * ang.reshape(-1, 1))
    t = decode(m.array(5))
    sheet = (UV[:, 0] >= .5).astype(int)
    ax = np.array([axes[0], axes[1]])[sheet]
    t = t * ax[:, :1]                                    # the stored tangent already carries red's sign; undone below
    t[v] = np.where(np.linalg.norm(S[same], axis=1, keepdims=True) > 1e-9, S[same], t[v])
    t = t - new * (t * new).sum(1, keepdims=True)
    lost = np.linalg.norm(t, axis=1) < 1e-6
    alt = np.where(np.abs(new[:, :1]) < .9, [[1., 0, 0]], [[0, 1., 0]])
    t[lost] = (alt - new * (alt * new).sum(1, keepdims=True))[lost]
    t = unit(t)
    # seen from outside, u to the right and v down: the way v grows is cross(u, n) on unmirrored art
    b = np.cross(t, new) * np.where(side < 0, -1, 1)[:, None] * V_WAY
    set_array(m, 5, encode(t * ax[:, :1], m.array(5)))
    set_array(m, 6, encode(b * ax[:, 1:], m.array(6)))
    return len(both)


V_WAY = -1                      # det > 0 from outside means (u, v, n) is right-handed: v = cross(n, u) = -cross(u, n)


def _along(x, y, mask):
    """do two pictures rise together: -1..1, big outliers capped"""
    x, y = x[mask], y[mask]
    if len(x) < 500:
        return 0.
    x, y = (np.clip(k / (np.percentile(np.abs(k), 80) + 1e-6), -1, 1) for k in (x, y))
    return float((x * y).mean() / np.sqrt((x * x).mean() * (y * y).mean() + 1e-9))


def map_axes(colour, normal):
    """((r, g), evidence) of one normal map. Bright paint stands proud, so a map that leans against the brightness slope
    has that axis pointing the way the picture grows. Red and green of one relief must also agree with each other."""
    a = np.asarray(normal.convert("RGB")).astype("f4") / 127.5 - 1
    size = (a.shape[1], a.shape[0])
    L = np.asarray(colour.convert("RGB").resize(size, 4).convert("L")).astype("f4")
    r, g = a[..., 0], a[..., 1]
    m = (np.hypot(r, g) > .02) & (a[..., 2] > .2)
    ly, lx = np.gradient(L)
    m2 = m & (np.abs(lx) + np.abs(ly) < 60)
    red, green = _along(r, lx, m2), _along(g, ly, m2)
    fit = _along(np.gradient(r, axis=0), np.gradient(g, axis=1), m)          # > 0: red and green have the same sense
    sr = -1 if red > .1 else 1                                               # every clear Warcraft map but one leans right
    if abs(red) < .1 and abs(green) > .1 and abs(fit) > .1:                  # red too faint to tell: from green
        sr = (1 if green < 0 else -1) * (1 if fit > 0 else -1)
    sg = sr * (1 if fit > 0 else -1) if abs(fit) > .1 else (-1 if green > .1 else 1)
    return (sr, sg), (red, green, fit)


def decide(found, mesh=""):
    """one sheet's axes from [(axes, evidence)] of its colour sheets and maps: the clear ones must agree. `fit` says only
    whether red and green match, not which way they point, so it does not make a map clear"""
    clear = [f for f in found if max(abs(f[1][0]), abs(f[1][1])) >= .1]
    signs = {a for a, _ in clear}
    assert len(signs) <= 1, f"{mesh}: its sheets disagree {clear}"
    if signs:
        return signs.pop()
    return max(found, key=lambda f: abs(f[1][2]))[0] if found else (1, 1)


def fill_holes(normal):
    """(map, share of holes): spots no one painted are 0,0,0 = a light normal pointing into the body; flat there instead"""
    a = np.asarray(normal.convert("RGBA")).copy()
    hole = np.linalg.norm(a[..., :3].astype("f4") / 127.5 - 1, axis=2) > 1.5          # a real one is about 1 long
    a[hole, :3] = 128, 128, 255
    return texio.Image.fromarray(a), float(hole.mean())


def sha(b):
    return hashlib.sha1(b).hexdigest()


def targets():
    """{mesh: [(body colour, body map), (kit colour, kit map)] lists} of every modeldb entry with a Warcraft mesh"""
    out = {}
    for e in parse(MODDB.read_text(encoding="latin-1"))[2]:
        for lod in {x[0] for x in e["lods"]}:
            if "_wtw/" in lod.lower() or "/wtw_" in lod.lower():
                body = [(r[1], r[2]) for r in e["tex"]]
                kit = [(r[1], r[2]) for r in e["att"]] or body
                out.setdefault(lod.lower(), []).append((body, kit))
    return out


def write(path, data):
    """all or nothing: a crash leaves the old file, never half a new one"""
    tmp = Path(str(path) + ".light_tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


class Files:
    """the originals, kept once each; a file someone rewrote since (an installer) counts as a new original. So a tool that
    edits an installed Warcraft mesh in place makes the relit mesh the original: run --remove before such an edit."""

    def __init__(self):
        self.state = json.loads(STATE.read_text()) if STATE.exists() else {}

    def original(self, rel):
        now = (DATA / rel).read_bytes()
        s = self.state.get(rel)
        return (KEEP / rel).read_bytes() if s and s["new"] == sha(now) else now

    def put(self, rel, old, new):
        """True when the installed file changes"""
        if sha((DATA / rel).read_bytes()) == sha(new):
            return False
        k = KEEP / rel
        k.parent.mkdir(parents=True, exist_ok=True)
        write(k, old)
        self.state[rel] = {"old": sha(old), "new": sha(new)}
        write(STATE, json.dumps(self.state, indent=1).encode())            # before the file: a crash leaves it restorable
        write(DATA / rel, new)
        return True

    def remove(self):
        left = {}
        for rel, s in self.state.items():
            p = DATA / rel
            if p.exists() and sha(p.read_bytes()) == s["new"]:
                write(p, (KEEP / rel).read_bytes())
            else:
                left[rel] = s
        return left


def build(files):
    """{path below data: (original bytes, new bytes)}"""
    todo, out, maps, seen = targets(), {}, {}, {}

    def picture(rel):
        b = files.original(rel)
        return texio.Image.open(io.BytesIO(b[48:])).convert("RGBA"), b

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "t"

        def normal_map(key):
            if key not in maps:
                n, raw = picture(key)
                maps[key], holes = fill_holes(n)
                if holes > .001:                                              # less = compression dust
                    texio.save(str(tmp), maps[key], raw[:48])
                    out[key] = raw, tmp.read_bytes()
            return maps[key]

        def axes(pairs, mesh):
            for pair in pairs:
                if pair not in seen:
                    seen[pair] = map_axes(picture(pair[0])[0], normal_map(pair[1]))
            return decide([seen[p] for p in pairs], mesh)

        for rel, uses in sorted(todo.items()):
            raw = files.original(rel)
            tmp.write_bytes(raw)
            m = Mesh(str(tmp))
            rebuild(m, {k: axes(sorted({(c.lower(), n.lower()) for u in uses for c, n in u[k] if c and n}), rel)
                        for k in (0, 1)})
            out[rel] = raw, m.tobytes()
    return out


def game_runs():
    t = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
    return "m2ex.exe" in t


def main(argv):
    apply, undo = "--apply" in argv, "--remove" in argv
    if (apply or undo) and game_runs():
        raise SystemExit("close the game first")
    files = Files()
    if undo:
        left = files.remove()
        print(f"{len(files.state) - len(left)} files put back")
        for rel in left:
            print("  left alone, changed or deleted since:", rel)
        shutil.rmtree(KEEP, ignore_errors=True) if not left else write(STATE, json.dumps(left, indent=1).encode())
        return
    out = build(files)
    change = [rel for rel, (_, new) in out.items() if (DATA / rel).read_bytes() != new]
    if apply:
        for rel in change:
            files.put(rel, *out[rel])
    print(f"{len(out)} files, {len(change)} {'changed' if apply else 'would change'}" if change else "nothing to change")


if __name__ == "__main__":
    main(sys.argv[1:])
