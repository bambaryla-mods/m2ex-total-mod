import os, collections, struct
BS = chr(92)
added = [l for l in open('snap_hell/added.txt', encoding='utf-8').read().split('\n') if l]
cnt = collections.Counter(os.path.splitext(p)[1] for p in added); print(cnt)
spr = [p for p in added if p.endswith('.spr')]
c = collections.Counter(); 
for p in spr:
    d = open(p, 'rb').read(); c[(d[:16].hex(), len(d) > 0)] += 1
print(c.most_common(5))
tex = [p for p in added if p.endswith('.texture')]
z = [p for p in tex if os.path.getsize(p) == 0]; print('zero textures', len(z), z[:5])
