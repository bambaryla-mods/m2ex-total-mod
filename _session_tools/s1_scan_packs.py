import os, sys
g = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\packs'
needles = [b'final slavic_poland_diff', b'Final Slavic_poland_diff', b'final slavic_hungary_diff', b'final special heads_e_magyars_diff']
for f in sorted(os.listdir(g)):
    if not f.startswith('data_'):
        continue
    p = os.path.join(g, f)
    found = {n: 0 for n in needles}
    prev = b''
    with open(p, 'rb') as fh:
        while True:
            c = fh.read(64 * 1024 * 1024)
            if not c:
                break
            buf = prev + c
            low = buf.lower()
            for n in needles:
                found[n] += low.count(n.lower())
            prev = buf[-64:]
    print(f, {k.decode(): v for k, v in found.items() if k == k.lower()})
