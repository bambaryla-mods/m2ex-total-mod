import re, sys, collections
BASE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign'
strat = open(BASE + r'\descr_strat.txt', 'rb').read().decode('cp1252')
merc = open(BASE + r'\descr_mercenaries.txt', 'rb').read().decode('cp1252')
pool_of = {}
for pm in re.finditer(r'(?m)^pool\s+(.+?)\s*\r?\n\s*regions\s+(.+?)\s*\r?\n', merc):
    for r in pm.group(2).split():
        pool_of[r] = pm.group(1)
owner = collections.defaultdict(list)
for fm in re.finditer(r'(?m)^faction\s+(\w+),.*?(?=^faction\s|\Z)', strat, re.S | re.M):
    fac = fm.group(1)
    for sm in re.finditer(r'(?m)^settlement\s*\r?\n\{\s*\r?\n\s*level\s+\w+\s*\r?\n\s*region\s+(\S+)', fm.group(0)):
        owner[fac].append(sm.group(1))
for fac, regs in owner.items():
    c = collections.Counter(pool_of.get(r + '_Province', pool_of.get(r, '?')) for r in regs)
    print(fac, dict(c))
