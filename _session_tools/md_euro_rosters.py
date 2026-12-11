"""Writes SS6.3\\EUROPEAN_ROSTER_BY_SUBFACTION.md: the 27 European regiments, per sub-faction (Roman / Polonus / Burger / British), with the school (building chain) that recruits each one.
Sub-faction share = how many of the regiment's model variants (eu_<model>_<nation>) belong to the nations of that sub-faction (assumed mapping below)."""
import re, json, collections
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3'
SUB = {'Roman': ['sicily', 'milan', 'venice', 'aragon', 'spain', 'portugal'], 'Polonus': ['poland', 'hungary', 'lithuania'], 'Burger': ['hre', 'denmark', 'norway'], 'British': ['england', 'scotland', 'france']}
NATION = {n: s for s, ns in SUB.items() for n in ns}
plan = json.load(open(F2 + r'\euro_plan.json'))
edb = open(SS + r'\data\export_descr_buildings.txt', 'rb').read().decode('cp1252').split('\r\n')
school = collections.defaultdict(lambda: collections.OrderedDict())     # unit -> (building, level) -> first level order
cur = None; lvl = None
for l in edb:
    m = re.match(r'^building\s+(\S+)', l)
    if m: cur = m.group(1); continue
    m = re.match(r'^\s{4}(\w+)\s+\w+\s+requires', l)
    if m: lvl = m.group(1); continue
    m = re.match(r'^\s*recruit_pool\s+"(European [^"]+)"\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+requires\s+factions\s*\{\s*lithuania', l)
    if m and cur: school[m.group(1)].setdefault((cur, lvl), (m.group(2), m.group(5)))
def role_txt(u): return '/'.join(u['role'])
def nations_of(u):
    c = collections.Counter()
    for tier in u['tiers_n']:
        for mdl in tier:
            m = re.search(r'_(' + '|'.join(NATION) + r')$', mdl)
            if m: c[m.group(1)] += 1
    return c
rows = []
for u in plan:
    c = nations_of(u); sc = collections.Counter()
    for n, k in c.items(): sc[NATION[n]] += k
    tot = sum(sc.values()) or 1
    sch = collections.OrderedDict()
    for (b, lv) in school.get(u['name'], {}): sch.setdefault(b, []).append(lv)
    rows.append(dict(name=u['name'], role=role_txt(u), men=u['men'], cost=u['cost'], share={s: round(100 * sc[s] / tot) for s in SUB}, schools={b: lvs for b, lvs in sch.items()}, nations=sorted(c)))
out = ['# European regiments by sub-faction', '',
       'Generated from `euro_plan.json` (model variants) and `export_descr_buildings.txt` (recruit lines for Europa Individa / Poland).', '',
       '**Sub-faction mapping (my assumption, tell me if wrong)** - the share is the part of the regiment\'s model variants (`eu_<model>_<nation>`) that come from these nations:', '']
out += ['- **%s**: %s' % (s, ', '.join(n)) for s, n in SUB.items()]
out += ['', 'A unit appears under every sub-faction where its share is >= 25 %. "School" = the building chain (and levels) whose recruit lines list the unit. "Tier 1" = cheapest (cost column).', '']
for s in SUB:
    out += ['## %s' % s, '', '| Regiment | Role | Men | Cost | Share | School (building: levels) |', '|---|---|---|---|---|---|']
    for r in sorted([r for r in rows if r['share'][s] >= 25], key=lambda r: (r['cost'], r['name'])):
        out.append('| %s | %s | %d | %d | %d %% | %s |' % (r['name'], r['role'], r['men'], r['cost'], r['share'][s], '; '.join('%s: %s' % (b, ', '.join(lv)) for b, lv in r['schools'].items()) or '-'))
    out.append('')
out += ['## All 27 regiments (shares per sub-faction)', '', '| Regiment | Roman | Polonus | Burger | British | Nations |', '|---|---|---|---|---|---|']
for r in sorted(rows, key=lambda r: (r['cost'], r['name'])):
    out.append('| %s | %d | %d | %d | %d | %s |' % (r['name'], r['share']['Roman'], r['share']['Polonus'], r['share']['Burger'], r['share']['British'], ', '.join(r['nations'])))
open(SS + r'\EUROPEAN_ROSTER_BY_SUBFACTION.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print(len(rows), 'units;', sum(1 for r in rows if not r['schools']), 'without recruit lines')
