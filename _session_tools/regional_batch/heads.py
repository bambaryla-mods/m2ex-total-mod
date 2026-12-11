"""Regional batch look gate (user 2026-11-28): "swap the head for 1648 units we imported with the head of austrian medium
halberds - just the head, not the helmet". Donor = Tsardoms Landsknecht Halberdiers (austria texture). Adapted from
me_build/head_swap.py for a different layout: the donor's face sits on its ATTACHMENT sheet (u >= 0.5) while every 1648
face sits on the BODY sheet (u < 0.5), and the 1648 body diffuse differs per faction (one normal map per mesh).
Per target mesh: the 'Head' groups take the donor's head triangles (new vertices, moved to where the target's heads
sat); the face islands are pasted into free texels of the body sheet (the old head texels count as free) of EVERY
faction diffuse that mesh uses and of its normal map. New files get the suffix _hs; entries are re-pointed.
Helmets, hats, hair and everything else stay the target's."""
import os, re, sys, json, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")]
import modeldb as mdb
import texio
import guns_mesh
from build_gunmen import coverage, islands, paste_norm
from build_officer_flags_lib import save_tc

SS = os.path.abspath(os.path.join(ST, ".."))
SD = os.path.join(SS, "data")
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
DONOR = "rg_tsar_landsknecht_halberdiers_austria"
CATS = ("head",)
PAD = 3


def _p(rel):
    return os.path.join(SD, *rel.replace("\\", "/").split("/"))


def _hs(rel):
    base, ext = os.path.splitext(rel)
    return base + "_hs" + ext


def _orig(rel):
    """the source path of a file we suffixed (plan() always starts from the original 1648 files)"""
    if not rel:
        return rel
    base, ext = os.path.splitext(rel)
    return base[:-3] + ext if base.endswith("_hs") else rel


def _targets(E):
    from regional_batch.apply import load_manifest
    names = load_manifest(SS).get("models", {}).get("names", [])
    return sorted(n for n in names if n.startswith("rg_1648_") and n.lower() in E)


def _donor(E):
    de = E[DONOR.lower()]
    sm = guns_mesh.Mesh(_p(de["lods"][0][0]))
    att = de["att"][0]
    S = (texio.load(_p(att[1]))[0], texio.load(_p(att[2]))[0])
    sg = [g for g in sm.groups if g.cat.lower() in CATS and len(g.tris) > 1]
    return sm, S, sg


def _mesh_plan(tm, sm, S, sg, size):
    """Replace tm's head groups with the donor's; returns (placements for the sheets, first new vertex, ok)."""
    TP, SP = tm.positions(), sm.positions()
    TUV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
    SUV = np.frombuffer(sm.array(0), "<f4").reshape(-1, 2)
    tg = [g for g in tm.groups if g.cat.lower() in CATS and len(g.tris) > 1]
    assert tg and sg
    tv = sorted({i for g in tg for t in g.tris for i in t})
    sv = sorted({i for g in sg for t in g.tris for i in t})
    delta = (TP[tv].mean(0) - SP[sv].mean(0)).astype("<f4")
    # user 2026-11-28 ("could use dropping down a bit"): the donor head is taller, so centring it pushed the crown into
    # the hat brim; line the crowns up instead (y is up)
    delta[1] = TP[tv, 1].max() - SP[sv, 1].max()
    saved = {id(g): g.tris for g in tg}
    for g in tg:
        g.tris = []
    TW, TH = size
    free = coverage(tm, TUV, 0, TW, TH)            # body half, without the target's heads
    for g in tg:
        g.tris = saved[id(g)]
    SW, SH = S[0].size
    moved = [t for g in sg for t in g.tris]
    need = sorted({i for t in moved for i in t})
    rects = []
    for tr in moved:
        uv = SUV[list(tr)]
        assert (uv[:, 0] >= 0.5).all(), "donor head expected on the attachment sheet"
        x, y = (2 * uv[:, 0] - 1) * SW, uv[:, 1] * SH
        rects.append([x.min(), y.min(), x.max(), y.max(), set(tr)])
    place, pastes = {}, []
    for r in sorted(islands(rects), key=lambda r: -(r[2] - r[0]) * (r[3] - r[1])):
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        w, h = sx1 - sx0, sy1 - sy0
        spot = next(((x, y) for y in range(0, TH - h, 4) for x in range(0, TW - w, 4) if free[y:y + h, x:x + w].all()),
                    None)
        if spot is None:
            return None, None, False
        dx, dy = spot
        free[dy:dy + h, dx:dx + w] = False
        pastes.append(((sx0, sy0, sx1, sy1), (dx, dy)))
        for v in r[4]:
            place[v] = (sx0, sy0, dx, dy)
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        parts = sm.vertex_bytes(v)
        u, vv = np.frombuffer(parts[0], "<f4")
        sx0, sy0, dx, dy = place[v]
        px, py = (2 * u - 1) * SW, vv * SH
        parts[0] = np.array([(dx + px - sx0) / TW / 2.0, (dy + py - sy0) / TH], "<f4").tobytes()
        parts[2] = (np.frombuffer(parts[2], "<f4") + delta).astype("<f4").tobytes()
        for i in range(tm.narr):
            arrays[i] += parts[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    for k, g in enumerate(tg):
        g.tris = [tuple(remap[i] for i in t) for t in sg[k % len(sg)].tris]
    return pastes, first, True


def plan():
    db = open(DB, encoding="latin-1", newline="").read()
    E = {e["name"].lower(): e for e in mdb.parse(db)[2]}
    sm, S, sg = _donor(E)
    targets, skipped = [], []
    meshes, textures, new_entries = {}, {}, {}
    for name in _targets(E):
        e = E[name.lower()]
        m0 = guns_mesh.Mesh(_p(_orig(e["lods"][0][0])))
        if not any(g.cat.lower() in CATS and len(g.tris) > 1 for g in m0.groups):
            skipped.append(name); continue                       # a horse (regional_batch.mounts): no head
        targets.append(name)
        e = dict(e, lods=[(_orig(p), d) for p, d in e["lods"]], tex=[(f, _orig(a), _orig(b), c) for f, a, b, c in e["tex"]])
        mesh_rel = e["lods"][0][0]
        if mesh_rel not in meshes:
            diff0 = texio.load(_p(e["tex"][0][1]))[0]
            tm = guns_mesh.Mesh(_p(mesh_rel))
            pastes, first, ok = _mesh_plan(tm, sm, S, sg, diff0.size)
            meshes[mesh_rel] = {"mesh": tm, "pastes": pastes, "first_new_vertex": first, "placed_in_free": ok}
        mp = meshes[mesh_rel]
        if not mp["placed_in_free"]:
            continue
        rows = []
        for fac, diff, norm, spr in e["tex"]:
            for rel, sheet in ((diff, 0), (norm, 1)):
                if rel and _hs(rel) not in textures:
                    img, hdr = texio.load(_p(rel))
                    for sbox, dpos in mp["pastes"]:
                        if sheet == 0:
                            img.paste(S[0].crop(sbox), dpos)
                        else:
                            paste_norm(S[1], sbox, S[0].size, img, dpos, img.size, 1.0)
                    textures[_hs(rel)] = (img, hdr)
            rows.append((fac, _hs(diff), _hs(norm) if norm else norm, spr))
        ne = dict(e)
        ne["lods"] = [(_hs(mesh_rel), d) for _, d in e["lods"][:1]] + list(e["lods"][1:])
        ne["tex"] = rows
        new_entries[name] = ne
    return {"entries": targets, "skipped": skipped, "meshes": meshes, "textures": textures, "new_entries": new_entries,
            "donor_head_verts": len({i for g in sg for t in g.tris for i in t}),
            "donor_group_verts": [len({i for t in g.tris for i in t}) for g in sg]}


def _splice(db, e):
    s0, s1 = e["span"]
    txt = mdb.emit(e)
    if not db[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
        txt = txt[:-3]
    return db[:s0] + txt + db[s1:]


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(SS)
    if M.get("heads"):
        return "already applied (remove first)"
    P = plan()
    bad = [m for m, mp in P["meshes"].items() if not mp["placed_in_free"]]
    msg = f"{len(P['new_entries'])} entries, {len(P['meshes'])} meshes, {len(P['textures'])} textures; no room: {bad}"
    if dry:
        return msg
    files = []
    for mesh_rel, mp in P["meshes"].items():
        if mp["placed_in_free"]:
            p = _p(_hs(mesh_rel)); os.makedirs(os.path.dirname(p), exist_ok=True)
            mp["mesh"].save(p)
            assert guns_mesh.Mesh(p).tobytes() == open(p, "rb").read()
            files.append(_hs(mesh_rel))
    for rel, (img, hdr) in P["textures"].items():
        save_tc(_p(rel), img, hdr)
        files.append(rel)
    db = open(DB, encoding="latin-1", newline="").read()
    E = {e["name"]: e for e in mdb.parse(db)[2]}
    originals = {n: db[E[n]["span"][0]:E[n]["span"][1]] for n in P["new_entries"]}
    for n in sorted(P["new_entries"], key=lambda n: -E[n]["span"][0]):
        ne = dict(P["new_entries"][n]); ne["span"] = E[n]["span"]
        db = _splice(db, ne)
    c, _, E2 = mdb.parse(db)
    assert len(E2) + 1 == c
    open(DB, "w", encoding="latin-1", newline="").write(db)
    M["heads"] = {"originals": originals, "files": files}
    save_manifest(SS, M)
    return msg + "; written"


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(SS)
    mh = M.get("heads")
    if not mh:
        return "nothing to remove"
    db = open(DB, encoding="latin-1", newline="").read()
    E = {e["name"]: e for e in mdb.parse(db)[2]}
    for n in sorted(mh["originals"], key=lambda n: -E[n]["span"][0] if n in E else 0):
        if n in E:
            s0, s1 = E[n]["span"]
            db = db[:s0] + mh["originals"][n] + db[s1:]
    open(DB, "w", encoding="latin-1", newline="").write(db)
    for rel in mh["files"]:
        if os.path.exists(_p(rel)):
            os.remove(_p(rel))
    M.pop("heads")
    save_manifest(SS, M)
    return f"restored {len(mh['originals'])} entries"
