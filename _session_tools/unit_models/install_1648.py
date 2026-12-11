"""TEMPORARY (2026-11-16): import from the 1648 mod into SS6.3
  - 4 Commonwealth custom-battle-only units (no EDB lines): Winged Hussars (Hussaria), Registered Cossacks (Minsker),
    Dragoons (Soeldner musketiere), Rauchhaupt Dragoons (Dragoner abg), with the hussar officers and the four
    Poland-only flag bearers (Flagger_Hat/2_Hat/3_Hat/Helm, Polish eagle flags painted 2026-11-16);
  - the 12 named-regiment flag bearers (Flagger_Reg_*) as officers on Europa's European Guard / Knights Guard and 10
    single-model Renaissance units (user's choice; the 27 'European ...' units are mixed and cannot take officers).
Needs the MTW2_Flagger skeleton: run ../anim_merge_1648.py --apply first.
usage: python install_1648.py <SS6.3 mod dir> <1648 mod dir> [--dry]
Undo: restore modeldb/EDU/export_units from data/_backup_1648_import_2026-11-16, delete
data/unit_models/_Units/y1648 and ui cards #Y1648_*; ../anim_merge_1648.py --restore for the animations."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit, Reader

SS, YM = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
SD, YD = os.path.join(SS, "data"), os.path.join(YM, "data")
BK = os.path.join(SD, "_backup_1648_import_2026-11-16")
CREL = "unit_models/_Units/y1648"
P = lambda *a: os.path.join(SD, *a)
MODELDB, EDU, TXT = P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"), P("text", "export_units.txt")
FACS = ("commonwealth", "europa", "slave", "merc")
newname = lambda n: "y1648_" + n.lower()

# 1648 type -> (new type, new dictionary, officers (1648 model names))
UNITS = {
    "Hussaria": ("1648 Winged Hussars", "Y1648_Hussaria", ["hussaria_general", "Flagger_Masowien", "Flagger_Helm"]),
    "Minsker": ("1648 Registered Cossacks", "Y1648_Minsker", ["Flagger_Hat", "1648_officer"]),
    "Soeldner musketiere": ("1648 Dragoons", "Y1648_Soeldner_musketiere", ["Flagger3_Hat", "1648_officer"]),
    "Dragoner abg": ("1648 Rauchhaupt Dragoons", "Y1648_Dragoner_abg", ["1648_officer", "Flagger2_Hat"]),
}
# named-regiment flag -> SS6.3 unit (replace = an existing officer it takes the place of)
REG = {
    "Flagger_Reg_Breuner": ("European Guard", "im_empire_standard_bearer_heavy"),
    "Flagger_Reg_Eynatten": ("European Knights Guard", None),
    "Flagger_Reg_Lebenstein": ("Reiters", None),
    "Flagger_Reg_Weimar": ("Gothic Knights", None),
    "Flagger_Reg_Wolkenstein": ("Reislaufer Pikemen", None),
    "Flagger_Reg_Fuerstenberg": ("Reislaufer Halberdiers", None),
    "Flagger_Reg_Vohenstein": ("Swiss Pavise Hookgunners", None),
    "Flagger_Reg_Verdugo": ("Rodeleros Swordsmen", None),
    "Flagger_Reg_Comargo": ("Flemish Pikemen", None),
    "Flagger_Reg_Lippe": ("Brabancons", None),
    "Flagger_Reg_Grana": ("Milanese Provisionati Arquebusiers", None),
    "Flagger_Reg_Ostpreussen": ("Order Halberdiers", None),
}
PROJ_SUB = {"dragon_bullet": "musket_bullet"}

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()
def wr(p, s, enc="latin-1"):
    if not DRY:
        open(p, "w", encoding=enc, newline="").write(s)
def cp(src, dst):
    if not DRY:
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)

# ---------- 1648 modeldb (no 'blank' header; entries found by name, FIRST definition = the one the game uses) ------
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
def y_entry(name):
    for m in re.finditer(r'(?mi)^%d %s ?\r?\n' % (len(name), re.escape(name)), yt):
        e = entry_at(m.start())
        if e['lods'] and e['lods'][0][0].lower().endswith('.mesh'):
            return e
    raise SystemExit("no 1648 modeldb entry: " + name)

yedu = rd(os.path.join(YD, "export_descr_unit.txt"))
blocks = {}
for b in re.split(r'\r?\n(?=type\s)', yedu):
    m = re.match(r'type\s+(.*)', b)
    if m and m.group(1).strip() in UNITS:
        blocks[m.group(1).strip()] = re.split(r'\r?\n\s*\r?\n', b.strip())[0]
assert set(blocks) == set(UNITS), set(UNITS) - set(blocks)

models = {}
for ty, b in blocks.items():
    models.setdefault(re.search(r'^soldier\s+([^,]+)', b, re.M).group(1).strip().lower(),
                      re.search(r'^soldier\s+([^,]+)', b, re.M).group(1).strip())
    for o in UNITS[ty][2]:
        models.setdefault(o.lower(), o)
for f in REG:
    models.setdefault(f.lower(), f)

st = rd(MODELDB)
count, (c0, c1), SE = parse(st)
ss_names = {e['name'].lower() for e in SE}
skel_idx = rd(P("animations", "skeletons.idx")).lower()
files = {}  # 1648 rel path -> SS6.3 rel path
def remap(path):
    if not path:
        return path
    rel = path.replace("\\", "/")
    if rel.lower().startswith("unit_sprites/"):
        files[rel] = rel; return rel
    sub = rel.split("/", 1)[1] if rel.lower().startswith("unit_models/") else rel
    files[rel] = f"{CREL}/{sub}"
    return files[rel]
new = []
for low, n in sorted(models.items()):
    assert newname(n) not in ss_names, "already installed? " + newname(n)
    e = y_entry(n)
    pick = lambda lst: next((x for x in lst if x[0].strip() == 'poland'), lst[0])
    t = pick(e['tex']); a = pick(e['att']) if e['att'] else None
    ne = {'name': newname(n), 'flag': e['flag'] if re.fullmatch(r'\d+', e['flag']) else '1',
          'lods': [(remap(p), d) for p, d in e['lods']],
          'tex': [(f, remap(t[1]), remap(t[2]), remap(t[3])) for f in FACS],
          'att': [(f, remap(a[1]), remap(a[2]), a[3]) for f in FACS] if a else [],
          'mounts': [], 'torch': e['torch']}
    for m in e['mounts']:
        for s in [m['pskel'], m['sskel']] + m['pri'] + m['sec']:
            assert not s or s.lower() in skel_idx, ("skeleton missing in SS6.3", n, s)
        ne['mounts'].append(dict(m))
    new.append(ne)
print("modeldb entries:", len(new), [e['name'] for e in new])

missing = [p for p in files if not os.path.exists(os.path.join(YD, p))]
for p in missing:
    print("  WARN missing 1648 file:", p)
body = st[:c0] + str(count + len(new)) + st[c1:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += "".join(emit(e) for e in new)
c2, _, E2 = parse(body)
assert c2 == count + len(new) and len(E2) + 1 == c2, (c2, len(E2))

# ---------- EDU: new units ----------
ss_proj = {x.lower() for x in re.findall(r'(?m)^projectile\s+(\S+)', rd(P("descr_projectile.txt")))}
ss_mounts = {x.strip().lower() for x in re.findall(r'(?m)^\s*type\s+([^;\r\n]+)', rd(P("descr_mount.txt")))}
ss_banners = {x.lower() for x in re.findall(r'Banner Name="([^"]+)"', rd(P("descr_banners_new.xml")))}
ytxt = rd(os.path.join(YD, "text", "export_units.txt"), "utf-16")
yname = lambda k: (re.search(r'\{%s\}([^\r\n]*)' % re.escape(k), ytxt, re.I) or [None, k])[1].strip()
edu = rd(EDU)
nl = "\r\n" if "\r\n" in edu else "\n"
out, txt, cards = [], [], []
for ty, b in blocks.items():
    nty, nd, offs = UNITS[ty]
    assert not re.search(r'(?mi)^type\s+%s\s*$' % re.escape(nty), edu), "already installed: " + nty
    dic = re.search(r'^dictionary\s+(\S+)', b, re.M).group(1)
    lines, off_done = [], False
    for ln in re.split(r'\r?\n', b):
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
        elif k == 'banner':
            bn = ln.split()[-1]
            if bn.lower() not in ss_banners:
                print("  drop banner line (not in SS6.3):", ty, ln.strip()); continue
        elif k == 'attributes':
            ln = re.sub(r',\s*mercenary_unit\b', '', ln)
        elif k == 'soldier':
            mdl = ln.split(None, 1)[1].split(',')[0].strip()
            ln = ln.replace(mdl, newname(mdl), 1)
        elif k == 'armour_ug_models':
            ln = "armour_ug_models " + ", ".join(newname(x.strip()) for x in ln.split(None, 1)[1].split(',') if x.strip())
        elif k == 'mount':
            mt = ln.split(None, 1)[1].strip()
            assert mt.lower() in ss_mounts, ("mount missing", ty, mt)
        elif k in ('stat_pri_attr', 'stat_sec_attr'):
            ln = re.sub(r',\s*spear_bonus_\d+', '', ln)
        elif k in ('stat_pri', 'stat_sec', 'stat_ter'):
            parts = ln.split(None, 1)[1].split(',')
            pj = parts[2].strip().lower()
            if pj != 'no' and pj not in ss_proj:
                parts[2] = " " + PROJ_SUB[pj]
            ln = f"{k:<17}" + ",".join(parts)
        lines.append(ln)
        if k == 'soldier' and not off_done:
            lines += [f"officer          {newname(o)}" for o in offs]; off_done = True
    out.append(nl.join(lines))
    name = yname(dic)
    txt += [f"{{{nd}}}{name} (1648)",
            f"{{{nd}_descr}}TEMPORARY test import of the 1648 mod's unit '{name}'. Custom battle only; stats are 1648's, not balanced for SS6.3.",
            f"{{{nd}_descr_short}}Temporary 1648 test unit."]
    cards.append((dic, nd))
edu2 = edu.rstrip("\r\n") + nl + nl + "; ===== TEMPORARY 1648 test units, custom battle only (install_1648.py, 2026-11-16) =====" + nl + (nl + nl).join(out) + nl + nl

# ---------- EDU: regiment flags on Europa units ----------
for f, (unit, repl) in REG.items():
    m = re.search(r'(?ms)^type\s+%s[ \t]*\r?\n.*?(?=^type\s|\Z)' % re.escape(unit), edu2)
    assert m, ("unit missing", unit)
    blk = m.group(0)
    assert not re.search(r'(?m)^soldiers\b', blk), ("mixed unit cannot take officers", unit)
    if repl:
        nb, n = re.subn(r'(?m)^(officer\s+)%s\b' % re.escape(repl), lambda x: x.group(1) + newname(f), blk, count=1)
        assert n == 1, (unit, repl)
    else:
        nb, n = re.subn(r'(?m)^(soldier\s+[^\r\n]*\r?\n)', lambda x: x.group(1) + f"officer          {newname(f)}{nl}", blk, count=1)
        assert n == 1, unit
    edu2 = edu2[:m.start()] + nb + edu2[m.end():]
    print(f"  flag {f} -> {unit}" + (f" (replaces {repl})" if repl else ""))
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
    s = os.path.join(YD, src)
    if src.lower().startswith("unit_sprites/") and os.path.exists(P(dst)):
        continue  # SS6.3 has its own sprite of that name: keep it
    if os.path.exists(s):
        cp(s, P(dst)); nfiles += 1
    if src.lower().endswith(".spr"):
        base = s[:-4]
        for i in range(10):
            tx = f"{base}_{i:03d}.texture"
            if os.path.exists(tx) and not os.path.exists(P(os.path.dirname(dst), os.path.basename(tx))):
                cp(tx, P(os.path.dirname(dst), os.path.basename(tx))); nfiles += 1
print("files copied:", nfiles, "of", len(files))

nc = 0
for dic, nd in cards:
    for sub, pat, dpat in (("units", "#%s.tga", "#%s.tga"), ("unit_info", "%s_info.tga", "%s_info.tga")):
        for fac in ("allgemein", "mercs", "merc", "poland", "slave"):
            s = os.path.join(YD, "ui", sub, fac, pat % dic)
            if os.path.exists(s):
                cp(s, P("ui", sub, "commonwealth", dpat % nd)); nc += 1; break
        else:
            print("  WARN no card", sub, dic)
print("ui cards:", nc)
print("DRY RUN" if DRY else "installed")
