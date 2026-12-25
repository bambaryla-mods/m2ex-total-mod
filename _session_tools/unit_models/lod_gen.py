"""Simpler meshes for soldiers and horses that only have one level of detail (3,364 of 4,096 models, 2026-12-17).
Without them every man is drawn in full out to 80-140 m, and a crowd at a gate costs 100 million triangles.

  python lod_gen.py --list                 what would be built
  python lod_gen.py --apply [model ...]    build <mesh>_far1 / _far2 next to each mesh and add them to the modeldb
  python lod_gen.py --remove [model ...]   put the old lines back and delete the meshes made here

NOT INSTALLED (2026-12-17): on 88 models in a 40 v 40 crowd it took the graphics card from 85% to 51% and looked the
same, but the frame rate stayed (the processor is the limit there). Worth it only where the graphics card is.

Only vertices that exist are used (each collapse moves a corner onto a neighbour), so UVs, weights and bones stay right."""
import collections, heapq, json, os, re, struct, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import m2mesh, modeldb
DATA = os.path.abspath(os.path.join(HERE, '..', '..', 'data'))
DB = os.path.join(DATA, 'unit_models', 'battle_models.modeldb')
DONE = os.path.join(HERE, 'lod_gen.json')           # model -> the LOD lines it had
NEAR, MID = 625, 2500                               # squared metres: full detail to 25 m, _far1 to 50 m, _far2 beyond
TARGET = {1: 2200, 2: 800}                          # triangles of what one man shows (one part of every kind)


def collapse(P, UV, B, W, tris, want):
    """tris (vertex ids) cut down to about `want`; returns the new list."""
    if len(tris) <= want:
        return tris
    _, pid = np.unique(np.round(P, 5), axis=0, return_inverse=True); pid = pid.ravel().tolist()
    used = sorted({v for t in tris for v in t})
    pos = {}; bone = {}
    for v in used:
        pos.setdefault(pid[v], P[v].astype(float)); bone.setdefault(pid[v], B[v])
    T = [list(t) for t in tris if len({pid[v] for v in t}) == 3]
    live = [True] * len(T); at = {}
    for i, t in enumerate(T):
        for v in t:
            at.setdefault(pid[v], set()).add(i)
    Q = {p: np.zeros((4, 4)) for p in pos}; edges = {}
    for i, t in enumerate(T):
        a, b, c = (pos[pid[v]] for v in t); n = np.cross(b - a, c - a); L = np.linalg.norm(n)
        if L > 1e-12:
            n /= L; q = np.append(n, -n @ a); K = np.outer(q, q) * L
            for v in t:
                Q[pid[v]] += K
        for k in range(3):
            e = tuple(sorted((pid[t[k]], pid[t[k - 1]]))); edges.setdefault(e, []).append((n, t))
    for (p, q), f in edges.items():                 # open rims keep their outline
        if len(f) == 1:
            d = pos[q] - pos[p]; n = np.cross(d, f[0][0]); L = np.linalg.norm(n)
            if L > 1e-12:
                n /= L; v = np.append(n, -n @ pos[p]); K = np.outer(v, v) * (d @ d) * 4
                Q[p] += K; Q[q] += K

    def cost(p, q):
        h = np.append(pos[q], 1.0); d = pos[q] - pos[p]
        c = h @ Q[p] @ h + 1e-7 * (d @ d)
        return c * (4.0 if bone[p] != bone[q] else 1.0)
    heap = []; stamp = {p: 0 for p in pos}

    def push(p):
        near = {pid[v] for i in at[p] for v in T[i]} - {p}
        best = min(((cost(p, q), q) for q in near), default=None)
        if best:
            heapq.heappush(heap, (best[0], stamp[p], p, 0))
    for p in pos:
        push(p)
    n = len(T); tried = {}
    while n > want and heap:
        c, s, p, k = heapq.heappop(heap)
        if p not in at or s != stamp[p]:
            continue
        near = sorted((cost(p, q), q) for q in {pid[v] for i in at[p] for v in T[i]} - {p})
        if k >= len(near):
            continue
        q = near[k][1]
        both = [i for i in at[p] if any(pid[v] == q for v in T[i])]
        swap = {}
        for i in both:
            vp = next(v for v in T[i] if pid[v] == p); swap[vp] = next(v for v in T[i] if pid[v] == q)
        ok = True
        qw = {v for i in at[q] for v in T[i] if pid[v] == q}
        rest = [i for i in at[p] if i not in both]
        for i in rest:
            vp = next(v for v in T[i] if pid[v] == p)
            if vp not in swap:                      # another copy of the corner (hard edge): the copy at q nearest on the sheet
                w = min(qw, key=lambda x: abs(UV[x] - UV[vp]).sum())
                if abs(UV[w] - UV[vp]).sum() > 0.015 or (UV[w][0] < 0.5) != (UV[vp][0] < 0.5):
                    ok = False; break
                swap[vp] = w
            o = [pos[pid[v]] for v in T[i]]; m = [pos[q] if pid[v] == p else pos[pid[v]] for v in T[i]]
            n0 = np.cross(o[1] - o[0], o[2] - o[0]); n1 = np.cross(m[1] - m[0], m[2] - m[0])
            if n0 @ n1 < 0.2 * np.linalg.norm(n0) * np.linalg.norm(n1) or len({pid[v] if pid[v] != p else q for v in T[i]}) < 3:
                ok = False; break
        if not ok:
            if k + 1 < len(near):
                heapq.heappush(heap, (near[k + 1][0], s, p, k + 1))
            continue
        for i in both:
            live[i] = False; n -= 1
            for v in T[i]:
                if pid[v] != p:
                    at[pid[v]].discard(i)
        for i in rest:
            T[i] = [swap[v] if pid[v] == p else v for v in T[i]]; at[q].add(i)
        Q[q] += Q[p]; del at[p]
        for r in {pid[v] for i in at[q] for v in T[i]} | {q}:
            stamp[r] += 1; push(r)
    out = [tuple(T[i]) for i in range(len(T)) if live[i]]
    return out or [tris[0]]


def shown(groups):
    """Triangles one man shows: the parts of one kind are variants, one of them is drawn."""
    kinds = {}
    for g in groups:
        if len(g.tris) > 1:
            kinds.setdefault(g.cat.lower(), []).append(len(g.tris))
    return sum(sum(v) / len(v) for v in kinds.values())


def compact(m):
    """Drop the vertices nothing uses any more."""
    used = sorted({v for g in m.groups for t in g.tris for v in t}); new = {v: i for i, v in enumerate(used)}
    if len(used) < 8 or len(used) == m.N:
        return
    S = m.strides; idx = np.array(used); rest = bytearray(m.rest); ends = []
    arrs = [np.frombuffer(m.array(i), 'u1').reshape(m.N, S[i])[idx].tobytes() for i in range(len(S))]
    starts = [o + 4 for o in m.arr_offs]; cut = [S[i] * (m.N - len(used)) for i in range(len(S))]
    for i in reversed(range(len(S))):
        rest[starts[i]:starts[i] + S[i] * m.N] = arrs[i]
    move = lambda k: k - sum(cut[i] for i in range(len(S)) if starts[i] <= k)
    for k in m.count_offs:
        struct.pack_into('<I', rest, move(k), len(used))
    m.arr_offs = [move(k) for k in m.arr_offs]; m.count_offs = [move(k) for k in m.count_offs]
    m.N = len(used); m.rest = bytes(rest)
    for g in m.groups:
        g.tris = [tuple(new[v] for v in t) for t in g.tris]


def far_name(mesh, level):
    return re.sub(r'\.mesh$', f'_far{level}.mesh', mesh, flags=re.I)


def build(mesh):
    """mesh (path under data) -> (mesh, triangles per level) or (mesh, reason it was left alone)"""
    src = os.path.join(DATA, mesh)
    if not os.path.isfile(src):
        return mesh, 'no loose file'
    try:
        m = m2mesh.Mesh(src)
        if m.tobytes() != open(src, 'rb').read():
            return mesh, 'does not survive a round trip'
        full = shown(m.groups); made = [round(full)]
        if full < 1500:
            return mesh, f'already light ({full:.0f})'
        P = m.positions(); UV = np.frombuffer(m.array(0), '<f4').reshape(-1, 2)
        bi = m.bone_idx(); B = [int(x) for x in bi[:, 2]]
        for level in (1, 2):
            share = min(1.0, TARGET[level] / full)
            if share < 1.0:
                for g in m.groups:
                    if len(g.tris) > 1:
                        g.tris = collapse(P, UV, B, None, g.tris, max(12, int(len(g.tris) * share * (1 if level == 1 else made[0] / made[1]))))
            made.append(max(1, round(shown(m.groups))))
            keep = [g.tris for g in m.groups]; rest, N, ao, co = m.rest, m.N, m.arr_offs, m.count_offs
            compact(m); m.save(os.path.join(DATA, far_name(mesh, level)))
            check = m2mesh.Mesh(os.path.join(DATA, far_name(mesh, level)))
            assert check.N == m.N and len(check.groups) == len(m.groups) and check.strides == m.strides
            m.rest, m.N, m.arr_offs, m.count_offs = rest, N, ao, co
            for g, t in zip(m.groups, keep):
                g.tris = t
        return mesh, made
    except Exception as e:
        for level in (1, 2):
            if os.path.exists(os.path.join(DATA, far_name(mesh, level))):
                os.remove(os.path.join(DATA, far_name(mesh, level)))
        return mesh, f'{type(e).__name__}: {e}'


def lines(lods, nl):
    return f'{len(lods)} ' + nl + ''.join(f'{len(p)} {p} {d} {nl}' for p, d in lods)


def write(t, changes):
    """changes: entry -> new LOD list; only those lines of the modeldb are replaced"""
    nl = '\r\n' if '\r\n' in t[:400] else '\n'
    for e, lods in sorted(changes, key=lambda c: -c[0]['span'][0]):
        a, b = e['span']; r = modeldb.Reader(t); r.p = a        # walk to the LOD list, layouts of the lines differ
        r.str(); r.tok(); r.ws(); i = r.p
        assert [(r.str(), r.int()) for _ in range(r.int())] == e['lods'], e['name']
        t = t[:i] + lines(lods, nl) + t[r.p:].lstrip(' \r\n')
    n, _, back = modeldb.parse(t)
    assert len(back) in (n, n - 1), (len(back), n)
    names = {e['name']: l for e, l in changes}
    assert all(e['lods'] == names[e['name']] for e in back if e['name'] in names)
    with open(DB + '.new', 'w', encoding='latin1', newline='') as f: f.write(t)
    os.replace(DB + '.new', DB)


def main(a):
    names = {x.lower() for x in a if not x.startswith('--')}
    t = open(DB, encoding='latin1', newline='').read(); _, _, entries = modeldb.parse(t)
    done = json.load(open(DONE)) if os.path.exists(DONE) else {}
    if '--remove' in a:
        ours = [n for n in done if not names or n in names]       # also models whose lines never got into the modeldb
        ch = [(e, [tuple(x) for x in done[e['name'].strip().lower()]]) for e in entries
              if e['name'].strip().lower() in ours and any('_far1.mesh' in p for p, _ in e['lods'])]
        if ch:
            write(t, ch)
        kept = {p.lower() for e in modeldb.parse(open(DB, encoding='latin1', newline='').read())[2] for p, _ in e['lods']}
        for n in ours:
            src = done.pop(n)[0][0]
            for level in (1, 2):
                f = far_name(src, level)
                if f.lower() not in kept and os.path.exists(os.path.join(DATA, f)):
                    os.remove(os.path.join(DATA, f))
        json.dump(done, open(DONE, 'w'), indent=0)
        print(len(ours), 'models back to one level of detail'); return
    todo = []; count = collections.Counter(e['name'].strip().lower() for e in entries)   # a name that is there twice is left alone
    for e in entries:
        n = e['name'].strip().lower(); files = {p.lower() for p, _ in e['lods']}
        if len(files) == 1 and e['lods'][-1][1] > MID and n not in done and count[n] == 1 and (not names or n in names):
            todo.append((e, e['lods'][0][0], e['lods'][-1][1]))
    meshes = sorted({m for _, m, _ in todo}); print(len(todo), 'models,', len(meshes), 'meshes')
    if '--apply' not in a:
        return
    res = {}
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 4) - 2)) as ex:
        for i, (m, r) in enumerate(ex.map(build, meshes, chunksize=2)):
            res[m] = r
            if len(meshes) < 60 or not isinstance(r, list) and 'light' not in r:
                print(' ', m, r)
            elif i % 200 == 0:
                print(i, flush=True)
    ch = [(e, [(m, NEAR), (far_name(m, 1), MID), (far_name(m, 2), last)]) for e, m, last in todo if isinstance(res[m], list)]
    for e, _ in ch:
        done[e['name'].strip().lower()] = e['lods']
    json.dump(done, open(DONE, 'w'), indent=0); write(t, ch)      # recorded first, so --remove finds the meshes whatever happens
    print(len(ch), 'models got two simpler levels;', sum(not isinstance(r, list) for r in res.values()), 'meshes left alone')


if __name__ == '__main__':
    main(sys.argv[1:])
