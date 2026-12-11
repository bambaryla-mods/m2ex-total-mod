"""2026-11-16: fold the TEMPORARY 1648 imports into real SS6.3 units (user's list):
  - 1648 Rauchhaupt Dragoons: deleted (unit, model y1648_dragoner_abg, its only flag bearer y1648_flagger2_hat).
  - 1648 Winged Hussars: their rider model becomes the 3rd armour model of Husaria (type Heavy Hussars), and Husaria
    rides the 1648 hussar horse (new mount "1648 barded horse", model y1648_mount_barded_horse). The mount is per unit
    in the EDU, so every Husaria level rides it.
  - 1648 Registered Cossacks: their model replaces every armour model of the regional Cossack Musketeers, which also
    get the 1648 officers (Polish eagle flag bearer + musket officer).
  - 1648 Dragoons -> new Burgher school unit "Town Watch" (type Burgher Town Watch), recruited wherever Keep Guard is.
  - 1648 magnate musketeers -> new Burgher school unit "City Handguns" (type Burgher City Handguns), Cologne colours,
    recruited wherever Army Crossbows are.
  - all 8 "1648 ..." custom-battle units, their text and cards are removed.
usage: python rework_1648_temps.py <SS6.3 mod dir> <1648 mod dir> [--dry]
Backup: data/_backup_rework_1648_2026-11-16 (modeldb, EDU, EDB, descr_mount, export_units, recruit_groups.nut)."""
import sys, os, re, shutil, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit, Reader

SS, YM = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
SD, YD = os.path.join(SS, "data"), os.path.join(YM, "data")
P = lambda *a: os.path.join(SD, *a)
MODELDB, EDU, EDB, MOUNT, TXT = (P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"),
                                 P("export_descr_buildings.txt"), P("descr_mount.txt"), P("text", "export_units.txt"))
RG = os.path.join(SS, "script", "ss63", "recruit_groups.nut")
BK = P("_backup_rework_1648_2026-11-16")
CREL = "unit_models/_Units/y1648"
FACS = ("commonwealth", "europa", "slave", "merc")
rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()


def block(edu, ty):
    m = re.search(r'(?ms)^type\s+%s[ \t]*\r?\n.*?(?=^type\s|^;\s*=====|\Z)' % re.escape(ty), edu)
    assert m, ty
    return m


def set_line(blk, key, value):
    nb, n = re.subn(r'(?m)^%s\s+[^\r\n]*' % re.escape(key), f"{key:<16} {value}", blk, count=1)
    assert n == 1, (key, blk[:40])
    return nb


# ---------------- modeldb ----------------
st = rd(MODELDB)
count, (c0, c1), E = parse(st)
names = {e['name'].lower() for e in E}
drop = [e for e in E if e['name'].lower() in ("y1648_dragoner_abg", "y1648_flagger2_hat")]
assert len(drop) == 2
body = st
for e in sorted(drop, key=lambda e: e['span'][0], reverse=True):
    s, t = e['span']
    while t < len(body) and body[t] in " \r\n":
        t += 1
    body = body[:s] + body[t:]
yt = rd(os.path.join(YD, "unit_models", "battle_models.modeldb"))
r = Reader(yt); r.p = re.search(r'(?mi)^18 mount_barded_horse ?\r?\n', yt).start()
he = {'name': r.str(), 'flag': r.tok()}; n = r.int()
he['lods'] = [(r.str(), r.int()) for _ in range(n)]
n = r.int(); he['tex'] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
n = r.int(); he['att'] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
n = r.int(); he['mounts'] = []
for _ in range(n):
    m = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
    m['pri'] = [r.str() for _ in range(r.int())]; m['sec'] = [r.str() for _ in range(r.int())]
    he['mounts'].append(m)
he['torch'] = [r.tok() for _ in range(7)]
files = {}
def remap(p):
    if not p or p.lower().startswith("unit_sprites/"):
        return p
    files[p] = f"{CREL}/{p.split('/', 1)[1]}"
    return files[p]
t = he['tex'][0]
horse = {'name': "y1648_mount_barded_horse", 'flag': he['flag'] if re.fullmatch(r'\d+', he['flag']) else '1',
         'lods': [(remap(p), d) for p, d in he['lods']],
         'tex': [(f, remap(t[1]), remap(t[2]), t[3]) for f in FACS], 'att': [], 'mounts': he['mounts'], 'torch': he['torch']}
assert horse['name'] not in names
_, (c0b, c1b), _ = parse(body)
body = body[:c0b] + str(count - len(drop) + 1) + body[c1b:]
if not body.endswith("\r\n"):
    body += " \r\n"
body += emit(horse)
c2, _, E2 = parse(body)
assert c2 == count - 1 and len(E2) + 1 == c2
print("modeldb: -y1648_dragoner_abg -y1648_flagger2_hat +y1648_mount_barded_horse", files)

# ---------------- descr_mount ----------------
mt = rd(MOUNT)
ym = rd(os.path.join(YD, "descr_mount.txt")).replace("\r", "")
mb = re.search(r'(?ms)^type\s+barded horse[ \t]*\n.*?(?=\n[ \t]*\n)', ym).group(0)
mb = re.sub(r'(?m)^type\s+barded horse', "type\t\t\t\t1648 barded horse\t\t;;;;; 1648 mod hussar horse (Husaria), 2026-11-16", mb)
mb = re.sub(r'(?m)^model\s+\S+', "model\t\t\t\ty1648_mount_barded_horse", mb)
nl = "\r\n" if "\r\n" in mt else "\n"
mt2 = mt.rstrip("\r\n") + nl + nl + mb.replace("\n", nl) + nl
assert "1648 barded horse" not in mt

# ---------------- EDU ----------------
edu = rd(EDU)
enl = "\r\n" if "\r\n" in edu else "\n"
# Husaria
m = block(edu, "Heavy Hussars"); b = m.group(0)
ug = [x.strip() for x in re.search(r'(?m)^armour_ug_models\s+([^\r\n]+)', b).group(1).split(",")]
assert len(ug) == 4
ug[2] = "y1648_hussaria"
b = set_line(b, "armour_ug_models", ", ".join(ug))
b = set_line(b, "mount", "1648 barded horse")
edu = edu[:m.start()] + b + edu[m.end():]
# Cossack Musketeers
m = block(edu, "Cossack Musketeers"); b = m.group(0)
assert not re.search(r'(?m)^officer\s', b)
b = re.sub(r'(?m)^(soldier\s+)[^,\r\n]+', r'\1y1648_minsker', b, count=1)
b = re.sub(r'(?m)^(soldier\s+[^\r\n]*\r?\n)', lambda x: x.group(1) + f"officer          y1648_flagger_hat{enl}officer          y1648_1648_officer{enl}", b, count=1)
b = set_line(b, "armour_ug_models", ", ".join(["y1648_minsker"] * 4))
edu = edu[:m.start()] + b + edu[m.end():]


def burgher_unit(src_type, new_type, dic, cost_from, flag):
    sb = block(edu, src_type).group(0).rstrip("\r\n")
    cost = re.search(r'(?m)^stat_cost\s+([^\r\n]+)', block(edu, cost_from).group(0)).group(1)
    model = re.search(r'(?m)^soldier\s+([^,]+)', sb).group(1).strip()
    sb = set_line(sb, "type", new_type)
    sb = set_line(sb, "dictionary", dic)
    sb = set_line(sb, "stat_cost", cost)
    sb = set_line(sb, "armour_ug_levels", "0, 3, 6, 9")
    sb = set_line(sb, "armour_ug_models", ", ".join([model] * 4))
    sb = re.sub(r'(?m)^officer\s+y1648_flagger\w+', f"officer          {flag}", sb, count=1)
    return sb


town = burgher_unit("1648 Dragoons", "Burgher Town Watch", "Burgher_Town_Watch", "Handgunners", "y1648_flagger3_hat")
city = burgher_unit("1648 Magnate Regiment KOLN", "Burgher City Handguns", "Burgher_City_Handguns", "Handgunners Hv",
                    "y1648_flagger_luc_cologne")
# drop every temporary 1648 unit and the section comments
temp = re.findall(r'(?m)^type\s+(1648 [^\r\n]*?)[ \t]*\r?$', edu)
assert len(temp) == 8, temp
for ty in temp:
    m = block(edu, ty)
    edu = edu[:m.start()] + edu[m.end():]
edu = re.sub(r'(?m)^; ===== TEMPORARY 1648[^\r\n]*\r?\n', '', edu)
edu = re.sub(r'(\r?\n){3,}', enl + enl, edu)
edu = edu.rstrip("\r\n") + enl + enl + "; ===== Burgher gun units from the 1648 mod (rework_1648_temps.py, 2026-11-16) =====" + enl + town + enl + enl + city + enl + enl
assert not re.search(r'(?m)^type\s+1648 ', edu)

# ---------------- EDB ----------------
edb = rd(EDB)
def dup(line_unit, new_unit):
    global edb
    pat = re.compile(r'(?m)^([ \t]*recruit_pool "%s"[^\r\n]*)(\r?\n)' % re.escape(line_unit))
    n = len(pat.findall(edb))
    edb = pat.sub(lambda x: x.group(1) + x.group(2) + x.group(1).replace(f'"{line_unit}"', f'"{new_unit}"') + x.group(2), edb)
    return n
nt, nc = dup("Handgunners", "Burgher Town Watch"), dup("Handgunners Hv", "Burgher City Handguns")
print(f"EDB: +{nt} Town Watch lines (next to Keep Guard), +{nc} City Handguns lines (next to Army Crossbows)")

# ---------------- text ----------------
u = rd(TXT, "utf-16")
u = re.sub(r'(?m)^\{Y1648_[^}]*\}[^\n]*\n?', '', u)
u = u.rstrip("\r\n") + "\n" + "\n".join([
    "{Burgher_Town_Watch}Town Watch",
    "{Burgher_Town_Watch_descr}The town watch keeps the walls and gates of the Commonwealth's chartered towns by night and rides out against raiders by day. Burghers' sons with matchlocks and short swords, lightly armoured and quick on their feet, they prefer the volley from cover and the sharp skirmish to a stand-up fight in the line.",
    "{Burgher_Town_Watch_descr_short}Light musketeers of the town watch.",
    "{Burgher_City_Handguns}City Handguns",
    "{Burgher_City_Handguns_descr}The city's own musketeers, raised, paid and drilled by the council and the guilds. Better armed and better drilled than the watch, they stand in the line with the army and carry the city's colours into the field.",
    "{Burgher_City_Handguns_descr_short}City musketeers who stand in the line of battle.",
]) + "\n"
assert "{Y1648_" not in u

# ---------------- recruit groups ----------------
rg = rd(RG, "utf-8")
anchor = '    ["Army Mortars"] = ["burgher"],'
assert anchor in rg and "Burgher Town Watch" not in rg
rg = rg.replace(anchor, anchor + '\n    ["Burgher City Handguns"] = ["burgher"],\n    ["Burgher Town Watch"] = ["burgher"],', 1)

if DRY:
    print("DRY RUN"); sys.exit(0)
os.makedirs(BK, exist_ok=True)
for f in (MODELDB, EDU, EDB, MOUNT, TXT, RG):
    dst = os.path.join(BK, os.path.basename(f))
    if not os.path.exists(dst):
        shutil.copy2(f, dst)
open(MODELDB, "w", encoding="latin-1", newline="").write(body)
open(MOUNT, "w", encoding="latin-1", newline="").write(mt2)
open(EDU, "w", encoding="latin-1", newline="").write(edu)
open(EDB, "w", encoding="latin-1", newline="").write(edb)
open(TXT, "w", encoding="utf-16", newline="").write(u)
open(RG, "w", encoding="utf-8", newline="").write(rg)
for src, dst in files.items():
    os.makedirs(os.path.dirname(P(dst)), exist_ok=True)
    shutil.copy2(os.path.join(YD, src), P(dst))
# cards: new Burgher units from the 1648 cards, temporary ones removed
for s, d in ((("units", "mercs", "#Soeldner_musketiere.tga"), ("units", "commonwealth", "#Burgher_Town_Watch.tga")),
             (("unit_info", "merc", "Soeldner_musketiere_info.tga"), ("unit_info", "commonwealth", "Burgher_Town_Watch_info.tga")),
             (("units", "allgemein", "#Lemberg.tga"), ("units", "commonwealth", "#Burgher_City_Handguns.tga")),
             (("unit_info", "poland", "Lemberg_info.tga"), ("unit_info", "commonwealth", "Burgher_City_Handguns_info.tga"))):
    shutil.copy2(os.path.join(YD, "ui", *s), P("ui", *d))
gone = glob.glob(P("ui", "units", "commonwealth", "#Y1648_*.tga")) + glob.glob(P("ui", "unit_info", "commonwealth", "Y1648_*_info.tga"))
for f in gone:
    os.remove(f)
for f in glob.glob(P("unit_models", "_Units", "y1648", "_Units", "dragoner_abg", "**", "*"), recursive=True):
    if os.path.isfile(f):
        os.remove(f)
print(f"applied; {len(gone)} temporary cards removed")
