import struct
from PIL import Image, ImageDraw
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\base'
def img(p):
    d = open(p, 'rb').read(); W, H = struct.unpack('<HH', d[12:16]); n = d[16] // 8; o = 18 + d[0]; px = d[o:]
    im = Image.new('RGB', (W, H))
    for y in range(H):
        for x in range(W):
            q = (y * W + x) * n; im.putpixel((x, y), (px[q + 2], px[q + 1], px[q]))
    return im
tiles = [(381,17),(385,13),(385,21),(389,17),(378,17),(381,14),(381,20),(385,10),(385,24),(388,13),(388,21),(392,17),(382,11),(382,23),(367,50),(371,46),(371,54),(375,50),(364,50),(367,47),(367,53),(371,43),(371,57),(374,46),(374,54),(378,50),(368,44),(347,40),(351,36),(351,44),(355,40),(344,40),(347,37),(351,33),(351,47),(354,36),(354,44),(358,40),(348,34)]
box = (330, 0, 400, 70); S = 8
out = Image.new('RGB', ((box[2]-box[0])*S*2, (box[3]-box[1])*S), (0,0,0))
for k, p in enumerate((B + r'\map_regions.tga', B + r'\map_features.tga')):
    im = img(p) if k == 0 else img(p)
    c = im.crop(box).resize(((box[2]-box[0])*S, (box[3]-box[1])*S), Image.NEAREST); d = ImageDraw.Draw(c)
    for x, y in tiles: d.rectangle(((x-box[0])*S, (y-box[1])*S, (x-box[0])*S+S, (y-box[1])*S+S), outline=(255,255,255))
    out.paste(c, (k * (box[2]-box[0]) * S, 0))
out.save('prev_menu/arab_tiles.png'); print(out.size)
