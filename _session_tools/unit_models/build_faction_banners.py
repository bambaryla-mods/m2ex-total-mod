"""Faction banner bearers (2026-11-17, user): one big flag per faction for Adunaim, Gondor, Arnor, Dol Amroth, Rohan,
Dale, Thorns, Eriador, Rhun, Europa, Imperium, carried by that faction's own flag-bearer model, as the FIRST officer of
every unit of those factions that can hold officers (old flag bearer and officer move back; at most 3 officers).

Models:
  - graft: the faction's own bearer (captain / banner carrier, all on the MTW2_Spear_new skeleton) loses its own flag
    (triangle pennants, tailed banners, random variants) and gets the wide rectangular cloth + pole of the SS6.3 northern
    captain (group pole05, bone 14 = the hand), shifted to the target's hand. All its flag groups draw that one cloth.
  - imperium: the Empire standard bearer keeps its own big banner (on the BODY sheet); Banner_4 draws Banner_3.
Sheets (graft): 2048 attachment sheet = target's own attachments 1024 (top-left; its UVs scaled into it), the captain's
sheet 1024 (top-right, for the pole's wood), the flag in the bottom half; the body sheet is upscaled to 2048 too (M2EX
resamples the attachment half to the body size). The flag cloth is cut to the flag's own proportions (like the hat).
Per-faction textures: a unit's officer model is per unit, so each body carries the flag of every one of the 11
factions that owns a unit using it; any other owner (commonwealth, rebels, ...) gets the same bearer with the pole and
flag invisible (user: "Other factions do not get the banners").
usage: python build_faction_banners.py <SS6.3 mod dir> [--dry] [--no-edu]
Backup: data/_backup_faction_banners_2026-11-17 (modeldb, EDU). Rerun replaces its own banner_* entries and EDU lines."""
import sys, os, re, struct, shutil, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageFilter
from m2mesh import Mesh
from modeldb import parse, emit
import texio
import officer_flags_compose as compose
from build_officer_flags_lib import save_tc, rs, shade

SS = sys.argv[1]
DRY = "--dry" in sys.argv
SD = os.path.join(SS, "data")
P = lambda *a: os.path.join(SD, *a)
ss_path = lambda rel: P(*rel.split("/"))
HERE = os.path.dirname(os.path.abspath(__file__))
FLAGS = os.path.join(HERE, "flag_sources", "factions")
REL = "unit_models/_Units/ss63_banners"
MODELDB, EDU = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt")
BK = P("_backup_faction_banners_2026-11-17")
F11 = ["adunaim", "gondor", "arnor", "amroth", "rohan", "dale", "thorns", "eriador", "rhun", "europa", "imperium", "dominion",  # dominion = Angmar
       "anduin", "rhudaur"]                    # 2026-11-24: the user's flags (Anduin Vale bear, Angmari snowflake)
# factions without a flag of their own that show another faction's (user, 2026-11-24 look-check: "Variags and dunland
# are okay" with Eriador's / Rhun's bearer flags)
FLAG_ALIAS = {"dunland": "eriador", "variags": "rhun"}
GRAFT = {  # faction -> (its flag-bearer model, the groups that draw its flag)
    "adunaim": ("aduniam_banner_carrier", ["banner01", "banner02", "banner03"]),
    "gondor": ("gondor_banner_carrier_ug1", ["banner_01"]),
    "amroth": ("gondor_dol_amroth_banner_carrier", ["banner_01"]),
    "arnor": ("arnor_captain_early_flag", ["pole04"]),
    "rohan": ("rohan_captain_early_flag", ["high_flag"]),
    "dale": ("dale_captain_early_flag", ["pole_dale"]),
    "thorns": ("dorwin_flag", ["pole_dale"]),
    "eriador": ("eriador_captain_early_flag", ["pole_eriador"]),
    "rhun": ("rhun_captain_early_flag", ["high_flag"]),
    "europa": ("northern_captain_early_flag", ["pole01", "pole02", "pole03", "pole04", "pole05"]),
    "dominion": ("angmarim_captain_early_flag", ["pole_dale"]),          # Angmar (added 2026-11-17)
    "anduin": ("dale_captain_early_flag", ["pole_dale"]),                # Anduin Vale: Dale's bearer, own flag (2026-11-24)
    "rhudaur": ("angmarim_captain_early_flag", ["pole_dale"]),           # Rhudaur: Angmar's bearer, own flag (2026-11-24)
}
SRC_MODEL = "northern_captain_early_flag"
SRC_CLOTH = (202, 324, 401, 455)        # pole05's cloth on the captain's 512 attachment sheet
CLOTH_ASPECT = 1.748 / 0.994            # its real width/height (hoist->fly / along the pole)
SIZE = 2048
CR = (144, 1036, 1904, 2036)            # the cloth on the new 2048 sheet (1760 x 1000 ~ the real aspect)
RING = 12
HAND = 14

rd = lambda p: open(p, encoding="latin-1", newline="").read()


def tex_of(e, fac):
    t = next((x for x in e['tex'] if x[0].strip() == fac), e['tex'][0])
    a = next((x for x in e['att'] if x[0].strip() == fac), e['att'][0]) if e['att'] else None
    return t, a


def load_rgba(rel):
    im, hdr = texio.load(ss_path(rel))
    return im.convert("RGBA"), hdr


def flag_piece(key, pw, ph, hoist=0.0):   # no hoist strip on faction banners: it smeared framed flags (Rohan, Dale)
    """the flag upright (hoist left) on a pw x ph cloth, the cloth cut to the flag's own proportions (top/hoist kept)"""
    img = Image.open(os.path.join(FLAGS, key + ".png")).convert("RGBA")
    e = {"kind": "flag"}
    h0 = hoist
    fa = img.width / img.height / (1 - h0)            # room for the hoist strip on top of the flag's own width
    fw, fh = (pw, round(pw / fa)) if fa >= pw / ph else (round(ph * fa), ph)
    a = np.asarray(shade(compose.render(e, img, fw, fh, h0))).copy()   # cut to the flag's aspect: a plain fit
    a = np.pad(a, ((0, ph - fh), (0, pw - fw), (0, 0)), mode="edge")
    a[fh:, :, 3] = 0; a[:, fw:, 3] = 0
    return Image.fromarray(a, "RGBA")


def put_cloth(sheet, piece, rect, ring=RING):
    """paste piece into rect; the ring around it takes the piece's edge colours/alpha (bilinear sampling at the edge)"""
    x0, y0, x1, y1 = rect
    p = rs(piece, (x1 - x0, y1 - y0))
    a = np.pad(np.asarray(p), ((ring, ring), (ring, ring), (0, 0)), mode="edge")
    sheet.paste(Image.fromarray(a, "RGBA"), (x0 - ring, y0 - ring))


# ---------------- inputs ----------------
st = rd(MODELDB)
count, _, SE = parse(st)
old = [e for e in SE if e['name'].lower().startswith("banner_") and e['name'].lower()[7:] in F11]
for e in sorted(old, key=lambda e: e['span'][0], reverse=True):
    s, t = e['span']
    while t < len(st) and st[t] in " \r\n":
        t += 1
    st = st[:s] + st[t:]
count, (c0, c1), SE = parse(st)
st = st[:c0] + str(count - len(old)) + st[c1:]
count, (c0, c1), SE = parse(st)
by = {e['name'].lower(): e for e in SE}
FACTIONS = [f.split(",")[0].strip() for f in re.findall(r'(?m)^faction\s+([^\r\n]+)', rd(P("descr_sm_factions.txt")))]

# ---------------- EDU plan: which bodies, which flags ----------------
edu = rd(EDU)
nl = "\r\n" if "\r\n" in edu else "\n"
edu = re.sub(r'(?m)^officer\s+banner_(%s)[ \t]*\r?\n' % "|".join(F11), "", edu)   # rerun: drop our earlier lines
plan = []           # (block start, end, primary faction)
flags_for = {f: set() for f in F11}
for m in re.finditer(r'(?ms)^type\s+[^\r\n]+\r?\n.*?(?=^type\s|\Z)', edu):
    b = m.group(0)
    om = re.search(r'(?m)^ownership\s+([^\r\n]+)', b)
    if not om:
        continue
    own = [x.strip() for x in om.group(1).split(",") if x.strip()]
    ours = [f for f in own if f in F11]
    if not ours:
        continue
    if re.search(r'(?m)^category\s+ship', b) or re.search(r'(?m)^soldiers\s|^\s*default\s*\{', b):
        continue
    plan.append((m.start(), m.end(), ours[0]))
    flags_for[ours[0]] |= set(ours)
print("units:", len(plan), {f: sorted(v) for f, v in flags_for.items() if v})

# ---------------- graft bodies ----------------
src_e = by[SRC_MODEL.lower()]
src = Mesh(ss_path(src_e['lods'][0][0]))
st_cap, _ = tex_of(src_e, "poland")
cap_att, _ = load_rgba(tex_of(src_e, "poland")[1][1])
cap_attn, _ = load_rgba(tex_of(src_e, "poland")[1][2])
g5 = [g for g in src.groups if g.name == "pole05"][0]
V5 = sorted({i for t in g5.tris for i in t})
SRC_POLES = {g.name for g in src.groups if g.name.startswith("pole")}


def hand_centroid(m, exclude):
    b = m.bone_idx(); pos = m.positions()
    ex = {i for g in m.groups if g.name in exclude for t in g.tris for i in t}
    idx = [i for i in range(m.N) if b[i, 2] == HAND and i not in ex]
    return pos[idx].mean(0)


new_entries = []
src_hand = hand_centroid(src, SRC_POLES)
for fac, (model, groups) in GRAFT.items():
    if not flags_for[fac]:
        print(fac, ": no units, skipped"); continue
    e = by[model.lower()]
    t, a = tex_of(e, fac)
    m = Mesh(ss_path(e['lods'][0][0]))
    # same skeleton (MTW2_Spear_new) = same grip in the rest pose: every faction's own pole lies within a pole's
    # thickness of the captain's pole axis (0.01-0.08), so no shift (hand-mesh centroids differ by glove size only)
    delta = np.zeros(3, np.float32)
    # 1. the target's own attachment UVs -> top-left quadrant (tiled UVs wrapped first)
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4
    attv = set()
    for g in m.groups:
        if g.name in groups:
            continue
        for tr in g.tris:
            p = [struct.unpack_from("<2f", rest, uv0 + 8 * i) for i in tr]
            if all(u >= 0.5 for u, v in p):
                fl = {int(np.floor(v)) for u, v in p}
                assert len(fl) == 1 or max(v for u, v in p) <= 1.0001, (fac, "attachment triangle spans a texture wrap", p)
                attv |= set(tr)
    for i in attv:
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        v = v - np.floor(v) if v > 1.0001 or v < -0.0001 else v
        struct.pack_into("<2f", rest, uv0 + 8 * i, 0.5 + (u - 0.5) / 2, v / 2)
    m.rest = bytes(rest)
    # 2. append the captain's pole05 (pole wood -> top-right quadrant, cloth -> the big rect), shifted to the hand
    arrays = [bytearray() for _ in m.strides]
    for i in V5:
        parts = src.vertex_bytes(i)
        u, v = struct.unpack_from("<2f", parts[0])
        x, y = (2 * u - 1) * 512, v * 512
        if SRC_CLOTH[0] - 3 <= x <= SRC_CLOTH[2] + 3 and SRC_CLOTH[1] - 3 <= y <= SRC_CLOTH[3] + 3:
            X = CR[0] + (x - SRC_CLOTH[0]) * (CR[2] - CR[0]) / (SRC_CLOTH[2] - SRC_CLOTH[0])
            Y = CR[1] + (y - SRC_CLOTH[1]) * (CR[3] - CR[1]) / (SRC_CLOTH[3] - SRC_CLOTH[1])
        else:
            y = (v - np.floor(v)) * 512                      # the wood is tiled at v 1.005..1.089
            X, Y = 1024 + x * 2, y * 2
        parts[0] = struct.pack("<2f", 0.5 + X / (2 * SIZE), Y / SIZE)
        pos = np.frombuffer(parts[2], '<f4') + delta
        parts[2] = pos.astype('<f4').tobytes()
        for k in range(len(arrays)):
            arrays[k] += parts[k]
    first = m.append_vertices([bytes(x) for x in arrays], len(V5))
    remap = {v: first + k for k, v in enumerate(V5)}
    tris = [tuple(remap[i] for i in tr) for tr in g5.tris]
    for g in m.groups:
        if g.name in groups:
            g.tris = list(tris)
    assert m.N < 65536
    out = f"{REL}/{fac}"
    mesh_rel = f"{out}/banner_{fac}_lod0.mesh"
    # 3. sheets
    body, bh = load_rgba(t[1]); bn, _ = load_rgba(t[2])
    att0, ah = load_rgba(a[1]); attn0, _ = load_rgba(a[2])
    body, bn = rs(body, (SIZE, SIZE)), rs(bn, (SIZE, SIZE))
    base = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    base.paste(rs(att0, (1024, 1024)), (0, 0)); base.paste(rs(cap_att, (1024, 1024)), (1024, 0))
    nbase = Image.new("RGBA", (SIZE, SIZE), (128, 128, 255, 0))
    nbase.paste(rs(attn0, (1024, 1024)), (0, 0)); nbase.paste(rs(cap_attn, (1024, 1024)), (1024, 0))
    ph = 600; pw = round(ph * CLOTH_ASPECT)
    texs = {}
    for fl in sorted(flags_for[fac]):
        sheet = base.copy(); put_cloth(sheet, flag_piece(fl, pw, ph), CR)
        texs[fl] = (f"{out}/att_{fl}.texture", sheet)
    hidden = base.copy()
    hidden.paste(Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)), (1024, 0))       # the pole's wood
    texs["_none"] = (f"{out}/att_hidden.texture", hidden)
    if not DRY:
        os.makedirs(ss_path(out), exist_ok=True)
        m.save(ss_path(mesh_rel))
        save_tc(ss_path(f"{out}/body.texture"), body, bh)
        save_tc(ss_path(f"{out}/body_normal.texture"), bn, bh)
        save_tc(ss_path(f"{out}/att_normal.texture"), nbase, ah)
        for rel, sh in texs.values():
            save_tc(ss_path(rel), sh, ah)
        if os.environ.get("PREVIEW_DIR"):
            texs[fac][1].resize((1024, 1024)).save(os.path.join(os.environ["PREVIEW_DIR"], f"banner_{fac}.png"))
    # "merc" = the line a unit hired as a mercenary is drawn with (no merc line was a fatal assert): its own flag
    att_for = lambda f: (texs[f][0] if f in texs else texs[fac][0] if f == "merc"
                         else texs[FLAG_ALIAS[f]][0] if FLAG_ALIAS.get(f) in texs else texs["_none"][0])
    new_entries.append({'name': f"banner_{fac}", 'flag': e['flag'] if re.fullmatch(r'\d+', e['flag']) else '1',
                        'lods': [(mesh_rel, d) for _, d in e['lods']],
                        'tex': [(f, f"{out}/body.texture", f"{out}/body_normal.texture", t[3]) for f in FACTIONS + ["merc"]],
                        'att': [(f, att_for(f), f"{out}/att_normal.texture", 0) for f in FACTIONS + ["merc"]],
                        'mounts': [dict(x) for x in e['mounts']], 'torch': e['torch']})
    print(f"{fac}: {model} grafted, flags {sorted(flags_for[fac])}")

# ---------------- imperium: its own banner, on the body sheet ----------------
if flags_for["imperium"]:
    fac = "imperium"
    e = by["im_empire_standard_bearer_heavy"]
    t, a = tex_of(e, fac)
    m = Mesh(ss_path(e['lods'][0][0]))
    b3 = [g for g in m.groups if g.name == "Banner_3"][0]
    for g in m.groups:
        if g.name == "Banner_4":
            g.tris = list(b3.tris)
    body, bh = load_rgba(t[1]); bn, _ = load_rgba(t[2])
    W, H = body.size
    uv = m.array(0)
    # the cloth = the biggest connected UV island of Banner_3 (body half: x = 2u * W)
    from scipy import ndimage
    from PIL import ImageDraw
    mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
    for tr in b3.tris:
        p = [struct.unpack_from("<2f", uv, i * 8) for i in tr]
        d.polygon([(2 * u * W, v * H) for u, v in p], fill=255)
    lab, n = ndimage.label(np.asarray(mask) > 0)
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    sl = ndimage.find_objects(lab)[int(np.argmax(sizes))]
    rect = (sl[1].start, sl[0].start, sl[1].stop, sl[0].stop)
    # real aspect of that island
    pos = m.positions(); pts = []
    for i in sorted({i for tr in b3.tris for i in tr}):
        u, v = struct.unpack_from("<2f", uv, i * 8); x, y = 2 * u * W, v * H
        if rect[0] - 2 <= x <= rect[2] + 2 and rect[1] - 2 <= y <= rect[3] + 2:
            pts.append((x, y, 1, *pos[i]))
    Pt = np.array(pts); A = np.linalg.lstsq(Pt[:, :3], Pt[:, 3:], rcond=None)[0]
    asp = (rect[2] - rect[0]) * np.linalg.norm(A[0]) / ((rect[3] - rect[1]) * np.linalg.norm(A[1]))
    out = f"{REL}/{fac}"
    mesh_rel = f"{out}/banner_{fac}_lod0.mesh"
    ph = 600; pw = round(ph * asp)
    bn2 = bn.copy(); bn2.paste(Image.new("RGBA", (rect[2] - rect[0], rect[3] - rect[1]), (128, 128, 255, 0)), rect[:2])
    texs = {}
    for fl in sorted(flags_for[fac]):
        sh = body.copy()
        piece = rs(flag_piece(fl, pw, ph, hoist=0.0), (rect[2] - rect[0], rect[3] - rect[1]))   # hangs from a crossbar: no hoist strip
        keep = np.asarray(sh.crop(rect))[..., 3]                         # the banner's own outline stays
        pa = np.asarray(piece).copy(); pa[..., 3] = np.minimum(pa[..., 3], np.maximum(keep, 255 * (keep > 0)))
        sh.paste(Image.fromarray(pa, "RGBA"), rect[:2])
        texs[fl] = (f"{out}/body_{fl}.texture", sh)
    hid = body.copy(); ha = np.asarray(hid).copy(); ha[rect[1]:rect[3], rect[0]:rect[2], 3] = 0
    texs["_none"] = (f"{out}/body_hidden.texture", Image.fromarray(ha, "RGBA"))
    if not DRY:
        os.makedirs(ss_path(out), exist_ok=True)
        m.save(ss_path(mesh_rel))
        save_tc(ss_path(f"{out}/body_normal.texture"), bn2, bh)
        for rel, sh in texs.values():
            save_tc(ss_path(rel), sh, bh)
        if os.environ.get("PREVIEW_DIR"):
            texs[fac][1].crop(rect).save(os.path.join(os.environ["PREVIEW_DIR"], f"banner_{fac}.png"))
    body_for = lambda f: texs[f][0] if f in texs else texs[fac][0] if f == "merc" else texs["_none"][0]
    new_entries.append({'name': f"banner_{fac}", 'flag': e['flag'] if re.fullmatch(r'\d+', e['flag']) else '1',
                        'lods': [(mesh_rel, dd) for _, dd in e['lods']],
                        'tex': [(f, body_for(f), f"{out}/body_normal.texture", t[3]) for f in FACTIONS + ["merc"]],
                        'att': [(f, a[1], a[2], a[3]) for f in FACTIONS + ["merc"]],
                        'mounts': [dict(x) for x in e['mounts']], 'torch': e['torch']})
    print(f"imperium: own banner, cloth {rect} aspect {asp:.2f}")

# ---------------- modeldb ----------------
body_txt = st[:c0] + str(count + len(new_entries)) + st[c1:]
if not body_txt.endswith("\r\n"):
    body_txt += " \r\n"
body_txt += "".join(emit(x) for x in new_entries)
c2, _, E2 = parse(body_txt)
assert c2 == count + len(new_entries) and len(E2) + 1 == c2

# ---------------- EDU: the banner bearer goes first ----------------
built = {x['name'][7:] for x in new_entries}
added = dropped = 0
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'me_build'))
from engine_rules import elephant_mounts                # 2026-11-24: 'elephant units may not have officers'
ELEPHANT = elephant_mounts()
for s0, s1, prim in sorted(plan, reverse=True):
    if prim not in built:
        continue
    b = edu[s0:s1]
    mnt = re.search(r'(?m)^mount[ \t]+([^;\r\n]+)', b)
    if mnt and mnt.group(1).strip().lower() in ELEPHANT:  # chariots, wolves, war wagons: no officers at all
        continue
    b = re.sub(r'(?m)^(soldier\s+[^\r\n]*\r?\n)', lambda x: x.group(1) + f"officer          banner_{prim}{nl}", b, count=1)
    offs = list(re.finditer(r'(?m)^officer\s+[^\r\n]*\r?\n', b))
    if len(offs) > 3:                       # the engine never has more than 3: the last one goes
        b = b[:offs[-1].start()] + b[offs[-1].end():]; dropped += 1
    edu = edu[:s0] + b + edu[s1:]; added += 1
print(f"EDU: banner officer added to {added} units ({dropped} lost their third officer)")

if not DRY:
    os.makedirs(BK, exist_ok=True)
    for f in (MODELDB, EDU):
        dst = os.path.join(BK, os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)
    open(MODELDB, "w", encoding="latin-1", newline="").write(body_txt)
    if "--no-edu" not in sys.argv:
        open(EDU, "w", encoding="latin-1", newline="").write(edu)
    print("written")
else:
    print("DRY RUN")
