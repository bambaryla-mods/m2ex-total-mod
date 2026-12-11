import os, shutil
from PIL import Image
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_dmsprites'
n = 0
for c in ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern'):
    for s in ('', '_mouseover.tga'):
        p = D + '/ui/%s/interface/shieldpage_01.tga%s' % (c, s)
        if not os.path.exists(p): continue
        d = SNAP + '/ui/%s/interface/shieldpage_01.tga%s' % (c, s)
        if not os.path.exists(d): os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
        im = Image.open(p).convert('RGBA')
        if im.height >= 188: continue
        nn = Image.new('RGBA', (im.width, 188), (0, 0, 0, 0)); nn.paste(im, (0, 0)); nn.save(p); n += 1
print('extended', n)
