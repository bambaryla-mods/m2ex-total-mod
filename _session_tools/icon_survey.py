import re, os
from PIL import Image, ImageDraw
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
t = open(SS + r'\descr_sm_factions.txt', 'rb').read().decode('latin-1')
F = [(m.group(1), int(m.group(2))) for m in re.finditer(r'(?ms)^faction\s+(\w+).*?^standard_index\s+(\d+)', t)]
def sprite(fn, name):
    x = open(SS + r'\ui\%s.sd.xml' % fn, encoding='latin-1').read(); pages = re.findall(r'<page file="([^"]+)"', x)
    m = re.search(r'<sprite index="\d+" name="%s"\s+page="(\d+)"\s+left="(\d+)" right="(\d+)" top="(\d+)" bottom="(\d+)"' % name, x)
    if not m: return None
    pg, l, r, tp, bt = (int(v) for v in m.groups()); return Image.open(SS + r'\ui\southern_european\interface\%s' % pages[pg]).convert('RGBA').crop((l, tp, r + 1, bt + 1))
cols = ['banner', 'btn24', 'btn48', 'fe80', 'faction_symbols', 'small_logo', 'big_logo']
W = 70; out = Image.new('RGB', (len(cols) * W + 90, len(F) * 66 + 14), (60, 60, 200)); d = ImageDraw.Draw(out)
for j, c in enumerate(cols): d.text((90 + j * W, 1), c, fill=(255, 255, 0))
for i, (f, idx) in enumerate(F):
    y = 14 + i * 66; d.text((2, y + 25), f, fill=(255, 255, 0))
    ims = []
    sh = Image.open(SS + r'\banners\symbols%d.tga' % (idx // 4 + 1)).convert('RGBA'); w = sh.width // 2; k = idx % 4
    ims.append(sh.crop(((k % 2) * w, (k // 2) * w, (k % 2) * w + w, (k // 2) * w + w)))
    for p in (r'\menu\symbols\fe_buttons_24\symbol24_%s.tga' % f, r'\menu\symbols\fe_buttons_48\symbol48_%s.tga' % f, r'\menu\symbols\fe_symbols_80\%s.tga' % f, r'\ui\faction_symbols\%s.tga' % f):
        ims.append(Image.open(SS + p).convert('RGBA') if os.path.exists(SS + p) else None)
    ims.append(sprite('shared', 'SMALL_FACTION_LOGO_' + f.upper())); ims.append(sprite('strategy', 'FACTION_LOGO_' + f.upper()))
    for j, im in enumerate(ims):
        if im is None: d.text((90 + j * W, y + 25), 'none', fill=(255, 255, 255)); continue
        bg = Image.new('RGBA', (64, 64), (60, 60, 200, 255)); im = im.resize((64, 64)); bg.alpha_composite(im); out.paste(bg.convert('RGB'), (90 + j * W, y))
out.save(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\prev_menu\iconsurvey.png'); print(out.size)
