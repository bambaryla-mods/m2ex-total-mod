import re, collections
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\system.log.txt'
L = open(p, encoding='utf-8', errors='replace').read().split('\n')
print('lines', len(L), '| pack corrupt:', sum('is corrupt' in l for l in L), '| unit_db(1685):', sum('unit_db.cpp(1685)' in l for l in L), '| EDU script errors:', sum('export_descr_unit.txt, at line' in l for l in L))
c = collections.Counter()
ex = {}
for i, l in enumerate(L):
    if re.search(r'\[fatal\].*unit\.cpp\(1617\)', l):
        msg = ' | '.join(x.strip()[:170] for x in L[i + 1:i + 3] if 'at   src' not in x)
        k = re.sub(r'0x[0-9a-f]+|\d+', 'N', msg)[:200]
        c[k] += 1; ex.setdefault(k, msg)
for k, v in c.most_common(8):
    print(v, ex[k])
for i, l in enumerate(L):
    if 'unit.cpp(1617)' in l:
        print('\n'.join(x[:200] for x in L[i - 3:i + 6])); break
tm = collections.Counter(re.search(r'(.*?)(?: and | for )', x).group(1)[:90] for x in L if 'no texture specified' in x or 'There is no' in x and 'texture' in x)
print(tm.most_common(5))
