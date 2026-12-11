import re, collections
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\system.log.txt'
L = open(p, encoding='utf-8', errors='replace').read().split('\n')
msgs = collections.Counter()
lines = {}
for i, l in enumerate(L):
    m = re.search(r'Script Error in mods/SS6.3/data/world/maps/campaign/imperial_campaign/descr_strat.txt, at line (\d+), column (\d+)', l)
    if m and i + 1 < len(L):
        k = re.sub(r"'[^']*'|\d+", 'X', L[i + 1].strip())[:150]
        msgs[k] += 1
        lines.setdefault(k, []).append(int(m.group(1)))
print('descr_strat script errors by message:')
for k, v in msgs.most_common(15):
    print('  %4dx %s  e.g. lines %s' % (v, k, lines[k][:4]))
names = collections.Counter(re.search(r"Couldn't find name (.+?) in the names database", l).group(1) for l in L if "Couldn't find name" in l)
print('missing names:', len(names), list(names)[:25])
sub = collections.Counter()
for i, l in enumerate(L):
    m = re.search(r'New Character - Faction\((\w+)\) - subfaction\((\w+)\)', l)
    if m: sub[m.group(2)] += 1
print('rebel sub_faction characters created:', dict(sub))
print('fatal asserts after names:', collections.Counter(re.search(r'\[fatal\] (?:ASSERT FAILED: |ERROR: )?(src\\\S+)', l).group(1) for l in L if '[fatal]' in l and ('world.cpp' in l or 'character' in l or 'names' in l)).most_common(8))
