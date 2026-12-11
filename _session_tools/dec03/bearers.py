"""Task 4: banner holders on named bodies (user note officer_changes.md; plan ruling 10).
The unit_banners.py hussar technique (2026-11-18, battle-tested) on any human-rig body:
  1. the body's own attachment UVs -> top-left quadrant of a 2048 attachment sheet;
  2. the left forearm + hand (bones 15/16, which the flag skeletons use for the CLOTH) is bent at the elbow so the hand
     lands on the knight bearer's grip on the pole, then rebound to 14 (the pole's bone);
  3. the knight bearer's pole05 (pole + cloth; the flag_knightfit_<flag> positions when the flag has a fitted cloth) is
     appended to an always-drawn category -> top-right quadrant = that flag's knight sheet;
  4. the knight's sword in every primaryactive group, shields and secondaries hidden (the left arm holds the pole);
  5. body sheet upscaled to 2048; mounts = the knight bearer's flag skeletons (foot + horse).
Small flags ('s'): the same full animated cloth with the flag painted at 0.65 into the hoist-top corner, rest transparent
(unit_banners.small_sheet). Entries bearer_<tag>_<flag> / bearer_<tag>_s_<flag>; files under DEST/bearers/<tag>/."""
from dec03.common import *
import struct
import numpy as np
from PIL import Image
from modeldb import parse
from m2mesh import Mesh
from build_officer_flags_lib import save_tc, rs
from dec03.graft import _tex

HAND = 14
KNIGHT_CLOTH = (202, 324, 401, 455)           # cloth rect on the captain's 512 attachment sheet
SMALL, RING = 0.65, 8
OUT = DEST + "/bearers"
BODIES = {"don": P + "don_captain", "gru": P + "grusia_cap", "tat": P + "tat_cap", "enk": "English_Knights_ug1",
          "rc": P + "roman_captain"}
WEAPON = re.compile(r"(primary|secondary)active|shield", re.I)


def _p(rel):
    return os.path.join(SD, *rel.replace("\\", "/").split("/"))


def _rgba(rel, size=None, normal=False):
    try:
        im = _tex(rel)[0].convert("RGBA")
    except AssertionError:
        if not normal:
            raise
        im = Image.new("RGBA", (1024, 1024), (128, 128, 255, 0))
    return rs(im, size) if size else im


def _hdr(rel):
    return _tex(rel)[1]


def flag_source(E, fk):
    """(att sheet rel, pole05 positions mesh rel) of a flag's knight bearer: the fitted cloth when there is one"""
    fit = E.get(f"flag_knightfit_{fk}")
    e = fit or E.get(f"flag_knight_{fk}")
    assert e, f"no knight flag for {fk}"
    return e["att"][0][1], e["lods"][0][0]


def small_of(sheet):
    """unit_banners.small_sheet for the knight cloth: the flag shrunk into its hoist-top corner, the rest transparent"""
    a = np.asarray(sheet.convert("RGBA")).copy()
    k = a.shape[0] / 512
    x0, y0, x1, y1 = (round(v * k) for v in KNIGHT_CLOTH)
    up = Image.fromarray(a[y0:y1, x0:x1].copy())
    W, H = up.size; sw, sh = round(W * SMALL), round(H * SMALL)
    sa = np.pad(np.asarray(rs(up, (sw, sh))), ((0, H - sh), (0, W - sw), (0, 0)), mode="edge").copy()
    sa[sh:, :, 3] = 0; sa[:, sw:, 3] = 0
    a[y0:y1, x0:x1] = sa
    ext = np.pad(sa[..., 3], RING, mode="edge")
    X0, Y0, X1, Y1 = max(0, x0 - RING), max(0, y0 - RING), min(a.shape[1], x1 + RING), min(a.shape[0], y1 + RING)
    ext = ext[Y0 - (y0 - RING):Y1 - (y0 - RING), X0 - (x0 - RING):X1 - (x0 - RING)]
    ring = np.ones(ext.shape, bool); ring[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = False
    sub = a[Y0:Y1, X0:X1, 3]; sub[ring & (ext < 128)] = 0
    return Image.fromarray(a, "RGBA")


def build_body(tag, E, write):
    """the body mesh with the pole appended (lith positions) -> (Mesh, first appended vertex, V5, kn entry, body entry)"""
    e = E[BODIES[tag].lower()]
    kn = E.get("flag_knight_poland") or E["flag_knight_kingdom_poland"]      # renamed later (officer flags)
    cap = Mesh(_p(kn["lods"][0][0]))
    g5 = [g for g in cap.groups if g.name == "pole05"][0]
    V5 = sorted({i for t in g5.tris for i in t})
    m = Mesh(_p(e["lods"][0][0]))
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4
    # 1. own attachment UVs -> top-left quadrant
    attv, wrapped = set(), 0
    for g in m.groups:
        for tr in g.tris:
            p = [struct.unpack_from("<2f", rest, uv0 + 8 * i) for i in tr]
            if all(u >= 0.5 for u, v in p):
                wrapped += max(v for u, v in p) > 1.0001 or min(v for u, v in p) < -0.0001
                attv |= set(tr)
    for i in attv:      # a tiled (wrapped) attachment UV cannot tile inside a quadrant: clamped to the sheet edge
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        struct.pack_into("<2f", rest, uv0 + 8 * i, 0.5 + (u - 0.5) / 2, min(max(v, 0.0), 1.0) / 2)
    if wrapped:
        print(f"{tag}: {wrapped} wrapped attachment triangles clamped to the sheet")
    # hide shields + secondaries first (their vertices are not bent)
    cats = {}
    for g in m.groups:
        cats.setdefault(g.cat, []).append(g)
    hidden = set()
    for c, gs in cats.items():
        if c.lower().startswith(("shield", "secondaryactive")):
            for g in gs:
                hidden |= {i for t in g.tris for i in t}
                g.cat = "no" + c.lower(); g.tris = [g.tris[0][:1] * 3]
    # 2. bend the forearm onto the knight's grip, then 15/16 -> 14
    bi = m.bone_idx(); wts = np.frombuffer(m.array(1), "<f4").reshape(-1, 2); Pm = m.positions()
    share = np.where(np.isin(bi[:, 2], (15, 16)), wts[:, 0], 0) + np.where(np.isin(bi[:, 1], (15, 16)), wts[:, 1], 0)
    fa = [i for i in range(m.N) if share[i] > 0 and i not in hidden]
    assert fa, (tag, "no forearm on bones 15/16")
    cb = cap.bone_idx(); cpos = cap.positions(); cuv = np.frombuffer(cap.array(0), "<f4").reshape(-1, 2)
    incl = lambda v: cuv[v, 0] >= .5 and KNIGHT_CLOTH[0] - 3 <= (2 * cuv[v, 0] - 1) * 512 <= KNIGHT_CLOTH[2] + 3 \
        and KNIGHT_CLOTH[1] - 3 <= cuv[v, 1] * 512 <= KNIGHT_CLOTH[3] + 3
    wood = [v for v in V5 if not incl(v)]
    cw = cpos[wood].mean(0); _, _, vt = np.linalg.svd(cpos[wood] - cw); pax = vt[0]
    cbody = sorted({i for g in cap.groups if g.cat == "Body" for t in g.tris for i in t})
    carm = cpos[[v for v in cbody if cb[v, 2] == HAND]]
    hc = carm[carm[:, 2] > carm[:, 2].max() - 0.12].mean(0)
    G = cw + pax * ((hc - cw) @ pax)
    blend = [i for i in fa if 0.15 < share[i] < 0.85]
    Eb = Pm[blend].mean(0) if len(blend) >= 5 else Pm[[i for i in fa if Pm[i, 0] > Pm[fa, 0].max() - 0.03]].mean(0)
    hand = [i for i in fa if (bi[i, 2] == 16 and wts[i, 0] > 0.5) or (bi[i, 1] == 16 and wts[i, 1] > 0.5)]
    if not hand:        # a rig with the hand on the forearm bone (Tsardoms knights, batch 2): the far 15% of the forearm
        d = np.linalg.norm(Pm[fa] - Eb, axis=1)
        hand = [fa[k] for k in np.where(d >= np.quantile(d, 0.85))[0]]
    H = Pm[hand].mean(0)
    va, vb = (H - Eb) / np.linalg.norm(H - Eb), (G - Eb) / np.linalg.norm(G - Eb)
    axis = np.cross(va, vb); axis /= np.linalg.norm(axis); ang = np.arccos(np.clip(va @ vb, -1, 1))
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    ap = m.arr_offs[2] + 4
    for i in fa:
        t_ = ang * min(1.0, share[i])
        R = np.eye(3) + np.sin(t_) * K + (1 - np.cos(t_)) * K @ K
        struct.pack_into("<3f", rest, ap + 12 * i, *(Eb + R @ (Pm[i] - Eb)))
        for arr_i in (4, 5, 6):                           # normal / tangent / binormal: bytes z,y,x
            o = m.arr_offs[arr_i] + 4 + 4 * i
            n = R @ (np.array([rest[o + 2], rest[o + 1], rest[o]], np.float32) / 127.5 - 1)
            q = np.clip(np.round((n + 1) * 127.5), 0, 255).astype(int)
            rest[o + 2], rest[o + 1], rest[o] = int(q[0]), int(q[1]), int(q[2])
    ab = m.arr_offs[3] + 4
    for i in range(m.N):
        for c in (1, 2):
            if rest[ab + 4 * i + c] in (15, 16):
                rest[ab + 4 * i + c] = HAND
    m.rest = bytes(rest)
    print(f"{tag}: forearm bent {np.degrees(ang):.0f} deg ({len(fa)} vertices), hand -> grip {np.round(G, 2)}")
    # 3. pole05 -> top-right quadrant
    arrays = [bytearray() for _ in m.strides]
    for i in V5:
        parts = cap.vertex_bytes(i)
        u, v = struct.unpack_from("<2f", parts[0])
        X = 1024 + (2 * u - 1) * 1024
        Y = (v - np.floor(v)) * 1024 if (v > 1.0001 or v < -0.0001) else v * 1024
        parts[0] = struct.pack("<2f", 0.5 + X / 4096, Y / 2048)
        for k in range(len(arrays)):
            arrays[k] += parts[k]
    first = m.append_vertices([bytes(x) for x in arrays], len(V5))
    remap = {v: first + k for k, v in enumerate(V5)}
    pole_tris = [tuple(remap[i] for i in tr) for tr in g5.tris]
    single = [c for c, gs in cats.items() if len(gs) == 1 and not WEAPON.match(c) and not c.lower().startswith("no")]
    host = next((c for c in single if not re.match(r"head|body", c, re.I)), None) or single[0]
    cats[host][0].tris = list(cats[host][0].tris) + pole_tris
    # 4. the knight's sword (built for the flag skeletons) in every primary weapon group
    gsw = [g for g in cap.groups if g.cat == "primaryactive0"][0]
    VS = sorted({i for tr in gsw.tris for i in tr})
    arr = [bytearray() for _ in m.strides]
    for i in VS:
        parts = cap.vertex_bytes(i)
        u, v = struct.unpack_from("<2f", parts[0])
        parts[0] = struct.pack("<2f", 0.5 + (1024 + (2 * u - 1) * 1024) / 4096, v * 1024 / 2048)
        for k in range(len(arr)):
            arr[k] += parts[k]
    f2 = m.append_vertices([bytes(x) for x in arr], len(VS))
    sword = [tuple(f2 + VS.index(i) for i in tr) for tr in gsw.tris]
    for c, gs in cats.items():
        if c.lower().startswith("primaryactive"):
            for g in gs:
                g.tris = list(sword)
    assert m.N < 65536
    return m, first, V5, kn, e


def build(specs, write=True):
    """specs: {tag: {(fk, small)}} -> modeldb entries (files written when write)"""
    E = {e["name"].lower(): e for e in parse(rd(MODDB))[2]}
    facs = [f.split(",")[0].strip() for f in re.findall(r"(?m)^faction\s+([^\r\n;]+)", rd(os.path.join(SD, "descr_sm_factions.txt")))] + ["merc"]
    entries = []
    for tag, flags in sorted(specs.items()):
        m, first, V5, kn, e = build_body(tag, E, write)
        out = f"{OUT}/{tag}"
        t = next((x for x in e["tex"] if x[0] == "commonwealth"), e["tex"][0])
        a = next((x for x in e["att"] if x[0] == "commonwealth"), e["att"][0]) if e["att"] else None
        mesh_base = f"{out}/bearer_{tag}_lod0.mesh"
        if write:
            os.makedirs(_p(out), exist_ok=True)
            m.save(_p(mesh_base))
            save_tc(_p(f"{out}/body.texture"), _rgba(t[1], (2048, 2048)), _hdr(t[1]))
            save_tc(_p(f"{out}/body_normal.texture"), _rgba(t[2], (2048, 2048), True), _hdr(t[1]))
            nb = Image.new("RGBA", (2048, 2048), (128, 128, 255, 0))
            if a:
                nb.paste(_rgba(a[2], (1024, 1024), True), (0, 0))
            nb.paste(_rgba(kn["att"][0][2], (1024, 1024), True), (1024, 0))
            save_tc(_p(f"{out}/att_normal.texture"), nb, _hdr(t[1]))
        own = _rgba(a[1], (1024, 1024)) if (a and write) else None
        tex = [(f, f"{out}/body.texture", f"{out}/body_normal.texture", t[3]) for f in facs]
        for fk, small in sorted(flags):
            sheet_rel, pos_rel = flag_source(E, fk)
            mesh_rel = mesh_base
            if "knightfit" in pos_rel:              # the fitted cloth: the appended pole05 takes that mesh's positions
                fpos = Mesh(_p(pos_rel)).positions()
                mv = Mesh(_p(mesh_base)) if write else m
                rest = bytearray(mv.rest); a0 = mv.arr_offs[2] + 4
                for k, vi in enumerate(V5):
                    struct.pack_into("<3f", rest, a0 + 12 * (first + k), *fpos[vi])
                mv.rest = bytes(rest)
                mesh_rel = f"{out}/bearer_{tag}_fit_{fk}.mesh"
                if write:
                    mv.save(_p(mesh_rel))
            name = f"bearer_{tag}_{'s_' if small else ''}{fk}"
            att_rel = f"{out}/att_{'s_' if small else ''}{fk}.texture"
            if write:
                fl = _rgba(sheet_rel)
                if small:
                    fl = small_of(fl)
                sheet = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
                if own is not None:
                    sheet.paste(own, (0, 0))
                sheet.paste(rs(fl, (1024, 1024)), (1024, 0))
                save_tc(_p(att_rel), sheet, _hdr(t[1]))
            att = [(f, att_rel, f"{out}/att_normal.texture", 0) for f in facs]
            entries.append({"name": name, "flag": e["flag"] if re.fullmatch(r"\d+", e["flag"]) else "1",
                            "lods": [(mesh_rel, d) for _, d in e["lods"]], "tex": tex, "att": att,
                            "mounts": [dict(x) for x in kn["mounts"]], "torch": e["torch"]})
        print(f"{tag}: {len(flags)} bearers")
    return entries
