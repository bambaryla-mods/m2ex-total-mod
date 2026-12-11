import sys, re
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
from mdb import MDB, lp_tokens
from animdb import SkelIdx, B
UNITS = ['orc boyz', 'orc stabba boyz', 'orc arrer boyz', 'savage orc boyz', 'orc big uns', 'savage orc big uns', 'black orcs', 'black orcs destroyers',
         'orc boar boyz', 'orc boar big uns', 'savage orc boar big uns', 'trolls', 'stone trolls', 'orc boss bg', 'savage orc arrer boyz']
bt, bu = load_units('BOTETv3')
D = {n.lower(): b for n, s, e, b in bu}
bm = MDB('BOTETv3'); sm = MDB('SS6.3')
sk_ss = {r['name'].rstrip(b'\x00').decode('latin-1').lower() for r in SkelIdx(B + r'\SS6.3\data\animations\skeletons.idx').recs}
mt = open(B + r'\BOTETv3\data\descr_mount.txt', 'rb').read().decode('cp1252')
def mounts(name):
    m = re.search(r'(?ms)^type\s+' + re.escape(name) + r'\s*(;[^\r\n]*)?\r?\n(.*?)(?=^type\s|\Z)', mt)
    if not m: return []
    mm = re.search(r'(?m)^model\s+(\S+)', m.group(2))
    return [mm.group(1)] if mm else []
need_sk = {}; allm = {}
for u in UNITS:
    b = D[u]
    sol = field(b, 'soldier').split(',')
    n = sol[1].strip()
    ug = [x.strip() for x in (field(b, 'armour_ug_models') or '').split(',') if x.strip()]
    offs = re.findall(r'(?m)^officer\s+(\S+)', b)
    mnt = field(b, 'mount')
    ms = [sol[0].strip()] + ug + offs + (mounts(mnt.strip()) if mnt else [])
    pri = (field(b, 'stat_pri') or '').split(',')
    print('%-24s n=%-3s class=%-8s model=%-22s ug=%d offs=%s mount=%s proj=%s' % (u, n, field(b, 'class'), sol[0].strip(), len(ug), offs, mnt, pri[2].strip() if len(pri) > 2 else ''))
    for m in ms:
        allm[m.lower()] = m
import json
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
rng = json.load(open(OLD + r'\botet_rng.json'))
rawb = open(B + r'\BOTETv3\data\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
def bblock(name):
    k = name.lower().split('\t')[0].split(';')[0].strip()
    if k not in rng: return None
    i, j = rng[k]; return rawb[i:j]
print('\nunique models:', len(allm))
need_sk = {}
for lm, m in sorted(allm.items()):
    m = m.split('\t')[0].split(';')[0].strip()
    b = bblock(m)
    if b is None: print('  NOT IN BOTET modeldb:', m); continue
    sk = []
    for i, l in enumerate(b):
        if re.match(r'^\d+ none\s*$', l, re.I) and i + 1 < len(b):
            sk = [x for x in lp_tokens(b[i + 1]) if x]; break
    for s in sk[:1]: need_sk.setdefault(s, []).append(m)
    tex = [l for l in b if '.texture' in l]
    print('  %-28s in SS6.3 modeldb=%-5s skeleton=%-40s textures=%d' % (m, sm.has(m), sk, len(tex)))
print('\nskeletons needed:')
for s, ms in sorted(need_sk.items()):
    print('  %-8s %-46s used by %s' % ('present' if s.lower() in sk_ss else 'MISSING', s, ms[:3]))