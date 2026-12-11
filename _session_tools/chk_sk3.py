from animdb import *
import re
for mod in ('SS6.3','Third_Age_3','SS6bkp'):
    s = SkelIdx(B + '\\' + mod + r'\data\animations\skeletons.idx')
    names = sorted(r['name'].decode() for r in s.recs)
    print(mod, len(names), [n for n in names if n.startswith('MTW2_HR') or 'Crossbow' in n or 'Ent_' in n][:60])
