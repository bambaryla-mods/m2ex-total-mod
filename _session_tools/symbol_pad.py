"""Banner symbol sheets (banners\\symbolsN.tga + .tga.dds, 2x2 cells): keep every emblem inside its own cell so mip-mapping / filtering does not bleed into the neighbouring cells.
 - each used cell: emblem bbox (alpha > 24) is scaled down (never up) and centred so it keeps a margin of 6% of the cell on every side
 - rebels (idx 28): the opaque white wolf background is made transparent first (flood fill from the corners)
usage: python symbol_pad.py [--apply] [--restore]   (backup: snap_symbolpad; preview prev_menu\\symbolpad.png)"""
import os, re, sys, shutil, struct
from PIL import Image, ImageDraw
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
BN = SS + r'\banners'; SNAP = F2 + r'\snap_symbolpad'
MARGIN = 0.06
if '--restore' in sys.argv:
    for f in os.listdir(SNAP): shutil.copy(SNAP + '\\' + f, BN + '\\' + f)
    print('restored'); sys.exit(0)
t = open(SS + r'\descr_sm_factions.txt', 'rb').read().decode('latin-1')
USED = sorted({int(m.group(2)) for m in re.finditer(r'(?ms)^faction\s+(\w+).*?^standard_index\s+(\d+)', t)})
def box(w, k): return ((k % 2) * w, (k // 2) * w, (k % 2) * w + w, (k // 2) * w + w)
def clear_white(c):
    px = c.load(); w, h = c.size; seen = set(); st = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    while st:
        x, y = st.pop()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h): continue
        r, g, b, a = px[x, y]
        if min(r, g, b) < 215: continue
        seen.add((x, y)); px[x, y] = (r, g, b, 0); st += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return c
def pad(cell, idx):
    w = cell.width
    if idx == 28: cell = clear_white(cell.copy())
    if idx == 14:                                                                       # stray yellow strip that bled in from the neighbouring cell
        cell = cell.copy(); ImageDraw.Draw(cell).rectangle((w - 5, 0, w, w), fill=(0, 0, 0, 0))
    bb = cell.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    if not bb: return cell, None
    m = max(2, round(w * MARGIN)); inner = w - 2 * m
    em = cell.crop(bb); s = min(1.0, inner / em.width, inner / em.height)
    if s >= 0.999 and min(bb[0], bb[1], w - bb[2], w - bb[3]) >= m and idx not in (14, 28): return cell, bb
    nw, nh = max(1, round(em.width * s)), max(1, round(em.height * s)); em = em.resize((nw, nh), Image.LANCZOS)
    out = Image.new('RGBA', cell.size, (0, 0, 0, 0)); out.alpha_composite(em, ((w - nw) // 2, (w - nh) // 2)); return out, bb
def dxt5_with_mips(img):
    chunks = []; lv = img.copy()
    while True:
        tmp = os.environ['TEMP'] + r'\_lvl.dds'; lv.save(tmp, pixel_format='DXT5'); chunks.append(open(tmp, 'rb').read()[128:])
        if lv.width == 1 and lv.height == 1: break
        lv = lv.resize((max(1, lv.width // 2), max(1, lv.height // 2)), Image.BOX)
    return chunks
APPLY = '--apply' in sys.argv
pv = Image.new('RGB', (8 * 136, 4 * 150), (110, 110, 110)); dr = ImageDraw.Draw(pv); changed = 0
for n in range(1, 9):
    p = BN + r'\symbols%d.tga' % n
    sh = Image.open(p).convert('RGBA'); w = sh.width // 2; touched = False
    for k in range(4):
        idx = (n - 1) * 4 + k
        c = sh.crop(box(w, k))
        if idx in USED:
            new, bb = pad(c, idx)
            if new is not c:
                sh.paste(new, box(w, k)[:2]); touched = True; changed += 1; c = new
        bg = Image.new('RGBA', (128, 128), (60, 60, 200, 255)); bg.alpha_composite(c.resize((128, 128), Image.LANCZOS))
        x = (idx % 8) * 136 + 4; y = (idx // 8) * 150 + 16; pv.paste(bg.convert('RGB'), (x, y)); dr.text((x, y - 13), str(idx), fill=(255, 255, 0))
    if touched and APPLY:
        os.makedirs(SNAP, exist_ok=True)
        for f in ('symbols%d.tga' % n, 'symbols%d.tga.dds' % n):
            if not os.path.exists(SNAP + '\\' + f): shutil.copy(BN + '\\' + f, SNAP + '\\' + f)
        sh.save(p, format='TGA', compression='raw')
        dds = p + '.dds'; h = bytearray(open(dds, 'rb').read(128)); assert h[84:88] == b'DXT5'
        ch = dxt5_with_mips(sh); struct.pack_into('<I', h, 12, sh.height); struct.pack_into('<I', h, 16, sh.width); struct.pack_into('<I', h, 20, len(ch[0])); struct.pack_into('<I', h, 28, len(ch))
        open(dds, 'wb').write(bytes(h) + b''.join(ch))
pv.save(F2 + r'\prev_menu\symbolpad.png')
print('cells changed:', changed, '| used indexes', len(USED)); print('APPLIED' if APPLY else '[DRY RUN]')
