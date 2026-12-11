"""Port the Divide_and_Conquer Dol Amroth roster into SS6.3 (owner: aragon). Derived from gen_dwarves.py.
Stats: numeric power comes from the existing SS6.3 dwarf units (templates); identity (models, size, weapon type, formation) from D&C.
usage: python gen_dwarves.py [--apply] [--restore]
"""
import sys, re, os, json, shutil, hashlib, collections, glob
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB

DC = BASE + r'\Divide_and_Conquer\data'
SS = BASE + r'\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt',
         'tbin': SS + r'\text\export_units.txt.strings.bin', 'mdb': SS + r'\unit_models\battle_models.modeldb', 'mount': SS + r'\descr_mount.txt'}
SNAP = F2 + r'\snap_dolamroth'
ADDED = SNAP + r'\added_files.txt'
APPLY = '--apply' in sys.argv
CRLF = '\r\n'
FACS = ('aragon',)
NEEDF = ['merc', 'slave', 'aragon']
DA_UNITS = {
    'Amrothian Guardsmen': 'gondor light swordsmen', 'Amrothian Archers': 'dol amroth archer', 'Sea-ward Footmen': 'dol amroth guardsmen',
    'Amrothian Pikemen': 'dol amroth pikemen', 'Sea-ward Spearmen': 'dol amroth guardsmen', 'Tirith Aear Wardens': 'dol amroth men at arms',
    'Haven Guard': 'dol amroth men at arms', 'Talon Knights': 'Dismounted Swan Knights', 'Amrothian Squires': 'Dol Amroth Squires',
    'Sea-ward Lancers': 'Dol Amroth Knights', 'Tirith Aear Knights': 'Dol Amroth Knights', 'Knights of the Silver Swan': 'Swan Knights',
    'Royal Swan-Guard': 'Swan Knights2', 'White Knights': 'Dol Amroth Squires', 'Coastal Wardens': 'dol amroth marines',
    'Nimrodel Mariners': 'dol amroth marines', 'Gondor Militia': 'gondor light swordsmen', 'Gondor Cavalry Militia': 'Gondor Cavalry'}
DA_MOUNTS = ['swan horse', 'swan guard horse', 'barded horse6', 'barded horse5']
DA_MOUNT_MODELS = ['mount_swan_horse', 'swan_guard_horse', 'dol_barded_horse', 'tirith_aear_horse']

if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s):
            shutil.copy(s, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l):
                os.remove(l)
        print('removed added files')
    sys.exit(0)

dc, ss = MDB('Divide_and_Conquer'), MDB('SS6.3')
dt, du = load_units('Divide_and_Conquer')
st, su = load_units('SS6.3')
D = {n.split(';')[0].strip(): b for n, s, e, b in du}
S = {n: b for n, s, e, b in su}
ddn, sdn = display_names('Divide_and_Conquer'), display_names('SS6.3')


def tok(v):
    return v.split(';')[0].strip()

def parse(b):
    items = []
    for l in b.splitlines():
        l = l.split(';')[0].rstrip()
        if not l.strip():
            continue
        m = re.match(r'(\S+)\s*(.*)$', l.strip())
        items.append((m.group(1), m.group(2).strip()))
    return items

def get(items, k):
    for a, v in items:
        if a == k:
            return v
    return None

def getall(items, k):
    return [v for a, v in items if a == k]

def csv(v):
    return [x.strip() for x in v.split(',')]

def own(b):
    return [x.strip() for x in tok(field(b, 'ownership') or '').split(',') if x.strip()]

EXCLUDE = {'Northmen Archers', 'Dale Cavalry', 'Merchant Cavalry', 'Human Boat', 'Elven Boat', 'Dwarven Ballista', 'Dwarven Catapult'}
REUSE = {'Iron Guard', 'Dragonslayers'}  # same type name already exists in SS6.3 with dwarf stats: just extend ownership
REUSE = set()
units = list(DA_UNITS)
for n in units:
    assert n in D, 'D&C unit missing: ' + n
port = [u for u in units if u not in S]
print('D&C Dol Amroth units:', len(units), '| to port:', len(port), '| reuse existing:', sorted(REUSE))

# ---------- template assignment ----------
def cost_of(b):
    return int(csv(tok(field(b, 'stat_cost')))[1])
def template_for(u, items):
    return DA_UNITS[u]

def template_for_old(u, items):
    cat = get(items, 'category').split()[0]
    cls = get(items, 'class')
    cnt = int(csv(get(items, 'soldier'))[1])
    c = int(csv(get(items, 'stat_cost'))[1])
    pri = csv(get(items, 'stat_pri'))
    if cat == 'cavalry':
        return 'Dale Cavalry'
    if pri[5] in ('missile', 'thrown'):
        return 'Axethrowers' if c < 1000 else 'Iron Crossbowmen'
    if cnt <= 15 or get(items, 'voice_type') == 'General':
        return 'Noble Bodyguards'
    if c < 800: return 'Miners'
    if c < 1100: return 'Clan Warriors'
    if c < 1300: return 'Iron Guard'
    if c < 1450: return 'Mattocks Iron'
    return 'Gundabad Hammers'

# ---------- model name resolution ----------
def models_of(items):
    ms = []
    sol = get(items, 'soldier')
    if sol: ms.append(csv(sol)[0])
    ms += [x.split()[0] for x in getall(items, 'officer')]
    ms += csv(get(items, 'armour_ug_models') or '')
    out = []
    for m in ms:
        if m and m.lower() not in [o.lower() for o in out]:
            out.append(m)
    return out

parsed = {u: parse(D[u]) for u in port}
all_models = collections.OrderedDict()
for u in port:
    for m in models_of(parsed[u]):
        all_models.setdefault(m.lower(), []).append(u)
for mn in DA_MOUNT_MODELS:
    all_models.setdefault(mn.lower(), ['mount'])

DCSRC = {}
def asset_paths(block):
    out = []
    for l in block:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            out.append(mm.group(2)[:int(mm.group(1))])
    return out

def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()

packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def in_ss(p):
    return os.path.exists(SS + '\\' + p.replace('/', '\\')) or ('data/' + p.lower()) in packs

rename = {}      # old model(lower) -> new model name
alias = {}       # old model(lower) -> existing SS6.3 model (assets only exist there)
imports = []     # model names (D&C, lower)
for m in all_models:
    if m.startswith('::reuse::'):
        continue
    if not dc.has(m):
        raise SystemExit('model not in D&C modeldb: ' + m)
    blk = dc.block(m)
    srcmiss = [p for p in asset_paths(blk) if not os.path.exists(DC + '\\' + p.replace('/', '\\'))]
    if ss.has(m):
        if srcmiss and all(in_ss(p) for p in srcmiss):
            alias[m] = m   # use SS6.3's own (compatible) model
            continue
        rename[m] = 'dc_' + m
    else:
        rename[m] = m
    imports.append(m)
    for p in srcmiss:
        if not in_ss(p):
            print('WARNING: asset missing everywhere:', p, '<-', m)

# asset plan
asset_map = {}   # source path -> dest path ('' = copy as is)
copy_jobs = []   # (src, dst)
for m in imports:
    for p in asset_paths(dc.block(m)):
        if p in asset_map:
            continue
        src = DC + '\\' + p.replace('/', '\\')
        if not os.path.exists(src):
            asset_map[p] = p; continue
        dst = SS + '\\' + p.replace('/', '\\')
        if os.path.exists(dst):
            if md5(src) == md5(dst):
                asset_map[p] = p; continue
            d, f = os.path.split(p)
            newp = d + '/dc_' + f
            asset_map[p] = newp
            copy_jobs.append((src, SS + '\\' + newp.replace('/', '\\')))
        else:
            asset_map[p] = p
            copy_jobs.append((src, dst))
# sprite companions
extra = []
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = DC + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            suffix = os.path.basename(comp)[len(os.path.basename(stem)):]
            dstp = SS + '\\' + np_.replace('/', '\\')[:-4] + suffix
            extra.append((comp, dstp))
copy_jobs += extra
copy_jobs = [(s, d) for s, d in dict.fromkeys(copy_jobs) if not (os.path.exists(d) and md5(s) == md5(d))]

# ---------- build units ----------
def num(x):
    try: return float(x)
    except Exception: return None

proj_files = [SS + r'\unit_models\descr_projectile.txt', SS + r'\descr_projectile.txt']
projs = set()
for pf in proj_files:
    if os.path.exists(pf):
        projs |= set(x.lower() for x in re.findall(r'(?m)^projectile\s+(\S+)', open(pf, 'rb').read().decode('cp1252')))

def mapm(m):
    k = m.lower()
    return rename.get(k) or (alias.get(k) and ss_name(alias[k])) or m

def ss_name(k):
    # original-cased header name in SS6.3 modeldb
    for i, n in ss.hdr:
        if n.lower() == k:
            return n
    return k

def tokset(field_name):
    c = set()
    for n, b in S.items():
        v = field(b, field_name)
        if v:
            for x in v.split(';')[0].split(','):
                x = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x.strip())
                if x:
                    c.add(x)
    return c
VALID = {k: tokset(k) for k in ('mount_effect', 'attributes', 'stat_pri_attr', 'stat_sec_attr')}
FORM_OK = {'square', 'shield_wall', 'schiltrom', 'phalanx', 'wedge', 'horde'}
removed = collections.Counter()

def filt(k, v):
    keep = []
    for x in csv(v):
        base = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x)
        if base in VALID[k]:
            keep.append(x)
        else:
            removed[(k, base)] += 1
    return ', '.join(keep)

def formation_ok(v):
    p = csv(v)
    head, tail = p[:5], p[5:]
    keep = [x for x in tail if x in FORM_OK]
    for x in tail:
        if x not in FORM_OK:
            removed[('formation', x)] += 1
    return ', '.join(head + (keep or ['square']))

new_edu, new_text, report = [], [], []
text_src = open(DC + r'\text\export_units.txt', 'rb').read().decode('utf-16')
text_keys = {m.group(1): m.group(2) for m in re.finditer(r'(?m)^\{(\S+)\}(.*)$', text_src)}
ssdict = set(sdn)
for u in port:
    items = parsed[u]
    cat = get(items, 'category').split()[0]
    tn = template_for(u, items)
    T = parse(S[tn])
    sol = csv(get(items, 'soldier'))
    out = []
    dic = get(items, 'dictionary').split()[0]
    if dic in ssdict:
        dic = 'DC_' + dic
    out.append(('type', u))
    out.append(('dictionary', dic))
    out.append(('category', cat))
    out.append(('class', get(items, 'class')))
    out.append(('voice_type', get(items, 'voice_type') or 'Heavy'))
    out.append(('banner faction', get(items, 'banner') and None or None))
    out.pop()
    for a, v in items:
        if a == 'banner':
            out.append(('banner', v))
    sol_new = [mapm(sol[0])] + sol[1:]
    out.append(('soldier', ', '.join(sol_new)))
    for v in getall(items, 'officer'):
        out.append(('officer', mapm(v.split()[0])))
    for v in getall(items, 'mount'):
        out.append(('mount', v))
    for v in getall(items, 'mount_effect'):
        fv = filt('mount_effect', v)
        if fv:
            out.append(('mount_effect', fv))
    out.append(('attributes', filt('attributes', get(items, 'attributes'))))
    if get(items, 'move_speed_mod'):
        out.append(('move_speed_mod', get(items, 'move_speed_mod')))
    out.append(('formation', formation_ok(get(items, 'formation'))))
    # stats: D&C identity + template numbers
    dpri, tpri = csv(get(items, 'stat_pri')), csv(get(T, 'stat_pri') and ','.join([]) or get(T, 'stat_pri'))
    ttp = csv(get(T, 'stat_pri'))
    newpri = list(dpri)
    newpri[0], newpri[1] = ttp[0], ttp[1]
    if dpri[5] in ('missile', 'thrown') and dpri[2].lower() not in projs and dpri[2] != 'no':
        newpri[2:7] = ttp[2:7]   # D&C projectile not in SS6.3: use the template's missile definition
    out.append(('stat_health', get(T, 'stat_health')))
    out.append(('stat_pri', ', '.join(newpri)))
    out.append(('stat_pri_attr', filt('stat_pri_attr', get(items, 'stat_pri_attr') or 'no') or 'no'))
    dsec = csv(get(items, 'stat_sec') or '0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1')
    tsec = csv(get(T, 'stat_sec'))
    newsec = list(dsec)
    if num(dsec[0]) and num(tsec[0]):
        newsec[0], newsec[1] = tsec[0], tsec[1]
    out.append(('stat_sec', ', '.join(newsec)))
    out.append(('stat_sec_attr', filt('stat_sec_attr', get(items, 'stat_sec_attr') or 'no') or 'no'))
    dar = csv(get(items, 'stat_pri_armour'))
    tar = csv(get(T, 'stat_pri_armour'))
    out.append(('stat_pri_armour', ', '.join(tar[:3] + [dar[3] if len(dar) > 3 else tar[3]])))
    out.append(('stat_sec_armour', get(items, 'stat_sec_armour') or '0, 0, flesh'))
    for k in ('stat_heat', 'stat_ground', 'stat_mental', 'stat_charge_dist', 'stat_fire_delay', 'stat_food', 'stat_cost'):
        out.append((k, get(T, k)))
    ugl, ugm = get(items, 'armour_ug_levels'), get(items, 'armour_ug_models')
    if ugl and ugm:
        ml = [mapm(x) for x in csv(ugm)]
        if len(csv(ugl)) == len(ml):
            out.append(('armour_ug_levels', ugl)); out.append(('armour_ug_models', ', '.join(ml)))
    owners = ['aragon']
    out.append(('ownership', ', '.join(owners)))
    if get(items, 'recruit_priority_offset'):
        out.append(('recruit_priority_offset', get(items, 'recruit_priority_offset')))
    new_edu.append((u, tn, out))
    for suf in ('', '_descr', '_descr_short'):
        k0 = get(items, 'dictionary').split()[0] + suf
        if k0 in text_keys:
            new_text.append('{%s}%s' % ((dic + suf), text_keys[k0]))
    report.append('%-28s %-9s c=%-5s n=%-3s -> %-18s own=%s' % (u[:28], cat[:8], get(items, 'stat_cost').split(',')[1].strip(), sol[1], tn, ','.join(owners)))
print('\n'.join(report))
print('removed (invalid for SS6.3) tokens:', dict(removed))
print('models: import %d (renamed with dc_: %d) | alias to existing SS6.3: %d | asset files to copy: %d' % (len(imports), sum(1 for m in imports if rename[m] != m), len(alias), len(copy_jobs)))
gen = collections.defaultdict(list)
for u, tn, out in new_edu:
    if 'general_unit' in get(out, 'attributes'):
        for f in csv(get(out, 'ownership')):
            gen[f].append(u)
print('general_unit units per faction:', dict(gen))
json.dump({'imports': imports, 'rename': rename, 'alias': alias}, open(F2 + r'\da_plan.json', 'w'))
json.dump({u: [tn, ['aragon']] for u, tn, out in new_edu}, open(F2 + r'\da_templates.json', 'w'))
if not APPLY:
    print('[DRY RUN]')
    sys.exit(0)

# ================= APPLY =================
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')

def bare(l):
    return re.match(r'^\d+\s*$', l) is not None

def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]):
        j += 1
    return j

def normalize(block):
    out = []
    for l in block:
        m = re.match(r'^(\d+) (.*)$', l.rstrip())
        if m and '/' in m.group(2) and int(m.group(1)) <= len(m.group(2)):
            n = int(m.group(1))
            path, tail = m.group(2)[:n], m.group(2)[n:].split()
            if path.lower().endswith('.mesh'):
                out.append('%d %s %s ' % (n, path, ' '.join(tail)) if tail else l.rstrip() + ' ')
                continue
            keep = tail[:1] if path.lower().endswith('.texture') else []
            out.append('%d %s%s ' % (n, path, (' ' + ' '.join(keep)) if keep else ''))
            out += tail[len(keep):]
        else:
            out.append(l.rstrip() + ' ')
    return out

def groups_of(block):
    hdrs = []
    for k, l in enumerate(block):
        m = HDR_RE.match(l)
        if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(block) and '/' in block[k + 1]:
            hdrs.append((k, m.group(2)))
    groups = {}
    for k, n in hdrs:
        c = k - 1
        while c >= 0 and not bare(block[c]):
            c -= 1
        groups.setdefault(c, []).append((k, n))
    return groups

def refactor(block, need):
    groups = groups_of(block)
    for c in sorted(groups, reverse=True):
        g = groups[c]
        entries = {n: block[k + 1:span_end(block, k)] for k, n in g}
        first = entries[g[0][1]]
        new = []
        for f in need:
            body = entries.get(f) or (entries.get('denmark') if f == 'aragon' else None) or entries.get('merc') or first
            new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]
        block[c] = '%d ' % len(need)
    return block

def ensure(block, facs):
    groups = groups_of(block)
    added = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]
        have = {n for _, n in g}
        missing = [f for f in facs if f not in have]
        if not missing:
            continue
        k0 = g[0][0]
        clone = block[k0:span_end(block, k0)]
        ins = []
        for f in missing:
            ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0])
        block = block[:le] + ins + block[le:]
        block[c] = '%d ' % (int(block[c].strip()) + len(missing))
        added += len(missing)
    return block

def remap_paths(block):
    out = []
    for l in block:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))(.*)$', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]
            np_ = asset_map.get(p, p)
            l = '%d %s%s' % (len(np_), np_, mm.group(2)[int(mm.group(1)):] + mm.group(3))
        out.append(l)
    return out

blocks = []
for m in imports:
    b = normalize(list(dc.block(m)))
    b = refactor(b, NEEDF)
    b = remap_paths(b)
    b[0] = '%d %s ' % (len(rename[m]), rename[m])
    blocks.append(b)

t = list(ss.t)
# extend factions on existing SS6.3 models that the dwarf factions will now use
ext = set(a for a in alias.values())
for u in REUSE:
    for m in models_of(parse(S[u])):
        ext.add(m.lower())
targets = sorted(((ss.rng[m][0], ss.rng[m][1] if ss.rng[m][1] is not None else len(t), m) for m in ext if ss.has(m)), reverse=True)
nfac = 0
for i, j2, m in targets:
    blk = ensure(t[i:j2], NEEDF)
    if blk != t[i:j2]:
        t[i:j2] = blk; nfac += 1
print('existing models extended with dwarf factions:', nfac)

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k):
        shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True)
    shutil.copy(s_, d_)
    added.append(d_)
for b in blocks:
    t += b
txt = '\r\n'.join(t)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt)
txt = mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))

# mounts
dmt = open(DC + r'\descr_mount.txt', 'rb').read().decode('cp1252')
smt = open(FILES['mount'], 'rb').read().decode('cp1252')
add_m = ''
for mname in DA_MOUNTS:
    mm_ = re.search(r'(?ms)^type\s+' + re.escape(mname) + r'\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', dmt)
    assert mm_, 'D&C mount block missing: ' + mname
    blk_ = mm_.group(0).rstrip('\r\n')
    for old_m, new_m in zip(DA_MOUNT_MODELS, [rename.get(x.lower(), x) for x in DA_MOUNT_MODELS]):
        blk_ = re.sub(r'(?m)^(model\s+)' + re.escape(old_m) + r'(\s*)$', lambda q: q.group(1) + new_m + q.group(2).rstrip(), blk_)
    add_m += CRLF + blk_.replace('\r\n', '\n').replace('\n', CRLF) + CRLF
open(FILES['mount'], 'wb').write((smt.rstrip('\r\n') + CRLF + add_m).encode('cp1252'))
# EDU
def emit(u, tn, out):
    lines = []
    for k, v in out:
        if v is None:
            continue
        lines.append('%-16s %s' % (k, v))
    return CRLF.join(lines) + CRLF + CRLF + CRLF
edu_txt = open(FILES['edu'], 'rb').read().decode('cp1252')
for u, bdy in ():
    mt_ = re.search(r'(?m)^type\s+' + re.escape(u) + r'\s*\r?$', edu_txt)
    nx = re.search(r'(?m)^type\s', edu_txt[mt_.end():])
    end = mt_.end() + nx.start()
    blk = edu_txt[mt_.start():end]
    om = re.search(r'(?m)^(ownership\s+)(.*?)\s*$', blk)
    owners = [x.strip() for x in om.group(2).split(',')]
    for f in bdy:
        if f not in owners:
            owners.append(f)
    blk = blk[:om.start()] + om.group(1) + ', '.join(owners) + blk[om.end():]
    edu_txt = edu_txt[:mt_.start()] + blk + edu_txt[end:]
edu_txt = edu_txt.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(emit(u, tn, out) for u, tn, out in new_edu)
open(FILES['edu'], 'wb').write(edu_txt.encode('cp1252'))
# text
rawt = open(FILES['text'], 'rb').read().decode('utf-16')
rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']):
    os.remove(FILES['tbin'])
# unit cards
nc = 0
for u, tn, out in new_edu:
    dic0 = get(parsed[u], 'dictionary').split()[0]
    dic = get(out, 'dictionary')
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = DC + r'\ui\\'.rstrip('\\') + '\\' + sub
        src = None
        if os.path.isdir(root):
            for d in os.listdir(root):
                c = os.path.join(root, d, pat % dic0)
                if os.path.exists(c):
                    src = c
                    break
        if not src:
            continue
        for d in ('aragon', 'mercs', 'merc', 'slave'):
            dd = SS + r'\ui\\'.rstrip('\\') + '\\' + sub + '\\' + d
            if os.path.isdir(dd):
                tgt = os.path.join(dd, pat % dic)
                if not os.path.exists(tgt):
                    shutil.copy(src, tgt)
                    added.append(tgt)
                    nc += 1
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('assets copied: %d | cards copied: %d | models added: %d | units added: %d' % (len(copy_jobs), nc, len(blocks), len(new_edu)))
print('APPLIED')
