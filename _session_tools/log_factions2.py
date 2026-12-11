import re, collections
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\system.log.txt'
L = open(p, encoding='utf-8', errors='replace').read().split('\n')
reg = collections.OrderedDict()
chars = collections.OrderedDict()
first = {}
for i, l in enumerate(L):
    m = re.search(r'attaching region (.+?)\((\d+)\) to faction\((\w+)\)', l)
    if m:
        reg.setdefault(m.group(3), []).append(m.group(1)); first.setdefault(m.group(3), i)
    m = re.search(r'New Character - Faction\((\w+)\) named character\((.+?)\)', l)
    if m:
        chars.setdefault(m.group(1), []).append(m.group(2)); first.setdefault(m.group(1), i)
fs = sorted(set(reg) | set(chars), key=lambda f: first[f])
for f in fs:
    print('%-15s first@%-6s regions=%-3d chars=%-3d %s' % (f, first[f], len(reg.get(f, [])), len(chars.get(f, [])), (', '.join(reg.get(f, [])[:4]))))
for i, l in enumerate(L):
    if re.search(r'has no faction leader|always be a slave|listed as present', l):
        print(i, l.strip()[:90])
        break
# slave creation context
idx = [i for i, l in enumerate(L) if 'Faction(slave)' in l]
print('slave events:', idx[:3], '...', len(idx))
