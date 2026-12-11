import re
B = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/'
for m in ('BOTETv3', 'SS6.3'):
    t = open(B + m + '/data/descr_mount.txt', 'rb').read().decode('latin-1')
    names = set(re.findall(r'(?m)^type\s+(.+?)\s*$', t)); print(m, len(names))
    for n in ['chaos armoured horse', 'champion horse', 'light horse chaos', 'chaos_hound', 'khornhound']: print('  ', n, n in names)
e = open(B + 'BOTETv3/data/export_descr_unit.txt', 'rb').read().decode('cp1252')
for u in ['chaos knights', 'marauder horsemen', 'chaos warhounds', 'flesh hounds khorne', 'champion knights khorne']:
    i = e.index('\ntype             ' + u + '\r'); print(u, re.findall(r'(?m)^(mount\S*.*)$', e[i:i + 1800])[:2])
