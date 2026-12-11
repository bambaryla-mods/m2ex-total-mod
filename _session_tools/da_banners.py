"""Dol Amroth (slot aragon) banner set from D&C denmark + Woodland Realm (mongols) banner-cell fix.
 1. banners\\textures\\faction_banner_aragon(.texture/_trans) <- D&C faction_banner_denmark
 2. ui\\captain banners\\captain_card/portrait_aragon(+_rebel, dead\\) <- D&C captain_*_denmark
 3. models_strat\\textures\\#banner_symbol_aragon.tga.dds <- D&C #banner_symbol_denmark.tga.dds
 4. mongols standard_index 29 -> 4 (cell #29 gave the rebels' crossed-swords fallback), D&C mongols glyph pasted into cell #4 (symbols2, 128 px cells)
 NOT done: royal_banner_aragon (D&C has no royal banner for Dol Amroth).
usage: python da_banners.py [--apply] [--restore]   (backup: snap_da_banners)"""
import os, re, shutil, struct, sys
from PIL import Image
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
SNAP = F2 + r'\snap_da_banners'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for r, _, fs in os.walk(SNAP):
        for f in fs:
            p = os.path.join(r, f); shutil.copy(p, SS + '\\' + os.path.relpath(p, SNAP))
    print('restored'); sys.exit()

COPIES = [
    (r'\banners\textures\faction_banner_denmark.texture', r'\banners\textures\faction_banner_aragon.texture'),
    (r'\banners\textures\faction_banner_denmark_trans.texture', r'\banners\textures\faction_banner_aragon_trans.texture'),
    (r'\ui\captain banners\captain_card_denmark.tga', r'\ui\captain banners\captain_card_aragon.tga'),
    (r'\ui\captain banners\captain_card_denmark_rebel.tga', r'\ui\captain banners\captain_card_aragon_rebel.tga'),
    (r'\ui\captain banners\captain_card_denmark.tga', r'\ui\captain banners\dead\captain_card_aragon.tga'),
    (r'\ui\captain banners\captain_portrait_denmark.tga', r'\ui\captain banners\captain_portrait_aragon.tga'),
    (r'\ui\captain banners\captain_portrait_denmark_rebel.tga', r'\ui\captain banners\captain_portrait_aragon_rebel.tga'),
    (r'\models_strat\textures\#banner_symbol_denmark.tga.dds', r'\models_strat\textures\#banner_symbol_aragon.tga.dds'),
]
problems = []
for s, d in COPIES:
    sp, dp = DC + s, SS + d
    if not os.path.exists(sp): problems.append('missing source ' + s); continue
    if not os.path.exists(dp): problems.append('missing target ' + d); continue
    if s.endswith('.tga') and Image.open(sp).size != Image.open(dp).size:
        a, b = Image.open(sp).size, Image.open(dp).size
        if abs(a[0] - b[0]) > 1 or a[1] != b[1]: problems.append('size differs %s %s vs %s' % (s, a, b))
        else: print('   note: 1px width difference, same as other factions\' cards')
    print('copy %-62s -> %s  (%d -> %d bytes)' % (s[1:], d[1:], os.path.getsize(sp), os.path.getsize(dp)))
for p in problems: print('PROBLEM:', p)
if problems: sys.exit(1)

# ---- mongols banner cell ----
def std(path, fac):
    t = open(path, 'rb').read().decode('latin-1')
    m = re.search(r'(?ms)^faction\s+%s\b.*?^standard_index\s+(\d+)' % fac, t)
    return int(m.group(1))
dc_idx = std(DC + r'\descr_sm_factions.txt', 'mongols')
cur_idx = std(SS + r'\descr_sm_factions.txt', 'mongols')
print('mongols standard_index now', cur_idx, '-> 4 ; D&C mongols art from cell', dc_idx)
sheet_dc = Image.open(DC + r'\banners\symbols%d.tga' % (dc_idx // 4 + 1)).convert('RGBA')
w, h = sheet_dc.size; cw, ch = w // 2, h // 2; k = dc_idx % 4
art = sheet_dc.crop(((k % 2) * cw, (k // 2) * ch, (k % 2) * cw + cw, (k // 2) * ch + ch))
sheet2 = Image.open(SS + r'\banners\symbols2.tga').convert('RGBA')
assert sheet2.size == (256, 256)
cell_old = sheet2.crop((0, 0, 128, 128))
sheet2.paste(art.resize((128, 128), Image.LANCZOS), (0, 0))
if not APPLY:
    pv = Image.new('RGB', (128 * 3 + 20, 128 + 10), (120, 120, 120))
    for i, im in enumerate((cell_old, art.resize((128, 128)))):
        bg = Image.new('RGBA', (128, 128), (140, 140, 140, 255)); bg.alpha_composite(im); pv.paste(bg.convert('RGB'), (5 + i * 133, 5))
    pv.save(F2 + r'\prev_menu\da_banners_cell4.png')
    print('[DRY RUN] nothing written'); sys.exit()

# ---- apply ----
for s, d in COPIES:
    dp = SS + d; bk = SNAP + d
    if not os.path.exists(bk): os.makedirs(os.path.dirname(bk), exist_ok=True); shutil.copy(dp, bk)
for rel in (r'\banners\symbols2.tga', r'\banners\symbols2.tga.dds', r'\descr_sm_factions.txt'):
    bk = SNAP + rel
    if not os.path.exists(bk): os.makedirs(os.path.dirname(bk), exist_ok=True); shutil.copy(SS + rel, bk)
for s, d in COPIES: shutil.copy(DC + s, SS + d)
def dxt5_chunks(img):
    chunks = []; lv = img.copy()
    while True:
        tmp = os.environ['TEMP'] + r'\_lvl.dds'; lv.save(tmp, pixel_format='DXT5'); chunks.append(open(tmp, 'rb').read()[128:])
        if lv.width == 1 and lv.height == 1: break
        lv = lv.resize((max(1, lv.width // 2), max(1, lv.height // 2)), Image.BOX)
    return chunks
tga = SS + r'\banners\symbols2.tga'
sheet2.save(tga, format='TGA', compression='raw')
hdr = bytearray(open(SNAP + r'\banners\symbols2.tga.dds', 'rb').read(128))
assert hdr[84:88] == b'DXT5'
ch = dxt5_chunks(sheet2)
struct.pack_into('<I', hdr, 12, 256); struct.pack_into('<I', hdr, 16, 256); struct.pack_into('<I', hdr, 20, len(ch[0])); struct.pack_into('<I', hdr, 28, len(ch))
open(tga + '.dds', 'wb').write(bytes(hdr) + b''.join(ch))
sm = SS + r'\descr_sm_factions.txt'
t = open(sm, 'rb').read().decode('latin-1')
t, n = re.subn(r'(?ms)(^faction\s+mongols\b.*?^standard_index\s+)\d+', lambda m: m.group(1) + '4', t, count=1)
assert n == 1
open(sm, 'wb').write(t.encode('latin-1'))
print('APPLIED: %d files copied; symbols2 rewritten (%d bytes dds); mongols standard_index = 4' % (len(COPIES), os.path.getsize(tga + '.dds')))
