import os
from PIL import Image
S = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\ui'
bad = 0
fixed = 0
for root, _, fs in os.walk(S):
    for f in fs:
        if not f.lower().endswith('.tga'):
            continue
        p = os.path.join(root, f)
        with open(p, 'rb') as fh:
            h = fh.read(18)
        if h[2] in (9, 10, 11):
            if root.endswith('faction_symbols') or 'interface' in root:
                im = Image.open(p)
                im.load()
                im.save(p, compression=None)
                fixed += 1
            else:
                bad += 1
print('re-saved uncompressed:', fixed, '| other RLE files left alone:', bad)
for p in (r'\faction_symbols\sicily.tga', r'\southern_european\interface\shieldpage_00.tga', r'\southern_european\interface\shieldpage_01.tga', r'\northern_european\interface\shieldpage_00.tga_mouseover.tga'):
    b = open(S + p, 'rb').read(18)
    print(p, 'type', b[2], 'size', os.path.getsize(S + p))
