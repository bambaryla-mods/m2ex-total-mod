import struct, collections
added = [l for l in open('snap_hell/added.txt', encoding='utf-8').read().split('\n') if l.endswith('.texture')]
c = collections.Counter(); odd = []
for p in added:
    d = open(p, 'rb').read(); magic = d[:4]
    if magic == b'DDS ':
        h, w = struct.unpack('<II', d[12:20]); fcc = d[84:88]; c[(fcc, w, h)] += 1
    else: c[('nodds', magic)] += 1; odd.append(p)
print(c.most_common(12)); print(odd[:5])
