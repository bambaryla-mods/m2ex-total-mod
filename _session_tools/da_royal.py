"""Custom Dol Amroth royal banner (royal_banner_aragon.texture): cloth of royal_banner_sicily recoloured to Dol Amroth blue, tree removed,
white swan from D&C banners\\symbols3 (cell #9, the swan) in the centre. Poles/finials untouched.
usage: python da_royal.py [--apply] [--restore]   (backup: snap_da_royal; preview prev_menu\\da_royal.png)"""
import io, os, shutil, struct, sys
from PIL import Image, ImageFilter, ImageChops, ImageDraw
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
TEX = B + r'\SS6.3\data\banners\textures'
DCB = B + r'\Divide_and_Conquer\data\banners'
SNAP = F2 + r'\snap_da_royal'
TARGET = TEX + r'\royal_banner_aragon.texture'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\royal_banner_aragon.texture', TARGET); print('restored'); sys.exit()

def read_tex(n):
    b = open(TEX + '\\' + n + '.texture', 'rb').read()
    return b[:48], b[48:48 + 128], Image.open(io.BytesIO(b[48:])).convert('RGBA')
wrap_a, ddsh_a, aragon = read_tex('royal_banner_aragon')
_, _, base = read_tex('royal_banner_sicily')
W, H = base.size
assert (W, H) == (256, 256)

CLOTH_H = 132          # cloth rows 0..131; tail strip below (x < 145, y 132..171)
BAND_W = 24            # gold braided band on the left stays as is
BLUE = (14, 48, 118)
px = base.load()
rgb = base.convert('RGB'); lum = rgb.convert('L')
# 1) clean luminance: erase the dark tree (thin dark structures) while keeping the soft cloth shading
cloth_box = (BAND_W, 0, W, CLOTH_H)
region = lum.crop(cloth_box)
clean = region.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(7))
# keep the original (non-tree) shading where the original was bright enough
orig = region
merged = ImageChops.lighter(orig.filter(ImageFilter.GaussianBlur(1.5)), clean.filter(ImageFilter.GaussianBlur(0))) if False else clean
lum_clean = lum.copy(); lum_clean.paste(merged, cloth_box)
# tail strip (underside of the cloth): no tree, just recolour from its own luminance
tail_box = (0, CLOTH_H, 145, 172)
# 2) recolour: blue scaled by the shading (white cloth ~ 225 -> BLUE)
out = base.copy(); op = out.load(); lc = lum_clean.load(); a_ch = base.getchannel('A').load()
def tint(l):
    k = max(0.35, min(1.35, l / 215.0))
    return tuple(max(0, min(255, int(c * k))) for c in BLUE)
for y in range(0, 172):
    for x in range(0, W):
        inside_cloth = (y < CLOTH_H and x >= BAND_W)
        inside_tail = (y >= CLOTH_H and x < 145 and y < 172)
        if not (inside_cloth or inside_tail): continue
        r, g, b, a = px[x, y]
        if a == 0: continue
        # tail strip pixels that are black (unused atlas gaps) stay black
        if inside_tail and r + g + b < 60: continue
        l = lc[x, y]
        op[x, y] = tint(l) + (a,)
# 3) the swan (D&C symbols3 cell #9 = TR)
sh = Image.open(DCB + r'\symbols3.tga').convert('RGBA')
cw, ch = sh.size[0] // 2, sh.size[1] // 2
swan = sh.crop((cw, 0, cw * 2, ch))
bb = swan.getchannel('A').point(lambda v: 255 if v > 10 else 0).getbbox()
swan = swan.crop(bb)
target_h = 92
s = target_h / swan.height
swan = swan.resize((max(1, round(swan.width * s)), target_h), Image.LANCZOS)
cx, cy = BAND_W + (W - BAND_W - 18) // 2, CLOTH_H // 2        # centre of the visible cloth (right end tapers)
out.alpha_composite(swan, (cx - swan.width // 2, cy - swan.height // 2))
print('swan size', swan.size, 'placed at', (cx - swan.width // 2, cy - swan.height // 2))

# preview: old aragon | new | sicily base
pv = Image.new('RGB', (3 * 260, 260), (70, 70, 70))
for i, im in enumerate((aragon, out, base)):
    bg = Image.new('RGBA', (W, H), (255, 0, 255, 255)); bg.alpha_composite(im); pv.paste(bg.convert('RGB'), (i * 260, 0))
pv = pv.resize((pv.width * 2, pv.height * 2), Image.NEAREST)
os.makedirs(F2 + r'\prev_menu', exist_ok=True); pv.save(F2 + r'\prev_menu\da_royal.png')
if not APPLY:
    print('[DRY RUN] preview prev_menu\\da_royal.png (old aragon | new | sicily base)'); sys.exit()

def dxt5_chunks(img):
    chunks = []; lv = img.copy()
    while True:
        tmp = os.environ['TEMP'] + r'\_lvl.dds'; lv.save(tmp, pixel_format='DXT5'); chunks.append(open(tmp, 'rb').read()[128:])
        if lv.width == 1 and lv.height == 1: break
        lv = lv.resize((max(1, lv.width // 2), max(1, lv.height // 2)), Image.BOX)
    return chunks
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\royal_banner_aragon.texture'): shutil.copy(TARGET, SNAP + r'\royal_banner_aragon.texture')
ch_ = dxt5_chunks(out)
hdr = bytearray(ddsh_a)
assert hdr[84:88] == b'DXT5'
struct.pack_into('<I', hdr, 28, len(ch_))
data = wrap_a + bytes(hdr) + b''.join(ch_)
orig_size = os.path.getsize(SNAP + r'\royal_banner_aragon.texture')
print('new size', len(data), 'original', orig_size)
assert len(data) == orig_size
open(TARGET, 'wb').write(data)
print('APPLIED')
