"""Dol Amroth battle general models for aragon: import D&C officer models and point the aragon character blocks at them.
usage: python da_general.py [--apply] [--restore]   (backup: snap_da_general)"""
import sys, re, os, shutil, hashlib, glob
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, OLD)
from edu import BASE
from mdb import MDB
DC = BASE + r'\Divide_and_Conquer\data'; SS = BASE + r'\SS6.3\data'
FILES = {'mdb': SS + r'\unit_models\battle_models.modeldb', 'chr': SS + r'\descr_character.txt'}
SNAP = F2 + r'\snap_da_general'; ADDED = SNAP + r'\added.txt'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    sys.exit()
MODELS = {'named': 'gondor_dol_amroth_officer_swan_knight', 'general': 'gondor_dol_amroth_officer_squire'}
NEED = ['merc', 'slave', 'aragon']
dc, ss = MDB('Divide_and_Conquer'), MDB('SS6.3')
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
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
def refactor(block, need):
    groups = groups_of(block)
    for c in sorted(groups, reverse=True):
        g = groups[c]; entries = {n: block[k + 1:span_end(block, k)] for k, n in g}; first = entries[g[0][1]]; new = []
        for f in need:
            body = entries.get(f) or (entries.get('denmark') if f == 'aragon' else None) or entries.get('merc') or first
            new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]; block[c] = '%d ' % len(need)
    return block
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
def paths(block):
    for l in block:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm: yield mm.group(2)[:int(mm.group(1))]

blocks, copy_jobs, amap = [], [], {}
for role, m in MODELS.items():
    assert dc.has(m) and not ss.has(m), m
    b = refactor(normalize(list(dc.block(m))), NEED)
    for p in paths(b):
        if p in amap: continue
        src = DC + '\\' + p.replace('/', '\\'); dst = SS + '\\' + p.replace('/', '\\')
        if not os.path.exists(src):
            amap[p] = p
            if not (os.path.exists(dst) or ('data/' + p.lower()) in packs): print('WARNING asset missing everywhere:', p)
            continue
        if os.path.exists(dst):
            if md5(src) == md5(dst): amap[p] = p; continue
            d, f = os.path.split(p); amap[p] = d + '/dc_' + f; copy_jobs.append((src, SS + '\\' + amap[p].replace('/', '\\')))
        else:
            amap[p] = p; copy_jobs.append((src, dst))
    out = []
    for l in b:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))(.*)$', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]; np_ = amap.get(p, p)
            l = '%d %s%s' % (len(np_), np_, mm.group(2)[int(mm.group(1)):] + mm.group(3))
        out.append(l)
    blocks.append(out)
for p, np_ in list(amap.items()):
    if p.endswith('.spr'):
        stem = DC + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            copy_jobs.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + os.path.basename(comp)[len(os.path.basename(stem)):]))
copy_jobs = [(s, d) for s, d in dict.fromkeys(copy_jobs) if not (os.path.exists(d) and md5(s) == md5(d))]
print('models:', [x[0].strip() for x in blocks], '| asset files to copy:', len(copy_jobs))

chr_txt = open(FILES['chr'], 'rb').read().decode('cp1252')
def swap(txt, old_model, new_model):
    pat = re.compile(r'(?ms)(^faction\s+aragon\s*\r?\n(?:(?!^faction\s).*?\r?\n)*?battle_model\s+)' + re.escape(old_model) + r'(\s*\r?$)')
    new, k = pat.subn(lambda q: q.group(1) + new_model + q.group(2), txt, count=1)
    assert k == 1, 'aragon block with %s not found' % old_model
    return new
chr_txt = swap(chr_txt, 'Northern_General', MODELS['named'])
chr_txt = swap(chr_txt, 'Northern_Captain', MODELS['general'])
if '--apply' not in sys.argv:
    print('[DRY RUN] descr_character: aragon named character -> %s, general -> %s' % (MODELS['named'], MODELS['general'])); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
t = list(ss.t)
for b in blocks: t += b
txt = '\r\n'.join(t)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt, re.S)
txt = mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))
open(FILES['chr'], 'wb').write(chr_txt.encode('cp1252'))
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED')
