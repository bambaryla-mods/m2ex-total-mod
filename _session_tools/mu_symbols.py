"""Ork Mutates (slot kwarezm) faction art from BOTET Orcs & Goblins (slot turks): banner symbol cell, menu shields, diplomacy logos, loading logo.
 1) banners\\symbols7.tga(+.dds) cell #27 (standard_index of kwarezm)  <-  BOTET banners\\symbols3.tga cell #9 (turks)
 2) menu\\symbols\\fe_buttons_24/48 (4 states) and fe_symbols_80  <-  BOTET turks
 3) FACTION_LOGO_KWAREZM / SMALL_FACTION_LOGO_KWAREZM sprites in all culture sprite pages, ui\\faction_symbols\\kwarezm.tga
 4) loading_screen\\symbols\\symbol128_kwarezm.tga <- BOTET symbol128_turks.tga, and kwarezm's loading_logo line in descr_sm_factions
usage: python mu_symbols.py [--apply] [--restore]   (backup: snap_mu_symbols, previews: prev_menu\\mu_*.png)"""
import os, re, shutil, struct, sys
from PIL import Image, ImageDraw, ImageEnhance
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, BO = B + r'\SS6.3\data', B + r'\BOTETv3\data'
SNAP = F2 + r'\snap_mu_symbols'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            p = os.path.join(r, f); shutil.copy(p, SS + '\\' + os.path.relpath(p, SNAP))
    for p in (SS + r'\loading_screen\symbols\symbol128_kwarezm.tga',):
        if os.path.exists(p) and not os.path.exists(SNAP + r'\loading_screen\symbols\symbol128_kwarezm.tga'): os.remove(p)
    print('restored'); sys.exit()

KW_IDX, TK_IDX = 27, 9
CULT = ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern')
os.makedirs(F2 + r'\prev_menu', exist_ok=True)

def fit(src, size):
    bb = src.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb: src = src.crop(bb)
    w, h = size
    s = min((w - 2) / src.width, (h - 2) / src.height)
    nw, nh = max(1, round(src.width * s)), max(1, round(src.height * s))
    out = Image.new('RGBA', size, (0, 0, 0, 0)); out.alpha_composite(src.resize((nw, nh), Image.LANCZOS), ((w - nw) // 2, (h - nh) // 2))
    return out
def cell_box(size, idx):
    w, h = size; cw, ch = w // 2, h // 2; k = idx % 4
    return ((k % 2) * cw, (k // 2) * ch, (k % 2) * cw + cw, (k // 2) * ch + ch)
def load_sheet(p):
    if os.path.getsize(p) == 0: p += '.dds'
    return Image.open(p).convert('RGBA')

files = {}   # dest path -> RGBA image to save (plain TGA)
prev = []    # (label, old, new)

# ---- 1) banner cell
ss_sheet = SS + r'\banners\symbols%d.tga' % (KW_IDX // 4 + 1)
bo_sheet = BO + r'\banners\symbols%d.tga' % (TK_IDX // 4 + 1)
sh, bs = load_sheet(ss_sheet), load_sheet(bo_sheet)
cb = cell_box(sh.size, KW_IDX)
old_cell = sh.crop(cb)
new_cell = bs.crop(cell_box(bs.size, TK_IDX)).resize((cb[2] - cb[0], cb[3] - cb[1]), Image.LANCZOS)
print('banner: SS sheet %s %s cell %s  <-  BOTET %s %s; new cell alpha min/max %s' % (os.path.basename(ss_sheet), sh.size, cb, os.path.basename(bo_sheet), bs.size, new_cell.getchannel('A').getextrema()))
prev.append(('banner cell', old_cell, new_cell))

# ---- 2) menu symbols
for d, pat in (('fe_buttons_24', 'symbol24_%s%s.tga'), ('fe_buttons_48', 'symbol48_%s%s.tga')):
    for s in ('', '_grey', '_roll', '_select'):
        sp = SS + r'\menu\symbols\%s\%s' % (d, pat % ('kwarezm', s))
        bp = BO + r'\menu\symbols\%s\%s' % (d, pat % ('turks', s))
        if not os.path.exists(bp): bp = BO + r'\menu\symbols\%s\%s' % (d, pat % ('turks', ''))
        src = Image.open(bp).convert('RGBA')
        if s == '_grey' and 'grey' not in bp: src = src.convert('LA').convert('RGBA')
        files[sp] = fit(src, Image.open(sp).size)
sp = SS + r'\menu\symbols\fe_symbols_80\kwarezm.tga'
files[sp] = fit(Image.open(BO + r'\menu\symbols\fe_symbols_80\turks.tga').convert('RGBA'), Image.open(sp).size)
prev.append(('fe_symbols_80', Image.open(sp).convert('RGBA'), files[sp]))

# ---- 3) logos
def sprite(root, fn, name):
    t = open(root + r'\ui\%s.sd.xml' % fn, encoding='latin-1').read()
    pages = re.findall(r'<page file="([^"]+)"', t)
    m = re.search(r'<sprite index="\d+" name="%s"\s+page="(\d+)"\s+left="(\d+)" right="(\d+)" top="(\d+)" bottom="(\d+)"' % name, t)
    pg, l, r, tp, bt = (int(x) for x in m.groups())
    return pages[pg], (l, r, tp, bt)
bo_cult = next(c for c in ('middle_eastern', 'southern_european') if os.path.isdir(BO + r'\ui\%s\interface' % c))
jobs = []
for kind, fn, sn, bn in (('big', 'strategy', 'FACTION_LOGO_KWAREZM', 'FACTION_LOGO_TURKS'), ('small', 'shared', 'SMALL_FACTION_LOGO_KWAREZM', 'SMALL_FACTION_LOGO_TURKS')):
    spage, (sl, sr, st, sb) = sprite(SS, fn, sn)
    bpage, (bl, br, bt, bb) = sprite(BO, fn, bn)
    src = Image.open(BO + r'\ui\%s\interface\%s' % (bo_cult, bpage)).convert('RGBA').crop((bl, bt, br + 1, bb + 1))
    w, h = sr - sl + 1, sb - st + 1
    jobs.append((spage, (sl, st), src.resize((w, h), Image.LANCZOS)))
    print('%-5s %s page %s (%dx%d at %d,%d) <- BOTET %s page %s (%dx%d) [%s]' % (kind, sn, spage, w, h, sl, st, bn, bpage, src.width, src.height, bo_cult))
logo_files = []
for pf in sorted({j[0] for j in jobs}):
    for c in CULT:
        for suf in ('', '_mouseover.tga'):
            p = SS + r'\ui\%s\interface\%s%s' % (c, pf, suf)
            if os.path.exists(p): logo_files.append(p)
fs_src, fs_dst = Image.open(BO + r'\ui\faction_symbols\turks.tga').convert('RGBA'), SS + r'\ui\faction_symbols\kwarezm.tga'
old_fs = Image.open(fs_dst)
if old_fs.size != fs_src.size: fs_src = fs_src.resize(old_fs.size, Image.LANCZOS)
files[fs_dst] = fs_src
print('logo sprite page files:', len(logo_files), '| faction_symbols', old_fs.size)

# ---- 4) loading logo
ll_src = BO + r'\loading_screen\symbols\symbol128_turks.tga'
ll_dst = SS + r'\loading_screen\symbols\symbol128_kwarezm.tga'
print('loading logo: exists in BOTET:', os.path.exists(ll_src), '| SS dir exists:', os.path.isdir(os.path.dirname(ll_dst)))

# ---- preview
pv = Image.new('RGB', (3 * 300, 2 * 150 + 140), (90, 90, 90)); dr = ImageDraw.Draw(pv)
x = 5
for lab, old, new in prev:
    for k, im in enumerate((old, new)):
        big = im.resize((120, 120), Image.LANCZOS); bg = Image.new('RGBA', (120, 120), (255, 0, 255, 255)); bg.alpha_composite(big)
        pv.paste(bg.convert('RGB'), (x + k * 130, 20))
    dr.text((x, 3), lab + ' (old | new)', fill=(255, 255, 0)); x += 280
x = 5
for _, _, g in jobs:
    bg = Image.new('RGBA', g.size, (255, 0, 255, 255)); bg.alpha_composite(g); pv.paste(bg.convert('RGB'), (x, 160)); x += g.width + 10
bg = Image.new('RGBA', fs_src.size, (255, 0, 255, 255)); bg.alpha_composite(fs_src); pv.paste(bg.convert('RGB').resize((100, 100)), (x, 160))
pv.save(F2 + r'\prev_menu\mu_symbols.png')
if not APPLY:
    print('[DRY RUN] preview prev_menu\\mu_symbols.png'); sys.exit()

# ---- apply
def backup(p):
    d = SNAP + '\\' + os.path.relpath(p, SS)
    if os.path.exists(p) and not os.path.exists(d):
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
def dxt5_with_mips(img):
    chunks = []; lv = img.copy()
    while True:
        tmp = os.environ['TEMP'] + r'\_lvl.dds'
        lv.save(tmp, pixel_format='DXT5'); chunks.append(open(tmp, 'rb').read()[128:])
        if lv.width == 1 and lv.height == 1: break
        lv = lv.resize((max(1, lv.width // 2), max(1, lv.height // 2)), Image.BOX)
    return chunks
sm = SS + r'\descr_sm_factions.txt'
for p in list(files) + logo_files + [ss_sheet, ss_sheet + '.dds', sm]: backup(p)
for p, im in files.items(): im.save(p, compression=None)
for p in logo_files:
    suf = '_mouseover.tga' if p.endswith('_mouseover.tga') else ''
    pf = os.path.basename(p)[:-len(suf)] if suf else os.path.basename(p)
    im = Image.open(p).convert('RGBA')
    for jp, xy, g in jobs:
        if jp == pf:
            gg = g
            if suf:
                r_, g_, b_, a_ = g.split()
                gg = Image.merge('RGBA', (*ImageEnhance.Brightness(Image.merge('RGB', (r_, g_, b_))).enhance(1.25).split(), a_))
            im.paste(gg, xy)
    im.save(p)
sh.paste(new_cell, cb[:2])
sh.save(ss_sheet, format='TGA', compression='raw')
dds = ss_sheet + '.dds'
h = bytearray(open(dds, 'rb').read(128))
if h[84:88] != b'DXT5': h = bytearray(open(SS + r'\banners\symbols5.tga.dds', 'rb').read(128))
chunks = dxt5_with_mips(sh)
struct.pack_into('<I', h, 12, sh.height); struct.pack_into('<I', h, 16, sh.width)
struct.pack_into('<I', h, 20, len(chunks[0])); struct.pack_into('<I', h, 28, len(chunks))
open(dds, 'wb').write(bytes(h) + b''.join(chunks))
if os.path.exists(ll_src):
    shutil.copy(ll_src, ll_dst)
    t = open(sm, 'rb').read().decode('latin-1')
    t, k = re.subn(r'(?ms)(^faction\s+kwarezm\b.*?^loading_logo\s+)loading_screen/symbols/symbol128_egypt\.tga', lambda m: m.group(1) + 'loading_screen/symbols/symbol128_kwarezm.tga', t, count=1)
    open(sm, 'wb').write(t.encode('latin-1')); print('loading_logo line', 'updated' if k else 'NOT FOUND')
print('APPLIED: %d image files, %d sprite pages, sheet %s' % (len(files), len(logo_files), os.path.basename(ss_sheet)))
