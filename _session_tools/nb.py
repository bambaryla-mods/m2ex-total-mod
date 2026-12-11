import struct, json
B = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/data/world/maps/base/'
d = open(B + 'map_regions.tga', 'rb').read(); W, H = struct.unpack('<HH', d[12:16]); px = d[18 + d[0]:]
def p(x, y): o = (y * W + x) * 3; return (px[o + 2], px[o + 1], px[o])
h = open(B + 'map_heights.tga', 'rb').read(); HW, HH = struct.unpack('<HH', h[12:16]); hp = h[18 + h[0]:]
def ht(x, y): o = (y * HW + x) * 3; return hp[o + 1]
tiles = [(389,17),(392,17),(388,13),(388,21),(385,13),(385,10),(385,24),(355,40),(358,40),(354,36),(354,44),(351,33),(351,47),(348,34),(381,17),(378,17),(347,40),(344,40)]
for x, y in tiles:
    same = sum(1 for a in range(x - 2, x + 3) for b in range(y - 2, y + 3) if p(a, b) == p(x, y))
    hh = [ht(2 * x + i, 2 * y + j) for i in (-2, 0, 2) for j in (-2, 0, 2)]
    print((x, y), 'same5x5', same, 'height', min(hh), max(hh))
