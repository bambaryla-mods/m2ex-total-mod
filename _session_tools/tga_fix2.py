import os
from PIL import Image
S = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_logos'
fixed = 0
total = 0
notraw = []
for root, _, fs in os.walk(SNAP):
    for f in fs:
        rel = os.path.relpath(os.path.join(root, f), SNAP)
        p = S + '\\' + rel
        total += 1
        if open(p, 'rb').read(18)[2] in (9, 10, 11):
            im = Image.open(p)
            im.load()
            im.save(p, compression=None)
            fixed += 1
        if open(p, 'rb').read(18)[2] != 2:
            notraw.append(rel)
print('files I wrote:', total, '| re-saved uncompressed:', fixed, '| still not type 2:', notraw)
for rel in (r'ui\faction_symbols\sicily.tga', r'ui\southern_european\interface\shieldpage_00.tga'):
    print(rel, os.path.getsize(S + '\\' + rel), 'orig', os.path.getsize(SNAP + '\\' + rel))
