"""Availability pass for ALL the other mercenary lines (Europa regiments + the old generic lines), same tiers as gen_merc_costs.py:
 cheap troops come in numbers and refill fast, elites are few and refill slowly; cavalry and siege engines are one tier scarcer than infantry of the same price.
 Prices stay as they are (pool line cost) except: a hire price above 1600 is capped at 1600. Fixes: inverted refill ranges (Gondor Spearmen 0.8 - 0.24 -> 0.08 - 0.24), absurdly wide refill ranges (0.02 - 0.4, 0.03 - 0.9) -> by tier.
 Skipped: ships (merc galley, corsair pirate ship), the Undead lines (;undead) and the units gen_merc_costs.py handles. Idempotent; run after gen_merc_costs.py. usage: python gen_merc_tier_all.py [--apply]"""
import re, sys
_s = open(__file__.replace('gen_merc_tier_all', 'gen_merc_costs'), encoding='utf-8').read()
exec(_s[:_s.index('def rd(')])                              # PRICE, CAV, tier
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
MP = SS + r'\world\maps\campaign\imperial_campaign\descr_mercenaries.txt'
edu = open(SS + r'\export_descr_unit.txt', 'rb').read().decode('cp1252').replace('\r\n', '\n')
cat = {}
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)', edu):
    c = re.search(r'(?m)^category\s+(\w+)', m.group(2)); cat[m.group(1).strip()] = c.group(1) if c else ''
SKIP = {'merc galley', 'corsair pirate ship'}
rx = re.compile(r'^(\s*unit\s+)(.*?)(\s+exp\s+\d\s+cost\s+)(\d+)(\s+replenish\s+)[\d.]+\s*-\s*[\d.]+(\s+max\s+)\d+(\s+initial\s+)\d+(.*)$')
mp = open(MP, 'rb').read().decode('latin-1'); n = [0, 0]; fixed = []
def fix(m):
    if ';undead' in m.group(0): return m.group(0)
    name = m.group(2).strip().rstrip(',')
    if name in SKIP or name in PRICE: return m.group(0)
    c = int(m.group(4)); capped = min(c, 1600)
    k = cat.get(name, ''); scarce = k in ('cavalry', 'siege')
    mx, rep, ini = tier(capped, scarce); n[0] += 1
    if capped != c: n[1] += 1; fixed.append((name, c))
    return '%s%s%s%d%s%s%s%d%s%d%s' % (m.group(1), m.group(2), m.group(3), capped, m.group(5), rep, m.group(6), mx, m.group(7), ini, m.group(8))
mp2 = rx.sub(fix, mp) if False else '\n'.join(rx.sub(fix, l) if rx.match(l.rstrip('\r')) else l for l in mp.split('\n'))
print('lines re-tiered:', n[0], '| prices capped at 1600:', sorted(set(fixed)))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
open(MP, 'wb').write(mp2.encode('latin-1')); print('APPLIED')
