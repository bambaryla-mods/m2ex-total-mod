"""Flag-bearer officers (2026-11-17, user): 45 flags x 4 bodies -> modeldb entries flag_<body>_<flag>.
Bodies: knight  = SS6.3 northern_captain_early_flag (5 random flag variants: pole01..05)
        hat     = 1648 hat flag bearer (y1648_flagger_hat, animated cloth on MTW2_Flagger)
        plate   = SS6.3 Knights_of_origo_banner (full-plate order knight, square banner)
        roman   = DBM Roman_Signifer_Gemina (wolf-pelt signifer, vexillum; its cloth UVs are moved to a 3x bigger
                  free area of our copy of the sheet so the flag gets real resolution)
Every body gets 1024 sheets (M2EX resamples the attachment half to the body size), texconv BC3 encoding, and a
normal map whose flag areas are blurred (the original crinkle noise made flags look crunchy).
Orientation per cloth area, from which sheet edge the pole is on (mesh geometry, 2026-11-17) + game-up = sheet-right
for the sideways ones (1648 tests): "up" pole left; "rot" pole on top (hat cloth, knight pole03): art turned 90 deg CW;
"tr" pole at the bottom (knight pole04 pennant): anti-diagonal mirror. The 1648 tests of 2026-11-16 were seen from the
flag's back, which is why TRANSVERSE looked right there.
Rework 2026-11-17 (user): one cloth shape per body - hat = big rectangle, knight = the Lithuanian outline of the
Pogon banner on his wide cloth (pole01..04 groups now draw pole05's triangles, so the random variants are gone), plate =
vertical rectangle, roman = near-square vexillum. Flags are rendered whole at each cloth's REAL 3D proportions (ASPECT,
measured from the mesh) by officer_flags_compose.render: no cropping, hoist strip kept clear.
usage: python build_officer_flags.py <SS6.3 mod dir> <1648 mod dir> <DBM mod dir> <composed flag dir> [--dry] [--only body]
Outputs: data/unit_models/_Units/ss63_flags/<body>/..., modeldb entries; backup data/_backup_officer_flags_2026-11-17."""
import sys, os, re, struct, shutil, subprocess, tempfile, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texio
import officer_flags_compose as compose
import flag_borders
from m2mesh import Mesh
from modeldb import parse, emit, Reader
from PIL import Image, ImageFilter, ImageChops
import numpy as np

SS, YM, DBM, FLAGDIR = sys.argv[1:5]
DRY = "--dry" in sys.argv
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
# --flags k1,k2: build / replace only these flag keys (2026-11-17: britain for knight + plate without touching the rest)
FLAGS_ONLY = set(sys.argv[sys.argv.index("--flags") + 1].split(",")) if "--flags" in sys.argv else None
SD = os.path.join(SS, "data")
P = lambda *a: os.path.join(SD, *a)
REL = "unit_models/_Units/ss63_flags"
TEXCONV = os.environ.get("TEXCONV", "texconv.exe")  # DirectXTex texconv: set TEXCONV to its full path, or put it on PATH
SIZE = 1024
MODELDB = P("unit_models", "battle_models.modeldb")
BK = P("_backup_officer_flags_2026-11-17")


def save_tc(dst, img, hdr):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "t.png"); img.save(src)
        subprocess.run([TEXCONV, "-nologo", "-y", "-f", "BC3_UNORM", "-m", "0", "-o", td, src], check=True,
                       stdout=subprocess.DEVNULL)
        dds = open(os.path.join(td, "t.dds"), "rb").read()
    open(dst, "wb").write(hdr + dds)


def rs(im, size):
    """resize without Pillow's premultiplied-alpha RGBA path, which turns every alpha-0 texel black (normal maps keep
    alpha 0; cut-outs got dark rims)"""
    if im.mode != "RGBA":
        return im.resize(size, Image.LANCZOS)
    return Image.merge("RGBA", [c.resize(size, Image.LANCZOS) for c in im.split()])


def shade(im):
    W, H = im.size
    xs = np.arange(W) / W
    f = 0.5 * np.sin(xs * 2 * math.pi * 2.3 + 0.7) + 0.3 * np.sin(xs * 2 * math.pi * 5.1 + 2.0)
    v = 0.96 + 0.03 * f[None, :] - 0.03 * (np.arange(H)[:, None] / H)
    a = np.asarray(im.convert("RGB")).astype(np.float32) * v[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    out.putalpha(im.convert("RGBA").split()[3])  # keep the flag's outline
    return out


ARMS_ASPECT = 4 / 3   # a coat of arms on its field has no proportions of its own: the hat cuts it to 4:3


# per-body options (2026-11-17, from battle screenshots):
#   roman: the vexillum hangs from a crossbar with the staff in the middle - no hoist strip, crests centred; the top
#   9% of its cloth wraps round the crossbar (texture rows 0-0.09 sit at 3D height 0-0.03), so the art starts below it;
#   no Pogon arms (that source has the banner outline drawn on it)
BODY_OPTS = {"roman": {"hoist": 0.0, "center": True, "sleeve": 0.09, "skip": {"pogon_arms"}},
             # wide plate (2026-11-17): the plate cloth stretched away from the pole to 1.6:1 for wide banners of arms
             # (the 2:1 royal standard was "kinda tiny" at its own proportions on the 0.85:1 cloth); only these flags
             "platew": {"only": {"royal_standard_uk", "royal_standard_uk_scotland", "royal_banner_england", "britain"}},
             "knightw": {"only": {"royal_standard_uk", "royal_standard_uk_scotland"}}}


# bandana borders (user 2026-11-17: "Each flag should end up with one of those three frames"): Lithuanian lands = the
# leaf vine, state/national flags = the scroll ring, every Crown voivodeship = wave & dots
LITH_LANDS = {"woj_wilenskie", "woj_trockie", "woj_zmudzkie", "woj_nowogrodzkie", "woj_brzeskolitewskie", "woj_minskie",
              "woj_polockie", "woj_witebskie", "woj_mscislawskie", "woj_smolenskie", "woj_inflanckie", "pogon_banner", "pogon_arms"}
STATE = {"rzeczpospolita", "kingdom_poland", "poland", "january_uprising", "hungary_angels", "lubeck", "ukraine_tryzub"}
# British royal banners + English counties (2026-11-17): state-flag frame, drawn at their own proportions (fill)
BRITISH = {"royal_standard_uk", "royal_standard_uk_scotland", "royal_banner_england", "royal_banner_scotland",
           "lancashire", "yorkshire", "wessex"}
# the user's three Romanus flags (2026-11-17): legions / auxilia / artillery; same treatment (romanus_1's diagonal
# bands would be broken by the stripes fitter)
BRITISH |= {"romanus_1", "romanus_2", "romanus_3"}
# the user's Polish-adjacent flags (2026-11-18, Burgher units): extra_0 lozenge cross, extra_1 tricolour + eagle shield,
# extra_2 triangle at the hoist, extra_3 crowned Piast eagle - own proportions (crosses/triangles break the fitter)
BRITISH |= {"extra_0", "extra_1", "extra_2", "extra_3", "extra_4"}
# Renaissance nation flags (2026-11-18, fetch_ren_flags.py): the rectangular ones at their own proportions; the arms
# sit on their field like the voivodeships; the tall Templar gonfanon goes through the stripes fitter
REN_FILL = {"albania", "bulgaria", "burgundy_cross", "byzantium", "castile_leon", "cilicia", "denmark", "flanders",
            "florence", "france_royal", "genoa", "georgia", "hospitallers", "hre", "hussite", "milan", "moldavia",
            "norway", "novgorod", "papal_keys", "pisa", "senyera", "serbia", "sicily", "siena", "swiss_guard",
            "switzerland", "teutonic", "toulouse", "venice", "wales", "wallachia", "templar", "pskov"}
BRITISH |= REN_FILL
# Native protectorate country flags (2026-11-23, country_flags.py; user-picked ones in flag_sources/countries/USER_PICKS.md)
COUNTRY_FILL = {"almohads_moroccan", "hungary_user", "jerusalem_crusader_states", "khwarazm", "kievan_rus", "kipchaks",
                "pogon_banner", "portugal_1185", "vladimir", "volga_bulgharia", "serbia_user", "kievan_rus_user"}
_uf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flag_sources", "countries", "user_flags.json")
if os.path.exists(_uf):   # user-sent protectorate flags (add_protectorate_flag.py)
    import json as _json
    COUNTRY_FILL |= set(_json.load(open(_uf, encoding="utf-8")).values())
BRITISH |= COUNTRY_FILL
# no-tail rectangles (2026-12-07, user: Eneidain Refugees banner "full sized rectangle, without the tail thing"): their
# knightfit cloth is stretched so the WHOLE cloth (body + tail) is the flag, drawn without the Lithuanian cut; no frame
NOTAIL = {"eneidain_refugee"}
BRITISH |= NOTAIL
STATE |= BRITISH
NOFRAME = {"royal_banner_scotland"} | NOTAIL
# 2026-12-14 (user: "remove the wing that's hanging there and replace it with a bigger banner instead (no transparency)"):
# NO knight cloth has the Lithuanian tail any more. The knight bodies are built with mode "whole" = the flag covers the
# whole cloth, opaque. no_tail_banners.py then gives every bearer's cloth its final (bigger) size: run it after this
# script, unit_banners.py and the dec03 / batch bearer builders.


def frame_of(fk):
    # 2026-11-17: the bandana frames were too complex for these small cloths ("let's fall back to the first pattern -
    # cant just python generate similar ones?"): simple drawn dots / motif / dots borders, one motif per group
    return "dotzigzag" if fk in LITH_LANDS else "dotbraid" if fk in STATE else "dotwave"


def art(fk, w, h, hoist=None, center=False):
    """the flag inside its bandana border, w x h; -> (RGBA, band colour)"""
    img = IMGS[fk]
    # a flag narrower than the space inside the frame (the Pogon banner): centred on its stretched field, not
    # extended from its fly edge (that showed a seam)
    narrow = lambda wi, hi: MAN[fk]["kind"] == "flag" and img.width / img.height < 0.88 * wi / hi
    if fk in NOFRAME:      # flags with a border of their own (user 2026-11-17: the Scottish royal banner's tressure)
        im = compose.render(MAN[fk], img, w, h, 0.0, center or narrow(w, h)).convert("RGBA")
        a = np.asarray(im).astype(np.float32)
        edge = np.concatenate([a[0, :, :3], a[-1, :, :3], a[:, 0, :3], a[:, -1, :3]])
        return im, np.median(edge, axis=0) * 0.6          # band (knight tail / roman sleeve) = its edge, darkened
    st = frame_of(fk)
    # thicker frame + bolder strokes on the fine styles: on these small cloths (plate ~355x388 texels) the thin
    # bandana lines aliased into "kinda crunchy" (user, 2026-11-17); wave & dots is bold already
    return flag_borders.framed(lambda wi, hi: compose.render(MAN[fk], img, wi, hi, 0.0, center or narrow(wi, hi)),
                               w, h, st, thick=0.10)


def upright_piece(fk, pw, ph, mode, opts=None):
    """flag fk rendered upright (hoist left) at pw x ph. mode None = fill the cloth; "lith" = cut to the Lithuanian
    outline; "fit" = cut the cloth down to the flag's own proportions (the hat's square cloth, 2026-11-17): the flag
    hangs from the top of the pole and the rest of the cloth is cut away"""
    e, img = MAN[fk], IMGS[fk]
    if mode == "whole":      # the flag covers the whole cloth, nothing cut away
        return shade(art(fk, pw, ph)[0])
    if e.get("fill") and mode in (None, "lith") and not (opts or {}).get("center"):
        # 2026-11-17 (user): the Union Flag keeps its own rectangle on the knight (inside the Lithuanian outline, tail
        # kept) and on the plate: drawn full width at its proportions from the top, the cloth below cut away
        fa = img.width / img.height
        if mode == "lith":
            mask, frac = compose.lith_mask(LITH, pw, ph); mw = round(pw * frac)
        else:
            mask, mw = None, pw
        fh = min(ph, round(mw / fa))
        im, band = art(fk, mw, fh)
        a = np.zeros((ph, pw, 4), np.uint8)
        a[:fh, :mw] = np.asarray(im)
        a[fh:, :mw, :3] = np.asarray(im)[-1:, :, :3]          # colour under the cut = the bottom edge (bilinear)
        if mode == "lith":
            a[:, mw:, :3] = band; a[:, mw:, 3] = 255             # the tail along the top, band colour
        p = shade(Image.fromarray(a, "RGBA"))
        al = np.asarray(p)[..., 3].copy()
        if mask is not None:
            al = np.minimum(al, np.asarray(mask))
        al[fh:, :] = 0                                           # nothing below the flag (the tail is along the top)
        p.putalpha(Image.fromarray(al))
        return p
    if mode == "fit":
        fa = ARMS_ASPECT if e["kind"] == "arms" else img.width / img.height
        fw, fh = (pw, round(pw / fa)) if fa >= pw / ph else (round(ph * fa), ph)
        p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        f = shade(art(fk, fw, fh)[0])
        a = np.asarray(f).copy()
        a = np.pad(a, ((0, ph - fh), (0, pw - fw), (0, 0)), mode="edge")   # colour under the cut = the flag's edge
        a[fh:, :, 3] = 0; a[:, fw:, 3] = 0
        return Image.fromarray(a, "RGBA")
    if mode != "lith":
        o = opts or {}
        top = round(ph * o.get("sleeve", 0))
        im, band = art(fk, pw, ph - top, center=o.get("center", False))
        a = np.asarray(im)
        sleeve = np.empty((top, pw, 4), np.uint8); sleeve[..., :3] = band; sleeve[..., 3] = 255
        a = np.concatenate([sleeve, a], axis=0)                  # the strip round the crossbar: plain band colour
        return shade(Image.fromarray(a, "RGBA"))
    mask, frac = compose.lith_mask(LITH, pw, ph)
    mw = round(pw * frac)
    body_im, band = art(fk, mw, ph)
    body = np.asarray(body_im)
    tail = np.empty((ph, pw - mw, 4), np.uint8); tail[..., :3] = band; tail[..., 3] = 255       # the tail in the band colour
    p = Image.fromarray(np.concatenate([body, tail], axis=1), "RGBA")
    p = shade(p)
    p.putalpha(mask)
    return p


RING = 8  # texels around a cloth area: the upscaled vanilla sheet bleeds cloth there, which shows along cut-out edges


def paint(sheet, fk, rect, orient, aspect, mode=None, opts=None):
    """aspect = the cloth's real width/height in game (hoist->fly / along the pole)"""
    x0, y0, x1, y1 = rect; w, h = x1 - x0, y1 - y0
    gw, gh = (w, h) if orient == "up" else (h, w)        # the area's size in upright terms
    ph = max(gh, 512); pw = round(ph * aspect)       # 512+: the bandana borders need the resolution
    piece = rs(upright_piece(fk, pw, ph, mode, opts), (gw, gh))
    if orient == "rot":      # pole on the top edge, game-up = sheet-right: the sheet is the art turned 90 deg clockwise
        piece = piece.transpose(Image.ROTATE_270)
    elif orient == "tr":     # pole on the bottom edge, game-up = sheet-right: mirrored across the anti-diagonal
        piece = piece.transpose(Image.TRANSVERSE)
    # cut-out = the cloth's own shape with its painted bullet holes closed, times the flag's outline (knight only)
    cloth = sheet.crop(rect).split()[3].filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.MinFilter(25))
    piece = piece.convert("RGBA")
    cut = piece.split()[3]
    if mode != "whole":                          # a whole cloth is opaque: the sheet's alpha may still hold an old cut-out
        piece.putalpha(ImageChops.multiply(cloth, cut))
    sheet.paste(piece, rect[:2])
    # where the flag is cut away at the area's border, clear the bleed ring too; a full no-tail rectangle gets its own
    # edge colour there (the vanilla cloth's red-brown rim bled in as a thin red line, user 2026-12-07)
    whole = mode == "whole"
    if mode or np.asarray(cut).min() < 128:
        RG = 24 if whole else RING   # no-tail: nothing else near it on the bearer sheet; wider = clean far mips
        ext = np.pad(np.asarray(cut), RG, mode="edge")
        X0, Y0 = max(0, x0 - RG), max(0, y0 - RG)
        X1, Y1 = min(sheet.width, x1 + RG), min(sheet.height, y1 + RG)
        ext = ext[Y0 - (y0 - RG):Y1 - (y0 - RG), X0 - (x0 - RG):X1 - (x0 - RG)]
        a = np.asarray(sheet).copy()
        ring = np.ones(ext.shape, bool); ring[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = False
        sub = a[Y0:Y1, X0:X1, 3]
        sub[ring & (ext < 128)] = 0
        col = np.pad(np.asarray(piece)[..., :3], ((RG, RG), (RG, RG), (0, 0)), mode="edge")
        col = col[Y0 - (y0 - RG):Y1 - (y0 - RG), X0 - (x0 - RG):X1 - (x0 - RG)]
        keep = ring & (ext >= 128)
        a[Y0:Y1, X0:X1, :3][keep] = col[keep]
        if whole:                           # opaque too, or far mips average the edge alpha below the cut-out
            a[Y0:Y1, X0:X1, 3][keep] = 255
        sheet.paste(Image.fromarray(a, "RGBA"))


def flag_normals(nm, regions, radius=6, flat=True):
    """a moved cloth area takes the normals of the area it came from (the free space held unrelated bumps and a
    non-zero alpha = shine patches, seen in battle 2026-11-17); then blurred, and the alpha (shine) cleared"""
    for r in regions:
        rect, src = r[0], r[4]
        if flat:   # flat cloth: the vanilla areas carry their old emblems in relief (plate's order cross, knight's eagle)
            nm.paste(Image.new("RGBA", (rect[2] - rect[0], rect[3] - rect[1]), (128, 128, 255, 0)), rect[:2])
            continue
        if src:
            nm.paste(rs(nm.crop(src), (rect[2] - rect[0], rect[3] - rect[1])), rect[:2])
        piece = nm.crop(rect).convert("RGB").filter(ImageFilter.GaussianBlur(radius)).convert("RGBA")
        piece.putalpha(0)
        nm.paste(piece, rect[:2])
    return nm


def raster_bbox(mesh, gname, W, H, keep):
    g = [x for x in mesh.groups if x.name == gname][0]; uv = mesh.array(0)
    xs, ys = [], []
    for t in g.tris:
        p = [struct.unpack_from("<2f", uv, i * 8) for i in t]
        q = [((2 * u - 1) * W, v * H) for u, v in p]
        if all(keep(x, y) for x, y in q):
            xs += [x for x, y in q]; ys += [y for x, y in q]
    return (round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys)))


def entry_at(text, name):
    m = re.search(r'(?mi)^%d %s ?\r?\n' % (len(name), re.escape(name)), text)
    r = Reader(text); r.p = m.start()
    e = {'name': r.str(), 'flag': r.tok()}; n = r.int()
    e['lods'] = [(r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['tex'] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
    n = r.int(); e['att'] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['mounts'] = []
    for _ in range(n):
        mm = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
        mm['pri'] = [r.str() for _ in range(r.int())]; mm['sec'] = [r.str() for _ in range(r.int())]
        e['mounts'].append(mm)
    e['torch'] = [r.tok() for _ in range(7)]
    return e


def free_rect(mesh, W, H, exclude_rect, aspect, step=4):
    """largest free rectangle (w/h = aspect) on the attachment half not covered by any other UV triangle"""
    from PIL import ImageDraw
    mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
    uv = mesh.array(0)
    for g in mesh.groups:
        for t in g.tris:
            p = [struct.unpack_from("<2f", uv, i * 8) for i in t]
            if min(u for u, v in p) < 0.5:
                continue
            q = [((2 * u - 1) * W, v * H) for u, v in p]
            if all(exclude_rect[0] - 1 <= x <= exclude_rect[2] + 1 and exclude_rect[1] - 1 <= y <= exclude_rect[3] + 1 for x, y in q):
                continue
            d.polygon(q, fill=255, outline=255)
    m = (np.asarray(mask.filter(ImageFilter.MaxFilter(9))) > 0).astype(np.int32)
    ii = np.pad(m, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    for h in range(H, 40, -step):
        w = int(h * aspect)
        if w > W:
            continue
        for y in range(0, H - h + 1, step):
            for x in range(0, W - w + 1, step):
                s = ii[y + h, x + w] - ii[y, x + w] - ii[y + h, x] + ii[y, x]
                if s == 0:
                    return (x, y, x + w, y + h)
    raise SystemExit("no free rect")


def remap_island(m, gname, old, nr):
    """move the group's UVs that lie inside `old` (attachment-sheet pixels) linearly onto `nr`; stays in the u>=0.5 half"""
    rest = bytearray(m.rest); uv0 = m.arr_offs[0] + 4; moved = 0
    g = [x for x in m.groups if x.name == gname][0]
    for i in {i for t_ in g.tris for i in t_}:
        u, v = struct.unpack_from("<2f", rest, uv0 + 8 * i)
        x, y = (2 * u - 1) * SIZE, v * SIZE
        if u >= 0.5 and old[0] - 1 <= x <= old[2] + 1 and old[1] - 1 <= y <= old[3] + 1:
            nx = nr[0] + (x - old[0]) * (nr[2] - nr[0]) / (old[2] - old[0])
            ny = nr[1] + (y - old[1]) * (nr[3] - nr[1]) / (old[3] - old[1])
            struct.pack_into("<2f", rest, uv0 + 8 * i, 0.5 + nx / (2 * SIZE), ny / SIZE); moved += 1
    m.rest = bytes(rest)
    return moved


# ---------------- inputs ----------------
FACTIONS = [f.split(",")[0].strip() for f in re.findall(r'(?m)^faction\s+([^\r\n]+)', open(P("descr_sm_factions.txt"), encoding="latin-1").read())]
FACTIONS += ["merc"]   # the texture line of a unit hired as a mercenary (a missing one is a fatal assert, 2026-11-17)
MAN, IMGS, LITH = compose.load(FLAGDIR)
# geometric flags are stretched to the cloth (2026-11-17: the Union Flag on the tall plate cloth went through the
# stripes+emblem fitter, which shrank the crosses into a band with plain blue above and below)
for _k in ("britain",) + tuple(sorted(BRITISH)):
    if _k in MAN:
        MAN[_k]["fill"] = True
flags = sorted(MAN) if not FLAGS_ONLY else sorted(f for f in MAN if f in FLAGS_ONLY)
print(len(flags), "flags,", len(FACTIONS), "factions")
st = open(MODELDB, encoding="latin-1", newline="").read()
count, _, SE = parse(st)
# --only <body> replaces just that body's entries (it used to drop all 175 and add back one body's)
old_flags = [e for e in SE if e['name'].lower().startswith(f"flag_{ONLY}_" if ONLY else "flag_")]
if FLAGS_ONLY:
    old_flags = [e for e in old_flags if any(e['name'].lower().endswith("_" + f) for f in FLAGS_ONLY)]
for e in sorted(old_flags, key=lambda e: e['span'][0], reverse=True):  # rebuild: drop this script's earlier entries
    s, t = e['span']
    while t < len(st) and st[t] in " \r\n":
        t += 1
    st = st[:s] + st[t:]
if old_flags:
    print("replacing", len(old_flags), "earlier flag_* entries")
count, (c0, c1), SE = parse(st)
st = st[:c0] + str(count - len(old_flags)) + st[c1:]
count, (c0, c1), SE = parse(st)
ss_by = {e['name'].lower(): e for e in SE}
assert FLAGS_ONLY or not any(n.startswith(f"flag_{ONLY}_" if ONLY else "flag_") for n in ss_by)
# read only by the roman body: DBM left the UnitLibrary 2026-12-05, knightfit builds must not need it
dbm_db = lambda: open(os.path.join(DBM, "data", "unit_models", "battle_models.modeldb"), encoding="latin-1").read()
ss_path = lambda rel: P(*rel.split("/"))


def tex_of(e, fac=None):
    t = next((x for x in e['tex'] if fac and x[0].strip() == fac), e['tex'][0])
    a = next((x for x in e['att'] if fac and x[0].strip() == fac), e['att'][0])
    return t, a


new_entries = []


def build_body(key, template, body_diff, body_norm, att_src, att_norm, regions, src_root, mesh_rel=None, extra_mounts=None, att_scale=None,
               flat=True):
    """regions: [(rect on the SIZE sheet, orient, real aspect, mode, original rect if the UVs were moved)]"""
    out = f"{REL}/{key}"
    bd, bh = texio.load(os.path.join(src_root, *body_diff.split("/")))
    bn, _ = texio.load(os.path.join(src_root, *body_norm.split("/")))
    att, ah = texio.load(os.path.join(src_root, *att_src.split("/")))
    an, _ = texio.load(os.path.join(src_root, *att_norm.split("/")))
    bd, bn, att, an = (rs(x, (SIZE, SIZE)) if x.size != (SIZE, SIZE) else x for x in (bd, bn, att, an))
    an = flag_normals(an, regions, flat=flat)
    if not DRY:
        save_tc(ss_path(f"{out}/body.texture"), bd, bh)
        save_tc(ss_path(f"{out}/body_normal.texture"), bn, bh)
        save_tc(ss_path(f"{out}/att_normal.texture"), an, ah)
    sprite = template['tex'][0][3]
    opts = BODY_OPTS.get(key, {})
    for fk in flags:
        if fk in opts.get("skip", ()) or (opts.get("only") and fk not in opts["only"]):
            continue
        sheet = att.copy()
        for r, o, asp, mode, _src in regions:
            paint(sheet, fk, r, o, asp, mode, opts)
        if not DRY:
            save_tc(ss_path(f"{out}/flag_{fk}.texture"), sheet, ah)
        if fk in ("pogon_banner", "ukraine_tryzub", "rzeczpospolita", "hungary_angels") and os.environ.get("PREVIEW_DIR"):
            sheet.save(os.path.join(os.environ["PREVIEW_DIR"], f"sheet_{key}_{fk}.png"))
        e = {'name': f"flag_{key}_{fk}", 'flag': template['flag'] if re.fullmatch(r'\d+', template['flag']) else '1',
             'lods': [(mesh_rel or p, d) for p, d in template['lods']] if mesh_rel else list(template['lods']),
             'tex': [(f, f"{out}/body.texture", f"{out}/body_normal.texture", sprite) for f in FACTIONS],
             'att': [(f, f"{out}/flag_{fk}.texture", f"{out}/att_normal.texture", 0) for f in FACTIONS],
             'mounts': [dict(m) for m in template['mounts']] + [dict(m) for m in (extra_mounts or [])],
             'torch': template['torch']}
        new_entries.append(e)
    print(f"{key}: {len(flags) - len(opts.get('skip', ()))} flags, regions {regions}")
    for f in os.listdir(ss_path(out)) if os.path.isdir(ss_path(out)) else []:   # textures of flags no longer built
        if f.startswith("flag_") and (f[5:-8] not in MAN or f[5:-8] in opts.get("skip", ())) and not DRY:
            os.remove(os.path.join(ss_path(out), f)); print("  removed", f)


S = SIZE / 512
# real width (hoist->fly) / height (along the pole) of each cloth, from the mesh positions (2026-11-17)
ASPECT = {"knight": 1.748 / 0.994, "hat": 1.944 / 1.921, "plate": 0.846 / 1.000, "roman": 0.395 / 0.457}
# ---- knight: SS6.3 northern captain (512 sheets -> 1024) ----
if ONLY in (None, "knight"):
    tk = ss_by["northern_captain_early_flag"]; t, a = tex_of(tk, "poland")
    # one cloth for every knight: the wide pole05 cloth (1.76:1 in 3D), cut to the Lithuanian outline
    km = Mesh(ss_path(tk['lods'][0][0]))
    g5 = [g for g in km.groups if g.name == "pole05"][0]
    for g in km.groups:
        if g.name in ("pole01", "pole02", "pole03", "pole04"):
            g.tris = list(g5.tris)
    mesh_rel = f"{REL}/knight/northern_captain_flag_lith_lod0.mesh"
    if not DRY:
        os.makedirs(os.path.dirname(ss_path(mesh_rel)), exist_ok=True); km.save(ss_path(mesh_rel))
    build_body("knight", tk, t[1], t[2], a[1], a[2], [(tuple(round(v * S) for v in (202, 324, 401, 455)), "up", ASPECT["knight"], "whole", None)],
               SD, mesh_rel=mesh_rel)

# ---- knightw: the knight with his cloth stretched away from the pole so a 2:1 banner of arms fills the full height ----
# (2026-11-17: the royal standard at its own shape filled ~60% of the knight's height and looked "substantially smaller"
# than the hat's Union Flag). Only the across (hoist->fly) direction is stretched: the cloth bones 15/16 pin its height
# in the animation, while the width follows the mesh (seen on the shrunk small flags), so the sway is kept.
if ONLY in (None, "knightw"):
    tk = ss_by["northern_captain_early_flag"]; t, a = tex_of(tk, "poland")
    km = Mesh(ss_path(f"{REL}/knight/northern_captain_flag_lith_lod0.mesh"))
    KR = tuple(round(v * S) for v in (202, 324, 401, 455))
    g = [x for x in km.groups if x.name == "pole05"][0]
    V = sorted({i for tr in g.tris for i in tr})
    uvk = np.frombuffer(km.array(0), "<f4").reshape(-1, 2); pos = km.positions().copy()
    ink = lambda u, v: u >= 0.5 and KR[0] - 3 <= (2 * u - 1) * SIZE <= KR[2] + 3 and KR[1] - 3 <= v * SIZE <= KR[3] + 3
    cl = [v for v in V if ink(*uvk[v])]; wd = [v for v in V if not ink(*uvk[v])]
    cw = pos[wd].mean(0); _, _, vt = np.linalg.svd(pos[wd] - cw, full_matrices=False); ax = vt[0]
    KW = 2.0                                                        # the whole cloth 2:1
    k = KW / ASPECT["knight"]
    tt = (pos[cl] - cw) @ ax; proj = cw + np.outer(tt, ax)
    pos[cl] = proj + k * (pos[cl] - proj)
    rest = bytearray(km.rest); a0 = km.arr_offs[2] + 4
    for v in cl:
        struct.pack_into("<3f", rest, a0 + 12 * v, *pos[v])
    km.rest = bytes(rest)
    mesh_rel = f"{REL}/knightw/northern_captain_flag_wide_lod0.mesh"
    if not DRY:
        os.makedirs(os.path.dirname(ss_path(mesh_rel)), exist_ok=True); km.save(ss_path(mesh_rel))
    print(f"knightw: {len(cl)} cloth vertices stretched x{k:.2f} across (cloth {KW:.2f}:1)")
    build_body("knightw", tk, t[1], t[2], a[1], a[2], [(KR, "up", KW, "whole", None)], SD, mesh_rel=mesh_rel)

# ---- knightfit: per flag, the knight's cloth stretched across so its body has EXACTLY the flag's proportions ----
# (2026-11-18, user: "the big flag is small again, you sure it takes 100% possible size?" - a 1.5-1.75:1 flag at its
# own shape on the 1.19:1 knight body filled 68-79% of the height). One mesh per flag: flag_knightfit_<flag>,
# files in ss63_flags/knightfit_<flag>/. Only flags drawn at their own proportions (the `fill` ones).
if ONLY in (None, "knightfit"):
    tk = ss_by["northern_captain_early_flag"]; t, a = tex_of(tk, "poland")
    KR = tuple(round(v * S) for v in (202, 324, 401, 455))
    for fk in sorted(k for k in MAN if MAN[k].get("fill") and (not FLAGS_ONLY or k in FLAGS_ONLY)):
        km = Mesh(ss_path(f"{REL}/knight/northern_captain_flag_lith_lod0.mesh"))
        g = [x for x in km.groups if x.name == "pole05"][0]
        V = sorted({i for tr in g.tris for i in tr})
        uvk = np.frombuffer(km.array(0), "<f4").reshape(-1, 2); pos = km.positions().copy()
        ink = lambda u, v: u >= 0.5 and KR[0] - 3 <= (2 * u - 1) * SIZE <= KR[2] + 3 and KR[1] - 3 <= v * SIZE <= KR[3] + 3
        cl = [v for v in V if ink(*uvk[v])]; wd = [v for v in V if not ink(*uvk[v])]
        cw = pos[wd].mean(0); _, _, vt = np.linalg.svd(pos[wd] - cw, full_matrices=False); ax = vt[0]
        fa = IMGS[fk].width / IMGS[fk].height
        KW = fa                                          # the whole cloth is the flag (no tail since 2026-12-14)
        k = KW / ASPECT["knight"]
        tt = (pos[cl] - cw) @ ax; proj = cw + np.outer(tt, ax)
        pos[cl] = proj + k * (pos[cl] - proj)
        rest = bytearray(km.rest); a0 = km.arr_offs[2] + 4
        for v in cl:
            struct.pack_into("<3f", rest, a0 + 12 * v, *pos[v])
        km.rest = bytes(rest)
        key = f"knightfit_{fk}"
        mesh_rel = f"{REL}/{key}/northern_captain_flag_fit_lod0.mesh"
        if not DRY:
            os.makedirs(os.path.dirname(ss_path(mesh_rel)), exist_ok=True); km.save(ss_path(mesh_rel))
        BODY_OPTS[key] = {"only": {fk}}
        n0 = len(new_entries)
        build_body(key, tk, t[1], t[2], a[1], a[2], [(KR, "up", KW, "whole", None)], SD,
                   mesh_rel=mesh_rel)
        for e in new_entries[n0:]:
            e['name'] = f"flag_knightfit_{fk}"           # not flag_knightfit_<fk>_<fk>
        print(f"knightfit {fk}: flag {fa:.3f}:1, cloth stretched x{k:.2f}")

# ---- hat: 1648 flag bearer (768 sheet -> 1024) ----
if ONLY in (None, "hat"):
    th = ss_by["y1648_flagger_hat"]; t, a = tex_of(th, "commonwealth")
    k = SIZE / 768
    R = [((55, 48, 290, 282), "rot"), ((371, 47, 606, 280), "rot")]
    # base sheet = the ORIGINAL 1648 Polish flag-bearer sheet (pole, weapons; before the eagle was painted on)
    os.makedirs(ss_path(f"{REL}/hat"), exist_ok=True)
    shutil.copy2(os.path.join(YM, "_backup_poland_flags_2026-11-16", "flagger_poland.texture"),
                 ss_path(f"{REL}/hat/base_sheet_768.texture"))
    build_body("hat", th, t[1], t[2], f"{REL}/hat/base_sheet_768.texture",
               "unit_models/_Units/y1648/AttachmentSets/flagger_all_norm.texture",
               [(tuple(round(v * k) for v in r), o, ASPECT["hat"], "fit", None) for r, o in R], SD, flat=False)  # keeps its cloth folds

# ---- plate: Knights of the Order banner ----
if ONLY in (None, "plate"):
    tp = ss_by["knights_of_origo_banner"]; t, a = tex_of(tp)
    pm = Mesh(ss_path(tp['lods'][0][0]))
    r = raster_bbox(pm, "pole05", SIZE, SIZE, lambda x, y: y < 175 and x > 480)
    nr = free_rect(pm, SIZE, SIZE, r, (r[2] - r[0]) / (r[3] - r[1]))
    print("plate: banner", r, "->", nr, "moved", remap_island(pm, "pole05", r, nr))
    mesh_rel = f"{REL}/plate/knights_of_origo_banner_flag_lod0.mesh"
    if not DRY:
        os.makedirs(os.path.dirname(ss_path(mesh_rel)), exist_ok=True); pm.save(ss_path(mesh_rel))
    build_body("plate", tp, t[1], t[2], a[1], a[2], [(nr, "up", ASPECT["plate"], None, r)], SD, mesh_rel=mesh_rel)

# ---- platew: the plate with its cloth stretched away from the pole (wide banners of arms) ----
if ONLY in (None, "platew"):
    tp = ss_by["knights_of_origo_banner"]; t, a = tex_of(tp)
    pm = Mesh(ss_path(f"{REL}/plate/knights_of_origo_banner_flag_lod0.mesh"))     # the plate's copy, banner UVs moved
    NR, R0, WIDE = (180, 356, 535, 744), (491, 2, 645, 170), 2.0   # 2:1: the royal standard fills the height                     # as the plate build printed them
    g = [x for x in pm.groups if x.name == "pole05"][0]
    V = sorted({i for tr in g.tris for i in tr})
    uvp = np.frombuffer(pm.array(0), "<f4").reshape(-1, 2); pos = pm.positions().copy()
    inr = lambda u, v: u >= 0.5 and NR[0] - 3 <= (2 * u - 1) * SIZE <= NR[2] + 3 and NR[1] - 3 <= v * SIZE <= NR[3] + 3
    cl = [v for v in V if inr(*uvp[v])]; wd = [v for v in V if not inr(*uvp[v])]
    cw = pos[wd].mean(0); _, _, vt = np.linalg.svd(pos[wd] - cw, full_matrices=False); ax = vt[0]
    k = WIDE / ASPECT["plate"]
    tt = (pos[cl] - cw) @ ax; proj = cw + np.outer(tt, ax)
    pos[cl] = proj + k * (pos[cl] - proj)                  # stretched across (hoist -> fly), not along the pole
    rest = bytearray(pm.rest); a0 = pm.arr_offs[2] + 4
    for v in cl:
        struct.pack_into("<3f", rest, a0 + 12 * v, *pos[v])
    pm.rest = bytes(rest)
    mesh_rel = f"{REL}/platew/knights_of_origo_banner_wide_lod0.mesh"
    if not DRY:
        os.makedirs(os.path.dirname(ss_path(mesh_rel)), exist_ok=True); pm.save(ss_path(mesh_rel))
    print(f"platew: {len(cl)} cloth vertices stretched x{k:.2f} across")
    build_body("platew", tp, t[1], t[2], a[1], a[2], [(NR, "up", WIDE, None, R0)], SD, mesh_rel=mesh_rel)

# ---- roman: DBM signifer, vexillum moved to a bigger free area ----
if ONLY in (None, "roman"):
    tr = entry_at(dbm_db(), "Roman_Signifer_Gemina"); t, a = tex_of(tr)
    DD = os.path.join(DBM, "data")
    mesh_src = os.path.join(DD, *tr['lods'][0][0].split("/"))
    m = Mesh(mesh_src)
    old = (1, 335, 115, 467)
    nr = free_rect(m, SIZE, SIZE, old, (old[2] - old[0]) / (old[3] - old[1]))
    print("roman: vexillum", old, "->", nr)
    moved = remap_island(m, "vessillo11", old, nr)
    # the "Vexillo" slot picks randomly between the vexillum and signum5 (a totem-like signum): user 2026-11-17 wants
    # the flag only, so the signum group draws the vexillum's triangles
    vx = [g for g in m.groups if g.name == "vessillo11"][0]
    for g in m.groups:
        if g.name == "signum5":
            g.tris = list(vx.tris)
    mesh_rel = f"{REL}/roman/roman_signifer_flag_lod0.mesh"
    if not DRY:
        os.makedirs(os.path.dirname(ss_path(mesh_rel)), exist_ok=True); m.save(ss_path(mesh_rel))
    print("roman: moved", moved, "vexillum vertices")
    knight_mounts = [mm for mm in ss_by["northern_captain_early_flag"]['mounts'] if mm['type'].lower() != "none"]
    build_body("roman", tr, t[1], t[2], a[1], a[2], [(nr, "up", ASPECT["roman"], None, old)], DD, mesh_rel=mesh_rel, extra_mounts=knight_mounts)

# ---------------- modeldb ----------------
body = st[:c0] + str(count + len(new_entries)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new_entries)
c2, _, E2 = parse(body)
assert c2 == count + len(new_entries) and len(E2) + 1 == c2
print("modeldb +", len(new_entries), "entries")
if not DRY:
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "battle_models.modeldb")):
        shutil.copy2(MODELDB, os.path.join(BK, "battle_models.modeldb"))
    open(MODELDB, "w", encoding="latin-1", newline="").write(body)
    print("written")
else:
    print("DRY RUN")
