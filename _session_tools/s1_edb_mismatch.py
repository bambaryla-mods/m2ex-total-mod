import re, collections, sys
g = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
L = open(g + r'\system.log.txt', encoding='utf-8', errors='replace').read().split('\n')
pairs = collections.Counter()
lines = collections.defaultdict(list)
for i, l in enumerate(L):
    m = re.match(r'unit\((.+?)\) does not match up to the ownership for faction\((\w+)\)', l.strip())
    if m:
        pairs[(m.group(1), m.group(2))] += 1
        pm = re.search(r'at line (\d+)', L[i - 1]) if i else None
        if pm: lines[(m.group(1), m.group(2))].append(int(pm.group(1)))
print('mismatch pairs:', len(pairs), '| total:', sum(pairs.values()))
for k, v in pairs.most_common():
    print('%4d  %-30s %-10s e.g. lines %s' % (v, k[0], k[1], lines[k][:4]))
other = collections.Counter(re.sub(r"\d+", 'N', l.strip())[:120] for l in L if 'export_descr_buildings' in l and 'at line' in l)
print('EDB script errors:', sum(other.values()))
