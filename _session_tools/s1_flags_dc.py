"""Replace SS6.3 strat-map flag textures (models_strat\\textures\\#banner_symbol_*) with Divide_and_Conquer art, mapped by faction name.
Does NOT touch banners\\symbols*.tga.   usage: python flags_dc.py [--apply] [--restore]"""
import os, re, sys, shutil
from PIL import Image
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
SNAP = F + r'\snap_flags'
PV = F + r'\banner_preview'
APPLY = '--apply' in sys.argv
MAP = {'sicily': 'sicily', 'byzantium': 'turks', 'turks': 'normans', 'milan': 'milan', 'scotland': 'scotland', 'denmark': 'ireland', 'mongols': 'mongols',
       'egypt': 'saxons', 'venice': 'venice', 'england': 'england', 'france': 'france', 'hre': 'hre', 'portugal': 'portugal', 'spain': 'spain',
       'papal_states': 'papal_states', 'cumans': 'aztecs', 'moors': 'moors', 'norway': 'norway', 'hungary': 'hungary'}
TEX = r'\models_strat\textures'
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            shutil.copy(os.path.join(r, f), SS + TEX + '\\' + f)
    print('restored'); sys.exit(0)

def sym_name(mod, fac):
    """texture base name used by a faction's strat flag: from its `symbol` cas (the cas names the texture)."""
    t = open(B + '\\' + mod + r'\data\descr_sm_factions.txt', 'rb').read().decode('cp1252')
    m = re.search(r'(?ms)^faction\t+' + fac + r'\b.*?^symbol\s+\S*?symbol_([^\s/\\]+?)\.cas', t, re.I)
    cas = m.group(1) if m else fac
    # prefer the texture string stored inside the cas when the cas is a loose file
    p = B + '\\' + mod + r'\data\models_strat\symbol_' + cas + '.cas'
    if not os.path.exists(p):
        for f in os.listdir(os.path.dirname(p)):
            if f.lower() == os.path.basename(p).lower(): p = os.path.join(os.path.dirname(p), f)
    if os.path.exists(p):
        s = re.findall(rb'#banner_symbol_([A-Za-z0-9_]+)\.tga', open(p, 'rb').read())
        if s: return s[0].decode()
    return cas

jobs = []
for f, g in MAP.items():
    tgt, src = sym_name('SS6.3', f), sym_name('Divide_and_Conquer', g)
    sd = DC + TEX + '\\#banner_symbol_%s.tga.dds' % src
    td = SS + TEX + '\\#banner_symbol_%s.tga.dds' % tgt
    st_ = DC + TEX + '\\#banner_symbol_%s.tga' % src
    tt = SS + TEX + '\\#banner_symbol_%s.tga' % tgt
    ok = os.path.exists(sd)
    print('%-13s <- %-13s  target #banner_symbol_%-18s <- #banner_symbol_%-18s src dds:%s  target dds exists:%s  target tga size:%s' % (
        f, g, tgt, src, ok, os.path.exists(td), os.path.getsize(tt) if os.path.exists(tt) else '-'))
    if ok: jobs.append((f, g, sd, td, st_, tt))
# before/after preview
os.makedirs(PV, exist_ok=True)
sheet = Image.new('RGBA', (128 * 2 * 5 + 40, (128 + 6) * 4), (80, 80, 80, 255))
for k, (f, g, sd, td, st_, tt) in enumerate(jobs):
    x, y = (k % 5) * (256 + 8), (k // 5) * 134
    for n, p in enumerate((td, sd)):
        try:
            im = Image.open(p).convert('RGBA')
            sheet.alpha_composite(im, (x + n * 128, y))
        except Exception as e:
            print('  preview failed', p, e)
sheet.convert('RGB').save(PV + r'\flags_before_after.png')
if not APPLY:
    print('[DRY RUN] preview: banner_preview\\flags_before_after.png (left = current, right = D&C)'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
n = 0
for f, g, sd, td, st_, tt in jobs:
    for p in (td, tt):
        if os.path.exists(p) and not os.path.exists(SNAP + '\\' + os.path.basename(p)):
            shutil.copy(p, SNAP + '\\' + os.path.basename(p))
    shutil.copy(sd, td); n += 1
    if os.path.exists(st_) and os.path.exists(tt) and os.path.getsize(tt) > 0:
        shutil.copy(st_, tt); n += 1
print('APPLIED: %d files written' % n)
