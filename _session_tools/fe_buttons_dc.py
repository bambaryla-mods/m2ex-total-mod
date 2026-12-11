"""Replace SS6.3 faction-select shield buttons (menu\\symbols\\fe_buttons_24/48) with D&C art, fitted to the SS6.3 size (no stretching).
usage: python fe_buttons_dc.py [--apply] [--restore]
"""
import os, shutil, sys
from PIL import Image
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS = B + r'\SS6.3\data\menu\symbols'
DC = B + r'\Divide_and_Conquer\data\menu\symbols'
SNAP = F + r'\snap_fe'
PV = F + r'\banner_preview'
APPLY = '--apply' in sys.argv
sys.path.insert(0, F)
MAP = {'sicily': 'sicily', 'byzantium': 'turks', 'turks': 'normans', 'milan': 'milan', 'scotland': 'scotland',
       'denmark': 'ireland', 'mongols': 'mongols', 'egypt': 'saxons', 'venice': 'venice', 'england': 'england',
       'france': 'france', 'hre': 'hre', 'portugal': 'portugal', 'spain': 'spain', 'papal_states': 'papal_states',
       'cumans': 'aztecs', 'moors': 'moors', 'norway': 'norway', 'hungary': 'hungary'}
SETS = (('fe_buttons_24', 'symbol24_%s%s.tga'), ('fe_buttons_48', 'symbol48_%s%s.tga'))
SUF = ('', '_grey', '_roll', '_select')

if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            p = os.path.join(r, f)
            shutil.copy(p, SS + '\\' + os.path.relpath(p, SNAP))
    print('restored')
    sys.exit(0)


def fit(src, size):
    bb = src.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb:
        src = src.crop(bb)
    w, h = size
    s = min((w - 2) / src.width, (h - 2) / src.height)
    nw, nh = max(1, round(src.width * s)), max(1, round(src.height * s))
    im = src.resize((nw, nh), Image.LANCZOS)
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    out.alpha_composite(im, ((w - nw) // 2, (h - nh) // 2))
    return out

jobs = []
missing = []
for d, pat in SETS:
    for f, g in MAP.items():
        for s in SUF:
            sp = SS + '\\%s\\%s' % (d, pat % (f, s))
            dp = DC + '\\%s\\%s' % (d, pat % (g, s))
            if not os.path.exists(sp):
                continue
            if not os.path.exists(dp):
                dp2 = DC + '\\%s\\%s' % (d, pat % (g, ''))
                if os.path.exists(dp2):
                    dp = dp2
                else:
                    missing.append(dp)
                    continue
            jobs.append((sp, dp, s))
print('files to write:', len(jobs), '| missing D&C sources:', len(missing))
for m in missing[:5]:
    print('  missing', m)

prev = Image.new('RGBA', (4 * 70 * 2, 6 * 70), (110, 110, 110, 255))
res = []
for sp, dp, s in jobs:
    size = Image.open(sp).size
    src = Image.open(dp).convert('RGBA')
    if s == '_grey':
        g = src.convert('LA').convert('RGBA')
        src = g
    res.append((sp, fit(src, size)))
for i, f in enumerate(('sicily', 'byzantium', 'milan', 'scotland', 'egypt', 'cumans')):
    x = 0
    for sp, im in res:
        if ('_%s' % f in sp or '\\%s' % f in sp) and 'fe_buttons_48' in sp:
            prev.alpha_composite(im, (x, i * 70))
            x += 64
prev.convert('RGB').save(PV + r'\fe48_new.png')
if not APPLY:
    print('[DRY RUN] preview: banner_preview\\fe48_new.png')
    sys.exit(0)
for sp, im in res:
    d = SNAP + '\\' + os.path.relpath(sp, SS)
    if not os.path.exists(d):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy(sp, d)
    im.save(sp, compression=None)
print('written:', len(res))
