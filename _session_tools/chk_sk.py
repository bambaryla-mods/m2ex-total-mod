import sys, json
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from animdb import SkelIdx, B
ss = SkelIdx(B + r'\SS6.3\data\animations\skeletons.idx'); bs = SkelIdx(B + r'\BOTETv3\data\animations\skeletons.idx')
have = {r['name'].rstrip(b'\x00').decode('latin-1').lower() for r in ss.recs}; bhave = {r['name'].rstrip(b'\x00').decode('latin-1').lower() for r in bs.recs}
need = set()
for r in json.load(open('chaos_rows.json')):
    for s in [r['skel']] + r['skel2']: need.add(s.lower())
for s in sorted(need): print('%-48s SS:%s BOTET:%s' % (s, s in have, s in bhave))
