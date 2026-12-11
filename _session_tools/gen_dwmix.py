"""Mixed dwarven mercenary units (Poland only), with armour-upgrade tiers.
usage: python gen_dwmix.py [--apply] [--restore]"""
import sys, re, os, shutil, collections, statistics
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
SS = BASE + r'\SS6.3\data'
CAMP = SS + r'\world\maps\campaign\imperial_campaign'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt', 'tbin': SS + r'\text\export_units.txt.strings.bin',
         'mdb': SS + r'\unit_models\battle_models.modeldb', 'merc': CAMP + r'\descr_mercenaries.txt'}
SNAP = F + r'\snap_dwmix'; ADDED = SNAP + r'\added.txt'
APPLY = '--apply' in sys.argv
CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    sys.exit(0)

MIXES = [
 dict(key='W1', name='Dwarven Militia Mix', dic='Dwarven_Militia_Mix', disp='Dwarven Militia',
      parts=['Erebor Infantry', 'Khazad Volunteers', 'Firebeard Warriors', 'Dwarven Labourers', 'Ered Luin Militia']),
 dict(key='W2', name='Dwarven Spear Militia Mix', dic='Dwarven_Spear_Militia_Mix', disp='Dwarven Spear Militia',
      parts=['Stonefoot Spearmen', 'Khazad Sentries']),
 dict(key='W3', name='Dwarven Shieldwall Mix', dic='Dwarven_Shieldwall_Mix', disp='Dwarven Shieldwall',
      parts=['Kings Shields', 'Legion Shieldguard']),
 dict(key='W4', name='Dwarven Line Infantry Mix', dic='Dwarven_Line_Infantry_Mix', disp='Dwarven Line Infantry',
      parts=['Legion Deeping Guard', 'Longbeard Swordsmen']),
 dict(key='W5', name='Dwarven Swordguard Mix', dic='Dwarven_Swordguard_Mix', disp='Dwarven Swordguard',
      parts=['Gabilgathol Guard', 'Grimborn Reavers']),
 dict(key='W6', name='Dwarven Guardians Mix', dic='Dwarven_Guardians_Mix', disp='Dwarven Guardians',
      parts=['Khazad-dum Guardians', 'Dragonslayers']),
 dict(key='W7', name='Dwarven Hammerguard Mix', dic='Dwarven_Hammerguard_Mix', disp='Dwarven Hammerguard',
      parts=['Hammers of Gundabad', 'Azaghals Tomb Protectors']),
 dict(key='W8', name='Dwarven Throwing Guard Mix', dic='Dwarven_Throwing_Guard_Mix', disp='Dwarven Throwing Guard',
      parts=['Axeguard of Erebor', 'Khazad-dum Reclaimers']),
 dict(key='W9', name='Dwarven Crossbowmen Mix', dic='Dwarven_Crossbowmen_Mix', disp='Dwarven Crossbowmen',
      parts=['Ered Luin Scouts', 'Longbeard Crossbows']),
 dict(key='W10', name='Dwarven Archers Mix', dic='Dwarven_Archers_Mix', disp='Dwarven Archers',
      parts=['Dwarven Travellers', 'Stiffbeard Archers', 'Hithaeglir Beast Hunters']),
]
RELIGION = 'polish'
def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
def fmt(x): return ('%.2f' % x).rstrip('0').rstrip('.')

text, units = load_units('SS6.3')
U = {n: b for n, s, e, b in units}
dn = display_names('SS6.3')
db = MDB('SS6.3')

def models_of(b):
    sd = field(b, 'soldier').split(',')[0].strip()
    ug = csv(field(b, 'armour_ug_models'))
    return ug if ug else [sd]

blocks, report, new_text, merc_lines = [], [], [], []
all_models = collections.OrderedDict()
for mx in MIXES:
    if mx['name'] in U: print('SKIP exists', mx['name']); continue
    parts = [(p, U[p]) for p in mx['parts']]
    for p, b in parts:
        assert 'soldiers' not in b.split('stat_health')[0] or True
    base_name, base = parts[0]
    base_model = field(base, 'soldier').split(',')[0].strip()
    sols = [csv(field(b, 'soldier')) for p, b in parts]
    count = int(round(statistics.mean(int(s[1]) for s in sols)))
    mass = statistics.mean(float(s[3]) for s in sols)
    extra = sols[0][4:]
    lists = [(p, models_of(b), csv(field(b, 'armour_ug_levels'))) for p, b in parts]
    best = max(lists, key=lambda x: len(x[1]))
    T = len(best[1])
    # tier pools, base first
    order = lists
    tiers = []
    for k in range(T):
        pool = []
        for p, ml, lv in order:
            m = ml[min(k, len(ml) - 1)]
            if m.lower() not in [x.lower() for x in pool]: pool.append(m)
        tiers.append(pool)
    for pool in tiers:
        for m in pool: all_models[m.lower()] = m
    skel = base_model
    all_models[skel.lower()] = skel
    new = ['soldiers         %d, 0, %s' % (count, fmt(mass)) + (', ' + ', '.join(extra) if extra else ''), '{', '    skeleton  ' + skel, '    default', '    {'] + ['        ' + m for m in tiers[0]] + ['    }']
    for k in range(1, T):
        new += ['    armour %d' % k, '    {'] + ['        ' + m for m in tiers[k]] + ['    }']
    new += ['}']
    out = []
    for l in base.rstrip().splitlines():
        k = l.split()[0] if l.strip() else ''
        if k == 'type': out.append('type             ' + mx['name'])
        elif k == 'dictionary': out.append('dictionary       ' + mx['dic'])
        elif k == 'soldier': out += new
        elif k in ('officer', 'armour_ug_levels', 'armour_ug_models', 'era'): continue
        elif k == 'ownership': out.append('ownership        poland')
        elif k == 'attributes':
            if 'mercenary_unit' not in l: l = l.rstrip() + ', mercenary_unit'
            out.append(l)
        else: out.append(l)
    blocks.append((mx, CRLF.join(x for x in out if x.strip() != '' or True) + CRLF + CRLF + CRLF))
    names = ', '.join(sorted({dn.get(field(U[p], 'dictionary'), p).encode('ascii', 'replace').decode().replace('?', 'e') for p in mx['parts']}))
    new_text += ['{%s}%s' % (mx['dic'], mx['disp']),
                 '{%s_descr}A mixed company of dwarven mercenaries drawn from several halls: %s. Warriors of every hall stand side by side in the ranks.' % (mx['dic'], names),
                 '{%s_descr_short}Mixed company of dwarven mercenaries: %s.' % (mx['dic'], names)]
    cost = int(csv(field(base, 'stat_cost'))[1])
    merc_lines.append((mx['name'], cost))
    report.append('%-4s %-26s n=%-3d mass=%-5s skel=%-22s tiers=%d pools=%s cls=%s' % (mx['key'], mx['disp'], count, fmt(mass), skel, T, [len(t) for t in tiers], field(base, 'class')))
print('\n'.join(report))
missing = [m for m in all_models if not db.has(m)]
print('models used:', len(all_models), '| missing from modeldb:', missing)
if missing: raise SystemExit('missing models')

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
def ensure(block, facs):
    groups = groups_of(block); added = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]; have = {n for _, n in g}
        miss = [f for f in facs if f not in have]
        if not miss: continue
        k0 = g[0][0]; clone = block[k0:span_end(block, k0)]
        ins = []
        for f in miss: ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0]); block = block[:le] + ins + block[le:]
        block[c] = '%d ' % (int(block[c].strip()) + len(miss)); added += len(miss)
    return block, added
t = list(db.t)
targets = sorted(((db.rng[m][0], db.rng[m][1] if db.rng[m][1] is not None else len(t), m) for m in all_models), reverse=True)
ng = 0
for i, j, m in targets:
    blk, a = ensure(t[i:j], ['merc', 'slave', 'poland'])
    if a: t[i:j] = blk; ng += 1
print('models needing a poland/merc/slave texture group:', ng)
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['mdb'], 'wb').write('\r\n'.join(t).encode('latin-1'))
edu = open(FILES['edu'], 'rb').read().decode('cp1252').rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(b for mx, b in blocks)
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16').rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
mt = open(FILES['merc'], 'rb').read().decode('cp1252')
lines = ''.join('\tunit %s\t\t\texp 1 cost %d replenish 0.03 - 0.09 max 2 initial 1 religions { %s }\r\n' % (n, c, RELIGION) for n, c in merc_lines)
mt, n1 = re.subn(r'(?m)^(pool\s+(?:Poland|Poland_Baltic)\s*\r?\n\s*regions\s+.+?\r?\n)', lambda m: m.group(1) + lines, mt)
open(FILES['merc'], 'wb').write(mt.encode('cp1252'))
added = []
for mx, b in blocks:
    base_dic = field(U[mx['parts'][0]], 'dictionary')
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = SS + r'\ui\\'.rstrip('\\') + '\\' + sub
        src = None
        for d in os.listdir(root):
            c = os.path.join(root, d, pat % base_dic)
            if os.path.exists(c): src = c; break
        if not src: print('NO CARD for', base_dic, sub); continue
        for d in os.listdir(root):
            dd = os.path.join(root, d)
            if os.path.isdir(dd):
                tgt = os.path.join(dd, pat % mx['dic'])
                if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt)
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: units %d, pools updated %d, card files %d' % (len(blocks), n1, len(added)))
