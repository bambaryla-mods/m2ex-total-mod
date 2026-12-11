from PIL import Image
import os
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
O = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\banner_preview'
os.makedirs(O, exist_ok=True)
for m in ('SS6.3', 'Divide_and_Conquer'):
    for n in range(1, 11):
        p = B + '\\' + m + r'\data\banners\symbols%d.tga' % n
        if os.path.exists(p) and os.path.getsize(p) > 100:
            im = Image.open(p)
            print(m, n, im.size, im.mode)
for m in ('SS6.3', 'Divide_and_Conquer'):
    ims = []
    for n in range(1, 11):
        p = B + '\\' + m + r'\data\banners\symbols%d.tga' % n
        if os.path.exists(p) and os.path.getsize(p) > 100:
            ims.append((n, Image.open(p).convert('RGBA')))
    w = ims[0][1].width
    h = ims[0][1].height
    sheet = Image.new('RGBA', (w * 5, h * 2), (90, 90, 90, 255))
    for k, (n, im) in enumerate(ims):
        sheet.alpha_composite(im, ((k % 5) * w, (k // 5) * h))
    sheet.convert('RGB').save(O + '\\%s_symbols.png' % m)
    print('saved', m, sheet.size)
