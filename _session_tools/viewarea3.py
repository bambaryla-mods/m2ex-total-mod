import struct
from PIL import Image, ImageDraw
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\base'
exec(open('viewarea2.py').read().split('tiles =')[0].split("B = ")[0])
def img(p):
    d = open(p, 'rb').read(); W, H = struct.unpack('<HH', d[12:16]); n = d[16] // 8; o = 18 + d[0]; px = d[o:]
    im = Image.new('RGB', (W, H))
    for y in range(H):
        for x in range(W):
            q = (y * W + x) * n; im.putpixel((x, y), (px[q + 2], px[q + 1], px[q]))
    return im
for nm in ('map_ground_types', 'map_heights', 'map_climates'):
    d = open(B + '\' + nm + '.tga', 'rb').read(); print(nm, struct.unpack('<HH', d[12:16]), d[16])
