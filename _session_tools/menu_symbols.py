"""Update data\\menu\\symbols for the factions we changed (NOT banners\\symbolsN):
 - fe_buttons_24 / fe_buttons_48: add aragon (Dol Amroth) from D&C denmark (the other 19 were done by fe_buttons_dc.py)
 - fe_symbols_80 (90x90 shield icons): all changed factions from the D&C shield art (D&C fe_buttons_48, 177x140), fitted without stretching
usage: python menu_symbols.py [--apply] [--restore]   (backup: snap_menu_symbols, preview: prev_menu\\symbols_after.png)"""
import os, re, shutil, sys
from PIL import Image, ImageDraw
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS = B + r'\SS6.3\data\menu\symbols'
DC = B + r'\Divide_and_Conquer\data\menu\symbols'
SNAP = F2 + r'\snap_menu_symbols'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            p = os.path.join(r, f); shutil.copy(p, SS + '\\' + os.path.relpath(p, SNAP))
    print('restored'); sys.exit()

# SS6.3 slot <- D&C slot (same mapping as fe_buttons_dc.py / logos_dc.py, plus Dol Amroth)
MAP = {'sicily': 'sicily', 'byzantium': 'turks', 'turks': 'normans', 'milan': 'milan', 'scotland': 'scotland', 'denmark': 'ireland', 'mongols': 'mongols',
       'egypt': 'saxons', 'venice': 'venice', 'england': 'england', 'france': 'france', 'hre': 'hre', 'portugal': 'portugal', 'spain': 'spain',
       'papal_states': 'papal_states', 'cumans': 'aztecs', 'moors': 'moors', 'norway': 'norway', 'hungary': 'hungary', 'aragon': 'denmark'}
SUF = ('', '_grey', '_roll', '_select')

def fit(src, size):
    bb = src.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb: src = src.crop(bb)
    w, h = size
    s = min((w - 2) / src.width, (h - 2) / src.height)
    nw, nh = max(1, round(src.width * s)), max(1, round(src.height * s))
    im = src.resize((nw, nh), Image.LANCZOS)
    out = Image.new('RGBA', size, (0, 0, 0, 0)); out.alpha_composite(im, ((w - nw) // 2, (h - nh) // 2))
    return out

jobs = []   # (dest path, image)
# 1) fe_buttons for aragon
for d, pat in (('fe_buttons_24', 'symbol24_%s%s.tga'), ('fe_buttons_48', 'symbol48_%s%s.tga')):
    for s in SUF:
        sp = SS + '\\%s\\%s' % (d, pat % ('aragon', s))
        dp = DC + '\\%s\\%s' % (d, pat % ('denmark', s))
        if not os.path.exists(dp): dp = DC + '\\%s\\%s' % (d, pat % ('denmark', ''))
        src = Image.open(dp).convert('RGBA')
        if s == '_grey': src = src.convert('LA').convert('RGBA')
        jobs.append((sp, fit(src, Image.open(sp).size)))
# 2) fe_symbols_80 for all changed factions
before = {}
for f, g in MAP.items():
    sp = SS + r'\fe_symbols_80\%s.tga' % f
    src = Image.open(DC + r'\fe_buttons_48\symbol48_%s.tga' % g).convert('RGBA')
    before[f] = Image.open(sp).convert('RGBA')
    jobs.append((sp, fit(src, (90, 90))))
print('files to write:', len(jobs), '(fe_buttons aragon: 8, fe_symbols_80:', len(MAP), ')')
# preview before/after
names = list(MAP)
sheet = Image.new('RGB', (10 * 94, 4 * 108), (60, 60, 60)); dr = ImageDraw.Draw(sheet)
after = {os.path.basename(p)[:-4]: im for p, im in jobs if 'fe_symbols_80' in p}
for i, f in enumerate(names):
    x, y = (i % 10) * 94, (i // 10) * 2 * 108
    for k, (lab, im) in enumerate((('old ' + f, before[f]), ('new ' + f, after[f]))):
        bg = Image.new('RGBA', (90, 90), (40, 40, 40, 255)); bg.alpha_composite(im, (0, 0))
        sheet.paste(bg.convert('RGB'), (x, y + k * 108 + 14)); dr.text((x + 2, y + k * 108 + 1), lab[:16], fill=(255, 255, 0))
os.makedirs(F2 + r'\prev_menu', exist_ok=True)
sheet.save(F2 + r'\prev_menu\symbols_after.png')
if not APPLY:
    print('[DRY RUN] preview: prev_menu\\symbols_after.png'); sys.exit()
for sp, im in jobs:
    d = SNAP + '\\' + os.path.relpath(sp, SS)
    if not os.path.exists(d):
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(sp, d)
    im.save(sp, compression=None)
print('APPLIED', len(jobs))
