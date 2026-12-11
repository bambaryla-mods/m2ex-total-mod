import sys, re, os
sys.path.insert(0, 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools')
from mdb import MDB
ss = MDB('SS6.3')
for n in ('Warrior_of_chaos_of_Khorne_bg', 'dunland_captain'):
    b = ss.block(n); print(n, len(b))
    for k, l in enumerate(b):
        if re.match(r'^\d+ (daemon|mongols|cumans) ?$', l): print(k, repr(l), [x[:70] for x in b[k + 1:k + 5]])
