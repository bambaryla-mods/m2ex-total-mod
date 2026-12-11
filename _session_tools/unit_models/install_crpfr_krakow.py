"""TEMPORARY: import CRPFR's Krakow ('poland' slot) units into SS6.3 as commonwealth units, to compare them.
Skips ships, siege, merchants, generals, mercenaries (incl. Free Company, Templars, Hospitallers),
and any unit without a Krakow ('poland') unit card.
usage: python install_crpfr_krakow.py <SS6.3 mod dir> <CRPFR mod dir> [--dry]
Undo: restore the 3 files from data/_backup_crpfr_krakow_2026-11-14, delete data/unit_models/_Units/crpfr_krakow,
the files listed in that backup's copied_files.txt, and ui cards named *CRP_*."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit, Reader

SS, DBM = sys.argv[1], sys.argv[2]
SRC_FAC = "poland"; TAG = "CRP"; PFX = "crpk_"
DRY = "--dry" in sys.argv
SD, DD = os.path.join(SS, "data"), os.path.join(DBM, "data")
BK = os.path.join(SD, "_backup_crpfr_krakow_2026-11-14")
CREL = "unit_models/_Units/crpfr_krakow"
P = lambda *a: os.path.join(SD, *a)
MODELDB, EDU, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), P("text", "export_units.txt")
FACS = ("commonwealth", "slave", "merc")
SKEL_SUB = {"MTW2_Legion_Pilum_fast": "MTW2_Fast_Legion_Pilum", "MTW2_Fast_Javelin_fast": "MTW2_Fast_Javelin",
            "MTW2_Javelin_fast": "MTW2_Javelin", "MTW2_Legion_Javelin_fast": "MTW2_Legion_Javelin",
            "MTW2_Fast_Spear_Overhand": "MTW2_Fast_Spear", "MTW2_Spear_Overhand": "MTW2_Spear"}
PROJ_SUB = {"pilum": "javelin", "mediumjavelin": "javelin", "selfbowarrow": "arrow", "persianarrow": "arrow"}
SKIP_CAT = ("ship", "siege")
DROP_NAMES = {"Knights Templar", "Knights Hospitaller"}  # mercenaries per the user
SKIP_NAME = re.compile(r"(?i)merchant|general|mercenar|free company")
# CRPFR horses SS6.3 lacks -> closest SS6.3 mount (horse model is SS6.3's, not CRPFR's)
MOUNT_SUB = {"alt barded horse": "barded horse", "order barded horse": "barded horse",
             "dobrzyn barded horse": "barded horse", "mailed horse": "mailed horse2", "pony": "fast pony"}

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()
def wr(p, s, enc="latin-1"):
    if not DRY:
        open(p, "w", encoding=enc, newline="").write(s)
def cp(src, dst):
    if not DRY:
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)

# ---------- DBM modeldb (no 'blank' header; find entries by name) ----------
dt = rd(os.path.join(DD, "unit_models", "battle_models.modeldb"))
def entry_at(pos):
    r = Reader(dt); r.p = pos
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
def dbm_entry(name):
    found = []
    for m in re.finditer(r'(?mi)^%d %s ?\r?\n' % (len(name), re.escape(name)), dt):
        try:
            e = entry_at(m.start())
            if e['lods'] and e['lods'][0][0].lower().endswith('.mesh'):
                found.append(e)
        except Exception:
            pass
    assert found, "no DBM modeldb entry: " + name
    return found[-1]  # last definition wins

# ---------- pick units ----------
dedu = rd(os.path.join(DD, "export_descr_unit.txt"))
units = []
seen_names = set()
SRC_TXT = rd(os.path.join(DD, "text", "export_units.txt"), "utf-16")
for b in re.split(r'\r?\n(?=type\s)', dedu):
    m = re.search(r'^ownership\s+([^;\r\n]*)', b, re.M)
    if not b.startswith("type") or not m or SRC_FAC not in [x.strip() for x in m.group(1).split(',')]:
        continue
    ty = re.match(r'type\s+(.*)', b).group(1).strip()
    cat = re.search(r'^category\s+(\S+)', b, re.M).group(1)
    dic0 = re.search(r'^dictionary\s+(\S+)', b, re.M).group(1)
    dn = (re.search(r'\{%s\}([^\r\n]*)' % re.escape(dic0), SRC_TXT, re.I) or [0, dic0])[1].strip()
    has_card = any(os.path.exists(os.path.join(DD, "ui", "units", SRC_FAC, "#%s.tga" % d)) for d in (dic0, dic0.lower()))
    if cat in SKIP_CAT or SKIP_NAME.search(dn + ' ' + ty) or dn in seen_names or not has_card or dn in DROP_NAMES:
        continue
    seen_names.add(dn)
    # drop trailing comments that belong to the next unit
    b = re.split(r'\r?\n\s*\r?\n', b.strip())[0]
    units.append((ty, b))
print("units:", len(units))

ss_proj = {x.lower() for x in re.findall(r'(?m)^projectile\s+(\S+)', rd(P("descr_projectile.txt")))}
ss_mounts = {x.strip().lower() for x in re.findall(r'(?m)^type\s+([^;\r\n]+)', rd(P("descr_mount.txt")))}

# ---------- models ----------
models = {}
def model_names(b):
    sol = re.search(r'^soldier\s+([^,]+)', b, re.M).group(1).strip()
    ug = re.search(r'^armour_ug_models\s+([^;\r\n]*)', b, re.M).group(1)
    off = re.findall(r'^officer\s+(\S+)', b, re.M)
    return [sol] + [u.strip() for u in ug.split(',') if u.strip()] + off
for ty, b in units:
    for n in model_names(b):
        models.setdefault(n.lower(), n)

st = rd(MODELDB)
count, (c0, c1), SE = parse(st)
ss_names = {e['name'].lower() for e in SE}
skel_idx = rd(P("animations", "skeletons.idx")).lower()
newname = lambda n: PFX + n.lower()
files = {}  # dbm rel path -> ss rel path
def remap(path):
    if not path:
        return path
    rel = path.replace("\\", "/")
    low = rel.lower()
    if not os.path.exists(os.path.join(DD, rel)):
        return rel  # not shipped by the source mod: served from the base game's packs
    if low.startswith("unit_sprites/"):
        dst = rel if not os.path.exists(P(rel)) else "unit_sprites/crpfr/" + rel.split("/", 1)[1]
        files[rel] = dst; return dst
    sub = rel.split("/", 1)[1] if low.startswith("unit_models/") else rel
    dst = f"{CREL}/{sub}"
    files[rel] = dst
    return dst
new = []
for low, n in sorted(models.items()):
    assert newname(n) not in ss_names, "already installed? " + newname(n)
    e = dbm_entry(n)
    pick = lambda lst: next((x for x in lst if x[0] == SRC_FAC), next((x for x in lst if x[0] == 'slave'), lst[0]))
    t = pick(e['tex']); a = pick(e['att']) if e['att'] else None
    ne = {'name': newname(n), 'flag': e['flag'] if re.fullmatch(r'\d+', e['flag']) else '1',
          'lods': [(remap(p), d) for p, d in e['lods']],
          'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
          'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS] if a else [],
          'mounts': [], 'torch': e['torch']}
    for m in e['mounts']:
        m = dict(m)
        for k in ('pskel', 'sskel'):
            if m[k] in SKEL_SUB:
                m[k] = SKEL_SUB[m[k]]
            assert not m[k] or m[k].lower() in skel_idx, ("skeleton missing", n, m[k])
        ne['mounts'].append(m)
    new.append(ne)
print("modeldb entries:", len(new))

missing = [p for p in files if not os.path.exists(os.path.join(DD, p))]
for p in missing:
    print("  WARN missing source file:", p)

body = st[:c0] + str(count + len(new)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2, (c2, len(E2))

# ---------- EDU ----------
dtxt = rd(os.path.join(DD, "text", "export_units.txt"), "utf-16")
dname = lambda k: (re.search(r'\{%s\}([^\r\n]*)' % re.escape(k), dtxt, re.I) or [None, k.replace('_', ' ')])[1].strip()
edu = rd(EDU)
nl = "\r\n" if "\r\n" in edu else "\n"
out, txt = [], []
for ty, b in units:
    dic = re.search(r'^dictionary\s+(\S+)', b, re.M).group(1)
    nd = TAG + "_" + dic
    assert not re.search(r'(?mi)^dictionary\s+%s\s*$' % nd, edu), "already installed: " + nd
    lines = []
    for ln in re.split(r'\r?\n', b):
        k = ln.split()[0] if ln.split() else ''
        if k in ('era', 'info_pic_dir', 'card_pic_dir') or ln.lstrip().startswith(';'):
            continue
        if k == 'type':
            ln = "type             " + TAG + " " + ty
        elif k == 'dictionary':
            ln = "dictionary       " + nd
        elif k == 'ownership':
            ln = "ownership        commonwealth"
        elif k == 'attributes':
            ln = re.sub(r'hide_long_grass\s+(?=\w)', 'hide_long_grass, ', ln)
        elif k in ('soldier', 'officer', 'armour_ug_models'):
            ln = re.sub(r'(?i)\b(' + '|'.join(re.escape(x) for x in sorted(models.values(), key=len, reverse=True)) + r')\b',
                        lambda m: newname(m.group(1)), ln.split(';')[0].rstrip())
        elif k == 'mount':
            mt = ln.split(None, 1)[1].split(';')[0].strip()
            if mt.lower() not in ss_mounts:
                assert mt.lower() in MOUNT_SUB, ("mount missing", ty, mt)
                ln = "mount            " + MOUNT_SUB[mt.lower()]
        elif k in ('stat_pri', 'stat_sec', 'stat_ter'):
            parts = ln.split(None, 1)[1].split(',')
            pj = parts[2].strip().lower()
            if pj != 'no' and pj not in ss_proj:
                parts[2] = " " + PROJ_SUB.get(pj, "javelin" if ("jav" in pj or "pil" in pj) else "arrow")
            ln = f"{k:<17}" + ",".join(parts)
        lines.append(ln)
    out.append(nl.join(lines))
    name = dname(dic)
    txt += [f"{{{nd}}}{name} (CRPFR)",
            f"{{{nd}_descr}}TEMPORARY test import of the CRPFR mod's Krakow unit '{name}'. Stats are CRPFR's, not balanced for SS6.3.",
            f"{{{nd}_descr_short}}Temporary CRPFR Krakow test unit."]
edu2 = edu.rstrip("\r\n") + nl + nl + "; ===== TEMPORARY CRPFR Krakow test units (install_crpfr_krakow.py) =====" + nl + (nl + nl).join(out) + nl + nl
print("EDU types:", len(re.findall(r'^type\s', edu2, re.M)))

u = rd(TXT, "utf-16")
u2 = u.rstrip("\r\n") + "\n" + "\n".join(txt) + "\n"

# ---------- write ----------
if not DRY:
    os.makedirs(BK, exist_ok=True)
    for f in (MODELDB, EDU, TXT):
        dst = os.path.join(BK, os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)
wr(MODELDB, body); wr(EDU, edu2); wr(TXT, u2, "utf-16")
copied = []
for src, dst in files.items():
    s = os.path.join(DD, src)
    if os.path.exists(s):
        assert not os.path.exists(P(dst)) or dst.startswith(CREL), ("would overwrite", dst)
        cp(s, P(dst)); copied.append(dst)
    if src.lower().endswith(".spr"):  # sprite sheet textures sit next to the .spr
        base = s[:-4]
        for i in range(10):
            tx = f"{base}_{i:03d}.texture"
            if os.path.exists(tx):
                d = os.path.dirname(dst) + "/" + os.path.basename(tx)
                assert not os.path.exists(P(d)) or d.startswith(CREL), ("would overwrite", d)
                cp(tx, P(d)); copied.append(d)
print("files copied:", len(copied))

# ---------- ui cards ----------
nc = 0
for ty, b in units:
    dic = re.search(r'^dictionary\s+(\S+)', b, re.M).group(1)
    for sub, pat, dpat in (("units", "#%s.tga", "#" + TAG + "_%s.tga"), ("unit_info", "%s_info.tga", TAG + "_%s_info.tga")):
        for fac in (SRC_FAC, "mercs", "merc", "slave"):
            s = os.path.join(DD, "ui", sub, fac, pat % dic)
            if os.path.exists(s):
                cp(s, P("ui", sub, "commonwealth", dpat % dic)); copied.append("ui/%s/commonwealth/%s" % (sub, dpat % dic)); nc += 1; break
        else:
            print("  WARN no card", sub, dic)
print("ui cards:", nc)
if not DRY:
    open(os.path.join(BK, "copied_files.txt"), "w").write(chr(10).join(copied))
print("DRY RUN" if DRY else "installed")
