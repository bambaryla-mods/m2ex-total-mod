import sys
sys.path.insert(0, 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools')
from mdb import MDB
ss = MDB('SS6.3')
for n in ('null', 'chaos_hound', 'wolvesC', 'khornhound'):
    if ss.has(n): b = ss.block(n); print('==', n, len(b)); print('\n'.join(x[:90] for x in b[:40]))
    else: print('==', n, 'absent')
