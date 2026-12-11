import sys, re, os
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
from mdb import MDB, lp_tokens
from animdb import SkelIdx, B
UNITS = ['Amrothian Guardsmen', 'Amrothian Archers', 'Sea-ward Footmen', 'Amrothian Pikemen', 'Sea-ward Spearmen', 'Tirith Aear Wardens', 'Haven Guard', 'Talon Knights',
         'Amrothian Squires', 'Sea-ward Lancers', 'Tirith Aear Knights', 'Knights of the Silver Swan', 'Royal Swan-Guard', 'White Knights', 'Coastal Wardens', 'Nimrodel Mariners',
         'Gondor Militia', 'Gondor Cavalry Militia']
dt, du = load_units('Divide_and_Conquer')
D = {n.lower(): b for n, s, e, b in du}
dm = MDB('Divide_and_Conquer'); sm = MDB('SS6.3')
sk_ss = {r['name'].rstrip(b'\x00').decode('latin-1').lower() for r in SkelIdx(B + r'\SS6.3\data\animations\skeletons.idx').recs}
sk_dc = {r['name'].rstrip(b'\x00').decode('latin-1').lower() for r in SkelIdx(B + r'\Divide_and_Conquer\data\animations\skeletons.idx').recs}
allm, miss_sk = {}, {}
for u in UNITS:
    b = D[u.lower()]
    sol = field(b, 'soldier').split(',')[0].strip()
    ug = [x.strip() for x in (field(b, 'armour_ug_models') or '').split(',') if x.strip()]
    mods = [sol] + [x for x in ug if x.lower() != sol.lower()]
    mt = field(b, 'mount')
    print('%-28s models=%s mount=%s officers=%s' % (u, sorted(set(mods), key=str.lower), mt, re.findall(r'(?m)^officer\s+(\S+)', b)))
    for m in mods:
        allm[m.lower()] = m
print('\nunique models:', len(allm))
need_sk = {}
for lm, m in allm.items():
    if not dm.has(m):
        print('  NOT in D&C modeldb:', m); continue
    info = dm.info(m)
    for s in (info['skeleton'] or ()):
        if s: need_sk.setdefault(s, []).append(m)
    print('  %-34s in SS6.3 modeldb: %-5s skeleton=%s' % (m, sm.has(m), info['skeleton']))
print('\nskeletons used:', len(need_sk))
for s, ms in sorted(need_sk.items()):
    print('  %-40s SS6.3: %-5s D&C: %-5s used by %d models' % (s, s.lower() in sk_ss, s.lower() in sk_dc, len(ms)))
