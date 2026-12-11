import re
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\M2EX.exe'
b = open(p, 'rb').read()
seen = []
for m in re.finditer(rb'[\x20-\x7e]{12,400}', b):
    s = m.group(0).decode('latin-1')
    l = s.lower()
    if (('soldiers' in l or 'soldier block' in l or 'soldier variation' in l or 'variant' in l) and ('armour' in l or 'upgrade' in l or 'skeleton' in l or 'pool' in l or 'default' in l)) or ('armour_ug' in l) or ('soldiers block' in l):
        if s not in seen:
            seen.append(s)
for s in seen[:60]:
    print('-', s[:300])
print(len(seen))
