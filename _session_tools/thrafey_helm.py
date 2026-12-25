"""User 2026-12-11: the TESTWUP vampires wear Thrafey's helmet ("swap everything to Thrafey's head/helmet, only the
vampires"); replaces the Draugr-head grafts of draugrhead.py on these units (that tool is retired for them).

vampire_khulari, vampire_montalion, vampire_vraseth, vampire_garlythi: their own vampire heads and hair (originals),
every group of their helmet category gets Thrafey's HelmThrafey geometry instead. All five models share the rig and
the vp_tx sheet (body and attachment), so the helmet's vertices go in byte for byte, UVs untouched; textures stay.
Originals come from the library modeldb backup .before_draugrhead (pristine), so reruns are clean.
Run with the toolkit runtime: ../../Medieval2-GUI-Toolkit/runtime/python.exe thrafey_helm.py [--apply]"""
import os, sys
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "me_build"), os.path.join(HERE, "..", "..", "Medieval2-GUI-Toolkit")]
import guns_mesh
from unittransfer import modeldb as mdb

LIB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "UnitLibrary", "TESTWUP_Enhanced", "data"))
MDB = os.path.join(LIB, "unit_models", "battle_models.modeldb")
ORIG = MDB + ".before_draugrhead"
OUT = "unit_models/_Units/undead/thrafeyhelm"
DONOR, DONOR_GROUP = "vampire_thrafey", "HelmThrafey"
TARGETS = ["vampire_khulari", "vampire_montalion", "vampire_vraseth", "vampire_garlythi", "vampire_thrafey"]
# user 2026-12-11 "remove the helmet variants from vampires where there is no helmet": the officer vampire_general wears
# no helmet; of his four Vampire_Heads variants 03 (silver mask) and 04 (gold mask) are masks -> they show heads 01/02
NOMASK = {"vampire_general": {"VampireHead_03": "VampireHead_01", "VampireHead_04": "VampireHead_02"}}


def lp(rel):
    return os.path.join(LIB, *rel.split("/"))


def build(src, d, write):
    m = guns_mesh.Mesh(lp(src))
    assert m.tobytes() == open(lp(src), "rb").read(), src
    helms = [g for g in m.groups if "helm" in g.cat.lower() and len(g.tris) > 1]
    assert helms, (src, [g.cat for g in m.groups])
    # in battle the helmet is just one more head variant (user screenshot 2026-12-11: Khulari soldiers bare-headed,
    # masked or helmeted) -> every head and hair variant becomes the helmet too
    helms += [g for g in m.groups if g.cat in ("Vampire_Heads", "Vampire_Hair")]
    fg = next(g for g in d.groups if g.name == DONOR_GROUP)
    V = sorted({i for t in fg.tris for i in t})
    arrays = [bytearray() for _ in m.strides]
    for i in V:
        for k, part in enumerate(d.vertex_bytes(i)):
            arrays[k] += part
    first = m.append_vertices([bytes(a) for a in arrays], len(V))
    remap = {v: first + k for k, v in enumerate(V)}
    tris = [tuple(remap[i] for i in t) for t in fg.tris]
    for g in helms:
        g.tris = list(tris)
    assert m.N < 65536
    dst = f"{OUT}/{os.path.splitext(os.path.basename(src))[0].replace('_lod0', '')}_thrafeyhelm_lod0.mesh"
    print(f"{os.path.basename(src)}: {[g.cat + '/' + g.name for g in helms]} -> HelmThrafey ({len(tris)} tris)")
    if write:
        os.makedirs(os.path.dirname(lp(dst)), exist_ok=True)
        m.save(lp(dst))
        assert guns_mesh.Mesh(lp(dst)).N == m.N
    return dst


def build_nomask(src, swap, write, d):
    """mask heads -> bare heads, and (user 2026-12-11 "helmetless variants are still there") Thrafey's helmet into
    every Vampire_Hair group: the officer has no helmet group of his own, groups are never added"""
    m = guns_mesh.Mesh(lp(src))
    assert m.tobytes() == open(lp(src), "rb").read(), src
    by = {g.name: g for g in m.groups}
    for a, b in swap.items():
        by[a].tris = list(by[b].tris)
    fg = next(g for g in d.groups if g.name == DONOR_GROUP)
    V = sorted({i for t in fg.tris for i in t})
    arrays = [bytearray() for _ in m.strides]
    for i in V:
        for k, part in enumerate(d.vertex_bytes(i)):
            arrays[k] += part
    first = m.append_vertices([bytes(a) for a in arrays], len(V))
    remap = {v: first + k for k, v in enumerate(V)}
    hair = [g for g in m.groups if g.cat in ("Vampire_Hair", "Vampire_Heads")]     # every head variant = helmet
    assert hair, src
    for g in hair:
        g.tris = [tuple(remap[i] for i in t) for t in fg.tris]
    dst = f"{OUT}/{os.path.splitext(os.path.basename(src))[0].replace('_lod0', '')}_nomask_lod0.mesh"
    print(f"{os.path.basename(src)}: {swap}")
    if write:
        os.makedirs(os.path.dirname(lp(dst)), exist_ok=True)
        m.save(lp(dst))
    return dst


def main(write):
    orig = {e.name.lower(): e for e in mdb.parse_text(Path(ORIG).read_text(encoding=mdb.ENCODING)).entries}
    db = mdb.parse_text(Path(MDB).read_text(encoding=mdb.ENCODING))
    de = orig[DONOR]
    d = guns_mesh.Mesh(lp(de.lods[0][0]))
    assert d.strides == guns_mesh.Mesh(lp(orig[TARGETS[0]].lods[0][0])).strides
    new = {}
    for n in TARGETS:
        e = orig[n]
        src = e.lods[0][0]
        assert all(l == src for l, _ in e.lods), e.lods
        assert {t.texture for t in e.main_textures + e.attach_textures} == \
               {t.texture for t in de.main_textures + de.attach_textures}, (n, "not on Thrafey's sheet")
        mesh = build(src, d, write)
        ne = mdb.parse_entry(mdb.rewrite_paths_indexed(e.raw, {i: mesh for i in range(len(e.lods))},
                                                       pad=e.first_entry_pad))
        ne.first_entry_pad = e.first_entry_pad
        new[n] = ne
    new.setdefault(DONOR, orig[DONOR])           # Thrafey: his own helmet into his head/hair variants too
    for n, swap in NOMASK.items():
        e = orig[n]
        src = e.lods[0][0]
        mesh = build_nomask(src, swap, write, d)
        ne = mdb.parse_entry(mdb.rewrite_paths_indexed(e.raw, {i: mesh for i, (l, _) in enumerate(e.lods) if l == src},
                                                       pad=e.first_entry_pad))
        ne.first_entry_pad = e.first_entry_pad
        new[n] = ne
    if not write:
        return
    db.entries = [new.get(x.name.lower(), x) for x in db.entries]
    tmp = MDB + ".tmp"
    Path(tmp).write_text(db.to_text(), encoding=mdb.ENCODING)
    chk = {x.name.lower(): x for x in mdb.parse_text(Path(tmp).read_text(encoding=mdb.ENCODING)).entries}
    assert all("thrafeyhelm" in chk[n].lods[0][0] for n in TARGETS) and len(chk) == len(db.entries)
    assert all("nomask" in chk[n].lods[0][0] for n in NOMASK)
    os.replace(tmp, MDB)
    print("library modeldb:", len(chk), "entries")


if __name__ == "__main__":
    main("--apply" in sys.argv)
