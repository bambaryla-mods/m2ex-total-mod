"""RETIRED 2026-12-11 (see main). TESTWUP vampire units get the Draugr head (Head_Draugr of SS6.3's tw_draugr_infantry, a copy of TESTWUP's
draugr_infantry; the library original was cut on 2026-12-11).
- 2026-12-11 first: vampire_lyrezi (Lyrezi Night Blades; the unit was cut from the library the same day).
- 2026-12-11 then: vampire_thrafey, vampire_khulari, vampire_montalion, vampire_vraseth, vampire_garlythi.

Same rig (MTW2_Slow_Swordsman, same head bone), so the Draugr head goes in at its own position, nudged back
(DZ) so the nose stays inside the helmets. It replaces all 4 Vampire_Heads groups; helmet, hair and neck stay.
Texture: these models use one 1024 sheet (vp_tx) for body AND attachment, so the new attachment sheet is 2048:
top-left = vp_tx (attachment UVs squeezed into that quadrant, no resolution lost), top-right = dr_tx (the head's
UVs moved there). Body sheet and body UVs untouched.

Writes into the TESTWUP UnitLibrary: new meshes + sheets under _Units/undead/draugrhead/, and REPLACES the target
modeldb entries (always rebuilt from the backup .before_draugrhead, so reruns are clean).
Run with the toolkit runtime: ../../Medieval2-GUI-Toolkit/runtime/python.exe draugrhead.py [--apply]
Needs env TEXCONV. DH_PREVIEW=<folder> writes the meshes there too; DH_DZ / DH_DY / DH_SCALE tune the fit."""
import os, sys, struct, shutil
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build"),
                os.path.join(HERE, "..", "..", "Medieval2-GUI-Toolkit")]
import numpy as np
from PIL import Image
import guns_mesh, texio
from build_officer_flags_lib import save_tc, rs
from unittransfer import modeldb as mdb

LIB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "UnitLibrary", "TESTWUP_Enhanced", "data"))
SS = os.path.normpath(os.path.join(HERE, "..", "data"))
MDB = os.path.join(LIB, "unit_models", "battle_models.modeldb")
ORIG = MDB + ".before_draugrhead"
OUT = "unit_models/_Units/undead/draugrhead"
# model -> skull size (user 2026-12-11: 0.85; then "thrafey and vraseth need even smaller head" + Garlythi added)
# model -> (skull size, shrink pivot). "front": about the eye point on the face front (the eyes stay in the visor);
# "centre": about the eye height at the skull's middle, so the brow and nose also pull back inside the helmet
# (user screenshots 2026-12-11: Garlythi + Vraseth skulls poked through the helmet fronts).
TARGETS = {"vampire_khulari": (0.85, "front"), "vampire_montalion": (0.85, "front"),
           "vampire_vraseth": (0.62, "centre"), "vampire_garlythi": (0.7, "centre")}
# back to the original vampire head (user 2026-12-11: "thrafey ... fully covered by helmet")
RESTORE = ["vampire_thrafey"]
DONOR, DONOR_GROUP = "tw_draugr_infantry", "Head_Draugr"
Q = 1024
DY, DZ = (float(os.environ.get(k, v)) for k, v in (("DH_DY", 0.0), ("DH_DZ", -0.012)))
PREVIEW = os.environ.get("DH_PREVIEW")


def lp(rel):
    return os.path.join(LIB, *rel.split("/"))


def sp(rel):
    return os.path.join(SS, *rel.split("/"))


def tex(path, normal=False):
    try:
        im = texio.load(path)[0].convert("RGBA")
    except (AssertionError, FileNotFoundError):
        if not normal:
            raise
        im = Image.new("RGBA", (Q, Q), (128, 128, 255, 0))
    return rs(im, (Q, Q)) if im.size != (Q, Q) else im


def build_mesh(src, d, write, scale, pivot):
    m = guns_mesh.Mesh(lp(src))
    assert m.tobytes() == open(lp(src), "rb").read()
    heads = [g for g in m.groups if g.cat.lower() == "vampire_heads"]
    assert len(heads) == 4, [g.name for g in heads]
    fg = next(g for g in d.groups if g.name == DONOR_GROUP)
    dP = d.positions()
    V = sorted({i for t in fg.tris for i in t})
    # shrink about the eye point (y 0.733), so the eyes stay in the helmets' eye openings (user 2026-12-11:
    # smaller heads, 0.85; shrinking about the neck sank the eyes behind the visors)
    c = np.array([dP[V, 0].mean(), 0.733, dP[V, 2].max() if pivot == "front" else dP[V, 2].mean()])
    shift = np.array([0.0, DY, DZ])
    # 1. the attachment UVs -> top-left quadrant (u 0.5..0.75, v 0..0.5)
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4
    att = {i for g in m.groups for t in g.tris for i in t if struct.unpack_from("<2f", rest, uv0 + 8 * i)[0] >= 0.5}
    for i in att:
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        struct.pack_into("<2f", rest, uv0 + 8 * i, 0.5 + (u - 0.5) / 2, min(max(v, 0.0), 1.0) / 2)
    m.rest = bytes(rest)
    # 2. the Draugr head appended once (UVs -> top-right quadrant, read from whichever half of dr_tx it used)
    arrays = [bytearray() for _ in m.strides]
    for i in V:
        parts = d.vertex_bytes(i)
        u, v = struct.unpack_from("<2f", parts[0])
        x = 2 * u if u < 0.5 else 2 * u - 1
        parts[0] = struct.pack("<2f", 0.5 + (1 + min(max(x, 0.0), 1.0)) / 4, min(max(v, 0.0), 1.0) / 2)
        p = np.array(struct.unpack_from("<3f", parts[2]))
        parts[2] = struct.pack("<3f", *(c + scale * (p - c) + shift))
        for k in range(len(arrays)):
            arrays[k] += parts[k]
    first = m.append_vertices([bytes(a) for a in arrays], len(V))
    remap = {v: first + k for k, v in enumerate(V)}
    tris = [tuple(remap[i] for i in t) for t in fg.tris]
    for g in heads:
        g.tris = list(tris)
    assert m.N < 65536
    dst = f"{OUT}/{os.path.splitext(os.path.basename(src))[0].replace('_lod0', '')}_draugrhead_lod0.mesh"
    if PREVIEW:
        m.save(os.path.join(PREVIEW, os.path.basename(dst)))
    if write:
        os.makedirs(os.path.dirname(lp(dst)), exist_ok=True)
        m.save(lp(dst))
        assert guns_mesh.Mesh(lp(dst)).N == m.N
    return dst


def sheets(rows, donor_att, write):
    dt, dn = tex(sp(donor_att.texture)), tex(sp(donor_att.normal), normal=True)
    out = {}
    for t, n in sorted(set(rows)):
        base = os.path.splitext(os.path.basename(t))[0]
        nt, nn = f"{OUT}/textures/{base}_draugrhead_att.texture", f"{OUT}/textures/{base}_draugrhead_att_nm.texture"
        out[(t, n)] = (nt, nn)
        if write:
            hdr = texio.load(lp(t))[1]
            a = Image.new("RGBA", (2 * Q, 2 * Q), (0, 0, 0, 0))
            a.paste(tex(lp(t)), (0, 0)); a.paste(dt, (Q, 0))
            save_tc(lp(nt), a, hdr)
            b = Image.new("RGBA", (2 * Q, 2 * Q), (128, 128, 255, 0))
            b.paste(tex(lp(n), normal=True), (0, 0)); b.paste(dn, (Q, 0))
            save_tc(lp(nn), b, hdr)
    return out


def main(write):
    # RETIRED 2026-12-11: the vampires wear Thrafey's helmet instead (thrafey_helm.py); a run here would undo it
    if "--force" not in sys.argv:
        sys.exit("draugrhead.py is retired: the vampires now come from thrafey_helm.py (pass --force to run anyway)")
    if not os.path.exists(ORIG):
        shutil.copy2(MDB, ORIG)
    orig = {e.name.lower(): e for e in mdb.parse_text(Path(ORIG).read_text(encoding=mdb.ENCODING)).entries}
    db = mdb.parse_text(Path(MDB).read_text(encoding=mdb.ENCODING))
    de = {e.name.lower(): e for e in mdb.parse_text(Path(sp("unit_models/battle_models.modeldb")).read_text(
        encoding=mdb.ENCODING)).entries}[DONOR]
    d = guns_mesh.Mesh(sp(de.lods[0][0]))
    meshes = {}
    for n in TARGETS:
        e = orig[n]
        src = e.lods[0][0]
        assert all(l == src for l, _ in e.lods), e.lods
        meshes[n] = build_mesh(src, d, write, float(os.environ.get("DH_SCALE", TARGETS[n][0])), TARGETS[n][1])
    sh = sheets([(a.texture, a.normal) for n in TARGETS for a in orig[n].attach_textures], de.attach_textures[0], write)
    new = {}
    for n in TARGETS:
        e = orig[n]
        idx = {i: meshes[n] for i in range(len(e.lods))}
        att0 = len(e.lods) + 3 * len(e.main_textures)
        for k, a in enumerate(e.attach_textures):
            idx[att0 + 3 * k], idx[att0 + 3 * k + 1] = sh[(a.texture, a.normal)]
        ne = mdb.parse_entry(mdb.rewrite_paths_indexed(e.raw, idx, pad=e.first_entry_pad))
        ne.first_entry_pad = e.first_entry_pad
        assert ne.name == e.name and [t.texture for t in ne.main_textures] == [t.texture for t in e.main_textures]
        new[n] = ne
        print(n, "->", meshes[n])
    if not write:
        return
    new.update({n: orig[n] for n in RESTORE})
    db.entries = [new.get(x.name.lower(), x) for x in db.entries]
    tmp = MDB + ".tmp"
    Path(tmp).write_text(db.to_text(), encoding=mdb.ENCODING)
    chk = {x.name.lower(): x for x in mdb.parse_text(Path(tmp).read_text(encoding=mdb.ENCODING)).entries}
    assert all(chk[n].lods[0][0] == meshes[n] for n in TARGETS) and len(chk) == len(db.entries)
    os.replace(tmp, MDB)
    print("library modeldb:", len(chk), "entries")


if __name__ == "__main__":
    main("--apply" in sys.argv)
