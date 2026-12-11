import struct, re
from PIL import Image, ImageDraw
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\base'
def load(p):
    d = open(p, 'rb').read(); W, H = struct.unpack('<HH', d[12:16]); bpp = d[16]; o = 18 + d[0]; return W, H, bpp // 8, d[o:]
W, H, n, px = load(B + r'\map_regions.tga')
im = Image.new('RGB', (W, H))
for y in range(H):
    for x in range(W):
        o = (y * W + x) * n; im.putpixel((x, H - 1 - y if False else y), (px[o + 2], px[o + 1], px[o]))
im.save('prev_menu/regions_full.png'); print(W, H)
