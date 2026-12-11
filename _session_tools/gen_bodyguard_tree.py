"""Draft the bodyguard tree (script/ss63/bodyguard_data.nut + bodyguard_tree_review.md).
Families come from script/ss63/recruit_groups.nut (what the Commonwealth can recruit). Units are split into 4 tiers
per family by cost then strength; tier t unlocks at career rank MIN_RANK[t-1]. Edit OVERRIDES to move a unit
(name -> tier, or name -> None to drop it) and re-run. The user reviews the .md.
"""
import re, io, os, sys
if __name__ == "__main__":
    print("retired 2026-11-29: the bodyguard grid is hand-written in bodyguard_lines.py")
    sys.exit(1)
ROOT = os.path.join(os.path.dirname(__file__), '..')
MIN_RANK = [1, 3, 4, 6]          # Military_Career_* level needed for tier 1..4 (1, 7, 12, 26 wins)
FAMILIES = [  # group id, trait/key, label, always selectable
    ('polonus', 'Polonus', 'Polonus', False), ('romanus', 'Romanus', 'Romanus', False),
    ('burgher', 'Burgensis', 'Burgher', False), ('british', 'Britonus', 'Britonus', False),
    ('european', 'European', 'European', False), ('dunedain', 'Dunedain', 'Dunedain', True),
    ('elves', 'Elven', 'Elven', True), ('dwarves', 'Dwarven', 'Dwarven', True), ('northmen', 'Northmen', 'Northmen', True)]
# 2026-11-14: the bg units were deleted; the regular versions go to tier 4 (user)
OVERRIDES = {'Heavy Hussars': 4, 'Reiksguard': 4, 'dismounted Reiksguard': 4, 'Kislev Grifon legio': 4,
             # 2026-11-21 (user): Cuirassiers bg / Pretorian Guard bg deleted, the regular units take their tier-4 place
             'Cuirassiers': 4, 'Pretorian Guard': 4, 'Privateer Hussars': 4,  # Privateer Hussars: keep tier 4 after the split shrank
             # 2026-11-21 (user): the native companies trained by the Britonus are not Britonus bodyguards
             'Dunedain Arquebusier Company': None, 'Elven Rifle Company': None, 'Northmen Bandolets': None,
             # 2026-11-21 (user): no foreign legionnaires or Legio Polonica in the Romanus tree
             'Northmen Legionnaires': None, 'Dunedain Legionnaires': None, 'Legio Polonica': None}
# tier 1 (cadet) = the ONE basic infantry unit of each family; the national ones are the starting bodyguards (cw_generals BODYGUARDS)
CADET = {'Polonus': 'Polish Swordsmen of Empire', 'Romanus': 'Roman Swordsmen of Empire', 'Burgensis': 'Swordsmen of Empire',
         'Britonus': 'British Swordsmen of Empire', 'European': 'European Sword Militia', 'Dunedain': 'Dunedain Foot Soldiers A',
         'Elven': 'Elven Light Infantry', 'Dwarven': 'Dwarven Militia Mix', 'Northmen': 'Northmen Foot Soldiers'}
DROP = {'Thunderers'}            # not noble-like

t = open(os.path.join(ROOT, 'data/export_descr_unit.txt'), encoding='latin-1').read()
g = open(os.path.join(ROOT, 'script/ss63/recruit_groups.nut'), encoding='utf8').read()
groups = {m.group(1): re.findall(r'"(\w+)"', m.group(2)) for m in re.finditer(r'\["([^"]+)"\] = \[([^\]]*)\]', g)}
# 2026-11-18 (user): the Commonwealth no longer RECRUITS European units, but keeps them as bodyguards for Native
# (ex-Renaissance) generals: the family = every European unit it still owns, not opened for everyone (always False)
for b in re.split(r'\n(?=type\s)', t):
    mt = re.match(r'type\s+(European .+)', b)
    if mt and re.search(r'ownership\s+[^\n]*commonwealth', b):
        groups[mt.group(1).strip()] = ['european']
info = {}
for b in re.split(r'\n(?=type\s)', t):
    mt = re.match(r'type\s+(.+)', b)
    if not mt or mt.group(1).strip() not in groups: continue
    n = mt.group(1).strip()
    if re.search(r'category\s+siege', b): continue
    cost = int(re.search(r'stat_cost\s+(\d+),\s*(\d+)', b).group(2))
    att = int(re.search(r'stat_pri\s+(\d+),\s*(\d+)', b).group(1)) + int(re.search(r'stat_pri\s+(\d+),\s*(\d+)', b).group(2)) // 2
    arm = re.search(r'stat_pri_armour\s+(\d+),\s*(\d+)', b)
    cat = re.search(r'category\s+(\w+)', b).group(1); cl = re.search(r'class\s+(\w+)', b).group(1)
    info[n] = dict(cost=cost, pow=att + int(arm.group(1)) + int(arm.group(2)), cat=cat, cl=cl)
out = {}
for gid, key, label, always in FAMILIES:
    names = [n for n, gs in groups.items() if n in info and n not in DROP and [x for x in gs if x != 'other'][:1] == [gid]
             or (n in info and n not in DROP and gid in gs and gs[0] == gid)]
    names = sorted(set(names))
    names = [n for n in names if not (not n.endswith(' bg') and n + ' bg' in names)]   # keep the bg variant only
    # strength = average of the unit's rank by cost and its rank by power (attack + armour + charge/2); cost alone put
    # strong cheap units (Knights of Origo: power 67, cost 2000) in tier 2 under expensive weak ones
    byc = sorted(names, key=lambda n: info[n]['cost']); byp = sorted(names, key=lambda n: info[n]['pow'])
    sc = {n: (byc.index(n) + byp.index(n)) / 2.0 for n in names}
    names.sort(key=lambda n: (sc[n], info[n]['pow']))
    cad = CADET[key]; assert cad in names, (key, cad)
    rest = [n for n in names if n != cad]
    k = len(rest); tiers = [[cad], [], [], []]
    for i, n in enumerate(rest):
        tiers[1 + min(2, i * 3 // k)].append(n)
    for n, tt in OVERRIDES.items():
        if n in names and n != CADET[key]:
            for tl in tiers:
                if n in tl: tl.remove(n)
            if tt: tiers[tt - 1].append(n)
    out[key] = (label, always, tiers)

nut = ['// GENERATED by _session_tools/gen_bodyguard_tree.py. Do not edit by hand (edit OVERRIDES there).',
       '// families: key -> { label, always, tiers = [[unit names]x4] }. minRank[t-1] = Military_Career_* level for tier t.',
       'return {', f'  minRank = {MIN_RANK}'.replace("'", ''), '  order = [' + ', '.join(f'"{k}"' for k in out) + ']', '  families = {']
for k, (label, always, tiers) in out.items():
    nut.append(f'    {k} = {{ label = "{label}", always = {"true" if always else "false"}, tiers = [')
    for tl in tiers:
        nut.append('      [' + ', '.join(f'"{n}"' for n in tl) + '],')
    nut.append('    ] }')
nut += ['  }', '}']
open(os.path.join(ROOT, 'script/ss63/bodyguard_data.nut'), 'w', encoding='utf8').write('\n'.join(nut) + '\n')
md = ['# Bodyguard tree (draft)\n', f'Tier unlock ranks (Military_Career_* level): {MIN_RANK} . A change costs 1000 x target tier.\n']
for k, (label, always, tiers) in out.items():
    md.append(f'\n## {label}{" (always selectable)" if always else ""}\n')
    for i, tl in enumerate(tiers):
        md.append(f'- **Tier {i+1}**: ' + '; '.join(f"{n} ({info[n]['cat']}/{info[n]['cl']}, cost {info[n]['cost']}, power {info[n]['pow']})" for n in tl))
open(os.path.join(ROOT, '_session_tools/bodyguard_tree_review.md'), 'w', encoding='utf8').write('\n'.join(md) + '\n')
print('ok', {k: [len(x) for x in v[2]] for k, v in out.items()})
