from PIL import Image
import os
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
O = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\banner_preview'
def info(p):
    if not os.path.exists(p):
        return None
    im = Image.open(p)
    h = open(p, 'rb').read(18)
    return im.size, im.mode, 'tga-type', h[2]
for d, pat in (('fe_buttons_24', 'symbol24_%s%s.tga'), ('fe_buttons_48', 'symbol48_%s%s.tga'), ('fe_symbols_80', '%s%s.tga'), ('fe_faction_units', '%s%s.tga')):
    for suf in ('', '_grey', '_roll', '_select'):
        for m in ('SS6.3', 'Divide_and_Conquer'):
            p = B + '\\' + m + r'\data\menu\symbols\%s\%s' % (d, pat % ('sicily', suf))
            print('%-18s %-20s %-20s %s' % (d, 'sicily' + suf, m, info(p)))
# preview of the 48px buttons: SS6.3 vs D&C for a few factions
fs = ['sicily', 'milan', 'scotland', 'byzantium']
sheet = Image.new('RGBA', (300, 4 * 130), (110, 110, 110, 255))
for r, f in enumerate(fs):
    x = 0
    for m in ('SS6.3', 'Divide_and_Conquer'):
        for suf in ('', '_select'):
            p = B + '\\' + m + r'\data\menu\symbols\fe_buttons_48\symbol48_%s%s.tga' % (f, suf)
            if os.path.exists(p):
                im = Image.open(p).convert('RGBA')
                sheet.alpha_composite(im, (x, r * 130))
                x += im.width + 4
sheet.convert('RGB').save(O + r'\fe48_compare.png')
