"""TEMPORARY (2026-11-16): 4 Commonwealth custom-battle copies of 1648's magnate musketeers ("Regiment of Magnat
Zolkiewski", 1648 type Lemberg), each with a flag bearer carrying a Lucium Total War faction flag:
British (Lucium england), Polish (poland), Cologne (hre), Wallachian (wallmold).
Needs install_1648.py first (y1648_flagger_hat, y1648_1648_officer, the MTW2_Flagger skeleton).
usage: python install_1648_magnates.py <SS6.3 mod dir> <1648 mod dir> <Lucium Europe data dir> [--dry]
Undo: restore modeldb/EDU/export_units/sounds from data/_backup_1648_magnates_2026-11-16, delete
unit_models/_Units/y1648/AttachmentSets/flagger_luc_*, unit_models/_Units/y1648/_Units/speziale/Lemberg*, cards #Y1648_Lemberg_*."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit, Reader
import texio
from PIL import Image

SS, YM, LUC = sys.argv[1], sys.argv[2], sys.argv[3]
DRY = "--dry" in sys.argv
SD, YD = os.path.join(SS, "data"), os.path.join(YM, "data")
BK = os.path.join(SD, "_backup_1648_magnates_2026-11-16")
CREL = "unit_models/_Units/y1648"
P = lambda *a: os.path.join(SD, *a)
MODELDB, EDU, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), P("text", "export_units.txt")
FACS = ("commonwealth", "europa", "slave", "merc")
# the original (pre-eagle) Polish flag-bearer sheet = template with pole, weapons and the cloth squares
TEMPLATE = os.path.join(YM, "_backup_poland_flags_2026-11-16", "flagger_poland.texture")
CLOTH = [(55, 48, 290, 282), (371, 47, 606, 280)]  # both flag squares (flagger_hat uses the right one)
CELL = (337, 14, 510, 285)  # Lucium faction_banner sheet: top-row right cell, stored sideways = upright on the cloth
FLAGS = [  # (key, Lucium banner faction, unit name suffix, dictionary suffix)
    ("britain", "england", "British Colours", "GB"),
    ("poland", "poland", "Polish Colours", "PL"),
    ("cologne", "hre", "Cologne Colours", "KOLN"),
    ("wallachia", "wallmold", "Wallachian Colours", "WAL"),
]

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()
def wr(p, s, enc="latin-1"):
    if not DRY:
        open(p, "w", encoding=enc, newline="").write(s)
def cp(src, dst):
    if not DRY:
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)

# ---------- flag textures ----------
tpl, hdr = texio.load(TEMPLATE)
for key, lf, _, _ in FLAGS:
    ban, _ = texio.load(os.path.join(LUC, "banners", "textures", f"faction_banner_{lf}.texture"))
    cell = ban.crop(CELL)
    img = tpl.copy()
    for r in CLOTH:
        e = cell.resize((r[2] - r[0], r[3] - r[1]), Image.LANCZOS).convert("RGBA")
        e.putalpha(img.crop(r).split()[3])
        img.paste(e, r[:2])
    dst = P(CREL, "AttachmentSets", f"flagger_luc_{key}.texture")
    if not DRY:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        texio.save(dst, img, hdr)
    img.convert("RGB").save(os.path.join(os.environ.get("PREVIEW_DIR", "."), f"flagger_luc_{key}.png")) if os.environ.get("PREVIEW_DIR") else None
print("flag textures:", [f"flagger_luc_{k}" for k, *_ in FLAGS])

# ---------- modeldb ----------
st = rd(MODELDB)
count, (c0, c1), SE = parse(st)
by = {e['name'].lower(): e for e in SE}
assert "y1648_flagger_hat" in by, "run install_1648.py first"
assert "y1648_lemberg_m" not in by, "already installed"
new = []
base = by["y1648_flagger_hat"]
for key, *_ in FLAGS:
    e = {k: (list(v) if isinstance(v, list) else v) for k, v in base.items() if k != 'span'}
    e['name'] = f"y1648_flagger_luc_{key}"
    e['att'] = [(f, f"{CREL}/AttachmentSets/flagger_luc_{key}.texture", norm, z) for f, _a, norm, z in base['att']]
    new.append(e)

yt = rd(os.path.join(YD, "unit_models", "battle_models.modeldb"))
def entry_at(pos):
    r = Reader(yt); r.p = pos
    e = {'name': r.str(), 'flag': r.tok()}; n = r.int()
    e['lods'] = [(r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['tex'] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
    n = r.int(); e['att'] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
    n = r.int(); e['mounts'] = []
    for _ in range(n):
        m = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
        m['pri'] = [r.str() for _ in range(r.int())]; m['sec'] = [r.str() for _ in range(r.int())]
        e['mounts'].append(m)
    e['torch'] = [r.tok() for _ in range(7)]
    return e
m = re.search(r'(?mi)^%d %s ?\r?\n' % (len("Lemberg_M"), "Lemberg_M"), yt)
le = entry_at(m.start())
files = {}
def remap(path):
    if not path:
        return path
    rel = path.replace("\\", "/")
    if rel.lower().startswith("unit_sprites/"):
        files[rel] = rel; return rel
    sub = rel.split("/", 1)[1] if rel.lower().startswith("unit_models/") else rel
    files[rel] = f"{CREL}/{sub}"
    return files[rel]
skel_idx = rd(P("animations", "skeletons.idx")).lower()
pick = lambda lst: next((x for x in lst if x[0].strip() == 'poland'), lst[0])
t = pick(le['tex']); a = pick(le['att']) if le['att'] else None
for mm in le['mounts']:
    for s in [mm['pskel'], mm['sskel']] + mm['pri'] + mm['sec']:
        assert not s or s.lower() in skel_idx, ("skeleton missing", s)
new.append({'name': "y1648_lemberg_m", 'flag': le['flag'] if re.fullmatch(r'\d+', le['flag']) else '1',
            'lods': [(remap(p), d) for p, d in le['lods']],
            'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
            'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS] if a else [],
            'mounts': le['mounts'], 'torch': le['torch']})
body = st[:c0] + str(count + len(new)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2
print("modeldb entries:", [e['name'] for e in new])

# ---------- EDU / text ----------
yedu = rd(os.path.join(YD, "export_descr_unit.txt"))
blk = next(re.split(r'\r?\n\s*\r?\n', b.strip())[0] for b in re.split(r'\r?\n(?=type\s)', yedu)
           if re.fullmatch(r'type\s+Lemberg', b.split("\n")[0].strip()))
edu = rd(EDU)
nl = "\r\n" if "\r\n" in edu else "\n"
out, txt = [], []
ytxt = rd(os.path.join(YD, "text", "export_units.txt"), "utf-16")
ydesc = re.search(r'\{Lemberg_descr\}([^\r\n]*)', ytxt).group(1).strip()
for key, lf, suffix, ds in FLAGS:
    nty, nd = f"1648 Magnate Regiment {ds}", f"Y1648_Lemberg_{ds}"
    assert not re.search(r'(?mi)^type\s+%s\s*$' % re.escape(nty), edu)
    lines = []
    for ln in re.split(r'\r?\n', blk):
        k = ln.split()[0] if ln.split() else ''
        if k in ('era', 'info_pic_dir', 'card_pic_dir', 'officer') or ln.lstrip().startswith(';'):
            continue
        ln = ln.split(';')[0].rstrip()
        if k == 'type':
            ln = "type             " + nty
        elif k == 'dictionary':
            ln = "dictionary       " + nd
        elif k == 'ownership':
            ln = "ownership        commonwealth"
        elif k == 'soldier':
            ln = ln.replace("Lemberg_M", "y1648_lemberg_m", 1)
        elif k == 'armour_ug_models':
            ln = "armour_ug_models y1648_lemberg_m"
        lines.append(ln)
        if k == 'soldier':
            lines += [f"officer          y1648_flagger_luc_{key}", "officer          y1648_1648_officer"]
    out.append(nl.join(lines))
    txt += [f"{{{nd}}}Magnate Regiment, {suffix} (1648)",
            f"{{{nd}_descr}}TEMPORARY test unit: the 1648 mod's magnate musketeers carrying the {suffix.lower()} from Lucium Total War. Custom battle only; stats are 1648's.\\n\\n{ydesc}",
            f"{{{nd}_descr_short}}Temporary 1648 magnate musketeers, {suffix.lower()}."]
edu2 = edu.rstrip("\r\n") + nl + nl + "; ===== TEMPORARY 1648 magnate regiments with Lucium flags, custom battle only (install_1648_magnates.py, 2026-11-16) =====" + nl + (nl + nl).join(out) + nl + nl
u2 = rd(TXT, "utf-16").rstrip("\r\n") + "\n" + "\n".join(txt) + "\n"

# ---------- write ----------
if not DRY:
    os.makedirs(os.path.join(BK, "sounds"), exist_ok=True)
    for f in (MODELDB, EDU, TXT, P("sounds", "events.dat"), P("sounds", "events.idx")):
        dst = os.path.join(BK, "sounds" if "sounds" in f else "", os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)
wr(MODELDB, body); wr(EDU, edu2); wr(TXT, u2, "utf-16")
n = 0
for src, dst in files.items():
    s = os.path.join(YD, src)
    if src.lower().startswith("unit_sprites/") and os.path.exists(P(dst)):
        continue
    if os.path.exists(s):
        cp(s, P(dst)); n += 1
    else:
        print("  WARN missing 1648 file:", src)
print("model files copied:", n)
for _, _, _, ds in FLAGS:
    cp(os.path.join(YD, "ui", "units", "allgemein", "#Lemberg.tga"), P("ui", "units", "commonwealth", f"#Y1648_Lemberg_{ds}.tga"))
    cp(os.path.join(YD, "ui", "unit_info", "poland", "Lemberg_info.tga"), P("ui", "unit_info", "commonwealth", f"Y1648_Lemberg_{ds}_info.tga"))
print("DRY RUN" if DRY else "installed")
