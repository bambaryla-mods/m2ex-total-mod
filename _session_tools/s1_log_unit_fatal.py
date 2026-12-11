import re, collections
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\system.log.txt'
L = open(p, encoding='utf-8', errors='replace').read().split('\n')
idx = [i for i, l in enumerate(L) if re.search(r'unit\.cpp\(\d+\)', l) and 'fatal' in l]
print('unit.cpp fatal asserts:', len(idx))
seen = collections.Counter()
for i in idx:
    msg = ' | '.join(x.strip()[:200] for x in L[i:i + 3])
    key = re.sub(r'^\d\d:\d\d:\d\d\.\d+ ', '', msg)
    seen[key] += 1
for k, v in seen.most_common(15):
    print(v, k)
