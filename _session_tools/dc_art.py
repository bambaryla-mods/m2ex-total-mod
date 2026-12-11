"""Faction art for a pulled D&C faction (B8.1): banner symbol cell, menu shields, diplomacy logos, battle banners, captain cards, strat flag. From D&C <dc_slot> to <slot>.
 1. banners\\symbolsN.tga(+.dds) cell = standard_index of <slot>  <-  D&C cell of <dc_slot>  (thorns: standard_index 17 -> free cell 7: it shared a cell with the Undead)
 2. menu\\symbols fe_buttons_24/48 (4 states) + fe_symbols_80, ui\\faction_symbols, FACTION_LOGO_<SLOT>/SMALL sprites in the 5 culture sprite pages
 3. banners\\textures faction_banner (+_trans), royal_banner, ui\\captain banners cards/portraits (+_rebel, dead\\)
 4. strat flag: models_strat\\symbol_<name>.cas = D&C symbol_<dc>.cas with the texture path renamed (same length) + textures, `symbol` line in descr_sm_factions
usage: python dc_art.py <thorns|adunaim|dominion> [--apply] [--restore]   (backup: snap_dcart_<key>; previews prev_menu\\dcart_<key>.png)"""
import os, re, shutil, struct, sys
from PIL import Image, ImageDraw, ImageEnhance
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F2)
from dcfac_config import CFG
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
KEY = sys.argv[1]; C = CFG[KEY]; SLOT, SRC = C['slot'], C['dc_slot']
FLAG = {'thorns': ('dorwinion', 'byzantium'), 'adunaim': ('adunai', 'russia'), 'dominion': ('dominion', 'portugal')}[KEY]   # new flag name must have the same length as the D&C slot name
NEW_INDEX = {'thorns': 7}.get(KEY)
SNAP = F2 + r'\snap_dcart_' + KEY
APPLY = '--apply' in sys.argv
CULT = ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern')
SM = SS + r'\descr_sm_factions.txt'
NEWFILES = SNAP + r'\new_files.txt'
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            if f == 'new_files.txt': continue
            p = os.path.join(r, f); shutil.copy(p, SS + '\\' + os.path.relpath(p, SNAP))
    if os.path.exists(NEWFILES):
        for l in open(NEWFILES, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    print('restored'); sys.exit()
os.makedirs(F2 + r'\prev_menu', exist_ok=True)
def std(path, fac):
    t = open(path, 'rb').read().decode('latin-1'); m = re.search(r'(?ms)^faction\s+%s\b.*?^standard_index\s+(\d+)' % fac, t); return int(m.group(1))
dst_idx = NEW_INDEX if NEW_INDEX is not None else std(SM, SLOT); src_idx = std(DC + r'\descr_sm_factions.txt', SRC)
def cell_box(size, idx):
    w, h = size; cw, ch = w // 2, h // 2; k = idx % 4
    return ((k % 2) * cw, (k // 2) * ch, (k % 2) * cw + cw, (k // 2) * ch + ch)
def load_sheet(p):
    if os.path.getsize(p) == 0: p += '.dds'
    return Image.open(p).convert('RGBA')
def fit(src, size):
    bb = src.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb: src = src.crop(bb)
    w, h = size; s = min((w - 2) / src.width, (h - 2) / src.height)
    nw, nh = max(1, round(src.width * s)), max(1, round(src.height * s))
    out = Image.new('RGBA', size, (0, 0, 0, 0)); out.alpha_composite(src.resize((nw, nh), Image.LANCZOS), ((w - nw) // 2, (h - nh) // 2)); return out
notes = []
# ---- 1) banner cell
ss_sheet = SS + r'\banners\symbols%d.tga' % (dst_idx // 4 + 1); dc_sheet = DC + r'\banners\symbols%d.tga' % (src_idx // 4 + 1)
sh, ds = load_sheet(ss_sheet), load_sheet(dc_sheet); cb = cell_box(sh.size, dst_idx)
old_cell = sh.crop(cb); new_cell = ds.crop(cell_box(ds.size, src_idx)).resize((cb[2] - cb[0], cb[3] - cb[1]), Image.LANCZOS)
notes.append('banner cell: SS6.3 %s idx %d box %s <- D&C %s idx %d' % (os.path.basename(ss_sheet), dst_idx, cb, os.path.basename(dc_sheet), src_idx))
files = {}; copies = []; newf = []
# ---- 2) menu symbols
for d, pat in (('fe_buttons_24', 'symbol24_%s%s.tga'), ('fe_buttons_48', 'symbol48_%s%s.tga')):
    for s in ('', '_grey', '_roll', '_select'):
        sp = SS + r'\menu\symbols\%s\%s' % (d, pat % (SLOT, s)); dp = DC + r'\menu\symbols\%s\%s' % (d, pat % (SRC, s))
        if not os.path.exists(dp): dp = DC + r'\menu\symbols\%s\%s' % (d, pat % (SRC, ''))
        if not (os.path.exists(sp) and os.path.exists(dp)): notes.append('skip ' + sp); continue
        src = Image.open(dp).convert('RGBA')
        if s == '_grey' and '_grey' not in dp: src = src.convert('LA').convert('RGBA')
        files[sp] = fit(src, Image.open(sp).size)
fs80 = SS + r'\menu\symbols\fe_symbols_80\%s.tga' % SLOT
files[fs80] = fit(Image.open(DC + r'\menu\symbols\fe_buttons_48\symbol48_%s.tga' % SRC).convert('RGBA'), Image.open(fs80).size)
prev_old80 = Image.open(fs80).convert('RGBA')
# ---- 3) logos
def sprite(root, fn, name):
    t = open(root + r'\ui\%s.sd.xml' % fn, encoding='latin-1').read(); pages = re.findall(r'<page file="([^"]+)"', t)
    m = re.search(r'<sprite index="\d+" name="%s"\s+page="(\d+)"\s+left="(\d+)" right="(\d+)" top="(\d+)" bottom="(\d+)"' % name, t)
    pg, l, r, tp, bt = (int(x) for x in m.groups()); return pages[pg], (l, r, tp, bt)
jobs = []
for kind, fn, sn, bn in (('big', 'strategy', 'FACTION_LOGO_' + SLOT.upper(), 'FACTION_LOGO_' + SRC.upper()), ('small', 'shared', 'SMALL_FACTION_LOGO_' + SLOT.upper(), 'SMALL_FACTION_LOGO_' + SRC.upper())):
    spage, (sl, sr, st, sb) = sprite(SS, fn, sn); dpage, (dl, dr, dt, db) = sprite(DC, fn, bn)
    src = Image.open(DC + r'\ui\southern_european\interface\%s' % dpage).convert('RGBA').crop((dl, dt, dr + 1, db + 1))
    jobs.append((spage, (sl, st), src.resize((sr - sl + 1, sb - st + 1), Image.LANCZOS)))
logo_files = []
for pf in sorted({j[0] for j in jobs}):
    for c in CULT:
        for suf in ('', '_mouseover.tga'):
            p = SS + r'\ui\%s\interface\%s%s' % (c, pf, suf)
            if os.path.exists(p): logo_files.append(p)
fsym_src, fsym_dst = DC + r'\ui\faction_symbols\%s.tga' % SRC, SS + r'\ui\faction_symbols\%s.tga' % SLOT
fsym = Image.open(fsym_src).convert('RGBA'); osz = Image.open(fsym_dst).size
if fsym.size != osz: fsym = fsym.resize(osz, Image.LANCZOS)
files[fsym_dst] = fsym
# ---- 4) banners + captain cards (straight copies; sizes verified)
for rel_s, rel_d in ((r'\banners\textures\faction_banner_%s.texture', r'\banners\textures\faction_banner_%s.texture'), (r'\banners\textures\faction_banner_%s_trans.texture', r'\banners\textures\faction_banner_%s_trans.texture'),
                     (r'\banners\textures\royal_banner_%s.texture', r'\banners\textures\royal_banner_%s.texture'),
                     (r'\ui\captain banners\captain_card_%s.tga', r'\ui\captain banners\captain_card_%s.tga'), (r'\ui\captain banners\captain_card_%s_rebel.tga', r'\ui\captain banners\captain_card_%s_rebel.tga'),
                     (r'\ui\captain banners\captain_card_%s.tga', r'\ui\captain banners\dead\captain_card_%s.tga'),
                     (r'\ui\captain banners\captain_portrait_%s.tga', r'\ui\captain banners\captain_portrait_%s.tga'), (r'\ui\captain banners\captain_portrait_%s_rebel.tga', r'\ui\captain banners\captain_portrait_%s_rebel.tga')):
    s_, d_ = DC + rel_s % SRC, SS + rel_d % SLOT
    if not os.path.exists(s_): notes.append('no D&C source (skipped): ' + rel_s % SRC); continue
    if os.path.exists(d_) and s_.endswith('.tga') and Image.open(s_).size != Image.open(d_).size and abs(Image.open(s_).size[0] - Image.open(d_).size[0]) > 1:
        notes.append('size differs (skipped): %s' % rel_d % SLOT); continue
    copies.append((s_, d_))
# ---- strat flag
fcas = DC + r'\models_strat\symbol_%s.cas' % SRC
cas = open(fcas, 'rb').read(); oldp = ('textures\\#banner_symbol_%s.tga' % FLAG[1]).encode(); newp = ('textures\\#banner_symbol_%s.tga' % FLAG[0]).encode()
assert len(oldp) == len(newp) and cas.count(oldp) == 1, 'flag texture path not found exactly once'
flag_new = [SS + r'\models_strat\symbol_%s.cas' % FLAG[0], SS + r'\models_strat\textures\#banner_symbol_%s.tga' % FLAG[0], SS + r'\models_strat\textures\#banner_symbol_%s.tga.dds' % FLAG[0]]
# ---- preview
pv = Image.new('RGB', (3 * 300, 300), (90, 90, 90)); dr_ = ImageDraw.Draw(pv); x = 5
for lab, a_, b_ in (('banner cell', old_cell, new_cell), ('fe_symbols_80', prev_old80, files[fs80])):
    for k, im in enumerate((a_, b_)):
        bg = Image.new('RGBA', (120, 120), (255, 0, 255, 255)); bg.alpha_composite(im.resize((120, 120), Image.LANCZOS)); pv.paste(bg.convert('RGB'), (x + k * 130, 20))
    dr_.text((x, 3), lab + ' (old | new)', fill=(255, 255, 0)); x += 280
x = 5
for _, _, g in jobs:
    bg = Image.new('RGBA', g.size, (255, 0, 255, 255)); bg.alpha_composite(g); pv.paste(bg.convert('RGB'), (x, 160)); x += g.width + 10
pv.save(F2 + r'\prev_menu\dcart_%s.png' % KEY)
print('\n'.join(notes)); print('image files %d, sprite pages %d, plain copies %d, flag %s | standard_index %s -> %d' % (len(files), len(logo_files), len(copies), FLAG[0], std(SM, SLOT), dst_idx))
if not APPLY: print('[DRY RUN] preview prev_menu\\dcart_%s.png' % KEY); sys.exit()
# ---- apply
def backup(p):
    d = SNAP + '\\' + os.path.relpath(p, SS)
    if os.path.exists(p) and not os.path.exists(d): os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
def dxt5_with_mips(img):
    chunks = []; lv = img.copy()
    while True:
        tmp = os.environ['TEMP'] + r'\_lvl.dds'; lv.save(tmp, pixel_format='DXT5'); chunks.append(open(tmp, 'rb').read()[128:])
        if lv.width == 1 and lv.height == 1: break
        lv = lv.resize((max(1, lv.width // 2), max(1, lv.height // 2)), Image.BOX)
    return chunks
for p in list(files) + logo_files + [d for _, d in copies] + [ss_sheet, ss_sheet + '.dds', SM]: backup(p)
os.makedirs(SNAP, exist_ok=True)
for p, im in files.items(): im.save(p, compression=None)
for p in logo_files:
    suf = '_mouseover.tga' if p.endswith('_mouseover.tga') else ''
    pf = os.path.basename(p)[:-len(suf)] if suf else os.path.basename(p); im = Image.open(p).convert('RGBA')
    for jp, xy, g in jobs:
        if jp == pf:
            gg = g
            if suf:
                r_, g_, b_, a_ = g.split(); gg = Image.merge('RGBA', (*ImageEnhance.Brightness(Image.merge('RGB', (r_, g_, b_))).enhance(1.25).split(), a_))
            im.paste(gg, xy)
    im.save(p)
for s_, d_ in copies:
    if not os.path.exists(d_): newf.append(d_)
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_)
sh.paste(new_cell, cb[:2]); sh.save(ss_sheet, format='TGA', compression='raw')
dds = ss_sheet + '.dds'; h = bytearray(open(dds, 'rb').read(128))
if h[84:88] != b'DXT5': h = bytearray(open(SS + r'\banners\symbols5.tga.dds', 'rb').read(128))
ch = dxt5_with_mips(sh); struct.pack_into('<I', h, 12, sh.height); struct.pack_into('<I', h, 16, sh.width); struct.pack_into('<I', h, 20, len(ch[0])); struct.pack_into('<I', h, 28, len(ch))
open(dds, 'wb').write(bytes(h) + b''.join(ch))
open(flag_new[0], 'wb').write(cas.replace(oldp, newp)); open(flag_new[1], 'wb').close(); shutil.copy(DC + r'\models_strat\textures\#banner_symbol_%s.tga.dds' % FLAG[1], flag_new[2]); newf += flag_new
t = open(SM, 'rb').read().decode('latin-1')
t, k1 = re.subn(r'(?ms)(^faction\t+%s\b.*?^symbol\s+)\S+' % SLOT, lambda m: m.group(1) + 'models_strat/symbol_%s.cas' % FLAG[0], t, count=1)
if NEW_INDEX is not None: t, k2 = re.subn(r'(?ms)(^faction\t+%s\b.*?^standard_index\s+)\d+' % SLOT, lambda m: m.group(1) + str(NEW_INDEX), t, count=1)
open(SM, 'wb').write(t.encode('latin-1'))
open(NEWFILES, 'w', encoding='utf-8').write('\n'.join(newf))
print('APPLIED: symbol line %s, standard_index %s' % ('ok' if k1 else 'NOT FOUND', NEW_INDEX if NEW_INDEX is not None else 'unchanged'))
