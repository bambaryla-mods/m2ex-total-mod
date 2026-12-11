from PIL import Image
import os, hashlib
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
O = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\banner_preview'
def bg(im):
    b = Image.new('RGBA', im.size, (110, 110, 110, 255))
    b.alpha_composite(im.convert('RGBA'))
    return b.convert('RGB')
jobs = {
 'dc_strat05': B + r'\Divide_and_Conquer\data\ui\southern_european\interface\stratpage_05.tga',
 'dc_strat06': B + r'\Divide_and_Conquer\data\ui\southern_european\interface\stratpage_06.tga',
 'dc_shared02': B + r'\Divide_and_Conquer\data\ui\southern_european\interface\sharedpage_02.tga',
 'ss_shield00': B + r'\SS6.3\data\ui\southern_european\interface\shieldpage_00.tga',
 'ss_shield01': B + r'\SS6.3\data\ui\southern_european\interface\shieldpage_01.tga',
}
for k, p in jobs.items():
    im = Image.open(p)
    print(k, im.size, im.mode)
    bg(im).save(O + '\\' + k + '.png')
print('--- are SS6.3 shield pages identical across cultures?')
for n in ('shieldpage_00.tga', 'shieldpage_01.tga', 'shieldpage_00.tga_mouseover.tga'):
    hs = {}
    for c in ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern'):
        p = B + r'\SS6.3\data\ui\%s\interface\%s' % (c, n)
        hs[c] = hashlib.md5(open(p, 'rb').read()).hexdigest()[:6] if os.path.exists(p) else 'none'
    print(n, hs)
print('--- D&C logo pages identical across cultures?')
for n in ('stratpage_05.tga', 'stratpage_06.tga', 'sharedpage_02.tga'):
    hs = {}
    for c in ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern', 'gondor', 'mesoamerican'):
        p = B + r'\Divide_and_Conquer\data\ui\%s\interface\%s' % (c, n)
        hs[c] = hashlib.md5(open(p, 'rb').read()).hexdigest()[:6] if os.path.exists(p) else 'none'
    print(n, hs)
