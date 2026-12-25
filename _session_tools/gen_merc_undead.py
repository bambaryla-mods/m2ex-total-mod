"""Mercenary pools for the Undead units (PLAN_NOVEMBER: basic undead in all regions, elite undead in European regions, Vampire Coast units in coast regions).
Only the Undead (ownership cumans) can hire them. Lines are tagged `;undead` so a re-run replaces them (no snapshot restore needed).
 basic (every pool): skeleton warriors / spearmen / archers, zombies, skeleton horsemen / horse archers, black knights
 elite (European pools): grave guards, tomb guards, mummies, ushabti, scorpion legion, barded black knights, crypt ghouls, the two Tomb engines
 coast (coast pools): the Vampire Coast gunner mobs, deck gunners, men o' bones, the two Vampire Coast engines
usage: python gen_merc_undead.py [--apply]
STALE since gen_merc_pools.py (2026-11-11, per-province pools): its pool names match nothing now and a run would wipe the
per-province stock. Since the horde split the ;undead lines are filtered per pool by `python -m horde_split.apply --mercs`."""
import re, sys
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\descr_mercenaries.txt'
BASIC = ['Undead Skeleton Warriors', 'Undead Skeleton Spearmen', 'Tomb Skeleton Warriors', 'Tomb Skeleton Spearmen', 'Tomb Skeleton Archers', 'Undead Zombies', 'Tomb Skeleton Horsemen', 'Tomb Skeleton Horse Archers', 'Undead Black Knights']
ELITE = ['Grave guard', 'Undead Grave Guard Greatswords', 'Undead Grave Guard Halberdiers', 'Tomb Guard', 'Tomb Guard Halberdiers', 'Tomb Mummies', 'Tomb Ushabti', 'Tomb Ushabti Great Bows', 'Tomb Scorpion Legion',
         'Undead Barded Black Knights', 'Undead Crypt Ghouls', 'Tomb Skull Catapult', 'Tomb Casket of Souls']
COAST = ['Wreck Zombie Gunners', 'Wreck Zombie Pistoleers', 'Wreck Zombie Firewater Mob', 'Wreck Deck Gunners', 'Wreck Men o Bones', 'Wreck Carronade', 'Wreck Queen Bess']
EUROPE = ['Scotland', 'Ireland', 'England_Wales', 'Scandinavia', 'Norway', 'Russia', 'Netherlands', 'Northern_Germany', 'Southern_Germany', 'Poland', 'Poland_Baltic', 'Prussia', 'France', 'Burgundy', 'Switzerland', 'West Balkans',
          'East Balkans', 'Spain', 'Pyrenaes', 'Northern_Italy', 'Sicily', 'Sardinia', 'East_Greece', 'West_Greece']
COASTAL = ['Scotland', 'Ireland', 'England_Wales', 'Scandinavia', 'Norway', 'Netherlands', 'Northern_Germany', 'Poland', 'Poland_Baltic', 'Prussia', 'France', 'Spain', 'Pyrenaes', 'Northern_Italy', 'Sicily', 'Sardinia', 'West Balkans',
           'East Balkans', 'East_Greece', 'West_Greece', 'Anatolia', 'Armenia', 'Crusaders_Path', 'Levant', 'Egypt', 'North_Africa', 'North_East_Africa', 'Persia', 'Steppes']
def rd(p, enc): return open(p, 'rb').read().decode(enc)
edu = rd(SS + r'\export_descr_unit.txt', 'cp1252').replace('\r\n', '\n')
cost = {}
for n in BASIC + ELITE + COAST:
    m = re.search(r'(?ms)^type\s+' + re.escape(n) + r'\s*\n(.*?)(?=^type\s|\Z)', edu); assert m, n
    cost[n] = int(re.search(r'(?m)^stat_cost\s+\d+,\s*(\d+)', m.group(1)).group(1))
def line(n):
    c = cost[n]
    if c < 300: mx, rep, ini = 5, '0.15 - 0.45', 2
    elif c < 500: mx, rep, ini = 3, '0.10 - 0.30', 1
    elif c < 1000: mx, rep, ini = 2, '0.05 - 0.15', 1
    else: mx, rep, ini = 1, '0.02 - 0.06', 0
    return '\tunit %s\t\t\texp 1 cost %d replenish %s max %d initial %d religions { evil }\t;undead' % (n, c, rep, mx, ini)
t = rd(P, 'latin-1'); NL = '\r\n' if '\r\n' in t else '\n'
L = [l for l in t.split(NL) if ';undead' not in l]; out = []; i = 0; stat = {'pools': 0, 'lines': 0}; seen = set()
while i < len(L):
    out.append(L[i]); m = re.match(r'^pool\s+(.+?)\s*$', L[i])
    if m:
        name = re.sub('_(Numenor|Elven|Dwarven|Northmen)$', '', m.group(1)); seen.add(name); out.append(L[i + 1]); i += 1      # lore-split pools (gen_merc_rework.py) use their base name
        units = BASIC + (ELITE if name in EUROPE else []) + (COAST if name in COASTAL else [])
        out += [line(n) for n in units]; stat['pools'] += 1; stat['lines'] += len(units)
    i += 1
print(stat, '| coastal/europe names not found:', [x for x in EUROPE + COASTAL if x not in seen])
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
open(P, 'wb').write(NL.join(out).encode('latin-1')); print('APPLIED')
