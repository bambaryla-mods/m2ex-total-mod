import re, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
dt, du = load_units('Divide_and_Conquer')
st, su = load_units('SS6.3')
S = {n.lower(): b for n, s, e, b in su}
SSD = display_names('SS6.3')
DD = display_names('Divide_and_Conquer')
print('D&C units:', len(du), '| SS6.3 units:', len(su))
rows = []
for n, s, e, b in du:
    own = (field(b, 'ownership') or '').split(';')[0]
    if re.search(r'\bdenmark\b', own):
        sol = (field(b, 'soldier') or '').split(',')
        pri = [x.strip() for x in (field(b, 'stat_pri') or '').split(',')]
        arm = [x.strip() for x in (field(b, 'stat_pri_armour') or '').split(',')]
        cost = [x.strip() for x in (field(b, 'stat_cost') or '').split(',')]
        rows.append(n)
        print('%-30s %-8s %-9s model=%-26s n=%-3s atk=%-3s chg=%-3s armour=%s/%s/%s mor=%s cost=%s own=%s ug=%s exists_in_SS=%s' % (
            n[:30], field(b, 'category')[:8], field(b, 'class')[:9], sol[0].strip()[:26], sol[1].strip() if len(sol) > 1 else '', pri[0], pri[1], *(arm + ['', '', ''])[:3],
            (field(b, 'stat_mental') or '').split(',')[0], cost[1] if len(cost) > 1 else '', own.strip()[:40], field(b, 'armour_ug_models') or '', n.lower() in S))
print(len(rows), 'units owned by denmark in D&C')
