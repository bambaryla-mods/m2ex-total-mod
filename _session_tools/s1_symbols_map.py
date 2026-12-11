import re, os, collections
from PIL import Image, ImageDraw, ImageFont
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS = B + r'\SS6.3\data'
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
def rd16(p): return open(p, 'rb').read().decode('utf-16')
names = {m.group(1).upper(): m.group(2).strip() for m in re.finditer(r'(?m)^\{(\w+)\}(.*)$', rd16(SS + r'\text\expanded.txt'))}
t = open(SS + r'\descr_sm_factions.txt', 'rb').read().decode('cp1252')
fac = []
for blk in re.split(r'(?m)^(?=faction\t)', t):
    m = re.match(r'faction\t+(\w+)', blk)
    if not m: continue
    si = re.search(r'(?m)^standard_index\s+(\d+)', blk)
    fac.append((m.group(1), int(si.group(1)) if si else None))
by_idx = collections.defaultdict(list)
for f, i in fac: by_idx[i].append(f)
def disp(f): return names.get(f.upper(), f).encode('ascii', 'replace').decode().replace('?', 'e')
QN = ['top-left', 'top-right', 'bottom-left', 'bottom-right']
print('%-14s %-34s %5s  %-14s %s' % ('slot', 'name', 'index', 'file', 'cell'))
for f, i in sorted(fac, key=lambda x: (x[1] if x[1] is not None else 99)):
    if i is None: print('%-14s %-34s  (none)' % (f, disp(f))); continue
    n = i // 4 + 1
    sh = os.path.join(SS, 'banners', 'symbols%d.tga' % n)
    sz = Image.open(sh).size if os.path.exists(sh) and os.path.getsize(sh) > 100 else None
    shared = ' (shared with %s)' % ', '.join(x for x in by_idx[i] if x != f) if len(by_idx[i]) > 1 else ''
    print('%-14s %-34s %5d  symbols%-7d %s%s  sheet %s' % (f, disp(f), i, n, QN[i % 4], shared, sz))
used = set(i for f, i in fac if i is not None)
free = [i for i in range(0, 40) if i not in used]
print('indexes not used by any faction (0-39):', free)
# annotated sheet
tiles = []
for n in range(1, 11):
    p = SS + r'\banners\symbols%d.tga' % n
    if os.path.exists(p) and os.path.getsize(p) > 100:
        tiles.append((n, Image.open(p).convert('RGBA')))
cell = 128
out = Image.new('RGBA', (5 * (cell * 2 + 12), 2 * (cell * 2 + 12)), (70, 70, 70, 255))
d = ImageDraw.Draw(out)
for k, (n, im) in enumerate(tiles):
    ox, oy = (k % 5) * (cell * 2 + 12), (k // 5) * (cell * 2 + 12)
    im2 = im.resize((cell * 2, cell * 2), Image.LANCZOS)
    out.alpha_composite(im2, (ox, oy))
    d.rectangle([ox, oy, ox + cell * 2 - 1, oy + cell * 2 - 1], outline=(255, 255, 0, 255))
    d.line([ox + cell, oy, ox + cell, oy + cell * 2], fill=(255, 255, 0, 255)); d.line([ox, oy + cell, ox + cell * 2, oy + cell], fill=(255, 255, 0, 255))
    for q in range(4):
        idx = (n - 1) * 4 + q
        who = ', '.join(by_idx.get(idx, [])) or '-'
        x = ox + (q % 2) * cell + 3; y = oy + (q // 2) * cell + 3
        d.rectangle([x - 2, y - 2, x + cell - 8, y + 24], fill=(0, 0, 0, 170))
        d.text((x, y), 'symbols%d #%d' % (n, idx), fill=(255, 255, 255, 255))
        d.text((x, y + 11), who[:20], fill=(120, 255, 120, 255))
out.convert('RGB').save(F + r'\banner_preview\symbols_labeled.png')
print('saved', F + r'\banner_preview\symbols_labeled.png')
