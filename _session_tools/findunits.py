import sys, re
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
mod = sys.argv[1]
pats = [p.lower() for p in sys.argv[2:]]
t, units = load_units(mod)
dn = display_names(mod)
for name, s, e, b in units:
    dic = field(b, 'dictionary')
    disp = dn.get(dic, '') if dic else ''
    hay = (name + ' ' + disp).lower()
    if any(p in hay for p in pats):
        print('%-34s | %-30s | cls=%s cat=%s | %s | mount=%s | own=%s' % (
            name, disp.encode('ascii', 'replace').decode(), field(b, 'class'), field(b, 'category'),
            field(b, 'soldier') or 'SOLDIERS-BLOCK', field(b, 'mount'), (field(b, 'ownership') or '')[:60]))
