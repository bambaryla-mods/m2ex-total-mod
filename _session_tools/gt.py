import struct, json, collections
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\base'
d = open(B + '/map_ground_types.tga', 'rb').read(); W, H = struct.unpack('<HH', d[12:16]); o = 18 + d[0]; px = d[o:]
def g(x, y):
    q = (y * W + x) * 3; return (px[q + 2], px[q + 1], px[q])
tiles = [(381,17),(385,13),(385,21),(389,17),(378,17),(381,14),(381,20),(385,10),(385,24),(388,13),(388,21),(392,17),(382,11),(382,23),(367,50),(371,46),(371,54),(375,50),(364,50),(367,47),(367,53),(371,43),(371,57),(374,46),(374,54),(378,50),(368,44),(347,40),(351,36),(351,44),(355,40),(344,40),(347,37),(351,33),(351,47),(354,36),(354,44),(358,40),(348,34)]
print(W, H, collections.Counter(g(2 * x, 2 * y) for x, y in tiles).most_common(8))
RT = json.load(open('region_table.json'))
print('settlements', collections.Counter(g(2 * x, 2 * y) for n, o_, l, x, y in RT).most_common(8))
print('all map', collections.Counter(g(x, y) for y in range(0, H, 3) for x in range(0, W, 3)).most_common(12))
for n, o_, l, x, y in RT:
    if n in ('Mecca', 'Medina', 'Tayma'): print(n, x, y, g(2 * x, 2 * y), collections.Counter(g(2 * a, 2 * b) for a in range(x - 8, x + 9) for b in range(y - 8, y + 9)).most_common(6))
