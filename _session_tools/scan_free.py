from PIL import Image
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\ui\northern_european\interface'
for pg in ('stratpage_02', 'stratpage_03', 'stratpage_01'):
    im = Image.open(D + '/' + pg + '.tga').convert('RGBA'); al = im.getchannel('A').point(lambda v: 255 if v > 8 else 0); W, H = im.size
    found = [(x, y) for y in range(0, H - 73, 4) for x in range(0, W - 64, 4) if al.crop((x, y, x + 64, y + 73)).getbbox() is None]
    print(pg, im.size, len(found), found[:5])
import re
t = open(D.rsplit('/', 2)[0].replace('northern_european\interface', '') + 'strategy.sd.xml' if False else r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\ui\strategy.sd.xml', encoding='latin-1').read()
sp = [(int(a), int(b), int(c), int(d), int(e)) for a, b, c, d, e in re.findall(r'page="(\d+)"\s+left="(\d+)" right="(\d+)" top="(\d+)" bottom="(\d+)"', t)]
im = Image.open(D + '/stratpage_02.tga').convert('RGBA'); al = im.getchannel('A').point(lambda v: 255 if v > 8 else 0)
for y in range(0, 512 - 73, 4):
    for x in range(0, 512 - 64, 4):
        if al.crop((x, y, x + 64, y + 73)).getbbox() is None and not any(p == 1 and not (r < x or l > x + 63 or b < y or tp > y + 72) for p, l, r, tp, b in sp):
            print('free & unreferenced', x, y); raise SystemExit
