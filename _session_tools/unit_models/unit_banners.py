"""Polonus unit banners (2026-11-17, user): every listed unit gets 3 flag officers - one BIG flag, two SMALLER flags -
on the body the user named (knight / hat / hussar). Replaces the unit's officers (the school bearer).
Models:
  big   : the existing flag_<knight|hat>_<flag> officers (build_officer_flags.py)
  small : bearer_<knight|hat>_s_<flag> = the same textures, a mesh copy whose flag cloth is scaled by SMALL about the
          top of the hoist (the point on the pole axis level with the cloth's top), so it hangs smaller from the same
          pole top. The cloths are skinned to the hand (14) plus two cloth bones (15/16).
  hussar: bearer_<hh|lh>_<flag> (+ _s_) = the unit's own hussar rider (Heavy Hussars: Heavy_Hussars, Late Hussars:
          y1648_hussaria) with the knight bearer's pole + cloth (northern captain pole05, hand bone 14) appended. The pole
          triangles join an always-drawn one-group category (no group can be added); the lance groups draw the
          hussar's own sabre, the secondary weapon is dropped; mounts = the knight bearer's (flag skeletons). Sheets 2048:
          attachment = hussar's own attachments (top-left) + the knight's flag sheet for that flag (top-right); body
          upscaled to 2048 (M2EX resamples the attachment half to the body's size).
usage: python unit_banners.py <SS6.3 mod dir> [--dry]      Backup: data/_backup_unit_banners_2026-11-17 (modeldb, EDU)
Rerun replaces its own bearer_* entries and the listed units' officer lines."""
import sys, os, re, struct, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from m2mesh import Mesh
from modeldb import parse, emit
import texio
from build_officer_flags_lib import save_tc, rs

SS = sys.argv[1]
DRY = "--dry" in sys.argv
SD = os.path.join(SS, "data")
P = lambda rel: os.path.join(SD, *rel.replace("\\", "/").split("/"))
MODELDB, EDU = P("unit_models/battle_models.modeldb"), P("export_descr_unit.txt")
BK = P("_backup_unit_banners_2026-11-17")
REL = "unit_models/_Units/ss63_flags"
SMALL = 0.65
POLAND, LITHUANIA, WARSAW = "kingdom_poland", "pogon_banner", "woj_mazowieckie"   # Warsaw = Masovia Voivodeship
GB = "britain"
# EDU type -> (body, big flag, small flag, small flag)
UNITS = {
    "Polish Nobles": ("knight", POLAND, LITHUANIA, "woj_ruskie"),
    "Dismounted Polish Nobles": ("knight", POLAND, LITHUANIA, "woj_ruskie"),
    "Polish Empire archers": ("knight", LITHUANIA, "woj_ruskie", "woj_trockie"),
    "Piechota": ("hat", WARSAW, "woj_wilenskie", "woj_minskie"),
    "Polish Swordsmen of Empire": ("knight", "woj_krakowskie", "woj_smolenskie", "woj_inflanckie"),
    "Polish Halberdmen": ("knight", "woj_sandomierskie", "woj_podolskie", "woj_plockie"),
    "Polish Handgunners": ("hat", "rzeczpospolita", "woj_wolynskie", "woj_leczyckie"),
    "Noble Spearmen": ("knight", "hungary_angels", "woj_belskie", POLAND),                       # Papal Guard with Spears
    "Noble Pikemen": ("knight", "january_uprising", "lubeck", "woj_braclawskie"),                # "Scottish Pikemen"
    "Polish Swordsmen of Empire mounted": ("knight", "ukraine_tryzub", POLAND, LITHUANIA),
    "Polish Knights": ("knight", POLAND, "woj_brzeskokujawskie", "woj_gnieznienskie"),
    "Dismounted Polish Knights": ("knight", POLAND, "woj_brzeskokujawskie", "woj_gnieznienskie"),
    "Armored Clergy": ("knight", "january_uprising", "woj_inowroclawskie", "woj_kaliskie"),     # Norse clergy
    "Dismounted Armored Clergy": ("knight", "january_uprising", "woj_inowroclawskie", "woj_kaliskie"),
    "Luchniki": ("knight", "woj_ruskie", "ukraine_tryzub", "woj_kijowskie"),                     # Ruthenian archers
    "Heavy Hussars": ("hh", "rzeczpospolita", WARSAW, "woj_wilenskie"),
    "Late Hussars": ("lh", "january_uprising", "woj_kijowskie", WARSAW),
    # Britonus (2026-11-17, user's second list, then the British royal banners / counties swapped in); GB = britain
    # (Union Flag), Poland here = the plain white-red flag
    "British Swordsmen of Empire": ("knight", "royal_banner_england", "poland", "lubeck"),          # Support Infantry
    "Greystokes Cuirassers": ("knight", "royal_standard_uk", "wessex", "poland"),   # plate dropped (no sway)              # Britonus Foot Knights
    "British Halberdmen": ("knight", "royal_banner_scotland", "lancashire", "lubeck"),     # Support Spearmen
    "Greystokes Rifles": ("hat", GB, "lancashire", "yorkshire"),                           # Riflemen
    "British Empire archers": ("knight", "royal_banner_scotland", "lancashire", "wessex"),     # Support Archers
    "Thunderers": ("knight", "january_uprising", "woj_lubelskie", "woj_malborskie"),
    "British Handgunners": ("knight", "royal_banner_scotland", "lancashire", "wessex"),     # Support Handgunners
    "Privateer Hussars": ("hat", GB, "lancashire", "yorkshire"),                           # Uhlans
    "British Swordsmen of Empire mounted": ("knight", "royal_standard_uk", "royal_banner_scotland", "royal_banner_england"),  # Support Cavalry
    "Cuirassiers": ("hat", GB, GB, "january_uprising"),
    # Burgher (2026-11-18, user's list): extra_0..3 = the user's Polish-adjacent flags; Poland = white-red; None = no
    # second/third officer (artillery: the big flag only). City Guard, Sejmguards, Knights of the Order: not listed,
    # they keep the school bearer
    "Swordsmen of Empire mounted": ("hat", "extra_0", "lubeck", "poland"),          # Mounted Hold Guard
    "Burgher Town Watch": ("hat", "extra_0", "lubeck", "poland"),                    # Town Watch
    "Handgunners": ("hat", "extra_0", "lubeck", "poland"),                           # Keep Guard
    "Empire archers": ("hat", "extra_0", "lubeck", "poland"),                        # Wall Guard
    "Swordsmen of Empire": ("hat", "extra_0", "lubeck", "poland"),                   # Hold Guard
    "Handgunners Hv": ("knight", "extra_2", "lubeck", "poland"),                     # Army Crossbows
    "Ostland spearman": ("knight", "extra_2", "lubeck", "poland"),                   # Army Spears
    "Swordsmen of Empire Hv": ("knight", "extra_2", "lubeck", "poland"),             # Army Swords
    "Burgher City Handguns": ("knight", "extra_2", "lubeck", "poland"),              # City Handguns
    "Swordsmen of Empire mounted Hv": ("knight", "extra_2", "lubeck", "poland"),     # Army Horses
    "Polonus Professional Infantry": ("lh", "extra_1", "january_uprising", "lubeck"),       # the Late Hussar bearer
    "Polonus Professional Archers": ("lh", "extra_1", "january_uprising", "lubeck"),
    "Polonus Professional Heavy Cavalry": ("lh", "extra_1", "january_uprising", "lubeck"),
    "Army Mortars": ("hat", "extra_3", None, None),
    "Army Ribaults": ("hat", "extra_3", None, None),
    "Army Rocket Launchers": ("hat", "extra_3", None, None),
    "Army Serpentines": ("hat", "extra_3", None, None),
    "Arnor Cannon": ("hat", "extra_3", None, None),                                  # Polonorum Basilisk
    # 2026-11-18: "cityguard follows the hold guard, sejmguard gets the extra 03, order gets extra 04" (bearer and small
    # flags not named: the hat, Lubeck + Poland like the Guards)
    "Halberdmen": ("hat", "extra_0", "lubeck", "poland"),                            # City Guard
    "dismounted Reiksguard": ("hat", "extra_3", "lubeck", "poland"),                 # Dismounted Sejmguard
    "Reiksguard": ("hat", "extra_3", "lubeck", "poland"),                            # Sejmguard Cavalry
    "Knights of origo": ("hat", "extra_4", "lubeck", "poland"),                      # The Foot Knights of the Order
    "Kislev Grifon legio": ("hat", "extra_4", "lubeck", "poland"),                   # The Knights of the Order
}
# 2026-11-18 (user: "instead of having separate officers for each city, group them by regions like in-game"): on the
# knight body every voivodeship flag of a region becomes that region's random-flag officer (random_sets.py). Hat and
# hussar bearers have one cloth group and cannot pick at random: theirs stay per city.
from random_sets import RANDOM, REGION_OF, EU_UNITS
UNITS = {ty: (body,) + tuple(REGION_OF.get(x, x) if body == "knight" else x for x in flags)
         for ty, (body, *flags) in UNITS.items()}
HUSSARS = {"hh": "heavy_hussars", "lh": "y1648_hussaria",
           # 2026-11-17 (user: "rig mr vexillus to hold the big flag? so i have two officers to choose from"): the Roman
           # signifer with the knight's big swaying flag, bearer_rv_<flag>, for EVERY knight flag (not placed on units)
           "rv": "flag_roman_poland"}
KNIGHT_CLOTH = (202, 324, 401, 455)                       # on the captain's 512 attachment sheet
HAT_CLOTH = [(55, 48, 290, 282), (371, 47, 606, 280)]      # on the 1648 768 sheet (two faces)
PLATE_CLOTH = (180, 356, 535, 744)                         # the moved banner on the plate's 1024 sheet (build_officer_flags)
HAND = 14

rd = lambda p: open(p, encoding="latin-1", newline="").read()
st = rd(MODELDB)
count, _, SE = parse(st)
old = [e for e in SE if e['name'].lower().startswith("bearer_")]
for e in sorted(old, key=lambda e: e['span'][0], reverse=True):
    s, t = e['span']
    while t < len(st) and st[t] in " \r\n":
        t += 1
    st = st[:s] + st[t:]
count, (c0, c1), SE = parse(st)
st = st[:c0] + str(count - len(old)) + st[c1:]
count, (c0, c1), SE = parse(st)
by = {e['name'].lower(): e for e in SE}
FACTIONS = [f.split(",")[0].strip() for f in re.findall(r'(?m)^faction\s+([^\r\n]+)', rd(P("descr_sm_factions.txt")))] + ["merc"]


def cloth_test(kind):
    if kind == "plate":
        r = PLATE_CLOTH
        return lambda u, v: u >= 0.5 and r[0] - 3 <= (2 * u - 1) * 1024 <= r[2] + 3 and r[1] - 3 <= v * 1024 <= r[3] + 3
    if kind == "knight":
        return lambda u, v: u >= 0.5 and KNIGHT_CLOTH[0] - 3 <= (2 * u - 1) * 512 <= KNIGHT_CLOTH[2] + 3 \
            and KNIGHT_CLOTH[1] - 3 <= v * 512 <= KNIGHT_CLOTH[3] + 3
    return lambda u, v: u >= 0.5 and any(r[0] - 3 <= (2 * u - 1) * 768 <= r[2] + 3 and r[1] - 3 <= v * 768 <= r[3] + 3
                                         for r in HAT_CLOTH)


def shrink_cloth(m, verts, is_cloth, s=SMALL, rigid=True):
    """scale the cloth vertices among verts by s about the top of the hoist (on the pole axis, level with the cloth top).
    rigid: the cloth is skinned to the pole's bone only. The cloths carry 10-25% of weight on bones 15/16; the flag
    animation pins those, so a scaled cloth got narrower but not shorter (battle 2026-11-17); and under a RIDING skeleton
    15/16 are the arm, which split the hat's two cloth faces on horseback. A rigid cloth hangs flat (no sway)."""
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    pos = m.positions().copy()
    cloth = [v for v in verts if is_cloth(*uv[v])]
    wood = [v for v in verts if v not in set(cloth)]
    assert cloth and len(wood) > 8, (len(cloth), len(wood))
    cw = pos[wood].mean(0)
    _, _, vt = np.linalg.svd(pos[wood] - cw, full_matrices=False)
    ax = vt[0] / np.linalg.norm(vt[0])
    # "up" = towards the pole end NEAREST the cloth (the cloth hangs near the top). The hat's spearhead is at the end
    # the cloth's mean pointed away from: the first version scaled the hat cloth towards its BOTTOM ("half mast")
    tw = (pos[wood] - cw).dot(ax); cc = (pos[cloth] - cw).dot(ax).mean()
    if abs(tw.max() - cc) > abs(tw.min() - cc):
        ax = -ax; tw = -tw
    tc = (pos[cloth] - cw).dot(ax)
    pivot = cw + ax * tc.max()
    pos[cloth] = pivot + s * (pos[cloth] - pivot)
    shift = 0.0
    if rigid:
        # a rigid cloth stays where the bind pose has it (the animation lifted the hat's cloth higher): seat its top
        # just under the pole's top fitting (finial / spearhead = wood near the tip whose radius is off the shaft's)
        r = np.linalg.norm((pos[wood] - cw) - np.outer(tw, ax), axis=1)
        shaft = np.median(r)
        near = (tw > tw.max() - 0.6) & ((r > 1.4 * shaft) | (r < 0.6 * shaft))
        base = tw[near].min() if near.any() else tw.max()
        shift = (base - 0.03) - tc.max()
        if shift > 0.02:
            pos[cloth] += ax * shift
        else:
            shift = 0.0
    rest = bytearray(m.rest); a = m.arr_offs[2] + 4
    for v in cloth:
        struct.pack_into("<3f", rest, a + 12 * v, *pos[v])
    if rigid:
        bi = m.bone_idx(); pole_bone = int(np.bincount(bi[wood, 2]).argmax())
        ab, aw = m.arr_offs[3] + 4, m.arr_offs[1] + 4
        for v in cloth:
            rest[ab + 4 * v + 1] = 255; rest[ab + 4 * v + 2] = pole_bone
            struct.pack_into("<2f", rest, aw + 8 * v, 1.0, 0.0)
    m.rest = bytes(rest)
    print(f"    cloth top {tc.max():.3f} -> {tc.max() * 1 + shift:.3f} (pole tip {tw.max():.3f}), scale {s}")
    return len(cloth), pivot


new_entries = []


def entry_like(e, name, mesh_rel=None, tex=None, att=None, mounts=None):
    return {'name': name, 'flag': e['flag'] if re.fullmatch(r'\d+', e['flag']) else '1',
            'lods': [(mesh_rel, d) for _, d in e['lods']] if mesh_rel else list(e['lods']),
            'tex': tex or list(e['tex']), 'att': att or list(e['att']),
            'mounts': [dict(x) for x in (mounts or e['mounts'])], 'torch': e['torch']}


# ---------------- small knight / hat ----------------
need = {}            # body -> flags needed as big / small
MOUNTED = set()      # units with a mount: their hat bearer's BIG flag is the rigid copy bearer_hat_m_<flag>
for _b in re.split(r"(?m)^(?=type\s)", rd(EDU)):
    _m = re.match(r"type\s+([^\r\n]+?)\s*$", _b, re.M)
    if _m and _m.group(1) in UNITS and re.search(r"(?m)^mount\s", _b):
        MOUNTED.add(_m.group(1))
# 2026-11-17 (user: "why is uhlans big flag rigid but cuirassiers [bodyguard] is flowy?"): the full-size ANIMATED hat
# flag is fine on horseback - only the SHRUNK cloths split there. Mounted units' big hat flags are the animated
# flag_hat_<flag> again; the rigid copy is no longer used.
RIGID_MOUNTED_BIG = False
if not RIGID_MOUNTED_BIG:
    MOUNTED = set()
# big flags on another body than the unit's smalls (2026-11-17: the royal standard on the WIDE plate cloth)
BIG_BODY = {"Greystokes Cuirassers": "knightw", "British Swordsmen of Empire mounted": "knightw"}
RAND_USED = {"big": set(), "small": set(EU_UNITS.values())}    # random sets used as big / small (knight body)
for ty, (body, big, s1, s2) in UNITS.items():
    need.setdefault(body, {"big": set(), "small": set(), "mbig": set()})
    if big in RANDOM:
        RAND_USED["big"].add(big)
    else:
        need[body]["mbig" if (body == "hat" and ty in MOUNTED) else "big"].add(big)
    for x in (s1, s2):
        if x in RANDOM:
            RAND_USED["small"].add(x)
        elif x:
            need[body]["small"].add(x)
SMALL_REGIONS = {"knight": [((404, 648, 802, 910), "up")],                       # flag areas on the 1024 sheets
                 "hat": [(tuple(round(v * 1024 / 768) for v in r), "rot") for r in HAT_CLOTH]}
RING = 8


def small_sheet(kind, fk):
    """2026-11-17 (user: "is there any reason we cant have *all* flags swaying?"): a small flag = the FULL-SIZE animated
    cloth with the flag painted at SMALL size into its hoist-top corner and the rest transparent (alpha-tested), so it
    sways like the big ones. Built from the big flag's own sheet: each cloth area is turned upright (hoist left, top up),
    shrunk into its top-left corner, turned back; the bleed ring next to the cleared part is cleared too."""
    dst = f"{REL}/{kind}/small_{fk}.texture"
    im, hdr = texio.load(P(by[f"flag_{kind}_{fk}"]['att'][0][1]))
    a = np.asarray(im.convert("RGBA")).copy()
    for (x0, y0, x1, y1), orient in SMALL_REGIONS[kind]:
        up = Image.fromarray(a[y0:y1, x0:x1].copy())
        if orient == "rot":                    # the sheet holds the art turned ROTATE_270 (build_officer_flags.paint)
            up = up.transpose(Image.ROTATE_90)
        W, H = up.size; sw, sh = round(W * SMALL), round(H * SMALL)
        sa = np.pad(np.asarray(rs(up, (sw, sh))), ((0, H - sh), (0, W - sw), (0, 0)), mode="edge").copy()
        sa[sh:, :, 3] = 0; sa[:, sw:, 3] = 0                   # colour under the cut = the small flag's edge (bilinear)
        back = Image.fromarray(sa, "RGBA")
        if orient == "rot":
            back = back.transpose(Image.ROTATE_270)
        ba = np.asarray(back)
        a[y0:y1, x0:x1] = ba
        ext = np.pad(ba[..., 3], RING, mode="edge")
        X0, Y0 = max(0, x0 - RING), max(0, y0 - RING)
        X1, Y1 = min(a.shape[1], x1 + RING), min(a.shape[0], y1 + RING)
        ext = ext[Y0 - (y0 - RING):Y1 - (y0 - RING), X0 - (x0 - RING):X1 - (x0 - RING)]
        ring = np.ones(ext.shape, bool); ring[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = False
        sub = a[Y0:Y1, X0:X1, 3]; sub[ring & (ext < 128)] = 0
    if not DRY:
        save_tc(P(dst), Image.fromarray(a, "RGBA"), hdr)
    return dst


# the Roman big-flag signifer: only the flags the Romanus units carry (2026-11-18: unused officers dropped)
need["rv"] = {"big": {"romanus_1", "romanus_2", "romanus_3"}, "small": set(), "mbig": set()}
for kind in ("knight", "hat"):
    if kind not in need:
        continue
    for fk in sorted(need[kind]["small"]):
        e = by[f"flag_{kind}_{fk}"]
        path = small_sheet(kind, fk)
        new_entries.append(entry_like(e, f"bearer_{kind}_s_{fk}", att=[(x[0], path, x[2], x[3]) for x in e['att']]))
    print(f"{kind}: {len(need[kind]['small'])} small flags as small-flag textures on the full animated cloth")
    for fk in need[kind]["big"]:      # the fitted knight cloth stands in (prune_officers drops the unused plain one)
        assert f"flag_{kind}_{fk}" in by or (kind == "knight" and f"flag_knightfit_{fk}" in by), (kind, fk)
for kind in ("plate",):        # the plate's banner was never rigged to sway: its small flags stay shrunk + rigid
    if kind not in need:
        continue
    tmpl = by[f"flag_{kind}_poland"]
    m = Mesh(P(tmpl['lods'][0][0]))
    grp = "big_flag" if kind == "hat" else "pole05"
    g = [g for g in m.groups if g.name == grp][0]
    n, pivot = shrink_cloth(m, sorted({i for t in g.tris for i in t}), cloth_test(kind))
    mesh_rel = f"{REL}/{kind}/{os.path.basename(tmpl['lods'][0][0])[:-5]}_small.mesh"
    if not DRY:
        m.save(P(mesh_rel))
    print(f"{kind}: small mesh, {n} cloth vertices scaled {SMALL} about {np.round(pivot, 3)}, rigid")
    if need[kind].get("mbig"):
        m2 = Mesh(P(tmpl['lods'][0][0]))
        shrink_cloth(m2, sorted({i for t in g.tris for i in t}), cloth_test(kind), s=1.0)
        mrel = f"{REL}/{kind}/{os.path.basename(tmpl['lods'][0][0])[:-5]}_mounted.mesh"
        if not DRY:
            m2.save(P(mrel))
        for fk in sorted(need[kind]["mbig"]):
            new_entries.append(entry_like(by[f"flag_{kind}_{fk}"], f"bearer_{kind}_m_{fk}", mrel))
        print(f"{kind}: rigid full-size copy for mounted units: {sorted(need[kind]['mbig'])}")
    for fk in sorted(need[kind]["small"]):
        e = by[f"flag_{kind}_{fk}"]
        new_entries.append(entry_like(e, f"bearer_{kind}_s_{fk}", mesh_rel))
    for fk in need[kind]["big"]:      # the fitted knight cloth stands in (prune_officers drops the unused plain one)
        assert f"flag_{kind}_{fk}" in by or (kind == "knight" and f"flag_knightfit_{fk}" in by), (kind, fk)

# ---------------- random-flag knight bearers (random_sets.py) ----------------
def random_bearer(size, key):
    """bearer_knight_r_<key> (small flags) / bearer_knight_rb_<key> (big): the knight bearer whose 5 cloth groups
    (pole01..05, the engine picks one per man) draw their cloth from different tiles of a 2x2 attachment atlas of the
    set's flag sheets. Body sheet upscaled to 2048 like the atlas (M2EX resamples the attachment half to the body)."""
    flags = RANDOM[key]; n = len(flags); assert 2 <= n <= 4, key
    tmpl = by["flag_knight_poland"]
    out = f"{REL}/knight_r"
    sheets = [small_sheet("knight", fk) if size == "s" else by[f"flag_knight_{fk}"]['att'][0][1] for fk in flags]
    atl = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    natl = Image.new("RGBA", (2048, 2048), (128, 128, 255, 0))
    if not DRY:                                # dry: small_sheet() wrote nothing to read back
        for k, sp in enumerate(sheets):
            im, ah = texio.load(P(sp))
            atl.paste(rs(im.convert("RGBA"), (1024, 1024)), ((k % 2) * 1024, (k // 2) * 1024))
        an, anh = texio.load(P(tmpl['att'][0][2]))
        for k in range(4):
            natl.paste(rs(an.convert("RGBA"), (1024, 1024)), ((k % 2) * 1024, (k // 2) * 1024))
    m = Mesh(P(tmpl['lods'][0][0]))
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4
    def tile(u, v, k):
        if v > 1.0001 or v < -0.0001:          # the pole wood is tiled past the sheet edge (v 1.005-1.089)
            v -= np.floor(v)
        a = (u - 0.5) * 2
        return 0.5 + (a + k % 2) / 4, (v + k // 2) / 2
    polegs = [g for g in m.groups if g.cat == "shield0"]
    V = sorted({i for g in polegs for t in g.tris for i in t})
    orig = {i: struct.unpack_from("<2f", rest, uv0 + 8 * i) for i in V}
    for i in range(m.N):                       # every attachment vertex -> tile 0
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        if u >= 0.5:
            struct.pack_into("<2f", rest, uv0 + 8 * i, *tile(u, v, 0))
    m.rest = bytes(rest)
    for gi, g in enumerate(polegs):
        k = gi % n
        if k == 0:
            continue
        arrays = [bytearray() for _ in m.strides]
        for i in V:
            parts = m.vertex_bytes(i)
            parts[0] = struct.pack("<2f", *tile(*orig[i], k))
            for j in range(len(arrays)):
                arrays[j] += parts[j]
        first = m.append_vertices([bytes(x) for x in arrays], len(V))
        rm = {v: first + j for j, v in enumerate(V)}
        g.tris = [tuple(rm[i] for i in t) for t in g.tris]
    assert m.N < 65536
    name = f"bearer_knight_{'r' if size == 's' else 'rb'}_{key}"
    mesh_rel = f"{out}/{name}_lod0.mesh"
    if not DRY:
        os.makedirs(P(out), exist_ok=True)
        m.save(P(mesh_rel))
        save_tc(P(f"{out}/{name}_att.texture"), atl, ah)
        if not os.path.exists(P(f"{out}/att_normal.texture")):
            save_tc(P(f"{out}/att_normal.texture"), natl, anh)
        if not os.path.exists(P(f"{out}/body.texture")):
            b, bh = texio.load(P(tmpl['tex'][0][1])); save_tc(P(f"{out}/body.texture"), rs(b.convert("RGBA"), (2048, 2048)), bh)
            b, bh = texio.load(P(tmpl['tex'][0][2])); save_tc(P(f"{out}/body_normal.texture"), rs(b.convert("RGBA"), (2048, 2048)), bh)
    tex = [(t[0], f"{out}/body.texture", f"{out}/body_normal.texture", t[3]) for t in tmpl['tex']]
    att = [(t[0], f"{out}/{name}_att.texture", f"{out}/att_normal.texture", 0) for t in tmpl['att']]
    new_entries.append(entry_like(tmpl, name, mesh_rel, tex, att))
    print(f"random {name}: {n} flags {flags} over {len(polegs)} cloth groups (tiles {[gi % n for gi in range(len(polegs))]})")


for size, keys in (("s", RAND_USED["small"]), ("b", RAND_USED["big"])):
    for key in sorted(keys):
        random_bearer(size, key)


def small_model(body, x):
    return f"bearer_knight_r_{x}" if x in RANDOM else f"bearer_{body}_s_{x}"


# ---------------- hussar bearers ----------------
kn = by["flag_knight_poland"]
cap = Mesh(P(kn['lods'][0][0]))
g5 = [g for g in cap.groups if g.name == "pole05"][0]
V5 = sorted({i for t in g5.tris for i in t})
POLES = {g.name for g in cap.groups if g.name.startswith("pole")}


def hand_centroid(m, exclude=()):
    b = m.bone_idx(); pos = m.positions()
    ex = {i for g in m.groups if g.name in exclude for t in g.tris for i in t}
    idx = [i for i in range(m.N) if b[i, 2] == HAND and i not in ex]
    return pos[idx].mean(0)


def load(rel):
    path = P(rel)
    if not os.path.exists(path):      # Heavy Hussars name a missing "Final Wing_poland_diff": take the folder's other faction copy
        d, base = os.path.split(path)
        stem = re.sub(r"_[a-z]+_diff\.texture$", "", base.lower())
        kind = "_norm.texture" if base.lower().endswith("_norm.texture") else "_diff.texture"
        stem = base.lower()[:-len(kind)].rsplit("_", 1)[0]
        alt = [f for f in os.listdir(d) if f.lower().startswith(stem + "_") and f.lower().endswith(kind)]
        if not alt and kind == "_norm.texture":
            alt = [f for f in os.listdir(d) if f.lower().startswith(stem) and "norm" in f.lower()]
        assert alt, path
        print("    missing", rel, "-> using", alt[0]); path = os.path.join(d, alt[0])
    im, h = texio.load(path); return im.convert("RGBA"), h


for hk, model in HUSSARS.items():
    if hk not in need:
        continue
    e = by[model]
    t = next((x for x in e['tex'] if x[0].strip() == "commonwealth"), e['tex'][0])
    a = next((x for x in e['att'] if x[0].strip() == "commonwealth"), e['att'][0])
    m = Mesh(P(e['lods'][0][0]))
    delta = hand_centroid(m) - hand_centroid(cap, POLES)
    # NOT applied: the pole's place comes from the flag skeleton's bone 14 (same bind pose: head / right-hand bones
    # coincide), the captain's pole is just modelled away from the body - like the faction banner grafts (no shift)
    print(f"{hk}: bone-14 centroid offset to the captain {np.round(delta, 3)} (ignored)")
    delta = np.zeros(3, np.float32)
    # 1. the hussar's own attachment UVs -> top-left quadrant of the 2048 sheet
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4
    attv = set()
    for g in m.groups:
        for tr in g.tris:
            p = [struct.unpack_from("<2f", rest, uv0 + 8 * i) for i in tr]
            if all(u >= 0.5 for u, v in p):
                assert max(v for u, v in p) <= 1.0001 and min(v for u, v in p) >= -0.0001, (hk, "wrapped attachment UVs", p)
                attv |= set(tr)
    for i in attv:
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        struct.pack_into("<2f", rest, uv0 + 8 * i, 0.5 + (u - 0.5) / 2, v / 2)
    # 1b. in the flag skeletons bones 15/16 are the FLAG CLOTH's bones (the knight's own body never uses them); the
    # hussar riders bind their left forearm/hand to 15/16, so the hand flew about with the cloth (user, battle
    # 2026-11-18: "left hand of the hussar officer is not holding the pole but glitches out"). Their 15/16 -> 14, the
    # pole's bone: the hand stays on the pole.
    # ...but the flag skeleton moves the whole left arm as ONE bone (14): the knight's arm is modelled already bent
    # forward around the pole, the hussar's is straight out (T-pose), so on 14 alone his hand hung 40 cm off the pole
    # (user, battle 2026-11-18: "not holding the banner anymore"). Bend the hussar's forearm + hand at the elbow
    # (rotation weighted by each vertex's 15/16 share) so the hand lands on the knight's grip point on the pole.
    bi = m.bone_idx(); wts = np.frombuffer(m.array(1), "<f4").reshape(-1, 2); Pm = m.positions()
    share = np.where(np.isin(bi[:, 2], (15, 16)), wts[:, 0], 0) + np.where(np.isin(bi[:, 1], (15, 16)), wts[:, 1], 0)
    hidden = {i for g in m.groups if "wing" in g.name for t in g.tris for i in t}
    fa = [i for i in range(m.N) if share[i] > 0 and i not in hidden]
    if fa:
        cb = cap.bone_idx(); cpos = cap.positions(); cuv = np.frombuffer(cap.array(0), "<f4").reshape(-1, 2)
        wood = [v for v in V5 if not (cuv[v, 0] >= .5 and KNIGHT_CLOTH[0] - 3 <= (2 * cuv[v, 0] - 1) * 512 <= KNIGHT_CLOTH[2] + 3
                                      and KNIGHT_CLOTH[1] - 3 <= cuv[v, 1] * 512 <= KNIGHT_CLOTH[3] + 3)]
        cw = cpos[wood].mean(0); _, _, vt = np.linalg.svd(cpos[wood] - cw); pax = vt[0]
        cbody = sorted({i for g in cap.groups if g.cat == "Body" for t in g.tris for i in t})
        carm = cpos[[v for v in cbody if cb[v, 2] == HAND]]
        hc = carm[carm[:, 2] > carm[:, 2].max() - 0.12].mean(0)
        G = cw + pax * ((hc - cw) @ pax)                                  # the knight's grip point on the pole
        blend = [i for i in fa if 0.15 < share[i] < 0.85]
        E = Pm[blend].mean(0) if len(blend) >= 5 else Pm[[i for i in fa if Pm[i, 0] > Pm[fa, 0].max() - 0.03]].mean(0)
        hand = [i for i in fa if (bi[i, 2] == 16 and wts[i, 0] > 0.5) or (bi[i, 1] == 16 and wts[i, 1] > 0.5)]
        H = Pm[hand].mean(0)
        va, vb2 = (H - E) / np.linalg.norm(H - E), (G - E) / np.linalg.norm(G - E)
        axis = np.cross(va, vb2); axis /= np.linalg.norm(axis); ang = np.arccos(np.clip(va @ vb2, -1, 1))

        def rot(t):
            K_ = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
            return np.eye(3) + np.sin(t) * K_ + (1 - np.cos(t)) * K_ @ K_
        ap = m.arr_offs[2] + 4
        for i in fa:
            R = rot(ang * min(1.0, share[i]))
            struct.pack_into("<3f", rest, ap + 12 * i, *(E + R @ (Pm[i] - E)))
            for arr_i in (4, 5, 6):                                       # normal / tangent / binormal: bytes z,y,x
                o = m.arr_offs[arr_i] + 4 + 4 * i
                n = np.array([rest[o + 2], rest[o + 1], rest[o]], np.float32) / 127.5 - 1
                n = R @ n
                q = np.clip(np.round((n + 1) * 127.5), 0, 255).astype(int)
                rest[o + 2], rest[o + 1], rest[o] = int(q[0]), int(q[1]), int(q[2])
        print(f"{hk}: forearm bent {np.degrees(ang):.0f} deg at the elbow {np.round(E, 2)}: hand {np.round(H, 2)} -> grip {np.round(G, 2)} ({len(fa)} vertices)")
    ab = m.arr_offs[3] + 4
    moved = 0
    for i in range(m.N):
        for c in (1, 2):
            if rest[ab + 4 * i + c] in (15, 16):
                rest[ab + 4 * i + c] = HAND; moved += 1
    print(f"{hk}: {moved} bone refs 15/16 -> {HAND}")
    m.rest = bytes(rest)
    # 2. append the knight's pole05 (pole + cloth) -> top-right quadrant (the knight's whole flag sheet)
    arrays = [bytearray() for _ in m.strides]
    for i in V5:
        parts = cap.vertex_bytes(i)
        u, v = struct.unpack_from("<2f", parts[0])
        X = 1024 + (2 * u - 1) * 1024
        Y = (v - np.floor(v)) * 1024 if (v > 1.0001 or v < -0.0001) else v * 1024
        parts[0] = struct.pack("<2f", 0.5 + X / 4096, Y / 2048)
        parts[2] = (np.frombuffer(parts[2], '<f4') + delta).astype('<f4').tobytes()
        for k in range(len(arrays)):
            arrays[k] += parts[k]
    first = m.append_vertices([bytes(x) for x in arrays], len(V5))
    remap = {v: first + k for k, v in enumerate(V5)}
    pole_tris = [tuple(remap[i] for i in tr) for tr in g5.tris]
    cats = {}
    for g in m.groups:
        cats.setdefault(g.cat, []).append(g)
    if hk == "rv":
        # the Roman signifer (same skeleton set as the knight, vexillum on the same bone 14): both Vexillo groups (the
        # vexillum and the totem signum) draw the knight's pole + big flag; gladius, scutum, wolf pelt stay
        for g in cats["Vexillo"]:
            g.tris = list(pole_tris)
        host = cats["Vexillo"][0]
    else:
        host = next(gs[0] for c, gs in cats.items() if len(gs) == 1 and not re.match(r"(primary|secondary)active|Head|Body", c))
        host.tris = list(host.tris) + pole_tris
        # the weapon: the knight bearer's own sword (built for these flag skeletons - right on foot and on horseback).
        # The hussar's sabre was held like a spear on foot (sticking out at the hip), and no weapon at all was wrong too
        # (user 2026-11-18: "those guys need that sabre back mate"). Its texture is on the knight's attachment sheet,
        # which is the top-right quadrant here.
        gsw = [g for g in cap.groups if g.cat == "primaryactive0"][0]
        VS = sorted({i for tr in gsw.tris for i in tr})
        arr = [bytearray() for _ in m.strides]
        for i in VS:
            parts = cap.vertex_bytes(i)
            u, v = struct.unpack_from("<2f", parts[0])
            parts[0] = struct.pack("<2f", 0.5 + (1024 + (2 * u - 1) * 1024) / 4096, v * 1024 / 2048)
            for kk in range(len(arr)):
                arr[kk] += parts[kk]
        f2 = m.append_vertices([bytes(x) for x in arr], len(VS))
        rm = {v: f2 + kk for kk, v in enumerate(VS)}
        sword_tris = [tuple(rm[i] for i in tr) for tr in gsw.tris]
        for g in cats.get("primaryactive0", []):
            g.tris = list(sword_tris)
        # Heavy Hussars' wings are a 'shield' on the LEFT FOREARM (bone 15), placed to look right in the lance pose;
        # the flag skeleton raises that arm to hold the pole and the wings swung out like lances (user, battle
        # 2026-11-17): the bearer goes without wings (Late Hussars' wings are on the horse)
        for g in cats.get("shield0", []):
            g.cat = "nowings"; g.tris = [g.tris[0][:1] * 3]
        for c in [c for c in cats if c.startswith("secondaryactive")]:
            for g in cats[c]:
                g.cat = "nosecondary"; g.tris = [g.tris[0][:1] * 3]
    assert m.N < 65536
    out = f"{REL}/{hk}"
    big_rel, small_rel = f"{out}/bearer_{hk}_lod0.mesh", f"{out}/bearer_{hk}_small.mesh"
    is_cloth = lambda u, v: u >= 0.75 and KNIGHT_CLOTH[0] - 3 <= (u - 0.75) * 4 * 512 <= KNIGHT_CLOTH[2] + 3 \
        and KNIGHT_CLOTH[1] - 3 <= v * 2 * 512 <= KNIGHT_CLOTH[3] + 3
    if not DRY:
        os.makedirs(P(out), exist_ok=True)
        m.save(P(big_rel))
    small_rel = big_rel        # small flags: the full animated cloth with the knight's small-flag sheet (they sway)
    print(f"{hk}: {model} + pole in '{host.cat}', the knight's sword in hand")
    # 3. sheets
    body, bh = load(t[1]); bn, _ = load(t[2])
    att0, ah = load(a[1])
    try:
        attn0, _ = load(a[2])
    except AssertionError:            # no normal map anywhere for the wings sheet: flat
        print("    no attachment normal map: flat"); attn0 = Image.new("RGBA", (1024, 1024), (128, 128, 255, 0))
    kn_attn, _ = load(kn['att'][0][2])
    nbase = Image.new("RGBA", (2048, 2048), (128, 128, 255, 0))
    nbase.paste(rs(attn0, (1024, 1024)), (0, 0)); nbase.paste(rs(kn_attn, (1024, 1024)), (1024, 0))
    if not DRY:
        save_tc(P(f"{out}/body.texture"), rs(body, (2048, 2048)), bh)
        save_tc(P(f"{out}/body_normal.texture"), rs(bn, (2048, 2048)), bh)
        save_tc(P(f"{out}/att_normal.texture"), nbase, ah)
    tex = [(f, f"{out}/body.texture", f"{out}/body_normal.texture", t[3]) for f in FACTIONS]
    mounts = [x for x in kn['mounts']]
    for size, keys in (("", need[hk]["big"]), ("s_", need[hk]["small"])):
        for fk in sorted(keys):
            fit = by.get(f"flag_knightfit_{fk}")
            src = (by[f"flag_knight_{fk}"]['att'][0][1] if not fit else None) if not size else small_sheet("knight", fk)
            mesh_for = big_rel if not size else small_rel
            if not size and fit:
                # 2026-11-18: a flag drawn at its own proportions gets the knight cloth stretched to fit it exactly
                # (build_officer_flags knightfit): the appended pole05 vertices take that mesh's positions
                src = fit['att'][0][1]
                fpos = Mesh(P(fit['lods'][0][0])).positions()
                mv = Mesh(P(big_rel)); rest = bytearray(mv.rest); a0 = mv.arr_offs[2] + 4
                for kk, vi in enumerate(V5):
                    struct.pack_into("<3f", rest, a0 + 12 * (first + kk), *(fpos[vi] + delta))
                mv.rest = bytes(rest)
                mesh_for = f"{out}/bearer_{hk}_fit_{fk}.mesh"
                if not DRY:
                    mv.save(P(mesh_for))
            fl, _ = load(src)
            sheet = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
            sheet.paste(rs(att0, (1024, 1024)), (0, 0)); sheet.paste(rs(fl, (1024, 1024)), (1024, 0))
            if not DRY:
                save_tc(P(f"{out}/att_{size}{fk}.texture"), sheet, ah)
            att = [(f, f"{out}/att_{size}{fk}.texture", f"{out}/att_normal.texture", 0) for f in FACTIONS]
            new_entries.append(entry_like(e, f"bearer_{hk}_{size}{fk}", mesh_for, tex, att, mounts))

body_txt = st[:c0] + str(count + len(new_entries)) + st[c1:]
if not body_txt.endswith("\r\n"):
    body_txt += " \r\n"
body_txt += "".join(emit(x) for x in new_entries)
c2, _, E2 = parse(body_txt)
assert c2 == count + len(new_entries) and len(E2) + 1 == c2
print("modeldb +", len(new_entries), "bearer_* entries")

def big_model(ty, body, big):
    """the unit's big-flag officer: knight units take the per-flag fitted cloth (flag_knightfit_<flag>) when the flag
    is drawn at its own proportions (2026-11-18: fills 100% of the cloth height)"""
    if body == "hat" and ty in MOUNTED:
        return f"bearer_hat_m_{big}"
    if big in RANDOM:
        return f"bearer_knight_rb_{big}"
    if body == "knight" and f"flag_knightfit_{big}" in by:
        return f"flag_knightfit_{big}"
    if body in ("knight", "hat", "plate"):
        return f"flag_{BIG_BODY.get(ty, body)}_{big}"
    return f"bearer_{body}_{big}"


# ---------------- EDU ----------------
edu = rd(EDU)
parts = re.split(r"(?m)^(?=type\s)", edu)
done = set()
for k, b in enumerate(parts):
    mm = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not mm or mm.group(1) not in UNITS:
        continue
    ty = mm.group(1); body, big, s1, s2 = UNITS[ty]
    assert not re.search(r"(?m)^soldiers\s", b), ("mixed", ty)
    nl = "\r\n" if "\r\n" in b else "\n"
    bigm = big_model(ty, body, big)
    offs = [bigm] + [small_model(body, x) for x in (s1, s2) if x]
    b = re.sub(r"(?m)^officer\s[^\r\n]*\r?\n", "", b)
    b, n = re.subn(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda x: x.group(1) + "".join(f"officer          {o}{nl}" for o in offs), b, count=1)
    assert n == 1, ty
    parts[k] = b; done.add(ty)
    print(f"  {ty}: {offs}")
assert done == set(UNITS), set(UNITS) - done
names = {x['name'].lower() for x in new_entries} | set(by)

# ---- Romanus (2026-11-17, user): every regiment = a BIG flag on the big-flag signifer (bearer_rv_<flag>) + a small
# flag, always SPQR, on the vexillum signifer (flag_roman_spqr). Big: romanus_1 legions (and every other non-auxilia
# unit), romanus_2 auxilia, romanus_3 artillery. Units = the EDB recruit lines with hidden_resource school_romanus.
_edb = rd(P("export_descr_buildings.txt"))
_txt = open(P("text/export_units.txt"), encoding="utf-16").read()
ROMANUS = {m.group(1) for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource\s+school_romanus\b', _edb)}
for k, b in enumerate(parts):
    mm = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not mm or mm.group(1) not in ROMANUS or re.search(r"(?m)^category\s+ship", b):
        continue
    ty = mm.group(1)
    if re.search(r"(?m)^soldiers\s", b):
        print("  Romanus MIXED, no officers possible:", ty); continue
    dic = re.search(r"(?m)^dictionary\s+([^\s;]+)", b).group(1)
    nm = (re.search(r"\{%s\}([^\r\n]*)" % re.escape(dic), _txt) or [0, ty])[1].strip()
    key = ("romanus_3" if re.search(r"(?m)^category\s+siege", b) or re.search(r"Cannon|Mortar|Ribault|Rocket|Serpentine", nm)
           else "romanus_2" if "Auxilia" in nm else "romanus_1")
    offs = [f"bearer_rv_{key}", "flag_roman_spqr"]
    for o in offs:
        assert o in names, (ty, o)
    nl = "\r\n" if "\r\n" in b else "\n"
    b = re.sub(r"(?m)^officer\s[^\r\n]*\r?\n", "", b)
    b, n = re.subn(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda x: x.group(1) + "".join(f"officer          {o}{nl}" for o in offs), b, count=1)
    assert n == 1, ty
    parts[k] = b
    print(f"  Romanus {nm} ({ty}): {offs}")

# ---- Renaissance (2026-11-18, user): the European nations' units carry a BIG flag on the knight bearer, existing
# flags preferred; it takes the place of the (Commonwealth-hidden) Europa faction banner. Keys from build_officer_flags
# (fetch_ren_flags.py sources); the per-flag fitted cloth (flag_knightfit_*) when the flag keeps its own proportions.
REN_FLAGS = {
    "Hussites": "hussite", "Hussite Pavise Gunners": "hussite", "Hussite Pavise Crossbowmen": "hussite",
    "Hussar Lancers": "hungary_angels", "Vitezi Heavy Horse Archers": "hungary_angels", "Hajduks": "hungary_angels",
    "Calarasi Horse Archers": "moldavia", "Boieri Noble Cavalry": "moldavia", "Plaiesi Archers": "wallachia",
    "Greater Poland Guard": "woj_poznanskie", "Silesian Mailed Swordsmen": "silesia", "Czersk Guard": "woj_mazowieckie",
    "Bajorija": "pogon_banner", "Giltine's Chosen": "pogon_banner", "Samogitian Archers": "woj_zmudzkie",
    "Cossack Musketeers": "ukraine_tryzub", "Cossack Cavalry": "ukraine_tryzub", "Kievan Palace Guard": "woj_kijowskie",
    "Russian Vityaz Cavalry": "pskov", "Novgorod Berdiche Axemen": "novgorod", "Dvortsova Strazha Halberdiers": "pskov",   # Pskov, not Muscovy (user 2026-11-18)
    "Teutonic Knights": "teutonic", "Order Halberdiers": "teutonic", "Sword Brethren": "sword_brethren",
    "Prussian Horse Archers": "woj_malborskie", "Prussian Heavy Axemen": "woj_malborskie", "Sudovian Javelinmen": "woj_malborskie",
    "Livonian Auxiliaries": "woj_inflanckie", "Latvian Crossbowmen": "woj_inflanckie", "Estonian Rebels": "woj_inflanckie",
    "Finnish Archers": "finland", "Chude Militia": "finland", "Sami Axemen": "finland",
    "Danish Knights": "denmark", "Zealand Swordsmen": "denmark", "Skjoldborgs Crossbowmen": "denmark",
    "Swedish Lancers": "sweden", "Gotland Footmen": "gotland", "Swedish Knights": "sweden",
    "Norwegian Knights": "norway", "Norwegian Archers": "norway", "Atgeirmenn": "norway",
    "Gothic Knights": "hre", "Knights With Hammers": "hre", "Reiters": "hre",
    "Reislaufer Pikemen": "switzerland", "Reislaufer Halberdiers": "switzerland", "Swiss Pavise Hookgunners": "switzerland",
    "Flemish Pikemen": "flanders", "Brabancons": "brabant", "Burgundian Archers": "burgundy_cross",
    "Billmen": "royal_banner_england", "Hobilars": "royal_banner_england", "White Company Men-at-Arms": "royal_banner_england",
    "Welsh Longbowmen": "wales",
    "Scots Pikemen": "royal_banner_scotland", "Noble Highland Archers": "royal_banner_scotland", "Clansmen": "royal_banner_scotland",
    "Galloglaich": "ireland_harp", "Irish Kerns": "ireland_harp",
    "Gendarmes": "france_royal", "French Mounted Archers": "france_royal", "Huissiers d'Armes Voulgiers": "france_royal",
    "Chevaliers de Toulouse": "toulouse", "Toulousain Crossbowmen": "toulouse", "Provencal Voulgier Serjeants": "toulouse",
    "Jinetes": "castile_leon", "Rodeleros Swordsmen": "castile_leon", "Knights of Santiago": "santiago",
    "Almogavar Skirmishers": "senyera", "Catalan Crossbowmen": "senyera", "Catalan Knights": "senyera",
    "Sforzeschi Knights": "milan", "Ronconieri Milanesi": "milan", "Milanese Provisionati Arquebusiers": "milan",
    "Venetian Heavy Infantry": "venice", "Arsenalotti Arbalestiers": "venice", "Fanti da Mar": "venice",
    "Genoese Pavise Arbalestiers": "genoa", "Genoese Marines": "genoa", "Banner of Saint George": "genoa",
    "Florentine Citizen Pikemen": "florence", "Pisan Archers": "pisa", "Sienese Handgunners": "siena",
    "Papal Guard": "papal_keys", "Cohorta Pontifica Guard": "papal_keys", "Pontifical Swiss Guard": "swiss_guard",
    "Sicilio-Norman Knights": "sicily", "Sicilio-Norman Foot Knights": "sicily", "Sicilian Javelineers": "sicily",
    "Uskok Arquebusiers": "croatia", "Croatian Cuirassiers": "croatia", "Oklopnici Halberdiers": "croatia",
    "Bosnian Royal Guard": "bosnia", "Krajisnici Axemen": "bosnia", "Bosnian Crossbowmen": "bosnia",
    "Vlastela": "serbia", "Serbian Gusars": "serbia", "Puskari Arquebusiers": "serbia",
    "Bolyars Noble Cavalry": "bulgaria", "Zhelezoodezhdnitsi Heavy Macemen": "bulgaria", "Samostreltsi Heavy Crossbowmen": "bulgaria",
    "Stradiots": "albania", "Arvanite Heavy Lancers": "albania", "Tosk Heavy Macemen": "albania",
    "Varangian Guard": "byzantium", "Cretan Archers": "byzantium", "Menaulatoi Pikemen": "byzantium",
    "Monaspa Lancers": "georgia", "Khevsur Heavy Swordsmen": "georgia", "Svanian Hunters": "georgia",
    "Nakharar Lancers": "cilicia", "Royal Asbeds": "cilicia", "Heavy Cilician Swordsmen": "cilicia",
    "Knights Hospitaller": "hospitallers", "Hospitaller Foot Knights": "hospitallers",
    "Knights of Jerusalem": "jerusalem", "Turcopoles Horse Archers": "jerusalem", "Knights Templar": "templar",
}
ren_done = set()
for k, b in enumerate(parts):
    mm = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not mm or mm.group(1) not in REN_FLAGS:
        continue
    ty = mm.group(1); fk = REN_FLAGS[ty]
    if re.search(r"(?m)^soldiers\s", b):
        print("  Renaissance MIXED, no officers possible:", ty); continue
    om = f"flag_knightfit_{fk}" if f"flag_knightfit_{fk}" in names else f"flag_knight_{fk}"
    assert om in names, (ty, om)
    nl = "\r\n" if "\r\n" in b else "\n"
    b = re.sub(r"(?m)^officer\s+(banner_europa|flag_knight\w*|bearer_\w+)[ \t]*\r?\n", "", b)     # rerun-safe
    b, n = re.subn(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda x: x.group(1) + f"officer          {om}{nl}", b, count=1)
    assert n == 1, ty
    offs = re.findall(r"(?m)^officer\s+(\S+)", b)
    if len(offs) > 3:
        print("  WARN more than 3 officers:", ty, offs)
    parts[k] = b; ren_done.add(ty)
print(f"  Renaissance: big knight flags on {len(ren_done)} units; missing: {sorted(set(REN_FLAGS) - ren_done)}")
# ---- European regiments (2026-11-18, user: "national small flags behind the european one"): the unmixed units keep
# the Europa faction banner first and get a random medieval nation flag (random_sets EU_UNITS) as the second officer
eu_done = set()
for k, b in enumerate(parts):
    mm = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if not mm or mm.group(1) not in EU_UNITS:
        continue
    ty = mm.group(1)
    if re.search(r"(?m)^soldiers\s", b):
        print("  European MIXED, no officers possible:", ty); continue
    offs = ["banner_europa", f"bearer_knight_r_{EU_UNITS[ty]}"]
    for o in offs:
        assert o in names, (ty, o)
    nl = "\r\n" if "\r\n" in b else "\n"
    b = re.sub(r"(?m)^officer\s[^\r\n]*\r?\n", "", b)
    b, n = re.subn(r"(?m)^(soldier\s[^\r\n]*\r?\n)", lambda x: x.group(1) + "".join(f"officer          {o}{nl}" for o in offs), b, count=1)
    assert n == 1, ty
    parts[k] = b; eu_done.add(ty)
print(f"  European: banner + random nation flag on {len(eu_done)} units; missing: {sorted(set(EU_UNITS) - eu_done)}")
for ty, (body, big, s1, s2) in UNITS.items():
    for o in [big_model(ty, body, big)] + [small_model(body, x) for x in (s1, s2) if x]:
        assert o.lower() in names, (ty, o)

if not DRY:
    os.makedirs(BK, exist_ok=True)
    for f in (MODELDB, EDU):
        dst = os.path.join(BK, os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)
    open(MODELDB, "w", encoding="latin-1", newline="").write(body_txt)
    open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
    print("written")
else:
    print("DRY RUN")
