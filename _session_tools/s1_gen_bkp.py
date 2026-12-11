"""Backport SS6bkp knight models and create mixed European knight mercenary units in SS6.3.
usage: python gen_bkp.py [--apply] [--restore]
"""
import sys, re, os, shutil, importlib
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
import bkpspecs
importlib.reload(bkpspecs)
SPECS, MOUNT_POOLS = bkpspecs.SPECS_BKP, bkpspecs.MOUNT_POOLS

DATA = BASE + r'\SS6.3\data'
BKP = BASE + r'\SS6bkp\data'
CAMP = DATA + r'\world\maps\campaign\imperial_campaign'
FILES = {
    'edu': DATA + r'\export_descr_unit.txt',
    'mount': DATA + r'\descr_mount.txt',
    'text': DATA + r'\text\export_units.txt',
    'tbin': DATA + r'\text\export_units.txt.strings.bin',
    'mdb': DATA + r'\unit_models\battle_models.modeldb',
    'merc': CAMP + r'\descr_mercenaries.txt',
}
SNAP = F + r'\snap_s2'
ADDED = SNAP + r'\added_files.txt'
APPLY = '--apply' in sys.argv

if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s):
            shutil.copy(s, p)
            print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED).read().split('\n'):
            if l and os.path.exists(l):
                os.remove(l)
        print('removed added files')
    sys.exit(0)

CRLF = '\r\n'
bk = MDB('SS6bkp')
ss = MDB('SS6.3')
_, bunits = load_units('SS6bkp')
BU = {n: b for n, s, e, b in bunits}
edu_text, _u = load_units('SS6.3')
SU = {n for n, s, e, b in _u}
mount_text = open(FILES['mount'], 'rb').read().decode('cp1252')
bmount_text = open(BKP + r'\descr_mount.txt', 'rb').read().decode('cp1252')


def blk_of(txt, name):
    for blk in re.split(r'(?m)^(?=type\s)', txt):
        m = re.match(r'type\s+(.+?)\s*(;.*)?\r?\n', blk)
        if m and m.group(1).strip().lower() == name.lower():
            return blk
    raise KeyError(name)


def fmt(x):
    return ('%.2f' % x).rstrip('0').rstrip('.')


def sp(b):
    p = [x.strip() for x in field(b, 'soldier').split(',')]
    return p[0], int(p[1]), float(p[3]), p[4:]

NEED = ['merc', 'slave', 'poland']
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_]+) ?$')


def bare(l):
    return re.match(r'^\d+\s*$', l) is not None


def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]):
        j += 1
    return j


def refactor(block, need):
    """keep exactly the `need` factions in every faction group of a model block"""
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
        entries = {}
        for idx, (k, n) in enumerate(g):
            end = span_end(block, k)
            entries[n] = block[k + 1:end]
        first = entries[g[0][1]]
        new = []
        for f in need:
            body = entries.get(f) or entries.get('merc') or first
            new += ['%d %s ' % (len(f), f)] + body
        start, end = g[0][0], span_end(block, g[-1][0])
        block = block[:start] + new + block[end:]
        block[c] = '%d ' % len(need)
    return block


def normalize(block):
    """bkp glues group-tail tokens (e.g. '0 1') onto the last path line; put them on their own lines."""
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
            out.append(l.rstrip() + ' ' if not bare(l) else l.rstrip() + ' ')
    return out


def rename(block, new):
    block[0] = '%d %s ' % (len(new), new)
    return block

# ---- which models ----
rider_models = []
for s in SPECS:
    for p in s['parts']:
        m = sp(BU[p])[0]
        if m.lower() not in [x.lower() for x in rider_models]:
            rider_models.append(m)
mount_models = sorted({m for v in MOUNT_POOLS.values() for m in v})
blocks = []
assets = set()
report = []
for m in rider_models:
    if ss.has(m):
        raise SystemExit('name collision: ' + m)
    b = refactor(normalize(list(bk.block(m))), NEED)
    blocks.append(b)
for m in mount_models:
    nm = 'bkp_' + m.lower()
    if ss.has(nm):
        raise SystemExit('name collision: ' + nm)
    b = rename(refactor(normalize(list(bk.block(m))), NEED), nm)
    blocks.append(b)
for b in blocks:
    for l in b:
        mm = re.match(r'^\d+ (\S+\.(?:mesh|texture|spr|dds|tga))\b', l.strip(), re.I)
        if mm:
            assets.add(mm.group(1))
missing_src, to_copy = [], []
for a in sorted(assets):
    src = BKP + '\\' + a.replace('/', '\\')
    dst = DATA + '\\' + a.replace('/', '\\')
    if os.path.exists(dst):
        continue
    if os.path.exists(src):
        to_copy.append((src, dst))
    else:
        missing_src.append(a)
print('models to add: %d riders + %d mounts; assets referenced %d, to copy %d, missing in bkp %d' % (len(rider_models), len(mount_models), len(assets), len(to_copy), len(missing_src)))
for a in missing_src[:30]:
    print('   MISSING', a)

# ---- units ----
new_edu, new_mounts, new_text, merc_lines = [], [], [], []
dn = display_names('SS6bkp')
for s in SPECS:
    if s['name'] in SU:
        print('SKIP exists', s['name'])
        continue
    base = BU[s['base']]
    parts = [sp(BU[p]) for p in s['parts']]
    models = []
    for p in s['parts']:
        m = sp(BU[p])[0]
        if m.lower() not in [x.lower() for x in models]:
            models.append(m)
    bm = sp(base)[0]
    models.sort(key=lambda m: 0 if m.lower() == bm.lower() else 1)
    skel = sp(BU[s['skel']])[0]
    count = int(round(sum(p[1] for p in parts) / len(parts)))
    mass = sum(p[2] for p in parts) / len(parts)
    extra = sp(base)[3]
    soldiers = ['soldiers         %d, 0, %s' % (count, fmt(mass)) + (', ' + ', '.join(extra) if extra else ''),
                '{', '    skeleton  ' + skel, '    default', '    {'] + ['        ' + m for m in models] + ['    }', '}']
    cav = field(base, 'category').split()[0] == 'cavalry'
    mount_name = None
    if cav:
        pool = ['bkp_' + m.lower() for m in MOUNT_POOLS[s['key']]]
        mount_name = 'mixed ' + s['dic'].lower().replace('_', ' ')
        mb = blk_of(bmount_text, 'barded horse').rstrip()
        out = []
        for l in mb.split('\n'):
            l = l.rstrip('\r')
            if re.match(r'type\s', l):
                out.append('type\t\t\t\t' + mount_name + '\t\t;;;;; mixed mount pool')
            elif re.match(r'model\s', l):
                out += ['models', '{', '    skeleton    ' + pool[0], '    ' + ' '.join(pool), '}']
            else:
                out.append(l)
        new_mounts.append(CRLF.join(out) + CRLF + CRLF)
    out = []
    for l in base.rstrip().split('\r\n'):
        k = l.split()[0] if l.strip() else ''
        if k == 'type':
            out.append('type             ' + s['name'])
        elif k == 'dictionary':
            out.append('dictionary       ' + s['dic'])
        elif k == 'category':
            out.append('category         ' + ('cavalry' if cav else 'infantry'))
        elif k == 'banner':
            continue
        elif k == 'voice_type':
            out += [l, 'banner faction   ' + ('main_cavalry' if cav else 'main_infantry'), 'banner holy      crusade']
        elif k == 'soldier':
            out += soldiers
        elif k in ('officer', 'armour_ug_levels', 'armour_ug_models', 'era', 'accent'):
            continue
        elif k == 'ownership':
            out.append('ownership        ' + s['own'])
        elif k == 'mount' and mount_name:
            out.append('mount            ' + mount_name)
        elif k == 'attributes':
            if 'mercenary_unit' not in l:
                l = l.rstrip() + ', mercenary_unit'
            out.append(l)
        else:
            out.append(l.rstrip())
    out = [x for x in out if x.strip()]
    new_edu.append(CRLF.join(out) + CRLF + CRLF + CRLF)
    names = sorted({dn.get(field(BU[p], 'dictionary').split()[0], p) for p in s['parts']})
    new_text += ['{%s}%s' % (s['dic'], s['disp']),
                 '{%s_descr}%s Each knight keeps the arms and heraldry of his own land, so the ranks never look alike.' % (s['dic'], s['desc']),
                 '{%s_descr_short}%s' % (s['dic'], s['desc'])]
    merc_lines.append((s['name'], int(field(base, 'stat_cost').split(',')[1]), s['religion']))
    report.append('%s %-38s count=%d mass=%s models=%d skel=%s mount=%s' % (s['key'], s['disp'], count, fmt(mass), len(models), skel, mount_name))
print('\n'.join(report))
if not APPLY:
    print('[DRY RUN]')
    sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k):
        shutil.copy(p, SNAP + '\\' + k)
added = []
for src, dst in to_copy:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy(src, dst)
    added.append(dst)
# modeldb
raw = ss.raw
t = [l.rstrip('\r') for l in raw.split('\n')]
for b in blocks:
    t += b
txt = '\r\n'.join(t)
nm = len(blocks)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt)
txt = mm.group(1) + str(int(mm.group(2)) + nm) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))
# EDU
open(FILES['edu'], 'wb').write((edu_text.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(new_edu)).encode('cp1252'))
open(FILES['mount'], 'wb').write((mount_text.rstrip('\r\n') + CRLF + CRLF + ''.join(new_mounts)).encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16')
rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']):
    os.remove(FILES['tbin'])
mt = open(FILES['merc'], 'rb').read().decode('cp1252')
def add_units(m):
    return m.group(0) + ''.join('\tunit %s\t\t\texp 1 cost %d replenish 0.03 - 0.09 max 2 initial 1 religions { %s }\r\n' % (n, c, r) for n, c, r in merc_lines)
open(FILES['merc'], 'wb').write(re.sub(r'(?m)^pool\s+.+?\r?\n\s*regions\s+.+?\r?\n', add_units, mt).encode('cp1252'))
# UI cards from SS6bkp
for s in SPECS:
    base_dic = field(BU[s['base']], 'dictionary').split()[0]
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = BKP + r'\ui\\' + sub
        src = None
        for d in os.listdir(root):
            c = os.path.join(root, d, pat % base_dic)
            if os.path.exists(c):
                src = c
                break
        if not src:
            print('NO CARD', base_dic, sub)
            continue
        troot = DATA + r'\ui\\' + sub
        for d in os.listdir(troot):
            dd = os.path.join(troot, d)
            if os.path.isdir(dd):
                tgt = os.path.join(dd, pat % s['dic'])
                if not os.path.exists(tgt):
                    shutil.copy(src, tgt)
                    added.append(tgt)
open(ADDED, 'w').write('\n'.join(added))
print('added files:', len(added))
print('APPLIED')
