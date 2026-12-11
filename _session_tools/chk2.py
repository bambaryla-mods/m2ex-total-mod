import sys, re
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from animdb import SkelIdx, B
for m in ('SS6.3', 'BOTETv3'):
    n = [r['name'].rstrip(b'\x00').decode('latin-1') for r in SkelIdx(B + '/' + m + '/data/animations/skeletons.idx').recs]
    print(m, [x for x in n if re.search('dog|wolf|hound|heavy_horse|double_axe_slow', x, re.I)])
p = open(B + '/SS6.3/data/descr_projectile.txt', 'rb').read().decode('latin-1')
print([x for x in re.findall(r'(?m)^projectile\s+(\S+)', p) if re.search('javelin|fire|magic|bolt', x, re.I)][:40])
