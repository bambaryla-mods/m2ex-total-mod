"""Cost + availability pass for the special mercenaries (Dunedain / Elven / Dwarven / Northmen mixes, Thunderers, ork mercs).
 - EDU stat_cost: the silly prices (3000, 6000 ...) get a sensible tier price (cost and custom cost; upkeep capped to ~20% of the price when it was a silly one).
 - descr_mercenaries pool lines of these units: cost = that price; max / replenish / initial by tier: cheap troops refill fast and come in numbers, elites are few and refill slowly.
   tier by price: <300 levy (max 4, 0.20-0.50, init 2) | <500 line (max 3, 0.12-0.35, init 2) | <800 heavy (max 2, 0.06-0.18, init 1) | <1100 elite (max 1, 0.03-0.08, init 0) | else (max 1, 0.02-0.05, init 0)
   cavalry is one tier scarcer than infantry of the same price.
Idempotent; run after gen_merc_rework.py. usage: python gen_merc_costs.py [--apply]"""
import re, sys
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
PRICE = {'Dunedain Foot Archers': 225, 'Dunedain Foot Soldiers A': 200, 'Dunedain Foot Soldiers B': 350, 'Dunedain Heavy Archers': 700, 'Dunedain Heavy Cavalry A': 600, 'Dunedain Heavy Cavalry B': 950, 'Dunedain Heavy Infantry A': 500,
         'Dunedain Heavy Infantry B': 650, 'Elven Archers': 250, 'Elven Heavy Archers': 800, 'Elven Heavy Infantry A': 900, 'Elven Heavy Infantry B': 600, 'Elven Heavy Infantry C': 1000, 'Elven Light Infantry': 300,
         'Dwarven Archers Mix': 450, 'Dwarven Crossbowmen Mix': 450, 'Dwarven Guardians Mix': 900, 'Dwarven Hammerguard Mix': 1100, 'Dwarven Line Infantry Mix': 550, 'Dwarven Militia Mix': 225, 'Dwarven Shieldwall Mix': 650,
         'Dwarven Spear Militia Mix': 225, 'Dwarven Swordguard Mix': 1000, 'Dwarven Throwing Guard Mix': 700, 'Thunderers': 650, 'Northmen Foot Archers': 300, 'Northmen Foot Soldiers': 200, 'Northmen Heavy Cavalry': 700,
         'Northmen Heavy Infantry A': 800, 'Northmen Heavy Infantry B': 550, 'Northmen Light Cavalry': 450,
         'Uruk-Hai Infantry': 250, 'Uruk-Hai Crossbow': 265, 'Uruk-Hai Pikemen': 265, 'Uruk Archers': 490, 'Mordor Orcs Super': 320, 'Morgul Uruks': 720, 'Goblin Spears Mercs': 470}
CAV = {'Dunedain Heavy Cavalry A', 'Dunedain Heavy Cavalry B', 'Northmen Heavy Cavalry', 'Northmen Light Cavalry'}
def tier(price, cav):
    t = 0 if price < 300 else 1 if price < 500 else 2 if price < 800 else 3 if price < 1100 else 4
    t = min(4, t + (1 if cav else 0))
    return [(4, '0.20 - 0.50', 2), (3, '0.12 - 0.35', 2), (2, '0.06 - 0.18', 1), (1, '0.03 - 0.08', 0), (1, '0.02 - 0.05', 0)][t]
def rd(p, enc): return open(p, 'rb').read().decode(enc)
EDU = SS + r'\export_descr_unit.txt'; MP = SS + r'\world\maps\campaign\imperial_campaign\descr_mercenaries.txt'
edu = rd(EDU, 'cp1252'); n_edu = [0]
def fix_unit(m):
    n = m.group(1).strip()
    if n not in PRICE: return m.group(0)
    def sc(q):
        v = [x.strip() for x in q.group(2).split(',')]; old = int(v[1]); new = PRICE[n]
        if old > 1200: v[2] = str(min(int(v[2]), max(60, int(new * 0.2 / 5) * 5)))
        v[1] = str(new)
        if int(v[5]) > new * 1.6 or old > 1200: v[5] = str(int(new * 1.4))
        n_edu[0] += 1
        return q.group(1) + ', '.join(v)
    return re.sub(r'(?m)^(stat_cost\s+)([^\r\n;]*)', sc, m.group(0))
edu2 = re.sub(r'(?ms)^type\s+(.+?)\r?\n.*?(?=^type\s|\Z)', fix_unit, edu)
mp = rd(MP, 'latin-1'); n_l = [0]
def fix_line(m):
    n = m.group(2).strip().rstrip(',')
    if n not in PRICE: return m.group(0)
    mx, rep, ini = tier(PRICE[n], n in CAV); n_l[0] += 1
    return '%s%s\t\t\texp %s cost %d replenish %s max %d initial %d%s' % (m.group(1), m.group(2), m.group(3), PRICE[n], rep, mx, ini, m.group(4))
mp2 = re.sub(r'(?m)^(\s*unit\s+)(.*?)\s+exp\s+(\d)\s+cost\s+\d+\s+replenish\s+[\d. -]+?\s+max\s+\d+\s+initial\s+\d+(.*)$', fix_line, mp)
print('EDU stat_cost lines set:', n_edu[0], '| pool lines set:', n_l[0])
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
open(EDU, 'wb').write(edu2.encode('cp1252')); open(MP, 'wb').write(mp2.encode('latin-1')); print('APPLIED')
