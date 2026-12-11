import sys, re
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
dt, du = load_units('Divide_and_Conquer')
st, su = load_units('SS6.3')
D = {n: b for n, s, e, b in du}
S = {n: b for n, s, e, b in su}
def own(b):
    return [x.strip() for x in (field(b, 'ownership') or '').split(',')]
def row(n, b):
    sol = (field(b, 'soldier') or '').split(',')
    pri = [x.strip() for x in (field(b, 'stat_pri') or '').split(',')]
    arm = [x.strip() for x in (field(b, 'stat_pri_armour') or '').split(',')]
    cost = [x.strip() for x in (field(b, 'stat_cost') or '').split(',')]
    men = [x.strip() for x in (field(b, 'stat_mental') or '').split(',')]
    hp = field(b, 'stat_health')
    return '%-28s %-9s %-8s n=%-3s atk=%s/%s %s ch.%s | arm=%s/%s/%s %s | hp=%s | mor=%s %s | $%s upk%s' % (
        n[:28], field(b, 'category')[:8], field(b, 'class'), sol[1].strip() if len(sol) > 1 else '?', pri[0], pri[1], pri[8] if len(pri) > 8 else '', pri[9] if len(pri) > 9 else '',
        arm[0], arm[1], arm[2], arm[3] if len(arm) > 3 else '', hp, men[0], men[2] if len(men) > 2 else '', cost[1], cost[7] if len(cost) > 7 else '')
print('===== SS6.3 dwarves (moors-owned, templates)')
for n, b in S.items():
    if 'moors' in own(b) and field(b, 'category') in ('infantry', 'cavalry'):
        print(row(n, b))
seen = set()
print('===== D&C dwarves (unique)')
for fac in ('moors', 'norway', 'hungary'):
    for n, b in D.items():
        if fac in own(b) and n not in seen and field(b, 'category') in ('infantry', 'cavalry'):
            seen.add(n)
            print(row(n, b) + '   [' + fac + ']')
print(len(seen), 'unique D&C infantry/cav units')
