"""Ork Mutates general/captain, take 2: BOTET's Warhammer-size orc models instead of Mordor's small ones.
 1. models_strat: ork_general / ork_heir / ork_capitan .cas + textures copied; strat types added to descr_model_strat.txt
    (skeleton strat_named_with_army_orc_0.6_jog was added to descr_skeleton + pack by strat_orc_anim.py)
 2. battle_models.modeldb: orc_mini_boss imported (textures merc/slave/kwarezm, BOTET `turks` -> kwarezm); boss_black_orcs already present
 3. descr_character.txt: kwarezm named character -> ork_general/ork_heir/ork_heir + boss_black_orcs; general -> ork_capitan + orc_mini_boss
usage: python mu_chars2.py [--apply] [--restore]   (backup: snap_mu_chars2; copied files in snap_mu_chars2\\added.txt)"""
import os, re, shutil, sys, json, hashlib, glob
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, OLD)
from mdb import MDB, lp_tokens
from animdb import SkelIdx
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
BASE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS = BASE + r'\SS6.3\data'; BO = BASE + r'\BOTETv3\data'
FILES = {'chr': SS + r'\descr_character.txt', 'strat': SS + r'\descr_model_strat.txt', 'mdb': SS + r'\unit_models\battle_models.modeldb'}
SNAP = F + r'\snap_mu_chars2'; ADDED = SNAP + r'\added.txt'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
        print('removed added files')
    sys.exit(0)
MODEL_FACS = ['merc', 'slave', 'kwarezm']
STRAT = ['ork_general', 'ork_heir', 'ork_capitan']
NEW_BATTLE = ['orc_mini_boss']

# ---- strat models
st = open(FILES['strat'], 'rb').read().decode('latin-1')
bst = open(BO + r'\descr_model_strat.txt', 'rb').read().decode('latin-1')
copy_jobs = []
for n in STRAT:
    assert not re.search(r'(?m)^type\s+' + n + r'\s*$', st), n + ' already in SS6.3 descr_model_strat'
    m = re.search(r'(?ms)^type\s+' + n + r'\s*\r?\n(.*?)(?=^type\s|\Z)', bst); assert m, n
    body = m.group(1)
    sk = re.search(r'(?m)^skeleton\s+(\S+)', body).group(1); sc = re.search(r'(?m)^scale\s+(\S+)', body).group(1)
    cas = re.search(r'(?m)^model_flexi_m\s+(\S+?),', body).group(1)
    tex = re.search(r'(?m)^texture\s+turks,\s*(\S+)', body).group(1)
    for rel in (cas, tex, tex + '.dds'):
        s_ = BO + '\\' + rel.replace('/', '\\'); d_ = SS + '\\' + rel.replace('/', '\\')
        if os.path.exists(s_) and not os.path.exists(d_): copy_jobs.append((s_, d_))
        elif not os.path.exists(s_) and rel.endswith('.cas'): raise SystemExit('missing ' + s_)
    st = st.rstrip('\r\n') + '\r\n\r\n' + '\r\n'.join([
        'type\t\t\t\t' + n, 'skeleton\t\t\t' + sk, 'scale\t\t\t\t' + sc, 'indiv_range\t\t\t40',
        'texture\t\t\t\tkwarezm, ' + tex, 'texture\t\t\t\tslave, ' + tex, 'model_flexi_m\t\t\t' + cas + ', max']) + '\r\n'
    print('strat type', n, '| skeleton', sk, '| scale', sc, '|', cas, '|', tex)

# ---- descr_character
chr_ = open(FILES['chr'], 'rb').read().decode('latin-1')
def patch_block(txt, ctype, new_strat, new_battle):
    ts = re.search(r'(?m)^type\s+' + re.escape(ctype) + r'\s*(;[^\r\n]*)?\r?$', txt); assert ts, ctype
    nx = re.search(r'(?m)^type\s', txt[ts.end():]); end = ts.end() + nx.start() if nx else len(txt)
    sec = txt[ts.start():end]
    fb = re.search(r'(?ms)^(faction\s+kwarezm\s*\r?\n)(.*?)(?=^faction\s|\Z)', sec); assert fb, 'kwarezm block in ' + ctype
    out, done = [], False
    for l in fb.group(2).split('\r\n'):
        if re.match(r'\s*strat_model\s', l):
            if not done: out += ['\t\tstrat_model\t\t' + s for s in new_strat]; done = True
            continue
        if re.match(r'\s*battle_model\s', l): out.append('battle_model\t' + new_battle); continue
        out.append(l)
    return txt[:ts.start()] + sec[:fb.start(2)] + '\r\n'.join(out) + sec[fb.end(2):] + txt[end:]
chr2 = patch_block(chr_, 'named character', ['ork_general', 'ork_heir', 'ork_heir'], 'boss_black_orcs')
chr2 = patch_block(chr2, 'general', ['ork_capitan'], 'orc_mini_boss')

# ---- modeldb
ss = MDB('SS6.3'); t = list(ss.t)
rawb = open(BO + r'\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
rng = json.load(open(OLD + r'\botet_rng.json'))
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
            if toks and ' '.join('%d %s' % (len(t_), t_) for t_ in toks) == l.strip():
                l = ' '.join('%d %s' % (len(skel_names.get(t_.lower(), t_)), skel_names.get(t_.lower(), t_)) for t_ in toks) + ' '
        out.append(l)
    return out
blocks, asset_map = [], {}
for m in NEW_BATTLE:
    assert not ss.has(m), m + ' already in SS6.3 modeldb'
    i, j = rng[m.lower()]; raw = rawb[i:j]
    if empty_group(raw): raise SystemExit('EMPTY GROUP in BOTET block ' + m)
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
    print('model', m, '| lines', len(out), '| header', out[0].strip(), '| skeleton line', out[1].strip()[:90])
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = BO + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            copy_jobs.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + os.path.basename(comp)[len(os.path.basename(stem)):]))
copy_jobs = [(s_, d_) for s_, d_ in dict.fromkeys(copy_jobs) if not (os.path.exists(d_) and md5(s_) == md5(d_))]
print('files to copy:', len(copy_jobs))
print('boss_black_orcs groups:', ss.info('boss_black_orcs')['factions'])
if not APPLY: print('[DRY RUN]'); sys.exit()

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
for b in blocks: t += b
txt = '\r\n'.join(t)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt, re.S)
txt = mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))
open(FILES['strat'], 'wb').write(st.encode('latin-1'))
open(FILES['chr'], 'wb').write(chr2.encode('latin-1'))
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: models %d, files %d, strat types %d' % (len(blocks), len(copy_jobs), len(STRAT)))
