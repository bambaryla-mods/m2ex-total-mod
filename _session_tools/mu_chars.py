"""Ork Mutates general/captain: use Mordor's orc general and captain (battle + strat map) for kwarezm.
 1. descr_character.txt: kwarezm 'named character' -> strat mordor_general x3, battle mordor_general; 'general' -> strat mordor_captain, battle mordor_captain
 2. descr_model_strat.txt: `texture kwarezm, ...` lines added to the strat types mordor_general and mordor_captain
 3. battle_models.modeldb: kwarezm group added to mordor_general (mordor_captain already has one); refuses models with empty groups
usage: python mu_chars.py [--apply] [--restore]   (backup: snap_mu_chars)"""
import os, re, shutil, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from mdb import MDB
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
S = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'chr': S + r'\descr_character.txt', 'strat': S + r'\descr_model_strat.txt', 'mdb': S + r'\unit_models\battle_models.modeldb'}
SNAP = F + r'\snap_mu_chars'
if '--restore' in sys.argv:
    for k, p in FILES.items(): shutil.copy(SNAP + '\\' + k, p)
    print('restored'); sys.exit()
# 1. descr_character
chr_ = open(FILES['chr'], 'rb').read().decode('latin-1')
def patch_block(txt, ctype, new_strat, new_battle):
    # find the `type <ctype>` section, then its `faction kwarezm` block
    ts = re.search(r'(?m)^type\s+' + re.escape(ctype) + r'\s*(;[^\r\n]*)?\r?$', txt); assert ts, ctype
    nx = re.search(r'(?m)^type\s', txt[ts.end():]); end = ts.end() + nx.start() if nx else len(txt)
    sec = txt[ts.start():end]
    fb = re.search(r'(?ms)^(faction\s+kwarezm\s*\r?\n)(.*?)(?=^faction\s|\Z)', sec); assert fb, 'kwarezm block in ' + ctype
    body = fb.group(2)
    lines = body.split('\r\n')
    out, done = [], False
    for l in lines:
        if re.match(r'\s*strat_model\s', l):
            if not done:
                out += ['\t\tstrat_model\t\t' + s for s in new_strat]; done = True
            continue
        if re.match(r'\s*battle_model\s', l): out.append('battle_model\t' + new_battle); continue
        out.append(l)
    new_body = '\r\n'.join(out)
    sec2 = sec[:fb.start(2)] + new_body + sec[fb.end(2):]
    return txt[:ts.start()] + sec2 + txt[end:], body, new_body
chr2, old1, new1 = patch_block(chr_, 'named character', ['mordor_general', 'mordor_general', 'mordor_general'], 'mordor_general')
chr2, old2, new2 = patch_block(chr2, 'general', ['mordor_captain'], 'mordor_captain')
print('--- named character kwarezm:\n', re.sub(r'\t', ' ', new1).strip()[:300]); print('--- general kwarezm:\n', re.sub(r'\t', ' ', new2).strip()[:300])
# 2. descr_model_strat
st = open(FILES['strat'], 'rb').read().decode('latin-1')
for name in ('mordor_general', 'mordor_captain'):
    m = re.search(r'(?ms)^(type\s+' + name + r'\s*\r?\n.*?^texture\s+england,\s*)(\S+)([^\r\n]*\r?\n)', st); assert m, name
    assert 'texture\t\t\t\tkwarezm,' not in st[m.start():m.end() + 400]
    line = 'texture\t\t\t\tkwarezm, %s\r\n' % m.group(2)
    st = st[:m.end()] + line + st[m.end():]
    print('strat', name, '+', line.strip())
# 3. modeldb
db = MDB('SS6.3'); t = list(db.t)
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
FACN = {'turks', 'moors', 'slave', 'merc', 'aztecs', 'kwarezm', 'aragon', 'sicily', 'england', 'papal_states', 'hre', 'france', 'portugal', 'poland', 'byzantium', 'scotland', 'teutonic_order'}
def empty_group(b):
    for k, l in enumerate(b[:-1]):
        m = HDR_RE.match(l)
        if m and m.group(2) in FACN and int(m.group(1)) == len(m.group(2)) and re.match(r'^0(\s+0)?\s*$', b[k + 1].strip()): return True
    return False
def ensure(block, facs):
    groups = groups_of(block); a = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]; have = {n for _, n in g}; miss = [f for f in facs if f not in have]
        if not miss: continue
        k0 = g[0][0]; clone = block[k0:span_end(block, k0)]; ins = []
        for f in miss: ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0]); block = block[:le] + ins + block[le:]; block[c] = '%d ' % (int(block[c].strip()) + len(miss)); a += len(miss)
    return block, a
for m in ('mordor_general', 'mordor_captain'):
    i, j = db.rng[m]; j = j if j is not None else len(t)
    if empty_group(t[i:j]): raise SystemExit('EMPTY GROUP in ' + m)
    blk, a = ensure(t[i:j], ['kwarezm'])
    print('model', m, 'groups', db.info(m)['factions'], '+%d' % a)
    if a: t[i:j] = blk
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['chr'], 'wb').write(chr2.encode('latin-1'))
open(FILES['strat'], 'wb').write(st.encode('latin-1'))
open(FILES['mdb'], 'wb').write('\r\n'.join(t).encode('latin-1'))
print('APPLIED')
