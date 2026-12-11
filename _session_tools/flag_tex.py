import os, re, struct
from PIL import Image
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
for mod in ('SS6.3', 'Divide_and_Conquer'):
    d = B + '\\' + mod + r'\data\models_strat\textures'
    fs = sorted(os.listdir(d))
    ban = [f for f in fs if 'banner_symbol' in f.lower()]
    print('==', mod, len(fs), 'files in textures;', len(ban), 'banner_symbol files')
    for f in ban[:60]:
        p = os.path.join(d, f)
        try:
            im = Image.open(p); info = '%s %s' % (im.size, im.mode)
        except Exception as e:
            info = 'unreadable: %s' % str(e)[:40]
        print('   %-36s %8d bytes  %s' % (f, os.path.getsize(p), info))
# vanilla faction textures in packs?
packs = set(l.strip().lower().replace('\\', '/') for l in open(B + r'\SS6.3\data\unit_models\pack_contents.txt', encoding='latin-1'))
inpack = sorted(p for p in packs if 'models_strat/textures/#banner_symbol' in p)
print('banner_symbol textures listed in SS6.3 pack_contents:', len(inpack), inpack[:6])
