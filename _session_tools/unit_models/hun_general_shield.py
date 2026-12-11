"""UnitLibrary/ROC_LMA_IX: hun_general carries hun_captain's small shield instead of his pavise (user 2026-12-05).

The old shield (left-forearm triangles of group pavese-1, which also holds the helmet plume) sits on the general's attachment sheets, one per faction; the captain's shield art
is on the captain's BODY sheet. The general's body sheet (austrian_gothic_noble) is the same for all 10
factions, so the shield's texture islands are packed 1:1 into free texels of a COPY of that body sheet (and its
normal map) and the new vertices get body-half UVs u = x/(2W), v = y/H. The pavise group keeps its place and
category, its triangles become the captain's shield (vertices appended, shifted by the left-forearm offset).
New files: hun_general_hunshield_lod0.mesh + *_hunshield.texture; the modeldb entry is pointed at them.
Run with the GUI Toolkit runtime python. Idempotent: always builds from the original files.
"""
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh  # noqa: E402
import texio  # noqa: E402
import modeldb as mdbt  # noqa: E402

D = Path(r"C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/UnitLibrary/ROC_LMA_IX/data")
GEN_MESH = "unit_models/_units/hungary/gothic_general_lod0.mesh"
CAP_MESH = "unit_models/_units/hungary/hungarian_captain_lod0.mesh"
GEN_BODY = "unit_models/_Units/austria/textures/austrian_gothic_noble.texture"
GEN_NORM = "unit_models/_Units/austria/textures/gothic_armour_noble_normal.texture"
CAP_BODY = "unit_models/_units/hungary/textures/hungarian_bodyguard_ug1.texture"
CAP_NORM = "unit_models/_units/hungary/textures/hungarian_bodyguard_ug1_normal.texture"
OUT_MESH = "unit_models/_units/hungary/hun_general_hunshield_lod0.mesh"
OUT_BODY = "unit_models/_units/hungary/textures/austrian_gothic_noble_hunshield.texture"
OUT_NORM = "unit_models/_units/hungary/textures/gothic_armour_noble_normal_hunshield.texture"
LHAND = 15        # left forearm bone: both shields hang on it
PAD = 3


def islands(tris, px):
    isl = []
    for t in tris:
        p = px[list(t)]
        isl.append([p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max(), set(t)])
    merged = True
    while merged:
        merged, out = False, []
        while isl:
            r = isl.pop()
            i = 0
            while i < len(isl):
                q = isl[i]
                if not (q[0] > r[2] + 2 or q[2] < r[0] - 2 or q[1] > r[3] + 2 or q[3] < r[1] - 2):
                    r = [min(r[0], q[0]), min(r[1], q[1]), max(r[2], q[2]), max(r[3], q[3]), r[4] | q[4]]
                    isl.pop(i)
                    merged = True
                else:
                    i += 1
            out.append(r)
        isl = out
    return isl


def main():
    gm, cm = Mesh(str(D / GEN_MESH)), Mesh(str(D / CAP_MESH))
    for m, p in ((gm, GEN_MESH), (cm, CAP_MESH)):
        assert m.tobytes() == (D / p).read_bytes(), p
    assert gm.strides == cm.strides, (gm.strides, cm.strides)

    pav = [g for g in gm.groups if g.name == "pavese-1"][0]
    shd = [g for g in cm.groups if g.name == "shield_1"][0]
    need = sorted({i for t in shd.tris for i in t})

    CUV = np.frombuffer(cm.array(0), "<f4").reshape(-1, 2)
    assert CUV[need, 0].max() < 0.5, "captain shield must be on the body half"
    cbody, _ = texio.load(D / CAP_BODY)
    cnorm, _ = texio.load(D / CAP_NORM)
    gbody, hdr = texio.load(D / GEN_BODY)
    gnorm, hdr_n = texio.load(D / GEN_NORM)
    CW, CH = cbody.size
    GW, GH = gbody.size
    if cnorm.size != (CW, CH):
        cnorm = cnorm.resize((CW, CH), Image.LANCZOS)
    if gnorm.size != (GW, GH):
        raise SystemExit(f"general normal map {gnorm.size} != body {gbody.size}")
    # captain texels are scaled to the general's sheet density
    sc = GW / CW
    cpx = np.stack([2 * CUV[:, 0] * CW, CUV[:, 1] * CH], 1)
    isl = islands(shd.tris, cpx)

    # free texels on the general's body half: nothing of the general (pavise excluded) maps there
    GUV = np.frombuffer(gm.array(0), "<f4").reshape(-1, 2)
    cov = Image.new("L", (GW, GH), 0)
    dr = ImageDraw.Draw(cov)
    for g in gm.groups:
        if g is pav:
            continue
        for t in g.tris:
            uv = GUV[list(t)]
            if (uv[:, 0] < 0.5).all():
                dr.polygon([(2 * u * GW, v * GH) for u, v in uv], fill=255, outline=255)
    cov = np.array(cov) > 0
    grow = cov.copy()
    for dy in range(-6, 7, 2):
        for dx in range(-6, 7, 2):
            grow |= np.roll(np.roll(cov, dy, 0), dx, 1)
    free = ~grow
    print(f"general body sheet {GW}x{GH}: {free.mean():.1%} free")

    place = {}
    for r in sorted(isl, key=lambda r: -(r[3] - r[1])):
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        w, h = max(1, round((sx1 - sx0) * sc)), max(1, round((sy1 - sy0) * sc))
        spot = None
        for y in range(0, GH - h, 2):
            for x in range(0, GW - w, 2):
                if free[y:y + h, x:x + w].all():
                    spot = (x, y)
                    break
            if spot:
                break
        assert spot, ("no room for shield island", w, h)
        dx, dy = spot
        free[dy:dy + h, dx:dx + w] = False
        gbody.paste(cbody.crop((sx0, sy0, sx1, sy1)).resize((w, h), Image.LANCZOS), (dx, dy))
        gnorm.paste(cnorm.crop((sx0, sy0, sx1, sy1)).resize((w, h), Image.LANCZOS), (dx, dy))
        for v in r[4]:
            place[v] = (sx0, sy0, dx, dy)
    print(f"shield: {len(isl)} texture islands packed")

    # left-forearm offset between the two bodies
    GB, CB = gm.bone_idx(), cm.bone_idx()
    GP, CP = gm.positions(), cm.positions()
    delta = (GP[GB[:, 2] == LHAND].mean(0) - CP[CB[:, 2] == LHAND].mean(0)).astype("<f4")
    print("forearm delta", delta.round(3))

    arrays = [bytearray() for _ in range(cm.narr)]
    for v in need:
        parts = cm.vertex_bytes(v)
        sx0, sy0, dx, dy = place[v]
        px, py = cpx[v]
        nx, ny = dx + (px - sx0) * sc, dy + (py - sy0) * sc
        parts[0] = np.array([nx / (2.0 * GW), ny / GH], "<f4").tobytes()
        pos = np.frombuffer(parts[2], "<f4") + delta
        parts[2] = pos.astype("<f4").tobytes()
        for i in range(cm.narr):
            arrays[i] += parts[i]
    first = gm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    assert gm.N < 65536
    # the group also carries the helmet plume (head bone): keep every triangle not on the left forearm
    plume = [t for t in pav.tris if not any(GB[i, 2] == LHAND for i in t)]
    print(f"pavese-1: {len(pav.tris) - len(plume)} shield tris replaced, {len(plume)} plume tris kept")
    pav.tris = plume + [tuple(remap[i] for i in t) for t in shd.tris]

    gm.save(str(D / OUT_MESH))
    r = Mesh(str(D / OUT_MESH))
    assert r.tobytes() == (D / OUT_MESH).read_bytes()
    assert max(max(t) for g in r.groups for t in g.tris) < r.N
    texio.save(D / OUT_BODY, gbody, hdr)
    texio.save(D / OUT_NORM, gnorm, hdr_n)
    print("wrote", OUT_MESH, OUT_BODY, OUT_NORM)

    # modeldb: hun_general -> new mesh + body/normal copies (all factions)
    dbp = D / "unit_models" / "battle_models.modeldb"
    raw = dbp.read_bytes()
    t = raw.decode("latin-1")
    count, _span, entries = mdbt.parse(t)
    e = [x for x in entries if x["name"] == "hun_general"][0]
    s0, s1 = e["span"]
    old = t[s0:s1]
    e = dict(e)
    e["lods"] = [(OUT_MESH, d) for _p, d in e["lods"]]
    e["tex"] = [(f, OUT_BODY if a.lower() == GEN_BODY.lower() else a,
                 OUT_NORM if b.lower() == GEN_NORM.lower() else b, c) for f, a, b, c in e["tex"]]
    new = mdbt.emit(e)
    if "\r\n" not in old:
        new = new.replace("\r\n", "\n")
    # keep what followed the entry (separator) exactly
    t2 = t[:s0] + new.rstrip("\r\n") + t[s1:]
    mdbt.parse(t2)
    bk = dbp.with_suffix(".modeldb.before_hunshield")
    if not bk.exists():
        bk.write_bytes(raw)
    dbp.write_bytes(t2.encode("latin-1"))
    print("modeldb entry hun_general updated")


if __name__ == "__main__":
    main()
