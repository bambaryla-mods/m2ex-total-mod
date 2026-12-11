import re, struct, json
SSD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\base'
def tga(p):
    b = open(p, 'rb').read()
    w, h = struct.unpack('<HH', b[12:16])
    return w, h, b[18 + b[0]:], b[16]
W, H, PIX, bpp = tga(SSD + r'\map_regions.tga')
HW, HH, HT, hbpp = tga(SSD + r'\map_heights.tga')
FW, FH, FT, fbpp = tga(SSD + r'\map_features.tga')
rt = [re.sub(r';.*', '', l).strip() for l in open(SSD + r'\descr_regions.txt', encoding='latin-1').read().split('\n')]
rt = [l for l in rt if l]
LAND = {}
i = 0
while i + 4 < len(rt):
    if rt[i].endswith('_Province') and re.match(r'^\d+\s+\d+\s+\d+$', rt[i + 4]):
        LAND[tuple(int(v) for v in rt[i + 4].split())] = rt[i]
        i += 5
    else:
        i += 1
def reg(x, y):
    o = (y * W + x) * 3
    c = (PIX[o + 2], PIX[o + 1], PIX[o])
    if c == (0, 0, 0): return 'SETTLE'
    if c == (255, 255, 255): return 'PORT'
    return LAND.get(c, 'sea')[:6]
def hv(x, y):
    return HT[((2 * y + 1) * HW + 2 * x + 1) * 3 + 2]
def feat(x, y):
    o = (y * FW + x) * (fbpp // 8)
    return tuple(FT[o:o + fbpp // 8])
def show(cx, cy, r=3):
    print('around', cx, cy)
    for y in range(cy - r, cy + r + 1):
        print('  y=%d ' % y + ' '.join('%s/%03d' % (reg(x, y)[:5].ljust(5), hv(x, y)) for x in range(cx - r, cx + r + 1)))
show(133, 183)
print('known-good heir tiles:')
for nm, (x, y) in (('Thorin', (116, 280)), ('Ori', (242, 138)), ('Dain', (116, 281))):
    print(' ', nm, (x, y), reg(x, y), 'h', hv(x, y), 'feat', feat(x, y))
print('Grain (bad) (133,182):', reg(133, 182), 'h', hv(133, 182), 'feat', feat(133, 182))
print('Bern settle (133,183):', reg(133, 183), 'h', hv(133, 183), 'feat', feat(133, 183))
