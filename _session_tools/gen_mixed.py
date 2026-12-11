"""Create mixed-model mercenary units (soldiers block) in SS6.3.
usage: python gen_mixed.py [--apply] [--restore] [--keys N1,N2,...]
"""
import sys, re, os, shutil, glob, importlib
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
import mixspecs
importlib.reload(mixspecs)
SPECS = mixspecs.SPECS

MOD = BASE + r'\SS6.3'
DATA = MOD + r'\data'
CAMP = DATA + r'\world\maps\campaign\imperial_campaign'
FILES = {
    'edu': DATA + r'\export_descr_unit.txt',
    'mount': DATA + r'\descr_mount.txt',
    'text': DATA + r'\text\export_units.txt',
    'tbin': DATA + r'\text\export_units.txt.strings.bin',
    'mdb': DATA + r'\unit_models\battle_models.modeldb',
    'merc': CAMP + r'\descr_mercenaries.txt',
}
SNAP = F + r'\snap_s1'
UI_ADDED = SNAP + r'\ui_added.txt'
APPLY = '--apply' in sys.argv

if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s):
            shutil.copy(s, p)
            print('restored', k)
    if os.path.exists(UI_ADDED):
        for l in open(UI_ADDED).read().split('\n'):
            if l and os.path.exists(l):
                os.remove(l)
        print('removed ui files')
    sys.exit(0)

keys = None
for a in sys.argv:
    if a.startswith('--keys='):
        keys = set(a[7:].split(','))
specs = [s for s in SPECS if keys is None or s['key'] in keys]

CRLF = '\r\n'
edu_text, units = load_units('SS6.3')
U = {n: b for n, s, e, b in units}
db = MDB('SS6.3')
mount_text = open(FILES['mount'], 'rb').read().decode('cp1252')


def mount_block(name):
    for blk in re.split(r'(?m)^(?=type\s)', mount_text):
        m = re.match(r'type\s+(.+?)\s*(;.*)?\r?\n', blk)
        if m and m.group(1).strip().lower() == name.lower():
            return blk
    raise KeyError(name)


def soldier_parts(b):
    s = field(b, 'soldier')
    p = [x.strip() for x in s.split(',')]
    return p[0], int(p[1]), float(p[3]), p[4:]


def fmt(x):
    return ('%.2f' % x).rstrip('0').rstrip('.')


need_models = {}  # model -> set(factions)
new_edu = []
new_mounts = []
new_text = []
merc_lines = []
report = []

for sp in specs:
    if sp['name'] in U:
        print('SKIP (exists):', sp['name'])
        continue
    base = U[sp['base']]
    parts = [soldier_parts(U[p]) for p in sp['parts']]
    models = []
    for p in sp['parts']:
        m = soldier_parts(U[p])[0]
        if m.lower() not in [x.lower() for x in models]:
            models.append(m)
    # base model first so the sprite matches the base unit
    bm = soldier_parts(U[sp['base']])[0]
    models.sort(key=lambda m: 0 if m.lower() == bm.lower() else 1)
    skel_model = soldier_parts(U[sp['skel']])[0]
    count = int(round(sum(p[1] for p in parts) / len(parts)))
    mass = sum(p[2] for p in parts) / len(parts)
    extra = soldier_parts(base)[3]
    sold_line = 'soldiers         %d, 0, %s' % (count, fmt(mass)) + (', ' + ', '.join(extra) if extra else '')
    blk = [
        sold_line, '{', '    skeleton  ' + skel_model, '    default', '    {'] + ['        ' + m for m in models] + ['    }', '}']
    for m in models + [skel_model]:
        if not db.has(m):
            raise SystemExit('model missing in modeldb: ' + m)
    facs = {'merc', 'slave'} | {x.strip() for x in sp['own'].split(',')}
    for m in models + [skel_model]:
        need_models.setdefault(m, set()).update(facs)

    mount_name = None
    mt = field(base, 'mount')
    if mt:
        pools = []
        for p in sp['parts']:
            pm = field(U[p], 'mount')
            if pm and pm not in pools:
                pools.append(pm)
        base_mount_model = field(mount_block(mt), 'model').strip()
        sk = db.info(base_mount_model)['skeleton']
        pool_models, dropped = [], []
        for pm in pools:
            mm = field(mount_block(pm), 'model').strip()
            if db.info(mm)['skeleton'] == sk:
                if mm.lower() not in [x.lower() for x in pool_models]:
                    pool_models.append(mm)
            else:
                dropped.append((pm, mm, db.info(mm)['skeleton']))
        pool_models.sort(key=lambda m: 0 if m.lower() == base_mount_model.lower() else 1)
        masses = [float(field(mount_block(pm), 'mass')) for pm in pools if field(mount_block(pm), 'model').strip().lower() in [x.lower() for x in pool_models]]
        mount_name = 'mixed ' + sp['dic'].lower().replace('_', ' ')
        mb = mount_block(mt).rstrip()
        out = []
        for l in mb.split('\n'):
            l = l.rstrip('\r')
            if re.match(r'type\s', l):
                out.append('type\t\t\t\t' + mount_name + '\t\t;;;;; mixed mount pool')
            elif re.match(r'model\s', l):
                out += ['models', '{', '    skeleton    ' + base_mount_model, '    ' + ' '.join(pool_models), '}']
            elif re.match(r'mass\s', l):
                out.append('mass\t\t\t\t' + fmt(sum(masses) / len(masses)))
            else:
                out.append(l)
        new_mounts.append(CRLF.join(out) + CRLF + CRLF)
        for m in pool_models + [base_mount_model]:
            need_models.setdefault(m, set()).update(facs)
        report.append('   mount pool %s: %s (dropped, different skeleton: %s)' % (mount_name, pool_models, dropped))

    # build EDU block
    out = []
    for l in base.rstrip().split('\r\n'):
        k = l.split()[0] if l.strip() else ''
        if k == 'type':
            out.append('type             ' + sp['name'])
        elif k == 'dictionary':
            out.append('dictionary       ' + sp['dic'])
        elif k == 'soldier':
            out += blk
        elif k in ('officer', 'armour_ug_levels', 'armour_ug_models', 'era'):
            continue
        elif k == 'ownership':
            out.append('ownership        ' + sp['own'])
        elif k == 'mount' and mount_name:
            out.append('mount            ' + mount_name)
        elif k == 'attributes':
            if 'mercenary_unit' not in l:
                l = l.rstrip() + ', mercenary_unit'
            out.append(l)
        else:
            out.append(l)
    new_edu.append(CRLF.join(out) + CRLF + CRLF + CRLF)

    # text
    names = ', '.join(sorted({(display_names('SS6.3').get(field(U[p], 'dictionary'), p)) for p in sp['parts']}))
    names = names.encode('ascii', 'replace').decode().replace('?', 'e')
    new_text += ['{%s}%s' % (sp['dic'], sp['disp']),
                 '{%s_descr}A mixed company of mercenaries drawn from several kindred companies: %s. Each warrior is armed and dressed in the style of one of them, so the ranks never look alike.' % (sp['dic'], names),
                 '{%s_descr_short}Mixed company of mercenaries: %s.' % (sp['dic'], names)]
    cost = int(field(base, 'stat_cost').split(',')[1])
    merc_lines.append((sp['name'], cost, sp['religion']))
    report.append('%s %-34s count=%d mass=%s base=%s models=%s skel=%s' % (sp['key'], sp['disp'], count, fmt(mass), sp['base'], models, skel_model))

print('\n'.join(report))
print('models needing faction entries:', len(need_models))

# ---- modeldb faction ensure ----
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_]+) ?$')


def bare(l):
    return re.match(r'^\d+\s*$', l) is not None


def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]):
        j += 1
    return j


def ensure(block, facs):
    """block: list of lines (no EOL). returns (new_block, n_added)."""
    added = 0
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
    for c in sorted(groups, reverse=True):
        g = groups[c]
        have = {n for _, n in g}
        missing = sorted(facs - have)
        if not missing:
            continue
        k0 = g[0][0]
        e0 = span_end(block, k0)
        clone = block[k0:e0]
        last_end = span_end(block, g[-1][0])
        ins = []
        for f in missing:
            ins += ['%d %s ' % (len(f), f)] + clone[1:]
        block = block[:last_end] + ins + block[last_end:]
        block[c] = '%d ' % (int(block[c].strip()) + len(missing))
        added += len(missing)
    return block, added

t = list(db.t)
targets = sorted(((db.rng[m.lower()], m) for m in need_models), reverse=True)
tot = 0
for (i, j), m in targets:
    blk, n = ensure(t[i:j], need_models[m])
    if n:
        t[i:j] = blk
        tot += n
        report.append('  modeldb %s: +%d faction entries' % (m, n))
print('modeldb faction entries to add:', tot)

if not APPLY:
    print('[DRY RUN] nothing written')
    sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k):
        shutil.copy(p, SNAP + '\\' + k)

# EDU
txt = edu_text.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(new_edu)
open(FILES['edu'], 'wb').write(txt.encode('cp1252'))
# mounts
if new_mounts:
    mt_ = mount_text.rstrip('\r\n') + CRLF + CRLF + ''.join(new_mounts)
    open(FILES['mount'], 'wb').write(mt_.encode('cp1252'))
# text
raw = open(FILES['text'], 'rb').read().decode('utf-16')
raw = raw.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + raw.encode('utf-16-le'))
if os.path.exists(FILES['tbin']):
    os.remove(FILES['tbin'])
# modeldb
open(FILES['mdb'], 'wb').write('\r\n'.join(t).encode('latin-1'))
# mercenaries
mt = open(FILES['merc'], 'rb').read().decode('cp1252')
def add_units(m):
    head = m.group(0)
    lines = ''.join('\tunit %s\t\t\texp 1 cost %d replenish 0.03 - 0.09 max 2 initial 1 religions { %s }\r\n' % (n, c, r) for n, c, r in merc_lines)
    return head + lines
mt2 = re.sub(r'(?m)^pool\s+.+?\r?\n\s*regions\s+.+?\r?\n', add_units, mt)
open(FILES['merc'], 'wb').write(mt2.encode('cp1252'))
print('merc pools updated:', len(re.findall(r'(?m)^pool\s', mt)))

# UI cards
added = []
for sp in specs:
    dic = sp['dic']
    base_dic = field(U[sp['base']], 'dictionary')
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = DATA + r'\ui\\' + sub
        src = None
        for d in os.listdir(root):
            c = os.path.join(root, d, pat % base_dic)
            if os.path.exists(c):
                src = c
                break
        if not src:
            print('NO CARD for', base_dic, sub)
            continue
        for d in os.listdir(root):
            dd = os.path.join(root, d)
            if os.path.isdir(dd):
                tgt = os.path.join(dd, pat % dic)
                if not os.path.exists(tgt):
                    shutil.copy(src, tgt)
                    added.append(tgt)
open(UI_ADDED, 'w').write('\n'.join(added))
print('ui files added:', len(added))
print('APPLIED')
