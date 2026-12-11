"""Generic group graft between two models on the same rig (the OiM2 1550 family shares one human rig and scale, so donor
vertices go in unshifted unless `delta` is given):
  every target group of category `tcat` gets the triangles of the donor's `dcat` group (variant k % n) as new vertices,
  and is renamed to `new_cat` when given. Donor texels are read by the UV rule (u < 0.5 body @2u, u >= 0.5 attachment
  @2u-1) and packed 1:1 into texels no kept target triangle samples: a copy of the target attachment sheet first, then a
  copy of its body sheet. Original target UVs are never touched.
graft(target, donor, swaps, out, mount) -> modeldb entry (files written under DEST/graft/)."""
from dec03.common import *
import numpy as np
from modeldb import parse
import guns_mesh, texio
from PIL import Image
from build_gunmen import coverage, islands, paste_norm
from build_officer_flags_lib import save_tc

PAD = 3
SCALES = (1.0, 0.75, 0.6, 0.5, 0.4)
OUT = DEST + "/graft"


def _p(rel):
    return os.path.join(SD, *rel.replace("\\", "/").split("/"))


GAME = os.path.abspath(os.path.join(SS, "..", ".."))
CACHE = os.path.join(BK, "pack_cache")


def _tex(rel):
    """texio.load of a texture SS6.3 has loose, else the base game's copy read out of packs/*.pack (cached)"""
    p = _p(rel)
    if not os.path.exists(p):
        p = os.path.join(CACHE, rel.replace("\\", "/").replace("/", "__"))
        if not os.path.exists(p):
            sys.path.insert(0, os.path.join(GAME, "mods", "Medieval2-GUI-Toolkit"))
            from unittransfer import gamepack
            from pathlib import Path
            data = gamepack.read_bytes(rel.replace("\\", "/"), Path(GAME))
            assert data, f"{rel}: not loose and not in the game packs"
            os.makedirs(CACHE, exist_ok=True)
            open(p, "wb").write(data)
    return texio.load(p)


def graft(target, donor, swaps, out, mount=None, delta=(0.0, 0.0, 0.0), E=None, write=True):
    E = E or {e["name"]: e for e in parse(rd(MODDB))[2]}
    te, de = E[target], E[donor]
    tm = guns_mesh.Mesh(_p(te["lods"][0][0]))
    sm = guns_mesh.Mesh(_p(de["lods"][0][0]))
    # donor sheets: [body, att] x [diff, norm]
    DS = [(_tex((de["tex"][0][1]))[0], _tex((de["tex"][0][2]))[0])]
    DS.append((_tex((de["att"][0][1]))[0], _tex((de["att"][0][2]))[0]) if de["att"] else None)
    plan = []                                   # (target group, donor tris)
    for tcat, dcat, new_cat in swaps:
        tg = [g for g in tm.groups if g.cat == tcat and len(g.tris) > 1]
        dg = [g for g in sm.groups if g.cat == dcat and len(g.tris) > 1]
        assert tg and dg, (target, tcat, len(tg), donor, dcat, len(dg))
        for k, g in enumerate(tg):
            plan.append((g, list(dg[k % len(dg)].tris), new_cat))
    # free texels once the replaced triangles are gone
    for g, _, _ in plan:
        g.tris = []
    TUV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
    sheets = []                                 # target [att, body]: (diff, hdr, norm, nhdr, free, half)
    if te["att"]:
        ad, ah = _tex((te["att"][0][1])); an, nh = _tex((te["att"][0][2]))
        sheets.append([ad, ah, an, nh, coverage(tm, TUV, 1, *ad.size), 1])
    bd, bh = _tex((te["tex"][0][1])); bn, bnh = _tex((te["tex"][0][2]))
    sheets.append([bd, bh, bn, bnh, coverage(tm, TUV, 0, *bd.size), 0])
    SUV = np.frombuffer(sm.array(0), "<f4").reshape(-1, 2)
    rects = {0: [], 1: []}
    for _, tris, _ in plan:
        for tr in tris:
            uv = SUV[list(tr)]
            half = 1 if (uv[:, 0] >= 0.5).all() else 0
            assert half == 1 or (uv[:, 0] < 0.5).all(), "donor triangle straddles u = 0.5"
            W, H = DS[half][0].size
            x = (2 * uv[:, 0] - half) * W
            rects[half].append([x.min(), (uv[:, 1] * H).min(), x.max(), (uv[:, 1] * H).max(), set(tr)])
    place, pastes = {}, []
    for half in (1, 0):
        SW, SH = DS[half][0].size if DS[half] else (0, 0)
        for r in sorted(islands(rects[half]), key=lambda r: -(r[2] - r[0]) * (r[3] - r[1])):
            sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
            sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
            spot = None
            for s in SCALES:                    # 1:1 first, then smaller (like build_gunmen's packing)
                w, h = max(1, round((sx1 - sx0) * s)), max(1, round((sy1 - sy0) * s))
                for si, S in enumerate(sheets):
                    TW, TH = S[0].size
                    xy = next(((x, y) for y in range(0, TH - h, 4) for x in range(0, TW - w, 4)
                               if S[4][y:y + h, x:x + w].all()), None)
                    if xy:
                        spot = (si, xy[0], xy[1], s); break
                if spot:
                    break
            assert spot, f"{out}: no room for a {sx1 - sx0}x{sy1 - sy0} island even at {SCALES[-1]}"
            si, dx, dy, s = spot
            sheets[si][4][dy:dy + h, dx:dx + w] = False
            pastes.append((half, (sx0, sy0, sx1, sy1), si, (dx, dy), s))
            for v in r[4]:
                place[v] = (half, sx0, sy0, si, dx, dy, s)
    need = sorted({i for _, tris, _ in plan for t in tris for i in t})
    d = np.array(delta, "<f4")
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        vb = sm.vertex_bytes(v)
        u, vv = np.frombuffer(vb[0], "<f4")
        half, sx0, sy0, si, dx, dy, s = place[v]
        SW, SH = DS[half][0].size
        px, py = (2 * u - half) * SW, vv * SH
        TW, TH = sheets[si][0].size
        tu = (dx + (px - sx0) * s) / TW / 2.0 + (0.5 if sheets[si][5] == 1 else 0.0)
        vb[0] = np.array([tu, (dy + (py - sy0) * s) / TH], "<f4").tobytes()
        if d.any():
            vb[2] = (np.frombuffer(vb[2], "<f4") + d).astype("<f4").tobytes()
        for i in range(tm.narr):
            arrays[i] += vb[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    for g, tris, new_cat in plan:
        g.tris = [tuple(remap[i] for i in t) for t in tris]
        if new_cat:
            g.cat = new_cat
    for half, sbox, si, dpos, s in pastes:
        piece = DS[half][0].crop(sbox)
        if s != 1.0:
            piece = piece.resize((max(1, round(piece.size[0] * s)), max(1, round(piece.size[1] * s))), Image.LANCZOS)
        sheets[si][0].paste(piece, dpos)
        paste_norm(DS[half][1], sbox, DS[half][0].size, sheets[si][2], dpos, sheets[si][0].size, s)
    used = {p[2] for p in pastes}
    mesh_rel = f"{OUT}/{out}_lod0.mesh"
    ne = dict(te, name=out, lods=[(mesh_rel, te["lods"][0][1])])
    if mount:
        ne["mounts"] = [dict(m) for m in mount]
    for si in used:
        S = sheets[si]
        kind = "att" if S[5] == 1 else "body"
        drel, nrel = f"{OUT}/{out}_{kind}.texture", f"{OUT}/{out}_{kind}_norm.texture"
        if write:
            os.makedirs(_p(OUT), exist_ok=True)
            save_tc(_p(drel), S[0], S[1]); save_tc(_p(nrel), S[2], S[3])
        if kind == "att":
            ne["att"] = [(f, drel, nrel, x) for f, _, _, x in te["att"]]
        else:
            ne["tex"] = [(f, drel, nrel, s) for f, _, _, s in te["tex"]]
    if write:
        os.makedirs(_p(OUT), exist_ok=True)
        tm.save(_p(mesh_rel))
        assert guns_mesh.Mesh(_p(mesh_rel)).tobytes() == open(_p(mesh_rel), "rb").read()
    return ne


def preview(entry, png, which="primary"):
    import subprocess
    def path(rel):
        _tex(rel)
        return _p(rel) if os.path.exists(_p(rel)) else os.path.join(CACHE, rel.replace("\\", "/").replace("/", "__"))
    att = entry["att"][0][1] if entry["att"] else entry["tex"][0][1]
    subprocess.run([sys.executable, os.path.join(ST, "unit_models", "texpreview.py"), _p(entry["lods"][0][0]),
                    path(entry["tex"][0][1]), path(att), png, which], check=True)
