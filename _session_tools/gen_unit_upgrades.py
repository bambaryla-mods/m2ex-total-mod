"""Draft the unit upgrade chains (script/ss63/unit_upgrade_data.nut + unit_upgrades_review.md).
Families = recruit_groups.nut groups (first non-'other' group of a unit). Within a family a unit belongs to a LINE:
  polearm (spearmen class, or halberd/axe/spear heavy foot), sword (other melee foot, incl. javelin-legions), bow, gun, cavalry.
Each line is sorted by strength (average of cost rank and power rank) and chained weakest -> strongest. A unit upgrades
to the NEXT unit in its line only. '... bg' bodyguard units are left out (bodyguards have their own window).
Edit OVERRIDES (name -> next name, or None to cut the link) and re-run; the user reviews the .md."""
import re, os
ROOT = os.path.join(os.path.dirname(__file__), '..')
FAMILIES = ['polonus', 'romanus', 'burgher', 'british', 'european', 'dunedain', 'elves', 'dwarves', 'northmen']
LINE_FIX = {'Dwarven Spear Militia Mix': 'polearm', 'Dwarven Militia Mix': 'polearm', 'Dwarven Archers Mix': 'bow', 'Dwarven Throwing Guard Mix': 'bow'}
OVERRIDES = {
    # polonus: nobles/knights lines start at the Nobles, they are not reached from the Empire swordsmen
    'Polish Swordsmen of Empire': 'Dismounted Polish Nobles',   # 2026-11-14
    'Dismounted Polish Nobles': 'Dismounted Polish Knights',
    'Dismounted Armored Clergy': None,
    'Polish Swordsmen of Empire mounted': 'Polish Nobles',   # 2026-11-14
    'Polish Nobles': 'Polish Knights',
    'Armored Clergy': None,
    'Polish Knights': 'Heavy Hussars',
    # burgher
    'Swordsmen of Empire': 'Swordsmen of Empire Hv',
    'Swordsmen of Empire Hv': 'Knights of origo',   # 2026-11-14
    'dismounted Reiksguard': None,
    'Knights of origo': 'dismounted Reiksguard',   # 2026-11-14
    'Northmen Bandolets': None,
    'Dunedain Arquebusier Company': None,
    'Swordsmen of Empire mounted': 'Swordsmen of Empire mounted Hv',
    'Swordsmen of Empire mounted Hv': 'Reiksguard',
    'Kislev Grifon legio': None,
    # dwarves: spear line, axe line, thrown-axe line; hammer/sword guard, crossbow and thunderers stand alone
    'Dwarven Spear Militia Mix': 'Dwarven Shieldwall Mix',
    'Dwarven Shieldwall Mix': None,
    'Dwarven Militia Mix': 'Dwarven Line Infantry Mix',
    'Dwarven Line Infantry Mix': 'Dwarven Guardians Mix',
    'Dwarven Guardians Mix': None,
    'Dwarven Archers Mix': 'Dwarven Throwing Guard Mix',
    'Dwarven Throwing Guard Mix': None,
    'Dwarven Hammerguard Mix': None,
    'Dwarven Swordguard Mix': None,
    'Dwarven Crossbowmen Mix': None,
    # european
    'European Spear Militia': 'European Spearmen',
    'European Spearmen': 'European Halberdiers',
    'European Halberdiers': None,
    'European Pikemen': 'European Landsknecht Pikemen',
    'European Landsknecht Pikemen': None,
    'European Axemen': None,
    'European Sword Militia': 'European Men-at-Arms',
    'European Men-at-Arms': 'European Foot Knights',
    'European Foot Knights': 'European Dismounted Knights',
    'European Dismounted Knights': None,
    'European Skirmishers': None,
    'European Two-Handed Swordsmen': None,
    'European Levy Archers': 'European Archers',
    'European Archers': 'European Longbowmen',
    'European Longbowmen': None,
    'European Crossbowmen': 'European Pavise Crossbowmen',
    'European Pavise Crossbowmen': None,
    'European Mounted Sergeants': 'European Feudal Knights',
    'European Feudal Knights': 'European Cavalry Retainers',
    'European Cavalry Retainers': 'European Mailed Knights',
    'European Mailed Knights': None,
    'European Horse Archers': None,
    'European Pistoliers': None,
    'European Mounted Crossbowmen': 'European Mounted Arquebusiers',
    'European Mounted Arquebusiers': None,
}
t = open(os.path.join(ROOT, 'data/export_descr_unit.txt'), encoding='latin-1').read()
g = open(os.path.join(ROOT, 'script/ss63/recruit_groups.nut'), encoding='utf8').read()
groups = {m.group(1): re.findall(r'"(\w+)"', m.group(2)) for m in re.finditer(r'\["([^"]+)"\] = \[([^\]]*)\]', g)}
info = {}
for b in re.split(r'\n(?=type\s)', t):
    mt = re.match(r'type\s+(.+)', b)
    if not mt: continue
    n = mt.group(1).strip()
    if n not in groups or n.endswith(' bg'): continue
    cat = re.search(r'category\s+(\w+)', b).group(1); cl = re.search(r'class\s+(\w+)', b).group(1)
    if cat == 'siege': continue
    pri = re.search(r'stat_pri\s+(\d+),\s*(\d+),\s*(\w+),[^,]*,[^,]*,\s*(\w+),\s*(\w+),\s*\w+,\s*(\w+)', b)
    if not pri: continue      # malformed stat line (Arnor Militia '2, 3 no'): ME protectorate units chain below
    att, chg, proj, atype, atech, wtech = int(pri.group(1)), int(pri.group(2)), pri.group(3), pri.group(4), pri.group(5), pri.group(6)
    arm = re.search(r'stat_pri_armour\s+(\d+),\s*(\d+)', b)
    cost = int(re.search(r'stat_cost\s+(\d+),\s*(\d+)', b).group(2))
    if cat == 'cavalry': line = 'cavalry'
    elif atech == 'missile_gunpowder': line = 'gun'
    elif atype == 'missile' and cl in ('missile', 'skirmish'): line = 'bow'
    elif cl == 'spearmen' or wtech in ('spear', 'axe') and cl == 'heavy' and proj == 'no': line = 'polearm'
    else: line = 'sword'
    fam = [x for x in groups[n] if x != 'other'][:1]
    if not fam: continue
    if n in LINE_FIX: line = LINE_FIX[n]
    info[n] = dict(fam=fam[0], line=line, cost=cost, pow=att + chg // 2 + int(arm.group(1)) + int(arm.group(2)))
fam_lines = []; nxt = {}; md = ['# Unit upgrade chains (draft)\n', 'Each unit upgrades to the next one in its line, inside its own family. Cost = 2 x the NEW unit\'s base cost.\n']
for f in FAMILIES:
    md.append(f'\n## {f}\n')
    for line in ['polearm', 'sword', 'bow', 'gun', 'cavalry']:
        us = [n for n, i in info.items() if i['fam'] == f and i['line'] == line]
        if not us: continue
        byc = sorted(us, key=lambda n: info[n]['cost']); byp = sorted(us, key=lambda n: info[n]['pow'])
        us.sort(key=lambda n: ((byc.index(n) + byp.index(n)) / 2.0, info[n]['pow']))
        for a, b2 in zip(us, us[1:]): nxt[a] = b2
for a, b2 in OVERRIDES.items():
    if b2 is None: nxt.pop(a, None)
    else: nxt[a] = b2

# ---- power pass (2026-11-22): the four nation schools chain by TIER from cw_tiers.py, replacing the lines above ----
# militia -> professional -> elite, same school, same role (fallback roles below), first unit of the table order.
# Spec: docs/features/2026-11-21-cw-power-pass.md Revision 2 ("Upgrades"). Min chevrons per TARGET tier = TIER_XP.
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cw_tiers import TIERS, TIER_ORDER
FAM_OF_SCHOOL = {'polonus': 'polonus', 'romanus': 'romanus', 'burgher': 'burgher', 'britonus': 'british'}
ROLE_FALLBACK = {'halberd': ['spear', 'sword'], 'spear': ['halberd', 'sword'], 'sword': ['halberd'],
                 'xbow': ['bow'], 'bow': ['xbow'], 'cav_missile': ['cav'], 'cav': ['cav_missile'], 'gun': []}
# never an upgrade target: other races' companies (user 2026-12-23: Thunderers are dwarves, no human unit becomes them)
NOT_A_TARGET = {'Thunderers', 'Elven Rifle Company'}
TIER_XP = {'prof': 4, 'elite': 7, 'royal': 7}
for n, (school, role, tier) in TIERS.items():
    blk = re.search(r'(?ms)^type\s+' + re.escape(n) + r'[ \t]*\r?$.*?(?=^type\s|\Z)', t)
    if blk:
        cost_ = int(re.search(r'stat_cost\s+(\d+),\s*(\d+)', blk.group(0)).group(2))
        info.setdefault(n, dict(line=role, cost=cost_, pow=0))
        info[n]['fam'] = FAM_OF_SCHOOL[school]
        info[n]['cost'] = cost_
for a in list(nxt):
    if a in TIERS or nxt[a] in TIERS:
        del nxt[a]
for n, (school, role, tier) in TIERS.items():
    i = TIER_ORDER.index(tier)
    if i + 1 >= len(TIER_ORDER):
        continue
    for nt in TIER_ORDER[i + 1:]:      # a missing professional (Britonus sword/spear/bow) skips straight to elite
        for r in [role] + ROLE_FALLBACK.get(role, []):
            cands = [m for m, (s2, r2, t2) in TIERS.items() if s2 == school and r2 == r and t2 == nt and m not in NOT_A_TARGET]
            if cands:
                nxt[n] = cands[0]
                break
        if n in nxt:
            break
tier_of = {n: v[2] for n, v in TIERS.items()}
# Native Protectorates (2026-11-24, plan Task 13): militia -> prof -> elite inside each nation, per role (same fallbacks,
# a missing professional skips to elite). Family "protectorate:<nation id>", so chains never cross nations.
LINE_OF = {'spear': 'polearm', 'halberd': 'polearm', 'sword': 'sword', 'bow': 'bow', 'xbow': 'bow', 'gun': 'gun',
           'cav': 'cavalry', 'cav_missile': 'cavalry', 'artillery': 'gun'}
try:
    import protectorate_build
    PU = protectorate_build.plan()['units']
except Exception as e:      # no protectorate units built yet
    print('protectorates skipped:', e); PU = []
try:                        # ME plan 4b: the Middle-earth protectorates' shared units
    _sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'me_build'))
    import me_prot_roster
    PU = PU + me_prot_roster.roster()['units']
except ImportError as e:
    print('ME protectorates skipped:', e)
# protectorate units added after the roster plan (its rosters JSON has one unit per slot): listed FIRST, so a tier's
# chain picks them over plan units that left the EDU (Outremer Pikes)
EXTRA_PROT = [
    dict(type='Outremer Light Archers', nation_id='jerusalem', role='bow', tier='militia'),   # 2026-12-07 user notes
    dict(type='Outremer Medium Spears', nation_id='jerusalem', role='spear', tier='prof'),    # 2026-12-07 user notes
]
PU = EXTRA_PROT + PU
for u in PU:
    blk = re.search(r'(?ms)^type\s+' + re.escape(u['type']) + r'[ \t]*\r?$.*?(?=^type\s|\Z)', t)
    if blk:
        info[u['type']] = dict(line=LINE_OF[u['role']], cost=int(re.search(r'stat_cost\s+(\d+),\s*(\d+)', blk.group(0)).group(2)),
                               pow=0, fam=f"protectorate:{u['nation_id']}")
        tier_of[u['type']] = u['tier']
for u in PU:
    i = TIER_ORDER.index(u['tier'])
    for nt in TIER_ORDER[i + 1:]:
        for r in [u['role']] + ROLE_FALLBACK.get(u['role'], []):
            c = [v['type'] for v in PU if v['nation_id'] == u['nation_id'] and v['role'] == r and v['tier'] == nt]
            if c:
                nxt[u['type']] = c[0]; break
        if u['type'] in nxt:
            break
assert all(info[a]['fam'] == info[b]['fam'] for a, b in nxt.items() if a in info and b in info
           and info[a]['fam'].startswith('protectorate:')), 'protectorate chain crosses nations'
# drop links whose ends have no cost/family any more (European units left the CW recruit groups 2026-11-18; review 2026-11-22)
nxt = {a: b2 for a, b2 in nxt.items() if a in info and b2 in info}
# markdown from the FINAL links (after OVERRIDES): every chain, from a unit nothing upgrades into, to its end
pre = set(nxt.values())
fmt = lambda n: f"{n} (c{info[n]['cost']} p{info[n]['pow']})"
md = md[:2]
for f in FAMILIES:
    md.append(f'\n## {f}\n')
    for line in ['polearm', 'sword', 'bow', 'gun', 'cavalry']:
        for n, i in info.items():
            if i['fam'] != f or i['line'] != line or n in pre: continue
            ch = [n]
            while ch[-1] in nxt: ch.append(nxt[ch[-1]])
            md.append(f'- **{line}**: ' + ' -> '.join(fmt(x) for x in ch) + ('' if len(ch) > 1 else '  (no upgrade)'))

# gate: unit -> list of alternatives, each a list of ESC_* event counters that must all be >= 1 for the Commonwealth to
# recruit it (from the recruit_pool lines of export_descr_buildings.txt). A unit with an ungated line is not listed.
gate = {}
targets = set(nxt.values())
alts = {}
for l in open(os.path.join(ROOT, 'data/export_descr_buildings.txt'), encoding='latin-1'):
    m = re.match(r'\s*recruit_pool\s+"([^"]+)"\s+.*?requires\s+(.*)', l)
    if not m or m.group(1) not in targets: continue
    req = m.group(2); fm = re.search(r'factions\s*\{([^}]*)\}', req)
    if not fm or 'commonwealth' not in [x.strip() for x in fm.group(1).split(',')]: continue
    if ' or ' in req: print('WARNING: "or" in pool line, check by hand:', l.strip()[:120])
    alts.setdefault(m.group(1), set()).add(tuple(sorted(set(re.findall(r'event_counter (ESC_\w+) 1', req)))))
for u, a in alts.items():
    if () not in a and u not in TIERS: gate[u] = sorted(a)   # tier units: "upgrade anywhere" (user, 2026-11-22)
out = ['// GENERATED by _session_tools/gen_unit_upgrades.py. Do not edit by hand (edit OVERRIDES there).',
       '// next: unit type -> the unit it upgrades to. cost: unit type -> base recruit cost. family: unit type -> family.',
       'return {', '  next = {']
out += [f'    "{a}" : "{b2}"' for a, b2 in nxt.items()]
out += ['  }', '  cost = {'] + [f'    "{n}" : {i["cost"]}' for n, i in info.items()] + ['  }', '  family = {'] + [f'    "{n}" : "{i["fam"]}"' for n, i in info.items()] + ['  }', '  gate = {']
out += ['    "%s" : [%s]' % (u, ', '.join('[' + ', '.join('"%s"' % e for e in a) + ']' for a in alts_)) for u, alts_ in sorted(gate.items())]
out += ['  }', '  tier = {'] + [f'    "{n}" : "{v}"' for n, v in tier_of.items()]
out += ['  }', '  minXp = {'] + [f'    "{k}" : {v}' for k, v in TIER_XP.items()] + ['  }', '}']
open(os.path.join(ROOT, 'script/ss63/unit_upgrade_data.nut'), 'w', encoding='utf8').write('\n'.join(out) + '\n')
open(os.path.join(ROOT, '_session_tools/unit_upgrades_review.md'), 'w', encoding='utf8').write('\n'.join(md) + '\n')
print('ok', len(nxt), 'links', len(info), 'units')
