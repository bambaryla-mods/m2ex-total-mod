"""Undead waves (slot cumans = The Undead Scourge): user design 2026-10-21.
 Recurring waves every 30 +-7 turns starting at turn 1: wave 1 = 1 city + 1 stack, wave 2 = 1 city + 2 stacks, wave 3 = 2 cities + 2 stacks, wave 4 = 2 + 3, wave 5 = 3 + 3 ... (stacks capped at 4, cities at 4); cities are drawn at random (fixed seed) from the TOWNS of the map.
 Turn 500: the flood = 30 major cities (large towns / cities, picked at random) each given to the Undead with a garrison and FLOOD_STACKS stacks standing beside it.
 Stacks are the faction's own roster (gen_arrivals roster/stack code), exp 3 armour 1 weapon 1; the first unit is the faction bodyguard.
 Re-runnable: the block between the UNDEAD WAVES markers of campaign_script.txt is replaced (no snapshot restore needed).
usage: python gen_undead.py [--apply]"""
import re, sys, os, json, struct, random
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen_arrivals.py'), encoding='utf-8').read()
SRC = SRC[:SRC.index("lines = ['', ';=====")]
APPLY = '--apply' in sys.argv
sys.argv = [a for a in sys.argv if a not in ('--apply', '--restore')]
exec(compile(SRC, 'gen_arrivals_prefix', 'exec'))
FIRST_TURN = 60; BASIC_UNTIL = 170      # user 2026-10-24: Iberia was overrun by turn 40 -> first wave later, early stacks = plain skeletons only
BASIC = ['Undead Skeleton Warriors', 'Undead Skeleton Spearmen', 'Tomb Skeleton Warriors', 'Tomb Skeleton Spearmen', 'Tomb Skeleton Archers', 'Undead Zombies']
BASIC_STACK = [BASIC[i] for i in (0, 1, 2, 3, 0, 1, 2, 3, 4, 4, 4, 5)]       # 12 units, no bodyguard
CUR = {'basic': False}
SLOT = 'cumans'; BGU = 'Undead Wight Guard'; FLOOD_STACKS = 2; FLOOD_TURN = 500; FLOOD_CITIES = 30
rnd = random.Random(2026)
r = roster(SLOT); fn = firstnames(SLOT)
levels = {n: l for n, o, l, x, y in RT}; owner = {n: o for n, o, l, x, y in RT}
ARR = {x for _, _, _, _, rg in PLAN for x in rg}      # regions that get their own faction arrival: not touched by the plague
TOWNS = [n for n in SET if levels[n] == 'town' and owner[n] != 'poland' and n in REGCOL and n not in ARR]
MAJOR = [n for n in SET if levels[n] in ('large_town', 'city', 'large_city') and owner[n] != 'poland' and n in REGCOL and n not in ARR]
print("TOWNS", len(TOWNS), "MAJOR", len(MAJOR), "ARR", len(ARR), "SET", len(SET))
rnd.shuffle(TOWNS); rnd.shuffle(MAJOR)
# wave turns and sizes
turns = [FIRST_TURN]
while True:
    t = turns[-1] + 30 + rnd.randint(-7, 7)
    if t >= FLOOD_TURN - 15: break
    turns.append(t)
waves = []; c, s = 1, 1
for i, t in enumerate(turns):
    waves.append((t, c, s))
    if i % 2 == 0: s = min(4, s + 1)
    else: c = min(3, c + 1)
print('waves (turn, cities, stacks):', waves)
lines = ['', ';;;;;;;;;; UNDEAD WAVES (gen_undead.py) START ;;;;;;;;;;', '']
nm = [0]; stat = []
def army(region, x, y, k):
    nm[0] += 1; name = fn[(nm[0] * 7 + 3) % len(fn)]
    out = ['\t\tspawn_army', '\t\t\tfaction %s' % SLOT, '\t\t\tcharacter %s, named character, age %d, x %d, y %d' % (name, 30 + nm[0] % 15, x, y)]
    if CUR['basic']: out += ['\t\t\tunit\t%s\t\t\texp 0 armour 0 weapon_lvl 0' % u for u in BASIC_STACK]
    else: out += ['\t\t\tunit\t%s\t\t\texp 3 armour 1 weapon_lvl 1' % u for u in ([BGU] + stack(r, nm[0], None)[:19])]
    return out + ['\t\tend', '']
def city(region, nstacks, taken):
    t = tiles(region, nstacks, taken); taken += t
    o = ['\t\tconsole_command give_settlement %s %s' % (SLOT, region)]
    garr = [(u, 2) for pool in (r['melee'], r['heavy'], r['ranged']) for _, u in pool[:2]]
    if CUR['basic']: o += ['\t\tcreate_unit %s, %s, num %d, exp 0, arm 0, wep 0' % (region, u, n_) for u, n_ in ((BASIC[0], 2), (BASIC[1], 2), (BASIC[4], 1))] + ['']
    else: o += ['\t\tcreate_unit %s, %s, num %d, exp 3, arm 1, wep 1' % (region, u, n_) for u, n_ in garr] + ['']
    for x, y in t: o += army(region, x, y, 0)
    stat.append((region, len(t), nstacks)); return o
ti = 0
for t, nc, ns in waves:
    lines += [';---- wave: turn %d, %d cities, %d stacks each' % (t, nc, ns), 'monitor_event PreFactionTurnStart FactionType slave', '', '\tif I_TurnNumber = %d' % t]
    taken = []; CUR['basic'] = t < BASIC_UNTIL
    for _ in range(nc): lines += city(TOWNS[ti], ns, taken); ti += 1
    lines += ['\tend_if', 'end_monitor', '']
lines += [';---- the flood: turn %d, %d major cities, %d stacks each' % (FLOOD_TURN, FLOOD_CITIES, FLOOD_STACKS), 'monitor_event PreFactionTurnStart FactionType slave', '', '\tif I_TurnNumber = %d' % FLOOD_TURN]
taken = []; CUR['basic'] = False
for reg in MAJOR[:FLOOD_CITIES]: lines += city(reg, FLOOD_STACKS, taken)
lines += ['\tend_if', 'end_monitor', '', ';;;;;;;;;; UNDEAD WAVES (gen_undead.py) END ;;;;;;;;;;', '']
short = [x for x in stat if x[1] < x[2]]
print('cities', len(stat), '| stacks with no free tile:', short)
print('roster melee %d heavy %d ranged %d cav %d | bodyguard %s' % (len(r['melee']), len(r['heavy']), len(r['ranged']), len(r['cav']), BGU))
print('wave cities:', TOWNS[:ti]); print('flood cities:', MAJOR[:FLOOD_CITIES])
s = rd(P); NLX = chr(13) + chr(10) if chr(13) + chr(10) in s else chr(10)
a = s.find(';;;;;;;;;; UNDEAD WAVES (gen_undead.py) START'); b = s.find('UNDEAD WAVES (gen_undead.py) END')
if a >= 0 and b >= 0:
    b = s.index('\n', b) + 1; s = s[:a].rstrip('\r\n') + NLX + s[b:]
anchor = s.rindex(NLX + ';' * 57 + NLX + 'wait_monitors')
new = s[:anchor] + NLX.join(lines) + NLX + s[anchor:]
if not APPLY: print('[DRY RUN]'); sys.exit(0)
open(P, 'wb').write(new.encode('latin-1')); print('APPLIED')
