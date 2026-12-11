import re, collections
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\system.log.txt'
L = open(p, encoding='utf-8', errors='replace').read().split('\n')
start = next(i for i, l in enumerate(L) if l.startswith('08:47:19') or l.startswith('08:47:2'))
c = collections.Counter()
first = {}
for i, l in enumerate(L[start:], start):
    m = re.match(r'^(\d\d:\d\d:\d\d)\.\d+ \[([^\]]+)\] \[([^\]]+)\] (.*)', l)
    if not m or 'DEPLOY-DIAG' in l:
        continue
    key = (m.group(2), m.group(3), re.sub(r'\d+', 'N', m.group(4))[:110])
    c[key] += 1
    first.setdefault(key, (m.group(1), i))
for k, v in c.most_common(30):
    print('%6dx %s %-8s %-6s %s' % (v, first[k][0], k[0][:18], k[1], k[2]))
print('total lines after start:', len(L) - start)
for key in ('link_faction_ai', 'campaign', 'unit_db', 'recruit', 'Faction', 'trait', 'ancillar', 'portrait'):
    hits = [l for l in L[start:] if key in l and 'DEPLOY' not in l][:3]
    print(key, '->', [h[:150] for h in hits])
