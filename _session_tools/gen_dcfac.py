"""Port a Divide_and_Conquer faction roster into SS6.3 (B8.1). Derived from gen_dolamroth.py / gen_dwarves.py.
usage: python gen_dcfac.py <thorns|adunaim|dominion> [--apply] [--restore]
Numeric power: from an auto-chosen SS6.3 template unit of the same role in the family factions, times the faction's stat/cost multiplier;
identity (models, size, weapon type, formation) from D&C. Owner = the new slot only.
"""
import sys, re, os, json, shutil, hashlib, collections, glob, math
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F); sys.path.insert(0, F2)
from edu import *
from mdb import MDB
from dcfac_config import CFG

KEY = sys.argv[1]
C = CFG[KEY]
SLOT, DCG, FAMILY, SM, CM = C['slot'], C['dc_group'], C['family'], C['stat_mult'], C['cost_mult']
DC = BASE + r'\Divide_and_Conquer\data'
SS = BASE + r'\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt',
         'tbin': SS + r'\text\export_units.txt.strings.bin', 'mdb': SS + r'\unit_models\battle_models.modeldb', 'mount': SS + r'\descr_mount.txt'}
SNAP = F2 + r'\snap_dc_' + KEY
ADDED = SNAP + r'\added_files.txt'
APPLY = '--apply' in sys.argv
CRLF = '\r\n'
NEEDF = ['merc', 'slave', SLOT]

if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s):
            shutil.copy(s, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
        print('removed added files')
    sys.exit(0)

dc, ss = MDB('Divide_and_Conquer'), MDB('SS6.3')
dt, du = load_units('Divide_and_Conquer')
st, su = load_units('SS6.3')
D = {n.split(';')[0].strip(): b for n, s, e, b in du}
S = {n: b for n, s, e, b in su}
ddn, sdn = display_names('Divide_and_Conquer'), display_names('SS6.3')

def tok(v): return v.split(';')[0].strip()
def parse(b):
    items = []
    for l in b.splitlines():
        l = l.split(';')[0].rstrip()
        if not l.strip(): continue
        m = re.match(r'(\S+)\s*(.*)$', l.strip())
        items.append((m.group(1), m.group(2).strip()))
    return items
def get(items, k):
    for a, v in items:
        if a == k: return v
    return None
def getall(items, k): return [v for a, v in items if a == k]
def csv(v): return [x.strip() for x in v.split(',')]
def own(b): return [x.strip() for x in tok(field(b, 'ownership') or '').split(',') if x.strip()]
def disp_of(b): return ddn.get(tok(field(b, 'dictionary') or '').split()[0], '')

# ---------- roster -> D&C types ----------
units, unresolved = [], []
for d in C['roster']:
    cands = [n for n, b in D.items() if disp_of(b) == d]
    cands = [n for n in cands if C['dc_slot'] in own(D[n])] or cands
    if not cands: unresolved.append(d); continue
    units.append(cands[0])
assert not unresolved, 'unresolved: %s' % unresolved
reuse = [u for u in units if u in S]              # same type name already in SS6.3: reuse it, extend ownership
port = [u for u in units if u not in S]
print('%s: roster %d | to port %d | reuse existing SS6.3 type %s' % (C['label'], len(units), len(port), reuse))

# ---------- template choice ----------
def cost_of(b): return int(csv(tok(field(b, 'stat_cost')))[1])
fam_units = {}
for n, b in S.items():
    if field(b, 'soldiers') or 'mercenary_unit' in (field(b, 'attributes') or '') or 'general_unit' in (field(b, 'attributes') or ''): continue
    if not field(b, 'soldier'): continue
    if not any(f in own(b) for f in FAMILY): continue
    if (field(b, 'category') or '').split()[0] not in ('infantry', 'cavalry'): continue
    fam_units[n] = b
def role(b):
    sp = csv(field(b, 'stat_pri'))
    return (field(b, 'category').split()[0], sp[5] if sp[5] in ('missile', 'thrown') else 'melee', bool(field(b, 'mount')))
# ladder: SS6.3 family units per role sorted by cost (no chariots/elephants/outliers); a D&C unit's rung = its cost percentile among ALL D&C units of that role
dc_all = collections.defaultdict(list)
for n, b in D.items():
    if field(b, 'soldiers') or 'mercenary_unit' in (field(b, 'attributes') or '') or not field(b, 'soldier') or (field(b, 'category') or '').split()[0] not in ('infantry', 'cavalry'): continue
    dc_all[role(b)].append(cost_of(b))
ss_fam = collections.defaultdict(list)
for n, b in fam_units.items():
    mt = (field(b, 'mount') or '').lower()
    if any(w in mt for w in ('chariot', 'elephant', 'mumak', 'camel')) or cost_of(b) > (2800 if role(b)[2] else 2300): continue
    ss_fam[role(b)].append((cost_of(b), n))
for r in ss_fam: ss_fam[r].sort()
def template_for(u, items):
    r = role(D[u]); cls = get(items, 'class'); c = cost_of(D[u])
    key_r = r if ss_fam.get(r) else ((r[0], 'missile', r[2]) if ss_fam.get((r[0], 'missile', r[2])) else (r[0], 'melee', r[2]))
    pool = ss_fam[key_r]
    dcs = sorted(dc_all.get(r) or [c]); p = sum(1 for x in dcs if x < c) / max(len(dcs) - 1, 1)
    k = min(len(pool) - 1, max(0, int(round(p * (len(pool) - 1)))))
    window = list(range(max(0, k - 1), min(len(pool), k + 2)))
    same = [i for i in window if field(S[pool[i][1]], 'class') == cls] or window
    return pool[min(same, key=lambda i: abs(i - k))][1]

# ---------- mounts needed ----------
smt = open(SS + r'\descr_mount.txt', 'rb').read().decode('cp1252'); dmt = open(DC + r'\descr_mount.txt', 'rb').read().decode('cp1252')
def mount_block(txt, name):
    m = re.search(r'(?ms)^type\s+' + re.escape(name) + r'\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', txt)
    return m.group(0) if m else None
need_mounts = []
for u in port:
    mt = tok(get(parse(D[u]), 'mount') or '')
    if mt and mt not in need_mounts and not mount_block(smt, mt): need_mounts.append(mt)
mount_models = []
for mt in need_mounts:
    mm = re.search(r'(?m)^model\s+(\S+)', mount_block(dmt, mt)); mount_models.append(mm.group(1))
print('mounts to import:', need_mounts, mount_models)

def models_of(items):
    ms = []
    sol = get(items, 'soldier')
    if sol: ms.append(csv(sol)[0])
    ms += [x.split()[0] for x in getall(items, 'officer')]
    ms += csv(get(items, 'armour_ug_models') or '')
    out = []
    for m in ms:
        if m and m.lower() not in [o.lower() for o in out]: out.append(m)
    return out

parsed = {u: parse(D[u]) for u in port}
all_models = collections.OrderedDict()
for u in port:
    for m in models_of(parsed[u]): all_models.setdefault(m.lower(), []).append(u)
for mn in mount_models: all_models.setdefault(mn.lower(), ['mount'])

def asset_paths(block):
    out = []
    for l in block:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm: out.append(mm.group(2)[:int(mm.group(1))])
    return out
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def in_ss(p): return os.path.exists(SS + '\\' + p.replace('/', '\\')) or ('data/' + p.lower()) in packs

rename, alias, imports = {}, {}, []
for m in all_models:
    if not dc.has(m): raise SystemExit('model not in D&C modeldb: ' + m)
    blk = dc.block(m)
    srcmiss = [p for p in asset_paths(blk) if not os.path.exists(DC + '\\' + p.replace('/', '\\'))]
    if ss.has(m):
        if srcmiss and all(in_ss(p) for p in srcmiss):
            alias[m] = m; continue
        rename[m] = 'dc_' + m
    else:
        rename[m] = m
    imports.append(m)
    for p in srcmiss:
        if not in_ss(p): print('WARNING: asset missing everywhere:', p, '<-', m)

asset_map, copy_jobs = {}, []
for m in imports:
    for p in asset_paths(dc.block(m)):
        if p in asset_map: continue
        src = DC + '\\' + p.replace('/', '\\')
        if not os.path.exists(src): asset_map[p] = p; continue
        dst = SS + '\\' + p.replace('/', '\\')
        if os.path.exists(dst):
            if md5(src) == md5(dst): asset_map[p] = p; continue
            d_, f_ = os.path.split(p); newp = d_ + '/dc_' + f_
            asset_map[p] = newp; copy_jobs.append((src, SS + '\\' + newp.replace('/', '\\')))
        else:
            asset_map[p] = p; copy_jobs.append((src, dst))
extra = []
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = DC + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            suffix = os.path.basename(comp)[len(os.path.basename(stem)):]
            extra.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + suffix))
copy_jobs += extra
copy_jobs = [(s, d) for s, d in dict.fromkeys(copy_jobs) if not (os.path.exists(d) and md5(s) == md5(d))]

# ---------- build units ----------
def num(x):
    try: return float(x)
    except Exception: return None
def scale(x, m):
    v = num(x)
    if v is None: return x
    return str(int(round(v * m)))
projs = set()
for pf in (SS + r'\unit_models\descr_projectile.txt', SS + r'\descr_projectile.txt'):
    if os.path.exists(pf): projs |= set(x.lower() for x in re.findall(r'(?m)^projectile\s+(\S+)', open(pf, 'rb').read().decode('cp1252')))
def mapm(m):
    k = m.lower()
    return rename.get(k) or (alias.get(k) and ss_name(alias[k])) or m
def ss_name(k):
    for i, n in ss.hdr:
        if n.lower() == k: return n
    return k
def tokset(field_name):
    c = set()
    for n, b in S.items():
        v = field(b, field_name)
        if v:
            for x in v.split(';')[0].split(','):
                x = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x.strip())
                if x: c.add(x)
    return c
VALID = {k: tokset(k) for k in ('mount_effect', 'attributes', 'stat_pri_attr', 'stat_sec_attr')}
FORM_OK = {'square', 'shield_wall', 'schiltrom', 'phalanx', 'wedge', 'horde'}
removed = collections.Counter()
def filt(k, v):
    keep = []
    for x in csv(v):
        base = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x)
        if base in VALID[k]: keep.append(x)
        else: removed[(k, base)] += 1
    return ', '.join(keep)
def formation_ok(v):
    p = csv(v); head, tail = p[:5], p[5:]
    keep = [x for x in tail if x in FORM_OK]
    for x in tail:
        if x not in FORM_OK: removed[('formation', x)] += 1
    return ', '.join(head + (keep or ['square']))

new_edu, new_text, report = [], [], []
text_src = open(DC + r'\text\export_units.txt', 'rb').read().decode('utf-16')
text_keys = {m.group(1): m.group(2) for m in re.finditer(r'(?m)^\{(\S+)\}(.*)$', text_src)}
ssdict = set(sdn); ssdisp = set(sdn.values())
PFX = {'thorns': 'Thorn ', 'adunaim': 'Adûnâim ', 'dominion': 'Northern '}[KEY]
CAL = dict(atk=1.8, chg=1.6, arm=1.5, skill=1.3)     # D&C -> SS6.3 stat range (median SS6.3/D&C ratios of shared units are 2.25/1.76/1.85/1.5; kept below the median)
TIERS = [200, 225, 300, 450, 550, 750, 900, 1200, 1500, 1800, 2250, 3000, 6000]   # SS6.3 cost tiers; curve fitted on 147 family units: cost = 2.89 * power^1.55
tpl_map = {}
for u in port:
    items = parsed[u]
    cat = get(items, 'category').split()[0]
    tn = '-'
    sol = csv(get(items, 'soldier'))
    out = []
    dic = get(items, 'dictionary').split()[0]
    if dic in ssdict: dic = 'DC_' + dic
    out.append(('type', u)); out.append(('dictionary', dic)); out.append(('category', cat)); out.append(('class', get(items, 'class')))
    out.append(('voice_type', get(items, 'voice_type') or 'Heavy'))
    for a, v in items:
        if a == 'banner': out.append(('banner', v))
    out.append(('soldier', ', '.join([mapm(sol[0])] + sol[1:])))
    for v in getall(items, 'officer'): out.append(('officer', mapm(v.split()[0])))
    for v in getall(items, 'mount'): out.append(('mount', v))
    for v in getall(items, 'mount_effect'):
        fv = filt('mount_effect', v)
        if fv: out.append(('mount_effect', fv))
    out.append(('attributes', ', '.join(x for x in csv(filt('attributes', get(items, 'attributes'))) if x != 'mercenary_unit')))   # faction units are not mercenaries (engine would then want merc texture groups)
    if get(items, 'move_speed_mod'): out.append(('move_speed_mod', get(items, 'move_speed_mod')))
    out.append(('formation', formation_ok(get(items, 'formation'))))
    # stats: D&C design scaled to SS6.3's range (CAL), times the faction multiplier SM; cost from SS6.3's cost~power curve on the UNboosted stats, times CM
    dpri = csv(get(items, 'stat_pri')); dar = csv(get(items, 'stat_pri_armour'))
    atk0, chg0 = float(dpri[0]) * CAL['atk'], float(dpri[1]) * CAL['chg']
    arm0, sk0, sh0 = float(dar[0]) * CAL['arm'], float(dar[1]) * CAL['skill'], float(dar[2]) * CAL['arm']
    power0 = atk0 + chg0 / 2 + arm0 + sk0
    newpri = list(dpri); newpri[0], newpri[1] = str(int(round(atk0 * SM))), str(int(round(chg0 * SM)))
    if dpri[5] in ('missile', 'thrown') and dpri[2].lower() not in projs and dpri[2] != 'no':
        tn = template_for(u, items); tpl_map[u] = tn           # projectile not in SS6.3: borrow the missile definition of a comparable unit
        newpri[2:7] = csv(get(parse(S[tn]), 'stat_pri'))[2:7]
    out.append(('stat_health', get(items, 'stat_health')))
    out.append(('stat_pri', ', '.join(newpri)))
    out.append(('stat_pri_attr', filt('stat_pri_attr', get(items, 'stat_pri_attr') or 'no') or 'no'))
    dsec = csv(get(items, 'stat_sec') or '0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1')
    newsec = list(dsec)
    if num(dsec[0]) and num(dsec[0]) > 0: newsec[0], newsec[1] = str(int(round(float(dsec[0]) * CAL['atk'] * SM))), str(int(round(float(dsec[1]) * CAL['chg'] * SM)))
    out.append(('stat_sec', ', '.join(newsec)))
    out.append(('stat_sec_attr', filt('stat_sec_attr', get(items, 'stat_sec_attr') or 'no') or 'no'))
    out.append(('stat_pri_armour', ', '.join([str(int(round(arm0 * SM))), str(int(round(sk0 * SM))), str(int(round(sh0 * SM)))] + dar[3:4])))
    out.append(('stat_sec_armour', get(items, 'stat_sec_armour') or '0, 0, flesh'))
    mental = csv(get(items, 'stat_mental')); mental[0] = str(min(30, int(round(float(mental[0]) * SM))))
    for k in ('stat_heat', 'stat_ground', 'stat_mental', 'stat_charge_dist', 'stat_fire_delay', 'stat_food'):      # EDU field order matters
        if k == 'stat_mental': out.append((k, ', '.join(mental)))
        elif get(items, k) is not None: out.append((k, get(items, k)))
    dcost = csv(get(items, 'stat_cost'))
    newcost = int(round(min(TIERS, key=lambda t_: abs(math.log(t_ / max(2.89 * power0 ** 1.55, 1)))) * CM / 5.0) * 5)
    f = newcost / float(dcost[1])
    cost = [dcost[0], str(newcost)] + [str(int(round(float(x) * f))) for x in dcost[2:]]
    out.append(('stat_cost', ', '.join(cost)))
    ugl, ugm = get(items, 'armour_ug_levels'), get(items, 'armour_ug_models')
    if ugl and ugm:
        ml = [mapm(x) for x in csv(ugm)]
        if len(csv(ugl)) == len(ml): out.append(('armour_ug_levels', ugl)); out.append(('armour_ug_models', ', '.join(ml)))
    out.append(('ownership', SLOT))
    if get(items, 'recruit_priority_offset'): out.append(('recruit_priority_offset', get(items, 'recruit_priority_offset')))
    new_edu.append((u, tn, out))
    for suf in ('', '_descr', '_descr_short'):
        k0 = get(items, 'dictionary').split()[0] + suf
        if k0 in text_keys:
            v = text_keys[k0].rstrip('\r')
            if suf == '' and v.strip() in ssdisp: v = PFX + v           # same display name as an existing SS6.3 unit
            new_text.append('{%s}%s' % (dic + suf, v))
    report.append('%-26s %-9s n=%-3s atk %s->%s chg %s->%s arm %s->%s skill %s->%s mor %s | cost %s -> %s%s' % (u[:26], cat[:8], sol[1], dpri[0], newpri[0], dpri[1], newpri[1], dar[0], out[[k for k, _ in out].index('stat_pri_armour')][1].split(',')[0],
                 dar[1], out[[k for k, _ in out].index('stat_pri_armour')][1].split(',')[1].strip(), mental[0], dcost[1], newcost, ('  proj from ' + tpl_map[u]) if u in tpl_map else ''))
print('\n'.join(report))
print('removed (invalid for SS6.3) tokens:', dict(removed))
print('models: import %d (renamed dc_: %d) | alias existing: %d | asset files: %d' % (len(imports), sum(1 for m in imports if rename[m] != m), len(alias), len(copy_jobs)))
gu = [u for u, tn, out in new_edu if 'general_unit' in get(out, 'attributes')] + [u for u in reuse if 'general_unit' in (field(S[u], 'attributes') or '')]
print('general_unit units:', gu)
json.dump({'imports': imports, 'rename': rename, 'alias': alias, 'templates': tpl_map, 'reuse': reuse, 'ported': port}, open(F2 + r'\dc_%s_plan.json' % KEY, 'w'))
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)

# ================= APPLY =================
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')
def bare(l): return re.match(r'^\d+\s*$', l) is not None
def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]): j += 1
    return j
def normalize(block):
    out = []
    for l in block:
        m = re.match(r'^(\d+) (.*)$', l.rstrip())
        if m and '/' in m.group(2) and int(m.group(1)) <= len(m.group(2)):
            n = int(m.group(1)); path, tail = m.group(2)[:n], m.group(2)[n:].split()
            if path.lower().endswith('.mesh'):
                out.append('%d %s %s ' % (n, path, ' '.join(tail)) if tail else l.rstrip() + ' '); continue
            keep = tail[:1] if path.lower().endswith('.texture') else []
            out.append('%d %s%s ' % (n, path, (' ' + ' '.join(keep)) if keep else '')); out += tail[len(keep):]
        else: out.append(l.rstrip() + ' ')
    return out
def groups_of(block):
    hdrs = []
    for k, l in enumerate(block):
        m = HDR_RE.match(l)
        if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(block) and '/' in block[k + 1]: hdrs.append((k, m.group(2)))
    groups = {}
    for k, n in hdrs:
        c = k - 1
        while c >= 0 and not bare(block[c]): c -= 1
        groups.setdefault(c, []).append((k, n))
    return groups
def empty_group(entries): return any(len(v) == 0 for v in entries.values())
def refactor(block, need):
    groups = groups_of(block)
    for c in sorted(groups, reverse=True):
        g = groups[c]
        entries = {n: block[k + 1:span_end(block, k)] for k, n in g}
        first = entries[g[0][1]]
        new = []
        for f in need:
            body = (entries.get(DCG) if f == SLOT else entries.get(f)) or entries.get(DCG) or entries.get('merc') or first
            if not body: body = first
            new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]
        block[c] = '%d ' % len(need)
    return block
def ensure(block, facs):
    groups = groups_of(block); added = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]; have = {n for _, n in g}
        missing = [f for f in facs if f not in have]
        if not missing: continue
        k0 = g[0][0]; clone = block[k0:span_end(block, k0)]
        if len(clone) <= 1: continue                      # empty first group: never clone it (modeldb crash rule)
        ins = []
        for f in missing: ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0]); block = block[:le] + ins + block[le:]
        block[c] = '%d ' % (int(block[c].strip()) + len(missing)); added += len(missing)
    return block
def remap_paths(block):
    out = []
    for l in block:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))(.*)$', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]; np_ = asset_map.get(p, p)
            l = '%d %s%s' % (len(np_), np_, mm.group(2)[int(mm.group(1)):] + mm.group(3))
        out.append(l)
    return out

def empty_groups(block):
    return [n for g in groups_of(block).values() for k, n in g if span_end(block, k) - (k + 1) <= 0]
blocks = []
for m in imports:
    b = normalize(list(dc.block(m))); b = refactor(b, NEEDF); b = remap_paths(b)
    b[0] = '%d %s ' % (len(rename[m]), rename[m]); blocks.append(b)
    eg = empty_groups(b)
    if eg: raise SystemExit('EMPTY texture group(s) %s in model %s - refusing to write (modeldb crash rule)' % (eg, m))
t = list(ss.t)
ext = set(alias.values())
for u in reuse:
    for m in models_of(parse(S[u])): ext.add(m.lower())
targets = sorted(((ss.rng[m][0], ss.rng[m][1] if ss.rng[m][1] is not None else len(t), m) for m in ext if ss.has(m)), reverse=True)
nfac = 0
for i, j2, m in targets:
    blk = ensure(t[i:j2], NEEDF)
    if blk != t[i:j2]: t[i:j2] = blk; nfac += 1
print('existing models extended with the new faction:', nfac)

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
for b in blocks: t += b
txt = '\r\n'.join(t)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt)
txt = mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))
# mounts
smt2 = open(FILES['mount'], 'rb').read().decode('cp1252'); add_m = ''
for mname in need_mounts:
    blk_ = mount_block(dmt, mname).rstrip('\r\n')
    for old_m in mount_models:
        new_m = rename.get(old_m.lower(), old_m)
        blk_ = re.sub(r'(?m)^(model\s+)' + re.escape(old_m) + r'(\s*)$', lambda q: q.group(1) + new_m + q.group(2).rstrip(), blk_)
    add_m += CRLF + blk_.replace('\r\n', '\n').replace('\n', CRLF) + CRLF
open(FILES['mount'], 'wb').write((smt2.rstrip('\r\n') + CRLF + add_m).encode('cp1252'))
# EDU
def emit(u, tn, out):
    return CRLF.join('%-16s %s' % (k, v) for k, v in out if v is not None) + CRLF + CRLF + CRLF
edu_txt = open(FILES['edu'], 'rb').read().decode('cp1252')
for u in reuse:                                           # same type already in SS6.3: add the new owner
    mt_ = re.search(r'(?m)^type\s+' + re.escape(u) + r'\s*\r?$', edu_txt)
    nx = re.search(r'(?m)^type\s', edu_txt[mt_.end():]); end = mt_.end() + nx.start()
    blk = edu_txt[mt_.start():end]; om = re.search(r'(?m)^(ownership\s+)(.*?)\s*$', blk)
    owners = [x.strip() for x in om.group(2).split(',')]
    if SLOT not in owners: owners.append(SLOT)
    edu_txt = edu_txt[:mt_.start()] + blk[:om.start()] + om.group(1) + ', '.join(owners) + blk[om.end():] + edu_txt[end:]
edu_txt = edu_txt.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(emit(u, tn, out) for u, tn, out in new_edu)
open(FILES['edu'], 'wb').write(edu_txt.encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16')
rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
# unit cards
nc = 0
for u, tn, out in new_edu:
    dic0 = get(parsed[u], 'dictionary').split()[0]; dic = get(out, 'dictionary')
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = DC + '\\ui\\' + sub; src = None
        if os.path.isdir(root):
            for d in os.listdir(root):
                c = os.path.join(root, d, pat % dic0)
                if os.path.exists(c): src = c; break
        if not src: continue
        for d in (SLOT, 'mercs', 'merc', 'slave'):
            dd = SS + '\\ui\\' + sub + '\\' + d
            if os.path.isdir(dd):
                tgt = os.path.join(dd, pat % dic)
                if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('assets copied: %d | cards copied: %d | models added: %d | units added: %d' % (len(copy_jobs), nc, len(blocks), len(new_edu)))
print('APPLIED')
