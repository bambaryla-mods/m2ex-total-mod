import re, collections
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\system.log.txt'
L = open(p, encoding='utf-8', errors='replace').read().split('\n')
out = collections.Counter()
for i, l in enumerate(L):
    if 'unit.cpp(1404)' in l or 'unit.cpp (1404)' in l:
        if i + 1 < len(L):
            out[L[i + 1].strip()[:240]] += 1
for k, v in out.most_common(40):
    print(v, k)
# also show first occurrence context
for i, l in enumerate(L):
    if 'unit.cpp(1404)' in l:
        print('\n'.join(x[:200] for x in L[i - 1:i + 4]))
        break
