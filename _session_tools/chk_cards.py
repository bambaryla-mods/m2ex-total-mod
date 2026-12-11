import os, struct, collections, glob
BS = chr(92)
R = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/data/ui'
added = [l for l in open('snap_hell/added.txt', encoding='utf-8').read().split('\n') if l.endswith('.tga') and '/ui/' in l.replace(BS, '/')]
print(len(added))
c = collections.Counter(); bad = []
for p in added:
    d = open(p, 'rb').read(); hdr = struct.unpack('<BBBHHBHHHHBB', d[:18]); c[(hdr[2], hdr[8], hdr[9], hdr[10])] += 1
    if len(d) < 100: bad.append(p)
print(c.most_common(10)); print('tiny', len(bad), bad[:3])
ref = glob.glob(R + '/units/*/#svartalf_hammerers.tga')[:1]
print(ref)
for p in ref:
    d = open(p, 'rb').read(); print(struct.unpack('<BBBHHBHHHHBB', d[:18]), len(d))
