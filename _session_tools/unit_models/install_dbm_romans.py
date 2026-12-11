"""TEMPORARY: import DBM's 'romani' land units into SS6.3 as commonwealth units, to look at them.
usage: python install_dbm_romans.py <SS6.3 mod dir> <DBM mod dir> [--dry]
Undo: restore the 4 files from data/_backup_dbm_romans_2026-11-14 and delete
data/unit_models/_Units/dbm_romans, data/unit_sprites/Romans, ui cards named #dbm_*."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit, Reader

SS, DBM = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
SD, DD = os.path.join(SS, "data"), os.path.join(DBM, "data")
BK = os.path.join(SD, "_backup_dbm_romans_2026-11-14")
CREL = "unit_models/_Units/dbm_romans"
P = lambda *a: os.path.join(SD, *a)
MODELDB, EDU, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), P("text", "export_units.txt")
FACS = ("commonwealth", "slave", "merc")
SKEL_SUB = {"MTW2_Legion_Pilum_fast": "MTW2_Fast_Legion_Pilum", "MTW2_Fast_Javelin_fast": "MTW2_Fast_Javelin",
            "MTW2_Javelin_fast": "MTW2_Javelin", "MTW2_Legion_Javelin_fast": "MTW2_Legion_Javelin",
            "MTW2_Fast_Spear_Overhand": "MTW2_Fast_Spear", "MTW2_Spear_Overhand": "MTW2_Spear"}
PROJ_SUB = {"pilum": "javelin", "mediumjavelin": "javelin", "selfbowarrow": "arrow", "persianarrow": "arrow"}
MOUNT_SUB = {}  # filled after checking descr_mount
SKIP_CAT = ("ship", "siege")
SKIP_TYPE = re.compile(r"^(Roman_Bodyguard|First_Cohort|Roman_Velites$|Roman_Hastato$|Roman_Principes$|Roman_Triaro$|Socii_Pedites_Extraordinarii$)")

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
for b in re.split(r'\r?\n(?=type\s)', dedu):
    m = re.search(r'^ownership\s+([^;\r\n]*)', b, re.M)
    if not b.startswith("type") or not m or 'romani' not in [x.strip() for x in m.group(1).split(',')]:
        continue
    ty = re.match(r'type\s+(.*)', b).group(1).strip()
    cat = re.search(r'^category\s+(\S+)', b, re.M).group(1)
    if cat in SKIP_CAT or SKIP_TYPE.match(ty):
        continue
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
newname = lambda n: "dbm_" + n.lower()
files = {}  # dbm rel path -> ss rel path
def remap(path):
    if not path:
        return path
    rel = path.replace("\\", "/")
    low = rel.lower()
    if low.startswith("unit_sprites/"):
        files[rel] = rel; return rel
    sub = rel.split("/", 1)[1] if low.startswith("unit_models/") else rel
    dst = f"{CREL}/{sub}"
    files[rel] = dst
    return dst
new = []
for low, n in sorted(models.items()):
    assert newname(n) not in ss_names, "already installed? " + newname(n)
    e = dbm_entry(n)
    pick = lambda lst: next((x for x in lst if x[0] == 'romani'), next((x for x in lst if x[0] == 'slave'), lst[0]))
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
    print("  WARN missing DBM file:", p)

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
    nd = "DBM_" + dic
    assert not re.search(r'(?mi)^dictionary\s+%s\s*$' % nd, edu), "already installed: " + nd
    lines = []
    for ln in re.split(r'\r?\n', b):
        k = ln.split()[0] if ln.split() else ''
        if k in ('era', 'info_pic_dir', 'card_pic_dir') or ln.lstrip().startswith(';'):
            continue
        if k == 'type':
            ln = "type             DBM " + ty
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
            assert mt.lower() in ss_mounts, ("mount missing", ty, mt)
        elif k in ('stat_pri', 'stat_sec', 'stat_ter'):
            parts = ln.split(None, 1)[1].split(',')
            pj = parts[2].strip().lower()
            if pj != 'no' and pj not in ss_proj:
                parts[2] = " " + PROJ_SUB.get(pj, "javelin" if ("jav" in pj or "pil" in pj) else "arrow")
            ln = f"{k:<17}" + ",".join(parts)
        lines.append(ln)
    out.append(nl.join(lines))
    name = dname(dic)
    txt += [f"{{{nd}}}{name} (DBM)",
            f"{{{nd}_descr}}TEMPORARY test import of the DBM mod's Roman unit '{name}'. Stats are DBM's, not balanced for SS6.3.",
            f"{{{nd}_descr_short}}Temporary DBM Roman test unit."]
edu2 = edu.rstrip("\r\n") + nl + nl + "; ===== TEMPORARY DBM Roman test units (install_dbm_romans.py) =====" + nl + (nl + nl).join(out) + nl + nl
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
nfiles = 0
for src, dst in files.items():
    s = os.path.join(DD, src)
    if os.path.exists(s):
        cp(s, P(dst)); nfiles += 1
    if src.lower().endswith(".spr"):  # sprite sheet textures sit next to the .spr
        base = s[:-4]
        for i in range(10):
            tx = f"{base}_{i:03d}.texture"
            if os.path.exists(tx):
                cp(tx, P(os.path.dirname(dst), os.path.basename(tx))); nfiles += 1
print("files copied:", nfiles)

# ---------- ui cards ----------
nc = 0
for ty, b in units:
    dic = re.search(r'^dictionary\s+(\S+)', b, re.M).group(1)
    for sub, pat, dpat in (("units", "#%s.tga", "#DBM_%s.tga"), ("unit_info", "%s_info.tga", "DBM_%s_info.tga")):
        for fac in ("romani", "mercs", "merc", "slave"):
            s = os.path.join(DD, "ui", sub, fac, pat % dic)
            if os.path.exists(s):
                cp(s, P("ui", sub, "commonwealth", dpat % dic)); nc += 1; break
        else:
            print("  WARN no card", sub, dic)
print("ui cards:", nc)
print("DRY RUN" if DRY else "installed")
