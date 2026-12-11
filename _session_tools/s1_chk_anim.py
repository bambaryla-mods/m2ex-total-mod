from edu import *
text, units = load_units('SS6.3')
import re
for n,s,e,b in units:
    for k in ('aum_rohan_mounted_axemen','besiegers','ents2','blank'):
        if re.search(r'\b'+k+r'\b', b): print(k, '<-', n, '|', field(b,'ownership')[:40])
