import re, collections
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\system.log.txt'
L = open(p, encoding='utf-8', errors='replace').read().split('\n')
c = collections.Counter()
for i, l in enumerate(L):
    if re.search(r'\[fatal\].*unit\.cpp\(1406\)', l):
        m = re.search(r'There is no texture specified for model (\S+) and faction name (\S+)', L[i + 1])
        if m: c[(m.group(1), m.group(2))] += 1
for (mdl, fac), v in sorted(c.items()):
    print('%3d  %-34s %s' % (v, mdl, fac))
print('total', sum(c.values()))
others = collections.Counter(re.sub(r'\d+', 'N', l.strip())[:130] for i, l in enumerate(L) if re.search(r'\[(fatal|error)\]', l) and 'unit.cpp(1406)' not in l and 'DEPLOY' not in l)
for k, v in others.most_common(8): print(v, k)
