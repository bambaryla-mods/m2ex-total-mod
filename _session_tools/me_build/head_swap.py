"""Head swap (user 2026-11-25: 'can we swap the ringlo head for head from another model?'). The target model's groups of
the given categories (head, eyes) take the donor's geometry, shifted to where the target's own heads sat; the donor's
face art (diffuse + normal islands) is packed 1:1 into free texels of a COPY of the target's sheets (the old face
texels count as free once the old heads are gone). Helmets, hair and everything else stay the target's.
Each swapped entry gets a new mesh + sheet files next to its own (suffix _hs) and its modeldb entry is rewritten
(lod mesh, every faction's att row); the original entry text is kept in head_swap.json for --revert.
Same base head required (both DaC GAW men here: identical topology). Texture rule: u < 0.5 body, u >= 0.5 attachment.
usage: python head_swap.py [--dry] [--revert]      backup: data/_backup_me_headswap_2026-11-25/"""
import os, sys, json, shutil
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "unit_models")]
import modeldb as mdb
import texio
import guns_mesh
from build_gunmen import coverage, islands, paste_norm
from build_officer_flags_lib import save_tc

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
BACKUP = os.path.join(SD, "_backup_me_headswap_2026-11-25")
MANIFEST = os.path.join(HERE, "head_swap.json")
SWAPS = [  # (target entry, donor entry, categories)
    ("me_ringlovale_pike", "me_gondor_archers", ("head", "eyes", "helmet", "hair")),   # the whole head (user)
    ("gun_amroth_rifle", "me_gondor_archers", ("head", "eyes", "helmet", "hair")),
]
PAD = 3


def _p(rel):
    return os.path.join(SD, *rel.split("/"))


def _rel(path):
    return os.path.relpath(path, SD).replace(os.sep, "/")


def _suffix(rel, tag="_hs"):
    base, ext = os.path.splitext(rel)
    return base + tag + ext


def swap(E, target, donor, cats):
    """-> (new entry dict, files {rel: (kind, payload)})"""
    te, de = E[target.lower()], E[donor.lower()]
    tm, sm = guns_mesh.Mesh(_p(te["lods"][0][0])), guns_mesh.Mesh(_p(de["lods"][0][0]))
    assert tm.narr == sm.narr == 7, (target, tm.narr, sm.narr)
    TP, SP = tm.positions(), sm.positions()
    TUV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
    SUV = np.frombuffer(sm.array(0), "<f4").reshape(-1, 2)
    tgroups = {c: [g for g in tm.groups if g.cat.lower() == c and len(g.tris) > 1] for c in cats}
    sgroups = {c: [g for g in sm.groups if g.cat.lower() == c and len(g.tris) > 1] for c in cats}
    for c in cats:
        assert tgroups[c] and sgroups[c], (target, donor, c)
    tv = sorted({i for g in tgroups[cats[0]] for t in g.tris for i in t})
    sv = sorted({i for g in sgroups[cats[0]] for t in g.tris for i in t})
    delta = (TP[tv].mean(0) - SP[sv].mean(0)).astype("<f4")

    # the target's sheets (att row of its first faction; every faction row shares them for these entries)
    att = te["att"][0]
    T = {}
    for half, (dp, npth) in ((1, (att[1], att[2])),):
        dimg, hdr = texio.load(_p(dp))
        nimg, nhdr = texio.load(_p(npth))
        T[half] = dict(diff=dimg, norm=nimg, hdr=hdr, nhdr=nhdr, src=(dp, npth))
    # free texels: coverage of the target WITHOUT the groups being replaced
    saved = {id(g): g.tris for c in cats for g in tgroups[c]}
    for c in cats:
        for g in tgroups[c]:
            g.tris = []
    T[1]["free"] = coverage(tm, TUV, 1, *T[1]["diff"].size)
    for c in cats:
        for g in tgroups[c]:
            g.tris = saved[id(g)]
    # donor sheets
    datt = de["att"][0]
    S = {1: (texio.load(_p(datt[1]))[0], texio.load(_p(datt[2]))[0])}

    moved = [t for c in cats for g in sgroups[c] for t in g.tris]
    need = sorted({i for t in moved for i in t})
    rects = []
    for tr in moved:
        uv = SUV[list(tr)]
        assert (uv[:, 0] >= 0.5).all(), (donor, "head triangle on the body sheet")
        W, H = S[1][0].size
        x = (2 * uv[:, 0] - 1) * W
        y = uv[:, 1] * H
        rects.append([x.min(), y.min(), x.max(), y.max(), set(tr)])
    place = {}
    tt = T[1]
    TW, TH = tt["diff"].size
    for r in sorted(islands(rects), key=lambda r: -(r[2] - r[0]) * (r[3] - r[1])):
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        w, h = sx1 - sx0, sy1 - sy0
        spot = None
        for y in range(0, TH - h, 4):
            for x in range(0, TW - w, 4):
                if tt["free"][y:y + h, x:x + w].all():
                    spot = (x, y)
                    break
            if spot:
                break
        assert spot, (target, "no room for a face island", w, h)
        dx, dy = spot
        tt["free"][dy:dy + h, dx:dx + w] = False
        tt["diff"].paste(S[1][0].crop((sx0, sy0, sx1, sy1)), (dx, dy))
        paste_norm(S[1][1], (sx0, sy0, sx1, sy1), S[1][0].size, tt["norm"], (dx, dy), tt["diff"].size, 1.0)
        for v in r[4]:
            place[v] = (sx0, sy0, dx, dy)
    SW, SH = S[1][0].size
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        parts = sm.vertex_bytes(v)
        u, vv = np.frombuffer(parts[0], "<f4")
        sx0, sy0, dx, dy = place[v]
        px, py = (2 * u - 1) * SW, vv * SH
        parts[0] = np.array([0.5 + (dx + px - sx0) / TW / 2.0, (dy + py - sy0) / TH], "<f4").tobytes()
        parts[2] = (np.frombuffer(parts[2], "<f4") + delta).astype("<f4").tobytes()
        for i in range(tm.narr):
            arrays[i] += parts[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    for c in cats:
        for k, g in enumerate(tgroups[c]):
            src = sgroups[c][k % len(sgroups[c])]
            g.tris = [tuple(remap[i] for i in t) for t in src.tris]

    mesh_rel = _suffix(te["lods"][0][0])
    diff_rel, norm_rel = _suffix(att[1]), _suffix(att[2])
    files = {mesh_rel: ("mesh", tm), diff_rel: ("tex", (tt["diff"], tt["hdr"])), norm_rel: ("tex", (tt["norm"], tt["nhdr"]))}
    new = dict(te)
    new["lods"] = [(mesh_rel, d) for _, d in te["lods"][:1]] + list(te["lods"][1:])
    new["att"] = [(r[0], diff_rel, norm_rel, r[3]) for r in te["att"]]
    print(f"{target}: {len(need)} donor verts from {donor}, delta {np.round(delta, 3)}, -> {mesh_rel}")
    return new, files


def _splice(db, e):
    s0, s1 = e["span"]
    txt = mdb.emit(e)
    if not db[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
        txt = txt[:-3]
    return db[:s0] + txt + db[s1:]


def apply(dry):
    if os.path.exists(MANIFEST):
        raise SystemExit("already applied; --revert first")
    db = open(DB, encoding="latin-1", newline="").read()
    E = {e["name"].lower(): e for e in mdb.parse(db)[2]}
    made, originals = {}, {}
    news = []
    for target, donor, cats in SWAPS:
        new, files = swap(E, target, donor, cats)
        news.append(new)
        made.update(files)
        s0, s1 = E[target.lower()]["span"]
        originals[target] = db[s0:s1]
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    bk = os.path.join(BACKUP, "battle_models.modeldb")
    if not os.path.exists(bk):
        shutil.copy2(DB, bk)
    for rel, (kind, payload) in made.items():
        p = _p(rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if kind == "mesh":
            payload.save(p)
            assert guns_mesh.Mesh(p).tobytes() == open(p, "rb").read()
        else:
            save_tc(p, payload[0], payload[1])
    for new in sorted(news, key=lambda e: -e["span"][0]):     # back to front: spans stay valid
        db = _splice(db, new)
    c, _, E2 = mdb.parse(db)
    assert len(E2) + 1 == c
    open(DB, "w", encoding="latin-1", newline="").write(db)
    json.dump({"originals": originals, "files": sorted(made)}, open(MANIFEST, "w"), indent=1)


def revert():
    M = json.load(open(MANIFEST))
    db = open(DB, encoding="latin-1", newline="").read()
    E = {e["name"]: e for e in mdb.parse(db)[2]}
    for name, text in sorted(M["originals"].items(), key=lambda kv: -E[kv[0]]["span"][0]):
        s0, s1 = E[name]["span"]
        db = db[:s0] + text + db[s1:]
    open(DB, "w", encoding="latin-1", newline="").write(db)
    for rel in M["files"]:
        if os.path.exists(_p(rel)):
            os.remove(_p(rel))
    os.remove(MANIFEST)
    print("reverted")


if __name__ == "__main__":
    revert() if "--revert" in sys.argv else apply("--dry" in sys.argv)
