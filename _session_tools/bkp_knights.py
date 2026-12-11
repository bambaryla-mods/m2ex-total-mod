import sys, re
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
t, units = load_units('SS6bkp')
rows = []
for n, s, e, b in units:
    attr = field(b, 'attributes') or ''
    ty = n.lower()
    if 'knight' in attr or 'knight' in ty or 'templar' in ty or 'hospital' in ty or 'teuton' in ty or 'order' in ty:
        sold = field(b, 'soldier') or ''
        arm = (field(b, 'stat_pri_armour') or '').split(',')[0]
        rows.append('%-32s|%s|%s|%s|%s|arm=%s|atk=%s|own=%s' % (n, field(b, 'category'), field(b, 'class'), sold.split(',')[0], field(b, 'mount'), arm, (field(b, 'stat_pri') or '').split(',')[0:2], (field(b, 'ownership') or '').replace(' ', '')))
open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\bkp_knights.txt', 'w').write('\n'.join(rows))
print(len(rows))
