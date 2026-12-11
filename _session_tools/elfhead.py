"""User 2026-12-03: TESTWUP Dominion (Aldmeri) units - "replace their head with our elves' head, this elder scrolls
head looks goofy". First a separate test model; then (user: "replace all the actual models + aldmeri captain too")
the REAL entries in the TESTWUP UnitLibrary: swordsmen, archers, halberds, cavalry (+ their *1 upgrade entries) and
aldmeri_captain. The original entries are always read from the modeldb backup (.before_elfhead), so a rerun rebuilds
from the originals; the original mesh/texture files stay on disk, the entries point at the new files.

How: each mesh's 4 'head' groups (Skyrim High Elf heads) get the 3 faces of SS6.3's elf_sword (eldar_swords,
Face1/2/3 + Face1 again) at natural size, crown and front anchored on the old heads. Texture = the bearer quadrant
trick: a 2048 attachment sheet per skin, top-left = the skin's own sheet (the mesh's attachment UVs squeezed into
that quadrant), top-right = the elf body sheet (the faces' UVs moved there). Body sheet rows stay as they are.
Run with the toolkit runtime (it has unittransfer): ../../Medieval2-GUI-Toolkit/runtime/python.exe elfhead.py [--apply]"""
import os, re, sys, struct, shutil
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build"),
                os.path.join(HERE, "..", "..", "Medieval2-GUI-Toolkit")]
import numpy as np
from PIL import Image
import guns_mesh, texio
from build_officer_flags_lib import save_tc, rs
from modeldb import parse
from unittransfer import modeldb as mdb

SD = os.path.normpath(os.path.join(HERE, "..", "data"))
LIB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "UnitLibrary", "TESTWUP_Enhanced", "data"))
MDB = os.path.join(LIB, "unit_models", "battle_models.modeldb")
ORIG = MDB + ".before_elfhead"          # the library modeldb before any head swap
OUT = "unit_models/_Units/aldmer/elfhead"
DONOR, FACES = "elf_sword", ["Face1", "Face2", "Face3", "Face1"]
MODELS = ["aldmeri_swordsmen", "aldmeri_swordsmen1", "aldmeri_archers", "aldmeri_archers1", "aldmeri_halberds",
          "aldmeri_halberds1", "aldmeri_cavalry", "aldmeri_cavalry1", "aldmeri_captain"]
TEST = ["aldmeri_swordsmen_elfhead", "aldmeri_swordsmen1_elfhead"]     # the first separate test models (dropped)
Q = 1024                     # quadrant size of the 2048 attachment sheet
SCALE, DY, DZ = (float(os.environ.get(k, v)) for k, v in (("EH_SCALE", 1.0), ("EH_DY", 0.0), ("EH_DZ", 0.0)))
PREVIEW = os.environ.get("EH_PREVIEW")      # a folder: write the meshes there instead (look check)


def lp(rel):
    return os.path.join(LIB, *rel.split("/"))


def sp(rel):
    return os.path.join(SD, *rel.split("/"))


def tex(path, size=(Q, Q), normal=False):
    try:
        im = texio.load(path)[0].convert("RGBA")
    except (AssertionError, FileNotFoundError):
        if not normal:
            raise
        im = Image.new("RGBA", size, (128, 128, 255, 0))
    return rs(im, size) if im.size != size else im


def donor_entry():
    return {e["name"]: e for e in parse(open(os.path.join(SD, "unit_models", "battle_models.modeldb"),
                                              encoding="latin-1", newline="").read())[2]}[DONOR]


def out_mesh(src):
    return f"{OUT}/{os.path.splitext(os.path.basename(src))[0].replace('_lod0', '')}_elfhead_lod0.mesh"


def build_mesh(src, d_ent, write):
    d = guns_mesh.Mesh(sp(d_ent["lods"][0][0]))
    m = guns_mesh.Mesh(lp(src))
    heads = [g for g in m.groups if g.cat.lower() == "head"]
    assert len(heads) == len(FACES), (src, [g.name for g in heads])
    P = m.positions()
    hv = sorted({i for g in heads for t in g.tris for i in t})
    t0, t1 = P[hv].min(0), P[hv].max(0)
    dP = d.positions()
    dg = {g.name: g for g in d.groups}
    dv_all = sorted({i for n in set(FACES) for t in dg[n].tris for i in t})
    d0, d1 = dP[dv_all].min(0), dP[dv_all].max(0)
    # the donor faces are front masks (the old heads are whole skulls): natural size (SCALE), centred in x, the
    # crown on the old heads' crown and the face on the old heads' front
    s = SCALE
    shift = np.array([(t0[0] + t1[0]) / 2 - s * (d0[0] + d1[0]) / 2, t1[1] - s * d1[1] + DY, t1[2] - s * d1[2] + DZ])
    print(f"{os.path.basename(src)}: shift {np.round(shift, 3)}, old heads {np.round(t0, 3)}..{np.round(t1, 3)}")
    # 1. the model's own attachment UVs -> top-left quadrant (u 0.5..0.75, v 0..0.5)
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4
    att = {i for g in m.groups for t in g.tris for i in t
           if struct.unpack_from("<2f", rest, uv0 + 8 * i)[0] >= 0.5}
    for i in att:
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        struct.pack_into("<2f", rest, uv0 + 8 * i, 0.5 + (u - 0.5) / 2, min(max(v, 0.0), 1.0) / 2)
    m.rest = bytes(rest)
    # 2. each donor face appended (moved, UVs -> top-right quadrant) and put into one old head group
    done = {}
    for g, fname in zip(heads, FACES):
        if fname not in done:
            fg = dg[fname]
            V = sorted({i for t in fg.tris for i in t})
            arrays = [bytearray() for _ in m.strides]
            for i in V:
                parts = d.vertex_bytes(i)
                u, v = struct.unpack_from("<2f", parts[0])
                assert u < 0.5, (fname, u)
                parts[0] = struct.pack("<2f", 0.5 + (Q + 2 * u * Q) / (4 * Q), min(max(v, 0.0), 1.0) / 2)
                x, y, z = struct.unpack_from("<3f", parts[2])
                parts[2] = struct.pack("<3f", *(s * np.array([x, y, z]) + shift))
                for k in range(len(arrays)):
                    arrays[k] += parts[k]
            first = m.append_vertices([bytes(a) for a in arrays], len(V))
            remap = {v: first + k for k, v in enumerate(V)}
            done[fname] = [tuple(remap[i] for i in t) for t in fg.tris]
        g.tris = list(done[fname])
    assert m.N < 65536
    dst = out_mesh(src)
    if PREVIEW:
        m.save(os.path.join(PREVIEW, os.path.basename(dst)))
    if write:
        os.makedirs(os.path.dirname(lp(dst)), exist_ok=True)
        m.save(lp(dst))
        assert guns_mesh.Mesh(lp(dst)).N == m.N
    return dst


def sheets(d_ent, rows, write):
    """{(texture, normal) of an attachment row -> (new texture, new normal)}"""
    dt = next((r for r in d_ent["tex"] if r[0] == "commonwealth"), d_ent["tex"][0])
    donor, donor_n = tex(sp(dt[1])), tex(sp(dt[2]), normal=True)
    out = {}
    for t, n in sorted(set(rows)):
        base = os.path.splitext(os.path.basename(t))[0]
        nt, nn = f"{OUT}/textures/{base}_elfhead_att.texture", f"{OUT}/textures/{base}_elfhead_att_nm.texture"
        out[(t, n)] = (nt, nn)
        if write:
            hdr = texio.load(lp(t))[1]
            a = Image.new("RGBA", (2 * Q, 2 * Q), (0, 0, 0, 0))
            a.paste(tex(lp(t)), (0, 0)); a.paste(donor, (Q, 0))
            save_tc(lp(nt), a, hdr)
            b = Image.new("RGBA", (2 * Q, 2 * Q), (128, 128, 255, 0))
            b.paste(tex(lp(n), normal=True), (0, 0)); b.paste(donor_n, (Q, 0))
            save_tc(lp(nn), b, hdr)
    return out


def main(write):
    if not os.path.exists(ORIG):
        shutil.copy2(MDB, ORIG)
    orig = {e.name.lower(): e for e in mdb.parse_text(Path(ORIG).read_text(encoding=mdb.ENCODING)).entries}
    db = mdb.parse_text(Path(MDB).read_text(encoding=mdb.ENCODING))
    d_ent = donor_entry()
    meshes = {}
    for n in MODELS:
        src = orig[n].lods[0][0]
        assert all(l == src for l, _ in orig[n].lods), (n, orig[n].lods)
        if src not in meshes:
            meshes[src] = build_mesh(src, d_ent, write)
    sh = sheets(d_ent, [(a.texture, a.normal) for n in MODELS for a in orig[n].attach_textures], write)
    new = {}
    for n in MODELS:
        e = orig[n]
        idx = {i: meshes[e.lods[0][0]] for i in range(len(e.lods))}
        att0 = len(e.lods) + 3 * len(e.main_textures)
        for k, a in enumerate(e.attach_textures):
            idx[att0 + 3 * k], idx[att0 + 3 * k + 1] = sh[(a.texture, a.normal)]
        ne = mdb.parse_entry(mdb.rewrite_paths_indexed(e.raw, idx, pad=e.first_entry_pad))
        ne.first_entry_pad = e.first_entry_pad
        assert ne.name == e.name and [t.texture for t in ne.main_textures] == [t.texture for t in e.main_textures]
        new[n] = ne
        print(n, "->", meshes[e.lods[0][0]].split("/")[-1], sorted({t.texture.split("/")[-1] for t in ne.attach_textures}))
    if not write:
        return
    out = []
    for e in db.entries:
        k = e.name.lower()
        if k in TEST:
            continue
        out.append(new.get(k, e))
    assert len(out) == len(db.entries) - sum(1 for e in db.entries if e.name.lower() in TEST)
    db.entries = out
    tmp = MDB + ".tmp"
    Path(tmp).write_text(db.to_text(), encoding=mdb.ENCODING)
    chk = {e.name.lower(): e for e in mdb.parse_text(Path(tmp).read_text(encoding=mdb.ENCODING)).entries}
    assert all(chk[n].lods[0][0].endswith("_elfhead_lod0.mesh") for n in MODELS) and not set(TEST) & set(chk)
    os.replace(tmp, MDB)
    print("library modeldb:", len(chk), "entries; test entries dropped:", TEST)


if __name__ == "__main__":
    main("--apply" in sys.argv)
