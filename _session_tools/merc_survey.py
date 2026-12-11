import re, collections
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
CAMP = D + r'\world\maps\campaign\imperial_campaign'
strat = open(CAMP + r'\descr_strat.txt', 'r', encoding='latin-1').read().splitlines()
fac, owner = None, {}
cur_reg = None
for i, l in enumerate(strat):
    t = l.split(';')[0].strip()
    m = re.match(r'faction\s+(\w+)\s*,', t)
    if m:
        fac = m.group(1)
    m = re.match(r'region\s+(\S+)', t)
    if m and i > 0 and re.match(r'(level\s|settlement)', strat[i - 1].strip()) or (m and 'level' in ' '.join(x.strip() for x in strat[max(0, i - 3):i])):
        owner[m.group(1)] = fac
byfac = collections.defaultdict(list)
for r, f in owner.items():
    byfac[f].append(r)
mer = open(CAMP + r'\descr_mercenaries.txt', 'r', encoding='latin-1').read().splitlines()
pools = collections.OrderedDict()
cur = None
for l in mer:
    t = l.strip()
    m = re.match(r'pool\s+(.+)', t)
    if m:
        cur = m.group(1).strip(); pools[cur] = {'regions': [], 'units': 0}
    elif cur and t.startswith('regions'):
        pools[cur]['regions'] += t.split()[1:]
    elif cur and t.startswith('unit'):
        pools[cur]['units'] += 1
reg2pool = {}
for p, d in pools.items():
    for r in d['regions']:
        reg2pool.setdefault(r, []).append(p)
print('regions owned in descr_strat:', len(owner))
print('regions in several pools:', {r: p for r, p in reg2pool.items() if len(p) > 1})
print('regions in no pool:', sorted(r for r in owner if r not in reg2pool))
NAMES = {'sicily': 'Gondor', 'byzantium': 'Arnor', 'milan': 'Rohan', 'scotland': 'Dale', 'turks': 'Eriador', 'egypt': 'GreyHavens', 'mongols': 'Woodland', 'denmark': 'Lorien',
         'moors': 'Erebor', 'hungary': 'EredLuin', 'norway': 'KhazadDum', 'poland': 'Poland', 'portugal': 'Angmar', 'hre': 'MistyMtns', 'france': 'Isengard', 'england': 'MordorHordes',
         'papal_states': 'Mordor', 'spain': 'Harad', 'venice': 'Rhun', 'cumans': 'Evil', 'slave': 'REBELS'}
for f, regs in sorted(byfac.items(), key=lambda x: str(x[0])):
    if f == 'slave':
        continue
    print('%-13s %-12s %s' % (f, NAMES.get(f, ''), ', '.join('%s[%s]' % (r.replace('_Province', ''), '/'.join(reg2pool.get(r, ['-']))) for r in regs)))
print()
for p, d in pools.items():
    print('%-18s units=%-3d regions=%s' % (p, d['units'], ' '.join(r.replace('_Province', '') for r in d['regions'])))
print('rebel (slave) regions:', len(byfac['slave']))
