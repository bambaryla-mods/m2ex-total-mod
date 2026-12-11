"""Banner symbol sheets (banners\\symbolsN.tga + .tga.dds): give every changed faction its own correct cell, from D&C's banner art.
Cell index = standard_index; sheet = idx//4+1; order TL, TR, BL, BR.
usage: python banner_cells.py [--apply] [--restore]   (backup: snap_banner_cells; preview: prev_menu\\banner_cells.png)
Also moves mongols (Woodland) from the cell it shared with denmark (#8) to the free cell #29 (descr_sm_factions standard_index)."""
import os, re, shutil, struct, sys
from PIL import Image, ImageDraw
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
SNAP = F2 + r'\snap_banner_cells'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            p = os.path.join(r, f); shutil.copy(p, SS + '\\' + os.path.relpath(p, SNAP))
    print('restored'); sys.exit()

# SS6.3 faction -> (target cell, D&C faction providing the art)
SRC = {'venice': 'venice', 'sicily': 'sicily', 'milan': 'milan', 'papal_states': 'papal_states', 'egypt': 'saxons', 'scotland': 'scotland',
       'denmark': 'ireland', 'mongols': 'mongols', 'turks': 'normans', 'france': 'france', 'hre': 'hre', 'england': 'england', 'portugal': 'portugal',
       'byzantium': 'turks', 'moors': 'moors', 'cumans': 'aztecs', 'spain': 'spain', 'hungary': 'hungary', 'aragon': 'denmark', 'norway': 'norway'}
NEW_INDEX = {'mongols': 29}          # separated from denmark (#8)

def std(path):
    t = open(path, 'rb').read().decode('latin-1'); out = {}
    for blk in re.split(r'(?m)^(?=faction\s)', t):
        m = re.match(r'faction\s+(\w+)', blk); s = re.search(r'(?m)^standard_index\s+(\d+)', blk)
        if m and s: out[m.group(1)] = int(s.group(1))
    return out
ss_idx, dc_idx = std(SS + r'\descr_sm_factions.txt'), std(DC + r'\descr_sm_factions.txt')
for f, i in NEW_INDEX.items(): ss_idx[f] = i

def sheet_path(root, idx): return root + r'\banners\symbols%d.tga' % (idx // 4 + 1)
def cell_box(size, idx):
    w, h = size; cw, ch = w // 2, h // 2; k = idx % 4
    return ((k % 2) * cw, (k // 2) * ch, (k % 2) * cw + cw, (k // 2) * ch + ch)
def load_sheet(p):
    if os.path.getsize(p) == 0:
        dp = p + '.dds'
        return Image.open(dp).convert('RGBA')
    return Image.open(p).convert('RGBA')

sheets = {}   # sheet number -> current RGBA image (SS6.3), modified in place
cur_cells, new_cells = {}, {}
dc_sheets = {}
for f, g in SRC.items():
    ti, si = ss_idx[f], dc_idx[g]
    sn = ti // 4 + 1
    if sn not in sheets:
        sheets[sn] = load_sheet(sheet_path(SS, ti))
    sh = sheets[sn]
    dsn = si // 4 + 1
    if dsn not in dc_sheets: dc_sheets[dsn] = Image.open(sheet_path(DC, si)).convert('RGBA')
    ds = dc_sheets[dsn]
    cb = cell_box(sh.size, ti)
    cur_cells[f] = sh.crop(cb)
    src = ds.crop(cell_box(ds.size, si)).resize((cb[2] - cb[0], cb[3] - cb[1]), Image.LANCZOS)
    new_cells[f] = (sn, cb, src)
# preview
cols = 5
pv = Image.new('RGB', (cols * 270, ((len(SRC) + cols - 1) // cols) * 150), (90, 90, 90)); dr = ImageDraw.Draw(pv)
for i, f in enumerate(SRC):
    x, y = (i % cols) * 270, (i // cols) * 150
    dr.text((x + 4, y + 2), '%s  #%d%s <- D&C %s #%d' % (f, ss_idx[f], ' (new)' if f in NEW_INDEX else '', SRC[f], dc_idx[SRC[f]]), fill=(255, 255, 0))
    for k, im in enumerate((cur_cells[f], new_cells[f][2])):
        big = im.resize((120, 120), Image.LANCZOS); bg = Image.new('RGBA', (120, 120), (255, 0, 255, 255)); bg.alpha_composite(big)
        pv.paste(bg.convert('RGB'), (x + 4 + k * 130, y + 20))
os.makedirs(F2 + r'\prev_menu', exist_ok=True); pv.save(F2 + r'\prev_menu\banner_cells.png')
print('sheets touched:', sorted(sheets), '| cells:', len(SRC), '| preview prev_menu\\banner_cells.png (left = current, right = new; magenta = transparent)')
for f in SRC:
    print('  %-13s cell #%-2d sheet %d  alpha(new) min=%d' % (f, ss_idx[f], new_cells[f][0], new_cells[f][2].getchannel('A').getextrema()[0]))
if not APPLY:
    print('[DRY RUN]'); sys.exit()

# ---- apply ----
def dxt5_with_mips(img):
    w, h = img.size; chunks = []; lv = img.copy(); n = 0
    while True:
        tmp = os.environ['TEMP'] + r'\_lvl.dds'
        lv.save(tmp, pixel_format='DXT5')
        data = open(tmp, 'rb').read()[128:]
        chunks.append(data); n += 1
        if lv.width == 1 and lv.height == 1: break
        lv = lv.resize((max(1, lv.width // 2), max(1, lv.height // 2)), Image.BOX)
    return chunks
def write_dds(path, img, template):
    t = open(template, 'rb').read(128)
    if t[84:88] != b'DXT5':
        t = open(SNAP + r'\banners\symbols5.tga.dds', 'rb').read(128)
    chunks = dxt5_with_mips(img)
    h = bytearray(t)
    struct.pack_into('<I', h, 12, img.height); struct.pack_into('<I', h, 16, img.width)
    struct.pack_into('<I', h, 20, len(chunks[0])); struct.pack_into('<I', h, 28, len(chunks))
    open(path, 'wb').write(bytes(h) + b''.join(chunks))
def write_tga(path, img):
    img.save(path, format='TGA', compression='raw')   # uncompressed 32-bit

for sn in sorted(sheets):
    for suf in ('', '.dds'):
        p = SS + r'\banners\symbols%d.tga%s' % (sn, suf)
        d = SNAP + '\\' + os.path.relpath(p, SS)
        if os.path.exists(p) and not os.path.exists(d):
            os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
sm = SS + r'\descr_sm_factions.txt'
d = SNAP + r'\descr_sm_factions.txt'
if not os.path.exists(d):
    os.makedirs(SNAP, exist_ok=True); shutil.copy(sm, d)
for f, (sn, cb, src) in new_cells.items():
    sheets[sn].paste(src, cb[:2])
for sn, im in sheets.items():
    tga = SS + r'\banners\symbols%d.tga' % sn
    tmpl = tga + '.dds'
    write_tga(tga, im)
    write_dds(tmpl, im, tmpl)
    print('written sheet', sn, im.size)
t = open(sm, 'rb').read().decode('latin-1')
for f, i in NEW_INDEX.items():
    t, k = re.subn(r'(?ms)(^faction\s+%s\b.*?^standard_index\s+)\d+' % f, lambda m: m.group(1) + str(i), t, count=1)
    print('standard_index', f, '->', i, 'ok' if k else 'NOT FOUND')
open(sm, 'wb').write(t.encode('latin-1'))
print('APPLIED')
