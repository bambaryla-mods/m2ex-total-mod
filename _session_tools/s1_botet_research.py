import sys, re, os, collections
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
from mdb import MDB
bo = MDB('BOTETv3')
ss = MDB('SS6.3')
dt, du = load_units('BOTETv3')
D = {n: b for n, s, e, b in du}
def csv(v): return [x.strip() for x in v.split(';')[0].split(',')]
sk_idx = open(BASE + r'\SS6.3\data\animations\skeletons.idx', 'rb').read().decode('latin-1').lower()
bo_idx = open(BASE + r'\BOTETv3\data\animations\skeletons.idx', 'rb').read().decode('latin-1').lower()
for u in ('thunderers', 'black orcs'):
    b = D[u]
    print('=====', u)
    print(b)
    ms = []
    sd = field(b, 'soldier')
    ms.append(sd.split(',')[0].strip())
    ms += [l.split()[1] for l in b.split('\r\n') if l.startswith('officer')]
    ms += [x.strip() for x in (field(b, 'armour_ug_models') or '').split(',') if x.strip()]
    for m in dict.fromkeys(x.lower() for x in ms):
        if not bo.has(m):
            print('  model %s: NOT IN BOTET modeldb' % m); continue
        info = bo.info(m)
        blk = bo.block(m)
        tail = [l for l in blk[-14:] if l.strip()]
        print('  model %-22s skel=%s inSS63modeldb=%s' % (m, info['skeleton'], ss.has(m)))
        print('      tail:', ' | '.join(t.strip() for t in tail[-8:]))
        for s_ in (info['skeleton'] or ()):
            if s_:
                print('      skeleton %-34s in SS6.3 idx=%s  BOTET idx=%s' % (s_, s_.lower() in sk_idx, s_.lower() in bo_idx))
