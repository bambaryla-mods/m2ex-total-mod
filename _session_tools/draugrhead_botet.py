"""User 2026-12-11: six BOTET library models get the Draugr head (SS6.3's tw_draugr_infantry Head_Draugr, the TESTWUP
original's copy): de_master (Druchii Nobles BG), fabius_de_warrior_ug0 (Bleakswords), fabius_de_executioner
(Har Ganeth Executioner), fabius_de_spearmen_ug0 (Dreadspears), he_spearmen_ug3 (High Elf Spears),
high_elf_archers_ug3 (High Elf Archers).

Two kinds of target:
- "mask": the face is its own groups (HE: Mask x8 = faces, Head x4 = back-of-head caps). The Draugr head goes into
  every face group; the caps become one degenerate triangle.
- "cut": the face is merged into helmet/head groups (DE, de_master). In each such group the face is the biggest
  connected piece in the face zone; it and every piece lying wholly inside its box (eyes, mouth) are cut out and
  the Draugr head is appended to the group in their place. Helmet, hair and crown pieces stay.
The Draugr head is scaled about its eye point so its width is FIT x the old face width, centred on the old face in x,
eyes on the old face's eye height, front on the old face's front (+DZ).
Texture: quadrant trick (see elfhead.py): a 2048 attachment sheet per skin, top-left = the skin's own sheet (the mesh's
attachment UVs squeezed there), top-right = dr_tx. Body sheets untouched.

Writes into the BOTETv3 UnitLibrary (_units/draugrhead/) and replaces the six modeldb entries; always rebuilt from the
backup .before_draugrhead. Run with the toolkit runtime: ../../Medieval2-GUI-Toolkit/runtime/python.exe
draugrhead_botet.py [--apply]. Needs env TEXCONV (texconv.exe). DH_PREVIEW=<folder> writes the meshes there too."""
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

GAME = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
LIB = os.path.join(GAME, "UnitLibrary", "BOTETv3", "data")
SS = os.path.normpath(os.path.join(HERE, "..", "data"))
MDB = os.path.join(LIB, "unit_models", "battle_models.modeldb")
ORIG = MDB + ".before_draugrhead"
OUT = "unit_models/_units/draugrhead"
DONOR, DONOR_GROUP = "tw_draugr_infantry", "Head_Draugr"
# user 2026-12-11: "on the elves' ones, can we get rid of the helmets?" (de_master wears a crown, not a helmet: kept)
NOHELM = {"nohelm": True, "hide": ["helmet", "equipmenthelmet", "feather"]}
NOHELM_DE = dict(NOHELM, neck=True)     # the Dark Elf bodies show a bare neck without the helmet
TARGETS = {
    "de_master": ("cut", ["head"]),
    "fabius_de_warrior_ug0": ("cut", ["helmet"], [], NOHELM_DE),
    "fabius_de_executioner": ("cut", ["helmet"], [], NOHELM_DE),
    "fabius_de_spearmen_ug0": ("cut", ["helmet"], [], NOHELM_DE),
    "he_spearmen_ug3": ("mask", ["mask"], ["head"], NOHELM),
    "high_elf_archers_ug3": ("mask", ["mask"], ["head"], NOHELM),
}
Q = 1024
FIT, DZ, EYE = float(os.environ.get("DH_FIT", 1.15)), float(os.environ.get("DH_DZ", 0.0)), 0.733
ZS = float(os.environ.get("DH_ZS", 0.8))
BARE = float(os.environ.get("DH_BARE", 0.85))      # bareheaded skull size

PREVIEW = os.environ.get("DH_PREVIEW")
EPS = 0.003


# HD head (user 2026-12-11 "i dont think original draugr is so low quality"): the donor's head + neck occupy only this
# box of the 1024 dr_tx; it is AI-upscaled HD_K x (Real-ESRGAN) into the free bottom half of the 2048 sheet at HD_AT
# (pixels of the combined sheet) and the grafted head/neck UVs point there
HD_BOX = (0.68, 0.31, 1.0, 0.65)          # x0, v0, x1, v1 in dr_tx (head 0.69-1.0 x 0.32-0.60, neck to 0.64)
HD_K, HD_AT = 2, (0, 2 * Q - 720)
ESRGAN = os.path.join(HERE, "esrgan", "realesrgan-ncnn-vulkan.exe")


def hd_uv(x, v):
    """donor sheet coordinates (0..1) -> combined attachment-sheet UV of the upscaled head box"""
    x0, v0, x1, v1 = HD_BOX
    X = HD_AT[0] + (min(max(x, x0), x1) - x0) * Q * HD_K
    Y = HD_AT[1] + (min(max(v, v0), v1) - v0) * Q * HD_K
    return 0.5 + X / (2 * Q) / 2, Y / (2 * Q)


def hd_crop(im, ai):
    """the head box of a donor sheet, HD_K x bigger: RGB through Real-ESRGAN (x4 then down) when ai, alpha plain"""
    import subprocess, tempfile
    x0, v0, x1, v1 = HD_BOX
    box = (round(x0 * Q), round(v0 * Q), round(x1 * Q), round(v1 * Q))
    c = im.crop(box)
    size = (c.width * HD_K, c.height * HD_K)
    if not ai:
        return rs(c, size)
    with tempfile.TemporaryDirectory() as td:
        i, o = os.path.join(td, "in.png"), os.path.join(td, "out.png")
        c.convert("RGB").save(i)
        subprocess.run([ESRGAN, "-i", i, "-o", o, "-n", "realesrgan-x4plus", "-s", "4"], cwd=os.path.dirname(ESRGAN),
                       capture_output=True, check=True)
        rgb = Image.open(o).convert("RGB").resize(size, Image.LANCZOS)
    return Image.merge("RGBA", (*rgb.split(), c.split()[3].resize(size, Image.LANCZOS)))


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


def components(tris):
    par = {}

    def f(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b, c in tris:
        r = f(a)
        par[f(b)] = r
        par[f(c)] = r
    out = {}
    for t in tris:
        out.setdefault(f(t[0]), []).append(t)
    return list(out.values())


def face_parts(P, tris):
    """(face box min, max, tris to cut) of one merged group"""
    cs = components(tris)
    box = lambda c: (P[sorted({i for t in c for i in t})].min(0), P[sorted({i for t in c for i in t})].max(0))
    zone = [c for c in cs if (lambda b: b[0][1] > 0.55 and b[1][1] < 0.92 and b[1][0] - b[0][0] < 0.17)(box(c))]
    face = max(zone, key=len)
    f0, f1 = box(face)
    cut = []
    for c in cs:
        b0, b1 = box(c)
        if c is face or (np.all(b0 >= f0 - EPS) and np.all(b1 <= f1 + EPS)):
            cut += c
    return f0, f1, cut


def build_mesh(name, src, spec, d, write):
    m = guns_mesh.Mesh(lp(src))
    assert m.tobytes() == open(lp(src), "rb").read(), src
    P = m.positions()
    mode, cats = spec[0], spec[1]
    groups = [g for g in m.groups if g.cat.lower() in cats and len(g.tris) > 1]
    assert groups, (name, cats)
    cuts = {}
    if mode == "cut":
        boxes = []
        for g in groups:
            f0, f1, cut = face_parts(P, g.tris)
            cuts[g.name] = set(map(tuple, cut))
            boxes.append((f0, f1))
            print(f"  {g.name}: cut {len(cut)} of {len(g.tris)} tris, face {np.round(f0, 3)}..{np.round(f1, 3)}")
        f0 = np.min([b[0] for b in boxes], 0); f1 = np.max([b[1] for b in boxes], 0)
    else:
        V = sorted({i for g in groups for t in g.tris for i in t})
        f0, f1 = P[V].min(0), P[V].max(0)
    # the Draugr head, scaled about its eye point to FIT x the old face width
    fg = next(g for g in d.groups if g.name == DONOR_GROUP)
    dP = d.positions()
    DV = sorted({i for t in fg.tris for i in t})
    d0, d1 = dP[DV].min(0), dP[DV].max(0)
    opts = spec[3] if len(spec) > 3 else {}
    nohelm = opts.get("nohelm", False)
    # bareheaded: the skull shows whole, so natural size and depth; under a helmet it is fitted to the old face
    s = 1.0 if nohelm else FIT * (f1[0] - f0[0]) / (d1[0] - d0[0])
    zs = 1.0 if nohelm else ZS
    pivot = np.array([(d0[0] + d1[0]) / 2, EYE, d1[2]])
    eye_t = f0[1] + 0.55 * (f1[1] - f0[1]) if mode == "cut" else f0[1] + 0.47 * (f1[1] - f0[1])
    target = np.array([(f0[0] + f1[0]) / 2, eye_t, f1[2] + DZ])
    # bareheaded shrink (user 2026-12-11 "make the head smaller"): about the placed skull's bottom centre, so it stays
    # seated on the collar
    k_bare = BARE if nohelm else 1.0
    base = target + s * (np.array([(d0[0] + d1[0]) / 2, d0[1], (d0[2] + d1[2]) / 2]) - pivot) * np.array([1, 1, zs])
    print(f"  {name}: scale {s * k_bare:.3f}, head to {np.round(target, 3)}")
    # attachment UVs -> top-left quadrant
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4
    att = {i for g in m.groups for t in g.tris for i in t if struct.unpack_from("<2f", rest, uv0 + 8 * i)[0] >= 0.5}
    for i in att:
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        struct.pack_into("<2f", rest, uv0 + 8 * i, 0.5 + (u - 0.5) / 2, min(max(v, 0.0), 1.0) / 2)
    m.rest = bytes(rest)
    arrays = [bytearray() for _ in m.strides]
    for i in DV:
        parts = d.vertex_bytes(i)
        u, v = struct.unpack_from("<2f", parts[0])
        x = 2 * u if u < 0.5 else 2 * u - 1
        parts[0] = struct.pack("<2f", *hd_uv(x, v))
        p = np.array(struct.unpack_from("<3f", parts[2]))
        q = s * (p - pivot)
        q[2] *= zs                          # the Draugr skull is deeper than an elf head: flatten it front-to-back
        parts[2] = struct.pack("<3f", *(base + k_bare * (target + q - base)))
        for k in range(len(arrays)):
            arrays[k] += parts[k]
    first = m.append_vertices([bytes(a) for a in arrays], len(DV))
    remap = {v: first + k for k, v in enumerate(DV)}
    head = [tuple(remap[i] for i in t) for t in fg.tris]
    if opts.get("neck"):
        # the Draugr neck piece at its natural place (same rig), unscaled: covers the bare neck stub the helmet hid
        # (user 2026-12-11 "cover the red neck stub on the dark elves")
        ng = next(g for g in d.groups if g.cat.lower() == "neck")
        NV = sorted({i for t in ng.tris for i in t})
        narr = [bytearray() for _ in m.strides]
        for i in NV:
            parts = d.vertex_bytes(i)
            u, v = struct.unpack_from("<2f", parts[0])
            x = 2 * u if u < 0.5 else 2 * u - 1
            parts[0] = struct.pack("<2f", *hd_uv(x, v))
            for k in range(len(narr)):
                narr[k] += parts[k]
        nfirst = m.append_vertices([bytes(a) for a in narr], len(NV))
        nmap = {v: nfirst + k for k, v in enumerate(NV)}
        head += [tuple(nmap[i] for i in t) for t in ng.tris]
    def hide(g):
        t0 = g.tris[0]
        g.tris = [(t0[0], t0[0], t0[0])]
    hidden = []
    if nohelm:          # helmet groups, and anything wholly above the brow that rides on them (feathers, gems)
        for g in m.groups:
            if g in groups or len(g.tris) <= 1:
                continue
            V = sorted({i for t in g.tris for i in t})
            if g.cat.lower() in opts.get("hide", []) or P[V, 1].min() > 0.78:
                hidden.append(g.name)
                hide(g)
        print(f"  {name}: helmet off, hidden {len(hidden)} groups: {sorted(set(hidden))}")
    for g in groups:
        if mode == "cut":
            # bareheaded: the whole group was face + helmet, so only the skull is left
            g.tris = list(head) if nohelm else [t for t in g.tris if tuple(t) not in cuts[g.name]] + head
        else:
            g.tris = list(head)
    if mode == "mask":
        for g in m.groups:
            if g.cat.lower() in spec[2] and len(g.tris) > 1:
                hide(g)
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
    ht, hn = (hd_crop(dt, True), hd_crop(dn, False)) if write else (None, None)
    out = {}
    for t, n in sorted(set(rows)):
        base = os.path.basename(t).replace(".texture", "").replace(".tga", "")
        nt, nn = f"{OUT}/textures/{base}_draugrhead_att.texture", f"{OUT}/textures/{base}_draugrhead_att_nm.texture"
        out[(t, n)] = (nt, nn)
        if write:
            hdr = texio.load(lp(t))[1]
            a = Image.new("RGBA", (2 * Q, 2 * Q), (0, 0, 0, 0))
            a.paste(tex(lp(t)), (0, 0)); a.paste(dt, (Q, 0)); a.paste(ht, HD_AT)
            save_tc(lp(nt), a, hdr)
            b = Image.new("RGBA", (2 * Q, 2 * Q), (128, 128, 255, 0))
            b.paste(tex(lp(n), normal=True), (0, 0)); b.paste(dn, (Q, 0)); b.paste(hn, HD_AT)
            save_tc(lp(nn), b, hdr)
    return out


def main(write):
    if not os.path.exists(ORIG):
        shutil.copy2(MDB, ORIG)
    orig = {e.name.lower(): e for e in mdb.parse_text(Path(ORIG).read_text(encoding=mdb.ENCODING)).entries}
    db = mdb.parse_text(Path(MDB).read_text(encoding=mdb.ENCODING))
    de = {e.name.lower(): e for e in mdb.parse_text(Path(sp("unit_models/battle_models.modeldb")).read_text(
        encoding=mdb.ENCODING)).entries}[DONOR]
    d = guns_mesh.Mesh(sp(de.lods[0][0]))
    meshes = {}
    for n, spec in TARGETS.items():
        e = orig[n]
        src = e.lods[0][0]
        assert all(l == src for l, _ in e.lods), (n, e.lods)
        print(n, src)
        meshes[n] = build_mesh(n, src, spec, d, write)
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
    if not write:
        return
    db.entries = [new.get(x.name.lower(), x) for x in db.entries]
    tmp = MDB + ".tmp"
    Path(tmp).write_text(db.to_text(), encoding=mdb.ENCODING)
    chk = {x.name.lower(): x for x in mdb.parse_text(Path(tmp).read_text(encoding=mdb.ENCODING)).entries}
    assert all(chk[n].lods[0][0] == meshes[n] for n in TARGETS) and len(chk) == len(db.entries)
    os.replace(tmp, MDB)
    print("library modeldb:", len(chk), "entries")


if __name__ == "__main__":
    main("--apply" in sys.argv)
