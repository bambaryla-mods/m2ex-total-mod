import re, os, sys
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\BOTETv3\data\export_descr_unit.txt'
S = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'

def parse(path):
    us = []
    cur = None
    for l in open(path, 'r', encoding='latin-1').read().splitlines():
        t = l.split(';')[0].strip()
        m = re.match(r'(\w+)\s+(.*)', t)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if k == 'type':
            cur = {'type': v}
            us.append(cur)
        elif cur is not None and k not in cur:
            cur[k] = v
    return us

def row(u):
    soldier = u.get('soldier', u.get('soldiers', '?')).split(',')
    pri = [x.strip() for x in u.get('stat_pri', '').split(',')]
    arm = [x.strip() for x in u.get('stat_pri_armour', '').split(',')]
    sk = [x.strip() for x in u.get('stat_pri_armour', '').split(',')]
    health = u.get('stat_health', '')
    mental = u.get('stat_mental', '')
    cost = [x.strip() for x in u.get('stat_cost', '').split(',')]
    return '%-34s %-9s n=%-4s atk=%-3s chg=%-3s proj=%-14s armour=%s/%s/%s def  hp=%s mor=%s cost(recruit)=%s upk=%s own=%s' % (
        u['type'][:34], u.get('category', '')[:5] + '/' + u.get('class', '')[:6], soldier[1].strip() if len(soldier) > 1 else '?',
        pri[0] if pri else '', pri[1] if len(pri) > 1 else '', pri[2] if len(pri) > 2 else '',
        arm[0] if arm else '', arm[1] if len(arm) > 1 else '', arm[2] if len(arm) > 2 else '',
        health, mental.split(',')[0], cost[1] if len(cost) > 1 else '', cost[2] if len(cost) > 2 else '', u.get('ownership', ''))

which = sys.argv[1]
pat = sys.argv[2] if len(sys.argv) > 2 else '.'
own = sys.argv[3] if len(sys.argv) > 3 else None
for u in parse(B if which == 'botet' else S):
    if re.search(pat, u['type'], re.I) and (not own or own in u.get('ownership', '')):
        print(row(u))
