"""Own banners + officers for three factions (user 2026-12-07):
  "NOLDOR should use NOLDOR banner and carriers - not lorien."
  "Variags shouldnt use Rhun Banners and officers"
  "dunland shouldnt use eriador officers and banners"

Models (graft code as build_faction_banners.py; that tool is NOT rerun, later tools added rows it would drop):
  banner_noldor   NEW  the high-elf flag bearer (highel_captain_early_flag) carrying the Noldor flag (noldor.png)
  banner_dunland  REBUILT on Dunland's own bearer (dunland_captain_early_flag) instead of Eriador's grafted body;
                  crow flag unchanged
  banner_variags  NEW  a Variag household warrior (me_khand_household_warblades) given the northern captain's pole +
                  wide cloth and sword (the hussar-bearer graft of unit_banners.py: forearm bent onto the pole,
                  bones 15/16 -> 14), shield + back banners hidden; flag = variags.png (variags_flag.py)
  variag_captain  NEW  me_khand_household_warblades as a captain (same mesh/textures, captain mounts)
Each banner shows its flag for its faction (+ commonwealth for Dunland, the Enedwaith protectorate) and merc; every
other owner gets the hidden-flag sheet (as every faction banner).

EDU officers:
  Noldor units:  lorien_captain_early_flag -> banner_noldor, lorien_captain -> high_elves_captain
  Dunland units: eriador_captain_early_flag -> dunland_captain_early_flag, eriador_captain -> dunland_captain
                 (Orthanc Guard keeps its Isengard officers)
  Variag units:  banner_rhun -> banner_variags, rhun_captain -> variag_captain, rhun_captain_early_flag dropped
Every officer model of a changed unit gets texture/attachment rows for all the unit's owners + merc (copied from its
first row) where it has none.

usage: python own_banners_2026_12_07.py [--apply] [--preview DIR]     (default: dry run, nothing written)
Backup: data/_backup_own_banners_2026-12-07 (modeldb, EDU; first run only)."""
import os, re, sys, struct, shutil
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from m2mesh import Mesh
from modeldb import parse, emit
import texio
import officer_flags_compose as compose
from build_officer_flags_lib import save_tc, rs, shade

APPLY = "--apply" in sys.argv
PREVIEW = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
P = lambda rel: os.path.join(SD, *rel.replace("\\", "/").split("/"))
FLAGS = os.path.join(HERE, "flag_sources", "factions")
REL = "unit_models/_Units/ss63_banners"
MODELDB, EDU = P("unit_models/battle_models.modeldb"), P("export_descr_unit.txt")
BK = P("_backup_own_banners_2026-12-07")
SRC_MODEL = "northern_captain_early_flag"
SRC_CLOTH = (202, 324, 401, 455)          # pole05's cloth on the captain's 512 attachment sheet
CLOTH_ASPECT = 1.748 / 0.994
SIZE, CR, RING, HAND = 2048, (144, 1036, 1904, 2036), 12, 14

CAPTAIN_GRAFT = {   # faction -> (its own flag bearer, the groups drawing its flag), as build_faction_banners.GRAFT
    "noldor": ("highel_captain_early_flag", ["high_flag"]),
    "dunland": ("dunland_captain_early_flag", ["pole_dale"]),
}
RIDER_GRAFT = {"variags": ("me_khand_household_warblades", "Attachments1", ("Shield", "Banner"))}
SHOW = {"noldor": {"noldor", "merc"}, "dunland": {"dunland", "commonwealth", "merc"}, "variags": {"variags", "merc"}}
CAPTAIN_NEW = {"variag_captain": "me_khand_household_warblades"}
SWAPS = {   # faction -> {old officer: new officer or None (drop)}
    "noldor": {"lorien_captain_early_flag": "banner_noldor", "lorien_captain": "high_elves_captain"},
    "dunland": {"eriador_captain_early_flag": "dunland_captain_early_flag", "eriador_captain": "dunland_captain"},
    "variags": {"banner_rhun": "banner_variags", "rhun_captain": "variag_captain", "rhun_captain_early_flag": None},
}

rd = lambda p: open(p, encoding="latin-1", newline="").read()


def load_rgba(rel):
    im, hdr = texio.load(P(rel))
    return im.convert("RGBA"), hdr


def tex_of(e, fac):
    t = next((x for x in e['tex'] if x[0].strip() == fac), e['tex'][0])
    a = next((x for x in e['att'] if x[0].strip() == fac), e['att'][0]) if e['att'] else None
    return t, a


def flag_piece(key, pw, ph):
    img = Image.open(os.path.join(FLAGS, key + ".png")).convert("RGBA")
    fa = img.width / img.height
    fw, fh = (pw, round(pw / fa)) if fa >= pw / ph else (round(ph * fa), ph)
    a = np.asarray(shade(compose.render({"kind": "flag"}, img, fw, fh, 0.0))).copy()
    a = np.pad(a, ((0, ph - fh), (0, pw - fw), (0, 0)), mode="edge")
    a[fh:, :, 3] = 0; a[:, fw:, 3] = 0
    return Image.fromarray(a, "RGBA")


def put_cloth(sheet, piece, rect, ring=RING):
    x0, y0, x1, y1 = rect
    p = rs(piece, (x1 - x0, y1 - y0))
    a = np.pad(np.asarray(p), ((ring, ring), (ring, ring), (0, 0)), mode="edge")
    sheet.paste(Image.fromarray(a, "RGBA"), (x0 - ring, y0 - ring))


st = rd(MODELDB)
count, cspan, SE = parse(st)
by = {e['name'].lower(): e for e in SE}
FACTIONS = [f.split(",")[0].strip() for f in re.findall(r'(?m)^faction\s+([^\r\n]+)', rd(P("descr_sm_factions.txt")))]
ALLF = FACTIONS + ["merc"]
src_e = by[SRC_MODEL]
src = Mesh(P(src_e['lods'][0][0]))
cap_att, _ = load_rgba(tex_of(src_e, "poland")[1][1])
cap_attn, _ = load_rgba(tex_of(src_e, "poland")[1][2])
g5 = [g for g in src.groups if g.name == "pole05"][0]
V5 = sorted({i for t in g5.tris for i in t})
cuv = np.frombuffer(src.array(0), "<f4").reshape(-1, 2)
in_cloth = lambda u, v: u >= .5 and SRC_CLOTH[0] - 3 <= (2 * u - 1) * 512 <= SRC_CLOTH[2] + 3 \
    and SRC_CLOTH[1] - 3 <= v * 512 <= SRC_CLOTH[3] + 3
WOOD = [v for v in V5 if not in_cloth(*cuv[v])]
cpos = src.positions()
cw = cpos[WOOD].mean(0); _, _, vt = np.linalg.svd(cpos[WOOD] - cw); PAX = vt[0]
notes = []


def pole_off(m, groups):
    """distance of the target's own pole wood from the captain's pole axis: 10th percentile of its flag groups' hand-bone
    vertices (the cloth hangs off the axis; the known-good Rhun/Eriador/Dale bearers give 0.05-0.14)"""
    bi = m.bone_idx(); pos = m.positions()
    vs = [i for g in m.groups if g.name in groups for t in g.tris for i in t if bi[i, 2] == HAND]
    if not vs:
        return None
    d = pos[vs] - cw
    return float(np.percentile(np.linalg.norm(d - np.outer(d @ PAX, PAX), axis=1), 10))


def scale_own_att(m, skip):
    """the target's own attachment UVs -> top-left quadrant of the 2048 sheet"""
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4
    attv = set()
    for g in m.groups:
        if g.name in skip:
            continue
        for tr in g.tris:
            p = [struct.unpack_from("<2f", rest, uv0 + 8 * i) for i in tr]
            if all(u >= 0.5 for u, v in p):
                fl = {int(np.floor(v)) for u, v in p}
                assert len(fl) == 1 or max(v for u, v in p) <= 1.0001, ("attachment triangle spans a wrap", p)
                attv |= set(tr)
    for i in attv:
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        v = v - np.floor(v) if v > 1.0001 or v < -0.0001 else v
        struct.pack_into("<2f", rest, uv0 + 8 * i, 0.5 + (u - 0.5) / 2, v / 2)
    m.rest = bytes(rest)


def append_pole(m):
    """append the captain's pole05: wood -> top-right quadrant (captain's sheet), cloth -> the CR rect; returns tris"""
    arrays = [bytearray() for _ in m.strides]
    for i in V5:
        parts = src.vertex_bytes(i)
        u, v = struct.unpack_from("<2f", parts[0])
        x, y = (2 * u - 1) * 512, v * 512
        if in_cloth(u, v):
            X = CR[0] + (x - SRC_CLOTH[0]) * (CR[2] - CR[0]) / (SRC_CLOTH[2] - SRC_CLOTH[0])
            Y = CR[1] + (y - SRC_CLOTH[1]) * (CR[3] - CR[1]) / (SRC_CLOTH[3] - SRC_CLOTH[1])
        else:
            X, Y = 1024 + x * 2, (v - np.floor(v)) * 512 * 2
        parts[0] = struct.pack("<2f", 0.5 + X / (2 * SIZE), Y / SIZE)
        for k in range(len(arrays)):
            arrays[k] += parts[k]
    first = m.append_vertices([bytes(x) for x in arrays], len(V5))
    remap = {v: first + k for k, v in enumerate(V5)}
    return [tuple(remap[i] for i in tr) for tr in g5.tris]


def append_sword(m):
    """the captain bearer's own sword (made for the flag skeletons), its UVs into the top-right quadrant"""
    gsw = [g for g in src.groups if g.cat == "primaryactive0"][0]
    VS = sorted({i for tr in gsw.tris for i in tr})
    arr = [bytearray() for _ in m.strides]
    for i in VS:
        parts = src.vertex_bytes(i)
        u, v = struct.unpack_from("<2f", parts[0])
        assert u >= 0.5, "captain sword not on the attachment sheet"
        parts[0] = struct.pack("<2f", 0.5 + (1024 + (2 * u - 1) * 1024) / (2 * SIZE), (v - np.floor(v)) * 1024 / SIZE)
        for k in range(len(arr)):
            arr[k] += parts[k]
    f2 = m.append_vertices([bytes(x) for x in arr], len(VS))
    rm = {v: f2 + k for k, v in enumerate(VS)}
    return [tuple(rm[i] for i in tr) for tr in gsw.tris]


def bend_forearm(m):
    """unit_banners.py hussar fix: the flag skeleton moves the whole left arm on bone 14; a T-pose forearm (15/16) is
    rotated about the elbow so the hand lands on the captain's grip on the pole, then 15/16 -> 14"""
    rest = bytearray(m.rest)
    bi = m.bone_idx(); wts = np.frombuffer(m.array(1), "<f4").reshape(-1, 2); Pm = m.positions()
    share = np.where(np.isin(bi[:, 2], (15, 16)), wts[:, 0], 0) + np.where(np.isin(bi[:, 1], (15, 16)), wts[:, 1], 0)
    fa = [i for i in range(m.N) if share[i] > 0]
    cb = src.bone_idx()
    cbody = sorted({i for g in src.groups if g.cat.lower() in ("body", "arms", "hands") for t in g.tris for i in t})
    carm = cpos[[v for v in cbody if cb[v, 2] == HAND]]
    hc = carm[carm[:, 2] > carm[:, 2].max() - 0.12].mean(0)
    G = cw + PAX * ((hc - cw) @ PAX)
    blend = [i for i in fa if 0.15 < share[i] < 0.85]
    E = Pm[blend].mean(0) if len(blend) >= 5 else Pm[[i for i in fa if Pm[i, 0] > Pm[fa, 0].max() - 0.03]].mean(0)
    hand = [i for i in fa if (bi[i, 2] == 16 and wts[i, 0] > 0.5) or (bi[i, 1] == 16 and wts[i, 1] > 0.5)]
    H = Pm[hand].mean(0)
    va, vb = (H - E) / np.linalg.norm(H - E), (G - E) / np.linalg.norm(G - E)
    axis = np.cross(va, vb); axis /= np.linalg.norm(axis); ang = np.arccos(np.clip(va @ vb, -1, 1))
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    rot = lambda t: np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
    ap = m.arr_offs[2] + 4
    for i in fa:
        R = rot(ang * min(1.0, share[i]))
        struct.pack_into("<3f", rest, ap + 12 * i, *(E + R @ (Pm[i] - E)))
        for arr_i in (4, 5, 6):                           # normal / tangent / binormal, bytes z,y,x
            if arr_i >= len(m.arr_offs):
                continue
            o = m.arr_offs[arr_i] + 4 + 4 * i
            n = np.array([rest[o + 2], rest[o + 1], rest[o]], np.float32) / 127.5 - 1
            q = np.clip(np.round((R @ n + 1) * 127.5), 0, 255).astype(int)
            rest[o + 2], rest[o + 1], rest[o] = int(q[0]), int(q[1]), int(q[2])
    ab = m.arr_offs[3] + 4
    moved = 0
    for i in range(m.N):
        for c in (1, 2):
            if rest[ab + 4 * i + c] in (15, 16):
                rest[ab + 4 * i + c] = HAND; moved += 1
    m.rest = bytes(rest)
    newH = np.mean([E + rot(ang * min(1.0, share[i])) @ (Pm[i] - E) for i in hand], axis=0)
    d = newH - cw
    notes.append(f"  forearm bent {np.degrees(ang):.0f} deg at the elbow {np.round(E, 2)}: hand {np.round(H, 2)} -> "
                 f"{np.round(newH, 2)} ({np.linalg.norm(d - (d @ PAX) * PAX):.3f} from the pole axis), {moved} refs 15/16 -> 14")


def sheets(fac, t, a, out):
    body, bh = load_rgba(t[1]); bn, _ = load_rgba(t[2])
    att0, ah = load_rgba(a[1]); attn0, _ = load_rgba(a[2])
    base = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    base.paste(rs(att0, (1024, 1024)), (0, 0)); base.paste(rs(cap_att, (1024, 1024)), (1024, 0))
    nbase = Image.new("RGBA", (SIZE, SIZE), (128, 128, 255, 0))
    nbase.paste(rs(attn0, (1024, 1024)), (0, 0)); nbase.paste(rs(cap_attn, (1024, 1024)), (1024, 0))
    ph = 600; pw = round(ph * CLOTH_ASPECT)
    flag = base.copy(); put_cloth(flag, flag_piece(fac, pw, ph), CR)
    hidden = base.copy()
    hidden.paste(Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)), (1024, 0))
    hidden.paste(Image.new("RGBA", (CR[2] - CR[0] + 2 * RING, CR[3] - CR[1] + 2 * RING), (0, 0, 0, 0)), (CR[0] - RING, CR[1] - RING))
    files = {f"{out}/body.texture": (rs(body, (SIZE, SIZE)), bh), f"{out}/body_normal.texture": (rs(bn, (SIZE, SIZE)), bh),
             f"{out}/att_normal.texture": (nbase, ah), f"{out}/att_{fac}.texture": (flag, ah),
             f"{out}/att_hidden.texture": (hidden, ah)}
    if PREVIEW:
        flag.resize((1024, 1024)).save(os.path.join(PREVIEW, f"banner_{fac}_att.png"))
    return files, t[3]


def entry(fac, out, mesh_rel, lods_from, mounts, sprite):
    show = SHOW[fac]
    return {'name': f"banner_{fac}", 'flag': lods_from['flag'] if re.fullmatch(r'\d+', lods_from['flag']) else '1',
            'lods': [(mesh_rel, d) for _, d in lods_from['lods'][:1]],
            'tex': [(f, f"{out}/body.texture", f"{out}/body_normal.texture", sprite) for f in ALLF],
            'att': [(f, f"{out}/att_{fac}.texture" if f in show else f"{out}/att_hidden.texture", f"{out}/att_normal.texture", 0)
                    for f in ALLF],
            'mounts': [dict(x) for x in mounts], 'torch': list(lods_from['torch'])}


writes = {}            # rel path -> (img, hdr) / ("mesh", Mesh)
new_entries = []
for fac, (model, groups) in CAPTAIN_GRAFT.items():
    e = by[model]
    t, a = tex_of(e, fac)
    m = Mesh(P(e['lods'][0][0]))
    off = pole_off(m, groups)
    assert off is not None and off < 0.15, (fac, "own pole off the captain's pole axis", off)
    scale_own_att(m, groups)
    tris = append_pole(m)
    for g in m.groups:
        if g.name in groups:
            g.tris = list(tris)
    assert m.N < 65536
    out = f"{REL}/{fac}"
    mesh_rel = f"{out}/banner_{fac}_lod0.mesh"
    files, sprite = sheets(fac, t, a, out)
    writes.update(files); writes[mesh_rel] = ("mesh", m)
    new_entries.append(entry(fac, out, mesh_rel, e, e['mounts'], sprite))
    notes.append(f"banner_{fac}: graft on {model} (own pole {off:.3f} from the captain's axis), flag {fac}.png, "
                 f"shown for {sorted(SHOW[fac])}")

for fac, (model, host_cat, hide) in RIDER_GRAFT.items():
    e = by[model]
    t, a = tex_of(e, fac)
    m = Mesh(P(e['lods'][0][0]))
    scale_own_att(m, ())
    notes.append(f"banner_{fac}: rider graft on {model}")
    bend_forearm(m)
    pole = append_pole(m)
    sword = append_sword(m)
    cats = {}
    for g in m.groups:
        cats.setdefault(g.cat, []).append(g)
    assert len(cats[host_cat]) == 1, (host_cat, [g.name for g in cats[host_cat]])
    cats[host_cat][0].tris = list(cats[host_cat][0].tris) + pole
    for g in cats.get("primaryactive0", []):
        g.tris = list(sword)
    for c in hide:
        for g in cats.get(c, []):
            g.cat = "no" + c.lower(); g.tris = [g.tris[0][:1] * 3]
    assert m.N < 65536
    out = f"{REL}/{fac}"
    mesh_rel = f"{out}/banner_{fac}_lod0.mesh"
    files, sprite = sheets(fac, t, a, out)
    writes.update(files); writes[mesh_rel] = ("mesh", m)
    new_entries.append(entry(fac, out, mesh_rel, e, src_e['mounts'], sprite))
    notes.append(f"  pole into '{host_cat}', captain's sword in hand, hidden {hide}; shown for {sorted(SHOW[fac])}")

CAP_MOUNTS = lambda own: [
    {'type': 'None', 'pskel': own['pskel'], 'sskel': '', 'pri': list(own['pri']), 'sec': []},
    {'type': 'horse', 'pskel': 'MTW2_HR_Sword', 'sskel': '', 'pri': list(own['pri']), 'sec': []},
    {'type': 'elephant', 'pskel': 'MTW2_Elephant_Crew', 'sskel': '', 'pri': ['MTW2_Sword_Primary'], 'sec': []},
    {'type': 'camel', 'pskel': 'MTW2_HR_Sword', 'sskel': '', 'pri': list(own['pri']), 'sec': []}]
for name, model in CAPTAIN_NEW.items():
    e = by[model]
    new_entries.append({'name': name, 'flag': e['flag'], 'lods': list(e['lods']), 'tex': list(e['tex']),
                        'att': list(e['att']), 'mounts': CAP_MOUNTS(e['mounts'][0]), 'torch': list(e['torch'])})
    notes.append(f"{name}: {model} as a captain, mounts None/horse/elephant/camel")

# ---------------- EDU ----------------
edu = rd(EDU)
nl = "\r\n" if "\r\n" in edu else "\n"
users = {}          # officer model -> set of owners (+merc)
changed = 0
pieces, last = [], 0
for mt in re.finditer(r'(?ms)^type\s+[^\r\n]+\r?\n.*?(?=^type\s|\Z)', edu):
    b = mt.group(0)
    om = re.search(r'(?m)^ownership\s+([^\r\n]+)', b)
    own = [x.strip() for x in om.group(1).split(",") if x.strip()] if om else []
    fac = next((f for f in SWAPS if own and own[0] == f), None)
    nb = b
    if fac:
        def sub(x):
            name = x.group(2)
            if name not in SWAPS[fac]:
                return x.group(0)
            new = SWAPS[fac][name]
            return "" if new is None else x.group(1) + new + x.group(3)
        nb = re.sub(r'(?m)^(officer\s+)(\S+)([^\r\n]*\r?\n)', sub, b)
        if nb != b:
            changed += 1
            for o in re.findall(r'(?m)^officer\s+(\S+)', nb):
                users.setdefault(o.lower(), set()).update(own + ["merc"])
    pieces.append(edu[last:mt.start()]); pieces.append(nb); last = mt.end()
pieces.append(edu[last:])
edu2 = "".join(pieces)
notes.append(f"EDU: officers swapped on {changed} units")
for fac, sw in SWAPS.items():
    left = [o for o in sw if re.search(r'(?ms)^ownership\s+%s\b[^\r\n]*\r?\n(?:(?!^type\s).)*^officer\s+%s\s' % (fac, re.escape(o)), edu2)]
    assert not left, (fac, "still carries", left)

# ---------------- modeldb ----------------
new_names = {x['name'] for x in new_entries}
patched = {}
for o, owners in sorted(users.items()):
    if o in new_names:
        continue
    e = by[o]
    have = {x[0].strip() for x in e['tex']}
    miss = [f for f in sorted(owners) if f not in have]
    if miss:
        e2 = dict(e)
        e2['tex'] = list(e['tex']) + [(f,) + tuple(e['tex'][0][1:]) for f in miss]
        if e['att']:
            e2['att'] = list(e['att']) + [(f,) + tuple(e['att'][0][1:]) for f in miss]
        patched[o] = e2
        notes.append(f"modeldb {o}: rows added for {miss}")
drop = [by[n.lower()] for n in new_names if n.lower() in by]          # rebuilt (banner_dunland) or rerun
body = st
for e in sorted(drop + [by[o] for o in patched], key=lambda e: -e['span'][0]):
    s, t2 = e['span']
    if e['name'].lower() in patched:
        body = body[:s] + emit(patched[e['name'].lower()]).rstrip("\r\n ") + body[t2:]
    else:
        while t2 < len(body) and body[t2] in " \r\n":
            t2 += 1
        body = body[:s] + body[t2:]
c, (c0, c1), _ = parse(body)
total = c - len(drop) + len(new_entries)
body = body[:c0] + str(total) + body[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(x) for x in new_entries)
c2, _, E2 = parse(body)
assert c2 == total and len(E2) + 1 == c2, (c2, total, len(E2))
notes.append(f"modeldb: {len(drop)} replaced, {len(new_entries)} written, {len(patched)} patched, count {count} -> {c2}")

print("\n".join(notes))
if not APPLY:
    print("dry run - nothing written")
    sys.exit(0)
os.makedirs(BK, exist_ok=True)
for f in (MODELDB, EDU):
    dst = os.path.join(BK, os.path.basename(f))
    if not os.path.exists(dst):
        shutil.copy2(f, dst)
for rel, v in writes.items():
    old = os.path.join(BK, *rel.split("/"))
    if os.path.exists(P(rel)) and not os.path.exists(old):       # e.g. the earlier ss63_banners/dunland/att_dunland
        os.makedirs(os.path.dirname(old), exist_ok=True)
        shutil.copy2(P(rel), old)
    os.makedirs(os.path.dirname(P(rel)), exist_ok=True)
    if v[0] == "mesh":
        v[1].save(P(rel))
    else:
        save_tc(P(rel), v[0], v[1])
open(MODELDB, "w", encoding="latin-1", newline="").write(body)
open(EDU, "w", encoding="latin-1", newline="").write(edu2)
print("applied; backup", BK)
