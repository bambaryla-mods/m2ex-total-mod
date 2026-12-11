import sys, re
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from animdb import SkelIdx, B
for m in ('SS6.3', 'BOTETv3'):
    n = [r['name'].rstrip(b'\x00').decode('latin-1') for r in SkelIdx(B + '/' + m + '/data/animations/skeletons.idx').recs]
    print(m, [x for x in n if re.search('sword_primary|harpy', x, re.I)])
