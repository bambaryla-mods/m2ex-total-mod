"""Task 2b: Polish Bandolet Infantry looks (note: "draby_arquebus - arquebusiers_fr1550 - arquebusiers_ar1550 (switch
latter twos heads to be like draby head (just head, not helmet))").
The two targets keep their head groups; in every head variant the biggest position-connected piece (the face/head) is
replaced by draby's head (variant k % 2), lined up on the neck. The donor head texels (draby ATTACHMENT sheet) are pasted into
free texels of a per-target copy of the target's ATTACHMENT sheet (its heads live there), rule u = 0.5 + x/2W.
Helmets, hats, beards: the target's. New entries d3_<target>_hs. usage: python -m dec03.heads [--apply] [--preview DIR]"""
import sys
from dec03.common import *
import numpy as np
from modeldb import parse
import guns_mesh, texio
from build_gunmen import coverage, islands, paste_norm
from build_officer_flags_lib import save_tc

DONOR = P + "draby_arquebus"
DONOR_CAT = "\xe3\xee\xeb\xee\xe2\xe0"          # cp1251 "golova" (head) read as latin-1
# the head's own parts: eyes ("glaz") fill its sockets, moustache ("usy"); each joins the head variant it is drawn with
DONOR_PARTS = ["\xe3\xeb\xe0\xe7", "\xf3\xf1\xfb"]
TARGETS = {P + "arquebusiers_fr1550": "heads", P + "arquebusiers_ar1550": "head"}
PAD = 3
OUT = DEST + "/heads"


def _p(rel):
    return os.path.join(SD, *rel.replace("\\", "/").split("/"))


def pieces(m, g):
    """group g split into pieces joined by shared POSITIONS (UV seams split vertices), biggest first"""
    Pp = m.positions()
    key, par = {}, {}
    def f(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    ids = [tuple(key.setdefault(tuple(np.round(Pp[i], 4)), len(key)) for i in t) for t in g.tris]
    for a, b, c in ids:
        par[f(b)] = f(a); par[f(c)] = f(a)
    comp = {}
    for t, k in zip(g.tris, ids):
        comp.setdefault(f(k[0]), []).append(t)
    return sorted(comp.values(), key=len, reverse=True)


def build(target, cat, E):
    de, te = E[DONOR], E[target]
    sm = guns_mesh.Mesh(_p(de["lods"][0][0]))
    sg = [g for g in sm.groups if g.cat == DONOR_CAT and len(g.tris) > 1]
    SB = (texio.load(_p(de["att"][0][1]))[0], texio.load(_p(de["att"][0][2]))[0])   # draby's head is on its ATTACHMENT sheet
    tm = guns_mesh.Mesh(_p(te["lods"][0][0]))
    tg = [g for g in tm.groups if g.cat == cat and len(g.tris) > 1]
    assert tg and sg
    parts = [[g for g in sm.groups if g.cat == c and len(g.tris) > 1] for c in DONOR_PARTS]
    donor_tris = [list(g.tris) + [t for pg in parts if pg for t in pg[k % len(pg)].tris] for k, g in enumerate(sg)]
    TP, SP = tm.positions(), sm.positions()
    split = [pieces(tm, g) for g in tg]
    fv = sorted({i for t in split[0][0] for i in t})
    sv = sorted({i for g in sg for t in g.tris for i in t})
    delta = (TP[fv].mean(0) - SP[sv].mean(0)).astype("<f4")
    delta[1] = TP[fv, 1].min() - SP[sv, 1].min()           # line the necks up (y is up)
    top = SP[sv, 1].max() + delta[1]
    # the face = the biggest piece + small pieces wholly below the new head's crown (beard, moustache, eyes)
    faces = [pc[0] + [t for q in pc[1:] if len(q) < 200 and TP[[i for t in q for i in t], 1].max() < top for t in q]
             for pc in split]
    keep = []
    for g, fc in zip(tg, faces):
        fs = set(fc)
        keep.append([t for t in g.tris if t not in fs])
    saved = [g.tris for g in tg]
    for g, k in zip(tg, keep):
        g.tris = k
    att_d, att_hdr = texio.load(_p(te["att"][0][1]))
    att_n, att_nhdr = texio.load(_p(te["att"][0][2]))
    AW, AH = att_d.size
    TUV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
    free = coverage(tm, TUV, 1, AW, AH)          # True = texel no kept triangle samples
    for g, s in zip(tg, saved):
        g.tris = s
    SUV = np.frombuffer(sm.array(0), "<f4").reshape(-1, 2)
    SW, SH = SB[0].size
    rects = []
    for dt in donor_tris:
        for tr in dt:
            uv = SUV[list(tr)]
            assert (uv[:, 0] >= 0.5).all(), "donor head expected on the attachment sheet"
            x, y = (2 * uv[:, 0] - 1) * SW, uv[:, 1] * SH
            rects.append([x.min(), y.min(), x.max(), y.max(), set(tr)])
    place, pastes = {}, []
    for r in sorted(islands(rects), key=lambda r: -(r[2] - r[0]) * (r[3] - r[1])):
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        w, h = sx1 - sx0, sy1 - sy0
        spot = next(((x, y) for y in range(0, AH - h, 4) for x in range(0, AW - w, 4) if free[y:y + h, x:x + w].all()), None)
        assert spot, f"{target}: no room for a {w}x{h} head island"
        dx, dy = spot
        free[dy:dy + h, dx:dx + w] = False
        pastes.append(((sx0, sy0, sx1, sy1), (dx, dy)))
        for v in r[4]:
            place[v] = (sx0, sy0, dx, dy)
    need = sorted({i for dt in donor_tris for t in dt for i in t})
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        vb = sm.vertex_bytes(v)
        u, vv = np.frombuffer(vb[0], "<f4")
        sx0, sy0, dx, dy = place[v]
        px, py = (2 * u - 1) * SW, vv * SH
        vb[0] = np.array([0.5 + (dx + px - sx0) / AW / 2.0, (dy + py - sy0) / AH], "<f4").tobytes()
        vb[2] = (np.frombuffer(vb[2], "<f4") + delta).astype("<f4").tobytes()
        for i in range(tm.narr):
            arrays[i] += vb[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    for k, (g, kp) in enumerate(zip(tg, keep)):
        g.tris = kp + [tuple(remap[i] for i in t) for t in donor_tris[k % len(donor_tris)]]
    for sbox, dpos in pastes:
        att_d.paste(SB[0].crop(sbox), dpos)
        paste_norm(SB[1], sbox, SB[0].size, att_n, dpos, att_d.size, 1.0)
    return tm, (att_d, att_hdr), (att_n, att_nhdr), te


def run(apply, preview=None):
    t = rd(MODDB)
    E = {e["name"]: e for e in parse(t)[2]}
    entries = []
    for target, cat in TARGETS.items():
        new = target + "_hs"
        if new in E:
            print(new, "exists"); continue
        tm, (ad, ah), (an, nh), te = build(target, cat, E)
        mesh_rel, ad_rel, an_rel = f"{OUT}/{new}_lod0.mesh", f"{OUT}/{new}_att.texture", f"{OUT}/{new}_att_norm.texture"
        if apply or preview:
            os.makedirs(_p(OUT), exist_ok=True)
            tm.save(_p(mesh_rel)); assert guns_mesh.Mesh(_p(mesh_rel)).tobytes() == open(_p(mesh_rel), "rb").read()
            save_tc(_p(ad_rel), ad, ah); save_tc(_p(an_rel), an, nh)
        if preview:
            import subprocess
            subprocess.run([sys.executable, os.path.join(ST, "unit_models", "texpreview.py"), _p(mesh_rel), _p(te["tex"][0][1]),
                            _p(ad_rel), os.path.join(preview, new + ".png"), "primary"], check=True)
        ne = dict(te, name=new, lods=[(mesh_rel, te["lods"][0][1])],
                  att=[(f, ad_rel, an_rel, x) for f, _, _, x in te["att"]])
        entries.append(ne)
        print(new, "built")
    if apply and entries:
        import medm_import as mi
        print("modeldb ->", mi.install(entries, {}, BK, False))


if __name__ == "__main__":
    pv = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    run("--apply" in sys.argv, pv)
