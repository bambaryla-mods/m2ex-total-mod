"""Writes SS6.3\\POLAND_SUBNATION_SCHOOLS.md: for each Poland sub-nation school (polish_nation, roman_nation, british_nation, burgher_nation building chains in export_descr_buildings.txt)
the units recruited there (recruit_pool lines with `factions { poland }`), with role, men, cost and core stats read from export_descr_unit.txt."""
import re, collections, os
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3'
edb = open(SS + r'\data\export_descr_buildings.txt', 'rb').read().decode('cp1252').split('\r\n')
edu = open(SS + r'\data\export_descr_unit.txt', 'rb').read().decode('cp1252').replace('\r\n', '\n')
B = {m.group(1).strip(): m.group(2) for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)', edu)}
def fld(b, k):
    m = re.search(r'(?m)^' + k + r'\s+([^\n;]*)', b); return m.group(1).strip() if m else ''
SCH = ['polish_nation', 'roman_nation', 'burgher_nation', 'british_nation']
LABEL = {'polish_nation': 'Polonus (polish_nation)', 'roman_nation': 'Roman (roman_nation)', 'burgher_nation': 'Burger (burgher_nation)', 'british_nation': 'British (british_nation)'}
cur = None; d = collections.defaultdict(list)
for l in edb:
    m = re.match(r'^building\s+(\S+)', l)
    if m: cur = m.group(1); continue
    m = re.match(r'^\s*recruit_pool\s+"([^"]+)"\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+requires\s+(.*)$', l)
    if m and cur in SCH and re.search(r'factions\s*\{[^}]*\bpoland\b', m.group(6)) and m.group(1) not in d[cur]: d[cur].append(m.group(1))
def row(n):
    b = B.get(n)
    if not b: return '| %s | ? | | | | | |' % n
    cat = (fld(b, 'category') + ' ' + fld(b, 'class')).strip()
    sd = fld(b, 'soldier') or fld(b, 'soldiers'); men = sd.split(',')[1].strip() if fld(b, 'soldier') else sd.split(',')[0].strip()
    cost = fld(b, 'stat_cost').split(',')[1].strip() if fld(b, 'stat_cost') else '?'
    sp = [x.strip() for x in fld(b, 'stat_pri').split(',')]; ar = [x.strip() for x in fld(b, 'stat_pri_armour').split(',')]
    wp = sp[5] if len(sp) > 5 else ''; kind = 'ranged' if wp in ('missile', 'thrown') else 'melee'
    atk = '%s/%s' % (sp[0], sp[1]) if len(sp) > 1 else ''; arm = '%s/%s/%s' % tuple(ar[:3]) if len(ar) > 2 else ''
    mor = fld(b, 'stat_mental').split(',')[0].strip()
    att = fld(b, 'attributes'); flag = []
    if 'general_unit' in att: flag.append('general bodyguard')
    if 'mercenary_unit' in att: flag.append('merc flag')
    return '| %s | %s %s | %s | %s | %s | %s | %s | %s |' % (n, cat, kind, men, cost, atk, arm, mor, ', '.join(flag))
out = ['# Poland sub-nation schools', '',
       'The four school buildings of the Poland slot (`polish_nation`, `roman_nation`, `burgher_nation`, `british_nation` in `export_descr_buildings.txt`) and the units each recruits (recruit lines `factions { poland }`).',
       'Stats are from `export_descr_unit.txt`: attack = attack/charge, armour = armour/defence skill/shield. Sorted by cost, so tier 1 = cheapest. Pick the tier-1 roster for each starting army from these lists.', '']
for s in SCH:
    out += ['## %s' % LABEL[s], '', '| Unit | Type | Men | Cost | Atk/Chg | Arm/Def/Shd | Morale | Notes |', '|---|---|---|---|---|---|---|---|']
    us = sorted(d[s], key=lambda n: (int(fld(B[n], 'stat_cost').split(',')[1]) if n in B and fld(B[n], 'stat_cost') else 0, n))
    out += [row(n) for n in us]; out.append('')
open(SS + r'\docs\POLAND_SUBNATION_SCHOOLS.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
if os.path.exists(SS + r'\EUROPEAN_ROSTER_BY_SUBFACTION.md'): os.remove(SS + r'\EUROPEAN_ROSTER_BY_SUBFACTION.md')
print({s: len(d[s]) for s in SCH})
