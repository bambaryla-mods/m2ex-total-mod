"""Dol Amroth (slot aragon) faction logos for the diplomacy/campaign UI, from D&C denmark (same method as the d916 logos_dc.py).
 - FACTION_LOGO_ARAGON (strategy.sd.xml sprite) and SMALL_FACTION_LOGO_ARAGON (shared.sd.xml sprite) pasted into the ui\\<culture>\\interface sprite pages
 - ui\\faction_symbols\\aragon.tga <- D&C denmark.tga
usage: python da_logos.py [--apply] [--restore]   (backup: snap_da_logos, preview: prev_menu\\da_logos.png)"""
import os, re, shutil, sys
from PIL import Image, ImageEnhance
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
SNAP = F2 + r'\snap_da_logos'
CULT = ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern')
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            p = os.path.join(r, f); shutil.copy(p, SS + '\\' + os.path.relpath(p, SNAP))
    print('restored'); sys.exit()

def sprite(mod_root, fn, name):
    t = open(mod_root + r'\ui\%s.sd.xml' % fn, encoding='latin-1').read()
    pages = re.findall(r'<page file="([^"]+)"', t)
    m = re.search(r'<sprite index="\d+" name="%s"\s+page="(\d+)"\s+left="(\d+)" right="(\d+)" top="(\d+)" bottom="(\d+)"' % name, t)
    pg, l, r, tp, bt = (int(x) for x in m.groups())
    return pages[pg], (l, r, tp, bt)

jobs = []   # (page file, (x,y), image, label)
for kind, fn, ss_name, dc_name in (('big', 'strategy', 'FACTION_LOGO_ARAGON', 'FACTION_LOGO_DENMARK'),
                                   ('small', 'shared', 'SMALL_FACTION_LOGO_ARAGON', 'SMALL_FACTION_LOGO_DENMARK')):
    spage, (sl, sr, st, sb) = sprite(SS, fn, ss_name)
    dpage, (dl, dr, dt, db) = sprite(DC, fn, dc_name)
    src = Image.open(DC + r'\ui\southern_european\interface\%s' % dpage).convert('RGBA').crop((dl, dt, dr + 1, db + 1))
    w, h = sr - sl + 1, sb - st + 1
    jobs.append((spage, (sl, st), src.resize((w, h), Image.LANCZOS), kind))
    print('%-5s %s page %s (%dx%d at %d,%d) <- D&C %s page %s (%dx%d)' % (kind, ss_name, spage, w, h, sl, st, dc_name, dpage, src.width, src.height))
sp_fs, dp_fs = SS + r'\ui\faction_symbols\aragon.tga', DC + r'\ui\faction_symbols\denmark.tga'
a, b = Image.open(sp_fs), Image.open(dp_fs)
print('faction_symbols aragon.tga %s <- denmark.tga %s' % (a.size, b.size))

files = []
for pf in sorted({j[0] for j in jobs}):
    for c in CULT:
        for suf in ('', '_mouseover.tga'):
            p = SS + r'\ui\%s\interface\%s%s' % (c, pf, suf)
            if os.path.exists(p): files.append(p)
print('sprite page files to update:', len(files))
prev = Image.new('RGBA', (400, 130), (110, 110, 110, 255))
x = 5
for _, _, im, _ in jobs:
    prev.alpha_composite(im, (x, 5)); x += im.width + 10
prev.alpha_composite(b.convert('RGBA').resize((100, 100)), (x, 5))
os.makedirs(F2 + r'\prev_menu', exist_ok=True); prev.convert('RGB').save(F2 + r'\prev_menu\da_logos.png')
if not APPLY:
    print('[DRY RUN] preview prev_menu\\da_logos.png'); sys.exit()
for p in files + [sp_fs]:
    d = SNAP + '\\' + os.path.relpath(p, SS)
    if not os.path.exists(d):
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
for p in files:
    suf = '_mouseover.tga' if p.endswith('_mouseover.tga') else ''
    pf = os.path.basename(p)[:-len(suf)] if suf else os.path.basename(p)
    im = Image.open(p).convert('RGBA')
    for jp, xy, g, _ in jobs:
        if jp == pf:
            gg = g
            if suf:
                r_, g_, b_, a_ = g.split()
                gg = Image.merge('RGBA', (*ImageEnhance.Brightness(Image.merge('RGB', (r_, g_, b_))).enhance(1.25).split(), a_))
            im.paste(gg, xy)
    im.save(p)
im = b.convert('RGBA')
if a.size != b.size: im = im.resize(a.size, Image.LANCZOS)
im.save(sp_fs)
print('APPLIED:', len(files) + 1, 'files')
