r"""Diplomacy-screen small faction icons: SMALL_FACTION_LOGO_<FACTION> sprites (ui\shared.sd.xml pages, all culture folders + _mouseover) are replaced by the round ui\faction_symbols\<faction>.tga art.
usage: python small_logo_fix.py [--apply] [--restore]   (backup: snap_smalllogo)"""
import re, os, sys, shutil
from PIL import Image, ImageEnhance
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
SNAP = F2 + r'\snap_smalllogo'
CULT = ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern')
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs: p = os.path.join(r, f); shutil.copy(p, SS + chr(92) + os.path.relpath(p, SNAP))
    print('restored'); sys.exit(0)
t = open(SS + r'\descr_sm_factions.txt', 'rb').read().decode('latin-1')
FAC = re.findall(r'(?m)^faction\s+(\w+)', t)
x = open(SS + r'\ui\shared.sd.xml', encoding='latin-1').read(); pages = re.findall(r'<page file="([^"]+)"', x)
jobs = {}
for f in FAC:
    src = SS + r'\ui\faction_symbols\%s.tga' % f
    if f == 'slave': src = F2 + '/prev_menu/rebel_round.png'
    m = re.search(r'<sprite index="\d+" name="SMALL_FACTION_LOGO_%s"\s+page="(\d+)"\s+left="(\d+)" right="(\d+)" top="(\d+)" bottom="(\d+)"' % ('REBELS' if f == 'slave' else f.upper()), x)
    if not m or not os.path.exists(src): print('skip', f); continue
    pg, l, r, tp, bt = (int(v) for v in m.groups()); w, h = r - l + 1, bt - tp + 1; iw = w - 4        # sprites are 26 wide on a 24 pitch: the art stays in the middle 22 columns so it never reaches the neighbour
    im = Image.open(src).convert('RGBA'); s = min(iw / im.width, h / im.height)
    nw, nh = max(1, round(im.width * s)), max(1, round(im.height * s)); g = Image.new('RGBA', (w, h), (0, 0, 0, 0)); g.alpha_composite(im.resize((nw, nh), Image.LANCZOS), ((w - nw) // 2, (h - nh) // 2))
    jobs.setdefault(pages[pg], []).append(((l, tp), g))
print({p: len(v) for p, v in jobs.items()})
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
n = 0
for pf, js in jobs.items():
    for c in CULT:
        for suf in ('', '_mouseover.tga'):
            p = SS + r'\ui\%s\interface\%s%s' % (c, pf, suf)
            if not os.path.exists(p): continue
            d = SNAP + chr(92) + os.path.relpath(p, SS)
            if not os.path.exists(d): os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
            im = Image.open(p).convert('RGBA')
            for xy, g in js:
                gg = g
                if suf:
                    r_, g_, b_, a_ = g.split(); gg = Image.merge('RGBA', (*ImageEnhance.Brightness(Image.merge('RGB', (r_, g_, b_))).enhance(1.25).split(), a_))
                im.paste(Image.new('RGBA', g.size, (0, 0, 0, 0)), xy); im.alpha_composite(gg, xy)
            im.save(p); n += 1
print('pages written', n, 'APPLIED')
