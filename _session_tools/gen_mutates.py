"""Ork Mutates stage 1 (plan step 8): BOTET orc units -> SS6.3, owner kwarezm. Adapted from gen_beast.py.
 - models (+ upgrade models, officers, mount_boar) imported with texture groups merc/slave/kwarezm (BOTET's `turks` orc textures -> kwarezm)
 - EDU entries (stats from the table below, structure from BOTET), descr_mount: mount_boar, text, unit cards
 - Black Orcs (already in SS6.3): re-owned to kwarezm, stats set from the table, black_orcs model gets a kwarezm group
Animations are NOT touched here (anim_merge_mut.py did that, backup snap_anim_mutates).
usage: python gen_mutates.py [--apply] [--restore]   (backup: snap_mutates; added files in snap_mutates\\added.txt)"""
import sys, re, os, json, shutil, hashlib, glob
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, OLD)
from edu import *
from mdb import MDB, lp_tokens
from animdb import SkelIdx
BO = BASE + r'\BOTETv3\data'
SS = BASE + r'\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt', 'tbin': SS + r'\text\export_units.txt.strings.bin',
         'mdb': SS + r'\unit_models\battle_models.modeldb', 'mount': SS + r'\descr_mount.txt'}
SNAP = F + r'\snap_mutates'; ADDED = SNAP + r'\added.txt'
APPLY = '--apply' in sys.argv
CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
        print('removed added files')
    sys.exit(0)
OWNER = 'kwarezm'
MODEL_FACS = ['merc', 'slave', 'kwarezm']
CARD_DIRS = ['kwarezm', 'mercs', 'merc', 'slave']
# new type, dictionary, BOTET unit, count, atk, chg, (armour, defence, shield), morale, (turns, cost, upkeep)
UNITS = [
    dict(type='Mutate Boyz', dic='Mutate_Boyz', bt='orc boyz', n=44, atk=25, chg=12, arm=(24, 16, 14), mor=16, cost=(1, 700, 170)),
    dict(type='Mutate Stabbas', dic='Mutate_Stabbas', bt='orc stabba boyz', n=44, atk=20, chg=14, arm=(24, 16, 16), mor=16, cost=(1, 700, 170)),
    dict(type='Mutate Arrer Boyz', dic='Mutate_Arrer_Boyz', bt='orc arrer boyz', n=40, atk=14, chg=1, arm=(18, 10, 0), mor=15, cost=(1, 750, 170)),
    dict(type='Savage Mutates', dic='Savage_Mutates', bt='savage orc boyz', n=40, atk=30, chg=20, arm=(14, 18, 0), mor=15, cost=(1, 750, 170)),
    dict(type='Mutate Big Uns', dic='Mutate_Big_Uns', bt='orc big uns', n=32, atk=34, chg=16, arm=(30, 18, 16), mor=19, cost=(2, 1100, 230)),
    dict(type='Savage Big Uns', dic='Savage_Big_Uns', bt='savage orc big uns', n=30, atk=38, chg=22, arm=(16, 20, 0), mor=18, cost=(2, 1100, 230)),
    dict(type='Black Orc Destroyers', dic='Black_Orcs_Destroyers', bt='black orcs destroyers', n=26, atk=42, chg=18, arm=(34, 20, 0), mor=24, cost=(3, 1700, 320)),
    dict(type="Mutate Warlord's Guard", dic='Mutate_Warlords_Guard', bt='orc boss bg', n=14, atk=40, chg=16, arm=(36, 20, 20), mor=25, cost=(1, 1800, 300), guard=True),
    dict(type='Mutate Boar Boyz', dic='Mutate_Boar_Boyz', bt='orc boar boyz', n=20, atk=24, chg=28, arm=(18, 12, 10), mor=15, cost=(2, 1000, 220)),
    dict(type='Mutate Boar Big Uns', dic='Mutate_Boar_Big_Uns', bt='orc boar big uns', n=16, atk=32, chg=36, arm=(28, 14, 14), mor=19, cost=(2, 1400, 280)),
]
BLACK = dict(type='Black Orcs', n=28, atk=38, chg=14, arm=(34, 20, 20), mor=23)     # existing unit, re-owned
ARROW = 'uruk_mass_arrow'

bt, bu = load_units('BOTETv3'); BU = {n.lower(): b for n, s, e, b in bu}
st, su = load_units('SS6.3'); S = {n: b for n, s, e, b in su}
def csv(v): return [x.strip() for x in v.split(';')[0].split(',')]
rawb = open(BO + r'\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
rng = json.load(open(OLD + r'\botet_rng.json'))
def bblock(name): i, j = rng[name.lower()]; return rawb[i:j]
ss = MDB('SS6.3')
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
skel_names = {}
for r in SkelIdx(SS + r'\animations\skeletons.idx').recs:
    n = r['name'].rstrip(b'\x00').decode('latin-1'); skel_names[n.lower()] = n

HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')
def bare(l): return re.match(r'^\d+\s*$', l) is not None
def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]): j += 1
    return j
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
FACNAMES = {'turks', 'moors', 'slave', 'merc', 'aztecs', 'kwarezm', 'sicily', 'england', 'papal_states', 'hre', 'france', 'portugal', 'poland', 'byzantium'}
def empty_group(block):
    """True if a faction header is followed by an empty body ('0' line): the generic clone code corrupts such blocks."""
    for k, l in enumerate(block[:-1]):
        m = HDR_RE.match(l)
        if m and m.group(2) in FACNAMES and int(m.group(1)) == len(m.group(2)) and re.match(r'^0(\s+0)?\s*$', block[k + 1].strip()): return True
    return False
def to_ss_style(block):
    b = [l.rstrip() for l in block]
    out = [b[0] + ' ', b[1] + ' ' + b[2] + ' ']
    rest = b[3:]; k = 0
    while k < len(rest):
        l = rest[k]
        if re.search(r'\.texture$', l) and k + 1 < len(rest) and re.match(r'^0$', rest[k + 1].strip()): out.append(l + ' 0 '); k += 2; continue
        out.append(l + ' '); k += 1
    return out
def refactor(block, need):
    groups = groups_of(block)
    for c in sorted(groups, reverse=True):
        g = groups[c]; entries = {n: block[k + 1:span_end(block, k)] for k, n in g}; first = entries[g[0][1]]; new = []
        for f in need:
            body = entries.get(f) or (entries.get('turks') if f == 'kwarezm' else None) or entries.get('merc') or first
            new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]; block[c] = '%d ' % len(need)
    return block
def fix_skel_case(blk):
    out = []
    for l in blk:
        if '/' not in l and re.match(r'^\d+ [A-Za-z_]', l):
            toks = lp_tokens(l)
            if toks and ' '.join('%d %s' % (len(t), t) for t in toks) == l.strip():
                l = ' '.join('%d %s' % (len(skel_names.get(t.lower(), t)), skel_names.get(t.lower(), t)) for t in toks) + ' '
        out.append(l)
    return out

# ---------- which models ----------
VALID_ATTR = set()
for n, b in S.items():
    v = field(b, 'attributes')
    if v:
        for x in v.split(';')[0].split(','):
            x = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x.strip())
            if x: VALID_ATTR.add(x)
def parse(b):
    items = []
    for l in b.splitlines():
        l = l.split(';')[0].rstrip()
        if l.strip():
            mm = re.match(r'(\S+)\s*(.*)', l.strip(), re.S); items.append((mm.group(1), mm.group(2).strip()))
    return items
def get(items, k):
    for a, v in items:
        if a == k: return v
def getall(items, k): return [v for a, v in items if a == k]
need_models = []        # ordered unique
def add_model(m):
    m = m.split('\t')[0].split(';')[0].strip()
    if m.lower() not in [x.lower() for x in need_models]: need_models.append(m)
parsed = {}
for u in UNITS:
    it = parse(BU[u['bt']]); parsed[u['bt']] = it
    add_model(csv(get(it, 'soldier'))[0])
    if not u.get('guard'):
        for x in csv(get(it, 'armour_ug_models') or ''): add_model(x) if x else None
    for o in getall(it, 'officer'): add_model(o.split()[0])
    if get(it, 'mount'): pass
add_model('mount_boar')
add_model('black_orcs')
blocks, copy_jobs, asset_map, ensure_existing, warnings = [], [], {}, [], []
for m in need_models:
    if ss.has(m):
        ensure_existing.append(m); continue
    if m.lower() not in rng: raise SystemExit('model not in BOTET modeldb: ' + m)
    raw = bblock(m)
    if empty_group(raw): warnings.append('EMPTY GROUP in BOTET block %s (skipped, needs manual handling)' % m); continue
    blk = fix_skel_case(refactor(to_ss_style(raw), MODEL_FACS))
    for l in blk:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]
            if p in asset_map: continue
            src = BO + '\\' + p.replace('/', '\\'); dst = SS + '\\' + p.replace('/', '\\')
            if not os.path.exists(src):
                asset_map[p] = p
                if not (os.path.exists(dst) or ('data/' + p.lower()) in packs): print('  WARNING asset missing everywhere:', p)
                continue
            if os.path.exists(dst):
                if md5(src) == md5(dst): asset_map[p] = p; continue
                d, f = os.path.split(p); asset_map[p] = d + '/bt_' + f; copy_jobs.append((src, SS + '\\' + asset_map[p].replace('/', '\\')))
            else: asset_map[p] = p; copy_jobs.append((src, dst))
    out = []
    for l in blk:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))(.*)$', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]; np_ = asset_map.get(p, p)
            l = '%d %s%s' % (len(np_), np_, mm.group(2)[int(mm.group(1)):] + mm.group(3))
        out.append(l)
    blocks.append(out)
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = BO + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            copy_jobs.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + os.path.basename(comp)[len(os.path.basename(stem)):]))
copy_jobs = [(s, d) for s, d in dict.fromkeys(copy_jobs) if not (os.path.exists(d) and md5(s) == md5(d))]
print('models to import:', [b[0].strip() for b in blocks], '| existing models needing a kwarezm group:', ensure_existing, '| assets to copy:', len(copy_jobs))
for w in warnings: print('  !!', w)

# ---------- EDU ----------
TEXT_B = open(BO + r'\text\export_units.txt', 'rb').read().decode('utf-16')
TEXTB = {m_.group(1).lower(): m_.group(2).rstrip('\r') for m_ in re.finditer(r'(?m)^\{(\S+)\}(.*)$', TEXT_B)}
new_edu, new_text = [], []
uruk_arch = csv(field(S['Uruk Archers'], 'stat_pri'))
for u in UNITS:
    assert u['type'] not in S, u['type']
    it = parsed[u['bt']]
    sol = csv(get(it, 'soldier'))
    cat = get(it, 'category'); cls = get(it, 'class')
    attrs = ', '.join(x.strip() for x in get(it, 'attributes').split(',') if x.strip() in VALID_ATTR)
    if u.get('guard') and 'general_unit' not in attrs: attrs += ', general_unit'
    out = [('type', u['type']), ('dictionary', u['dic']), ('category', cat), ('class', cls), ('voice_type', get(it, 'voice_type') or 'Heavy'),
           ('accent', 'Uruks')]
    for v in getall(it, 'banner'): out.append(('banner', v))
    out.append(('soldier', ', '.join([sol[0]] + [str(u['n']), sol[2]] + sol[3:])))
    for o in getall(it, 'officer'): out.append(('officer', o.split()[0]))
    if get(it, 'mount'): out.append(('mount', get(it, 'mount')))
    for v in getall(it, 'mount_effect'):
        fv = ', '.join(x for x in csv(v) if re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x) in {'elephant', 'horse', 'camel', 'chariot'} or True)
        out.append(('mount_effect', fv))
    out.append(('attributes', attrs))
    if get(it, 'move_speed_mod'): out.append(('move_speed_mod', get(it, 'move_speed_mod')))
    out.append(('formation', get(it, 'formation')))
    health = csv(get(it, 'stat_health'))
    out.append(('stat_health', ', '.join(health)))
    bp = csv(get(it, 'stat_pri'))
    if bp[5] == 'missile':
        newp = [str(u['atk']), str(u['chg']), ARROW, uruk_arch[3], uruk_arch[4]] + bp[5:]
    else:
        newp = list(bp); newp[0], newp[1] = str(u['atk']), str(u['chg'])
    out.append(('stat_pri', ', '.join(newp)))
    out.append(('stat_pri_attr', get(it, 'stat_pri_attr') if get(it, 'stat_pri_attr') in ('no', 'ap', 'light_spear, spear_bonus_4', 'light_spear') else 'no'))
    out.append(('stat_sec', get(it, 'stat_sec') or '0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1'))
    out.append(('stat_sec_attr', 'no'))
    mat = csv(get(it, 'stat_pri_armour'))[3]
    out.append(('stat_pri_armour', '%d, %d, %d, %s' % (u['arm'][0], u['arm'][1], u['arm'][2], mat)))
    out.append(('stat_sec_armour', '0, 0, flesh'))
    out.append(('stat_heat', '4')); out.append(('stat_ground', '0, -2, 0, -2'))
    out.append(('stat_mental', '%d, impetuous, trained' % u['mor']))
    out.append(('stat_charge_dist', get(it, 'stat_charge_dist') or '25'))
    out.append(('stat_fire_delay', '0')); out.append(('stat_food', '60, 300'))
    t_, c_, up = u['cost']
    out.append(('stat_cost', '%d, %d, %d, 100, 100, %d, 4, %d' % (t_, c_, up, c_, c_)))
    ugl, ugm = get(it, 'armour_ug_levels'), get(it, 'armour_ug_models')
    if not u.get('guard') and ugl and ugm and len(csv(ugl)) == len(csv(ugm)) and all(int(x) < 10 for x in csv(ugl)):
        out.append(('armour_ug_levels', ugl)); out.append(('armour_ug_models', ugm))
    out.append(('ownership', OWNER))
    out.append(('recruit_priority_offset', '0'))
    new_edu.append((u, out))
    for suf, tsuf in (('', ''), ('_descr', '_descr'), ('_descr_short', '_descr_short')):
        k = (get(it, 'dictionary') + suf).lower()
        if k in TEXTB: new_text.append('{%s}%s' % (u['dic'] + tsuf, TEXTB[k]))
        elif suf == '': new_text.append('{%s}%s' % (u['dic'], u['type']))
    u['_bdic'] = get(it, 'dictionary')
print('units:', [u['type'] for u, o in new_edu])
for u, o in new_edu: print('  %-24s n=%-3d atk/chg %d/%d arm %s mor %d' % (u['type'], u['n'], u['atk'], u['chg'], u['arm'], u['mor']))

# Black Orcs: re-own + stats
edu_txt = open(FILES['edu'], 'rb').read().decode('cp1252')
def edit_unit(txt, unit, fn):
    pat = re.compile(r'(?ms)^(type\s+' + re.escape(unit) + r'\s*\r?\n)(.*?)(?=^type\s|\Z)')
    mm = pat.search(txt); assert mm, unit
    return txt[:mm.start(2)] + fn(mm.group(2)) + txt[mm.end(2):]
def black_fn(blk):
    blk = re.sub(r'(?m)^(soldier\s+)([^,\r\n]+),\s*\d+', lambda m: '%s%s, %d' % (m.group(1), m.group(2), BLACK['n']), blk, count=1)
    blk = re.sub(r'(?m)^(stat_pri\s+)\d+,\s*\d+', lambda m: '%s%d, %d' % (m.group(1), BLACK['atk'], BLACK['chg']), blk, count=1)
    blk = re.sub(r'(?m)^(stat_pri_armour\s+)\d+,\s*\d+,\s*\d+', lambda m: '%s%d, %d, %d' % (m.group(1), *BLACK['arm']), blk, count=1)
    blk = re.sub(r'(?m)^(stat_mental\s+)\d+', lambda m: '%s%d' % (m.group(1), BLACK['mor']), blk, count=1)
    blk = re.sub(r'(?m)^(ownership\s+)[^\r\n]*', r'\1' + OWNER, blk, count=1)
    return blk
old_black = re.search(r'(?ms)^type\s+Black Orcs\s*\r?\n.*?^ownership\s+([^\r\n]*)', edu_txt).group(1)
print('Black Orcs ownership:', old_black, '-> kwarezm | n', BLACK['n'], 'atk', BLACK['atk'], 'arm', BLACK['arm'], 'mor', BLACK['mor'])
if not APPLY:
    print('[DRY RUN]'); sys.exit()
if warnings: raise SystemExit('refusing to apply with warnings')

# ---------- apply ----------
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
t = list(ss.t)
# existing models: add a kwarezm group (copy of the first group), only if structurally safe
def ensure(block, facs):
    groups = groups_of(block); added_ = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]; have = {n for _, n in g}; miss = [f for f in facs if f not in have]
        if not miss: continue
        k0 = g[0][0]; clone = block[k0:span_end(block, k0)]; ins = []
        for f in miss: ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0]); block = block[:le] + ins + block[le:]; block[c] = '%d ' % (int(block[c].strip()) + len(miss)); added_ += len(miss)
    return block, added_
for m in ensure_existing:
    i, j = ss.rng[m.lower()]
    if empty_group(t[i:j]): raise SystemExit('existing model has an empty group, handle manually: ' + m)
    blk, a = ensure(t[i:j], ['kwarezm'])
    if a: t[i:j] = blk
    print('  existing model', m, '+%d kwarezm group(s)' % a)
for b in blocks: t += b
txt = '\r\n'.join(t)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt, re.S)
txt = mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))
# mount
bm_mt = open(BO + r'\descr_mount.txt', 'rb').read().decode('cp1252')
mb = re.search(r'(?ms)^type\s+mount_boar\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', bm_mt).group(0).rstrip('\r\n')
smt = open(FILES['mount'], 'rb').read().decode('cp1252')
open(FILES['mount'], 'wb').write((smt.rstrip('\r\n') + CRLF + CRLF + mb.replace('\r\n', '\n').replace('\n', CRLF) + CRLF).encode('cp1252'))
def emit(out): return CRLF.join('%-16s %s' % (k, v) for k, v in out if v is not None) + CRLF + CRLF + CRLF
edu_txt = edit_unit(edu_txt, 'Black Orcs', black_fn)
edu_txt = edu_txt.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(emit(o) for u, o in new_edu)
open(FILES['edu'], 'wb').write(edu_txt.encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16')
rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
nc = 0
for u, o in new_edu:
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        src = None; root = BO + '\\ui\\' + sub
        for nm in (u['_bdic'], u['bt'].replace(' ', '_')):
            for d in (os.listdir(root) if os.path.isdir(root) else []):
                for cand in (pat % nm, pat % nm.lower()):
                    c = os.path.join(root, d, cand)
                    if os.path.exists(c): src = c; break
                if src: break
            if src: break
        if not src: print('  no card for', u['type'], sub); continue
        for d in CARD_DIRS:
            dd = SS + '\\ui\\' + sub + '\\' + d
            if os.path.isdir(dd):
                tgt = os.path.join(dd, pat % u['dic'])
                if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: models %d, assets %d, cards %d, units %d' % (len(blocks), len(copy_jobs), nc, len(new_edu)))
