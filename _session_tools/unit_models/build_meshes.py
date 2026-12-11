"""Build the two experimental meshes into a staging dir.
usage: python build_meshes.py <SS6.3/data/unit_models/_Units> <out_dir>"""
import sys, os, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def degenerate(g):
    v = g.tris[0][0]
    g.tris = [(v, v, v)]


# ---------------- 1. sword-only knight (pl_armats + pl_armats_ug1, 3 LODs each) ----------------
for src_name, out_name, lod in [(s, o, l) for s, o in (("armats", "men_at_arms_sword"), ("armats_ug1", "men_at_arms_sword_ug1")) for l in range(3)]:
    m = Mesh(os.path.join(SRC, f"EN_Pplate_Plate/{src_name}_lod{lod}.mesh"))
    lances = swords = 0
    for g in m.groups:
        if g.cat.startswith("primaryactive"):
            g.cat = "nolance"; degenerate(g); lances += 1
        elif g.cat.startswith("secondaryactive"):
            g.cat = "primaryactive" + g.cat[len("secondaryactive"):]; swords += 1
    assert lances == 21 and swords == 6, (lances, swords)
    m.save(os.path.join(OUT, f"{out_name}_lod{lod}.mesh"))
    print(f"{out_name} lod{lod}: {lances} lance groups disabled, {swords} sword groups -> primary")

# ---------------- 2. gondor infantry with arquebus ----------------
gm = Mesh(os.path.join(SRC, "NGU/swordsmen_lod0.mesh"))
hm = Mesh(os.path.join(SRC, "warhammer/empire/model/Handgunners/Handgunners_lod0.mesh"))
assert gm.narr == hm.narr == 7
HB = hm.bone_idx()

gun = [g for g in hm.groups if g.name == "svet_prost_1"][0]
hsword = [g for g in hm.groups if g.name == "sword_1"][0]
slung_tris = [t for t in hsword.tris if all(HB[i, 2] == 5 for i in t)]   # torso-bound = gun on the back
need = sorted({i for t in gun.tris for i in t})
remap = {}

# offset so the gun grip matches the gondor right hand
DELTA = np.array([0.853 - 0.874, 0.475 - 0.474, -0.002 - 0.009], dtype='<f4')

# M2TW UV RULE (found the hard way): a vertex with u < 0.5 samples the BODY texture at (2u, v);
# u >= 0.5 samples the ATTACHMENT texture at (2u - 1, v). So "which sheet" is decided per vertex by u.
# The gun's art is on the Ostland attachment sheet (its u >= 0.5). We copy the gondor attachment sheet,
# pack the gun's texture islands 1:1 into texels nothing else uses, and write u = 0.5 + x/2048, v = y/1024.
# Every original gondor vertex keeps its original UV, and the original gondor body texture is used.
import texio
from PIL import Image
HUV = np.frombuffer(hm.array(0), '<f4').reshape(-1, 2)
assert HUV[need, 0].min() >= 0.5, "gun must come from the attachment half"
SW, SH = 2048, 1024                     # Ostland attachment sheet size


def src_px(uv):                         # Ostland attachment-sheet pixel for an attachment-half UV
    return np.array([(2 * uv[..., 0] - 1) * SW, uv[..., 1] * SH]).T


isl = []
for t in gun.tris:
    p = src_px(HUV[list(t)])
    isl.append([p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max(), {*t}])
merged = True
while merged:
    merged = False; out = []
    while isl:
        r = isl.pop(); i = 0
        while i < len(isl):
            q = isl[i]
            if not (q[0] > r[2] + 2 or q[2] < r[0] - 2 or q[1] > r[3] + 2 or q[3] < r[1] - 2):
                r = [min(r[0], q[0]), min(r[1], q[1]), max(r[2], q[2]), max(r[3], q[3]), r[4] | q[4]]
                isl.pop(i); merged = True
            else:
                i += 1
        out.append(r)
    isl = out
gatt, hdr_g = texio.load(os.path.join(SRC, "NGU/attachments/soldiers_attachments_diff.texture"))
gnrm, _ = texio.load(os.path.join(SRC, "NGU/attachments/soldiers_attachments_norm.texture"))
oatt, _ = texio.load(os.path.join(SRC, "warhammer/empire/model/PROVINCES/attachmentsets/Att_ostland_infantry_diff.texture"))
onrm, _ = texio.load(os.path.join(SRC, "warhammer/empire/model/PROVINCES/attachmentsets/Att_ostland_infantry_norm.texture"))
assert gatt.size == (1024, 1024) and oatt.size == (SW, SH)
GW = 1024
free = np.array(gatt)[..., :3].max(-1) < 12
# never paste over attachment texels any original gondor triangle maps to (black can be real black art)
from PIL import ImageDraw as _D
cov = Image.new("L", (GW, GW), 0); _d = _D.Draw(cov)
GUV = np.frombuffer(gm.array(0), '<f4').reshape(-1, 2)
for g in gm.groups:
    for t in g.tris:
        uv = GUV[list(t)]
        if (uv[:, 0] >= 0.5).all():
            _d.polygon([((2 * u - 1) * GW, v * GW) for u, v in uv], fill=255, outline=255)
cov = np.array(cov) > 0
grow = cov.copy()
for dy in range(-6, 7, 2):
    for dx in range(-6, 7, 2):
        grow |= np.roll(np.roll(cov, dy, 0), dx, 1)
free &= ~grow
PAD = 3
place = {}
for r in sorted(isl, key=lambda r: -(r[3] - r[1])):
    sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
    sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
    w, h = sx1 - sx0, sy1 - sy0
    spot = None
    for y in range(0, GW - h, 4):
        for x in range(GW - w - 1, -1, -4):           # prefer the empty right side
            if free[y:y + h, x:x + w].all():
                spot = (x, y); break
        if spot:
            break
    assert spot, ("no room for gun island", w, h)
    dx, dy = spot
    free[dy:dy + h, dx:dx + w] = False
    gatt.paste(oatt.crop((sx0, sy0, sx1, sy1)), (dx, dy))
    gnrm.paste(onrm.crop((sx0, sy0, sx1, sy1)), (dx, dy))
    for v in r[4]:
        place[v] = (sx0, sy0, dx, dy)
print(f"gun: {len(isl)} texture islands packed into the gondor attachment sheet")
texio.save(os.path.join(OUT, "gondor_arq_att_diff.texture"), gatt, hdr_g)
texio.save(os.path.join(OUT, "gondor_arq_att_norm.texture"), gnrm, hdr_g)

arrays = [bytearray() for _ in range(7)]
for v in need:
    parts = hm.vertex_bytes(v)
    uv = np.frombuffer(parts[0], '<f4').copy()
    sx0, sy0, dx, dy = place[v]
    px, py = src_px(uv)
    uv = np.array([0.5 + (dx + px - sx0) / (2.0 * GW), (dy + py - sy0) / GW], '<f4')
    parts[0] = uv.tobytes()
    pos = np.frombuffer(parts[2], '<f4').copy()
    if HB[v, 2] == 12 or HB[v, 1] == 12:                                # hand-bound: shift to gondor grip
        pos = pos + DELTA
    parts[2] = pos.astype('<f4').tobytes()
    for i in range(7):
        arrays[i] += parts[i]

first = gm.append_vertices([bytes(x) for x in arrays], len(need))
for k, v in enumerate(need):
    remap[v] = first + k
assert gm.N < 65536

# Which texture sheet a group samples is hidden per-group data, and hair groups may also use a special
# material (the gun came out dark when it lived in a hair group). So only ORIGINAL WEAPON groups are used,
# both of which read the attachment sheet:
#   primary_1 (the old sword-in-hand group)  -> primaryactive0: the gun (packed into the attachment copy)
#   shield_1  (the old shield group)         -> secondaryactive0: the sword, original UVs
# No hair group is touched.
prim = [g for g in gm.groups if g.name == "primary_1"][0]
shield = [g for g in gm.groups if g.name == "shield_1"][0]
sword_tris = prim.tris
prim.cat, prim.name = "primaryactive0", "arquebus_1"
prim.tris = [tuple(remap[i] for i in t) for t in gun.tris]
shield.cat, shield.name = "secondaryactive0", "sword_secondary_1"
shield.tris = sword_tris

# no shield: hide the shield's forearm straps (the shield group itself now carries the sword)
for g in gm.groups:
    if g.cat == "shieldbelts":
        g.cat = "noshieldbelts"; degenerate(g)
assert not any(g.cat.startswith("shield") for g in gm.groups)

gm.save(os.path.join(OUT, "gondor_arquebusier_lod0.mesh"))
print(f"gondor: +{len(need)} verts (gun {len(gun.tris)} tris), N={gm.N}")

# self-check: reload
for f in os.listdir(OUT):
    if f.endswith(".mesh"):
        r = Mesh(os.path.join(OUT, f))
        assert r.tobytes() == open(os.path.join(OUT, f), 'rb').read()
        mx = max(max(t) for g in r.groups for t in g.tris)
        assert mx < r.N, (f, mx, r.N)
        print("  reload ok", f, "N", r.N, "groups", len(r.groups))
