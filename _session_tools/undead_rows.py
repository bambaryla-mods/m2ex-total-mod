import re, sys, json, collections
OLD = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools'; sys.path.insert(0, OLD)
from animdb import SkelIdx
B = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/'
edu = open(B + 'BOTETv3/data/export_descr_unit.txt', 'rb').read().decode('latin-1').replace('\r\n', '\n')
blocks = {m.group(1).strip(): m.group(2) for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)', edu)}
def f(b, k):
    m = re.search(r'(?m)^' + k + r'\s+([^\n;]*)', b); return m.group(1).strip() if m else ''
FAC = {'hungary': 'Vampire Counts', 'timurids': 'Tomb Kings', 'sicily': 'Vampire Coast', 'portugal': 'Mousillon'}
rows = []
for n, b in blocks.items():
    own = [x.strip() for x in f(b, 'ownership').split(',')]
    hit = [FAC[k] for k in FAC if k in own]
    if not hit: continue
    sd = [x.strip() for x in f(b, 'soldier').split(',')]
    sp = [x.strip() for x in f(b, 'stat_pri').split(',')]
    kind = 'gun' if sp[2] in ('musket_ball', 'pistol_ball') or 'gun' in f(b, 'stat_pri').lower() else ('bow' if len(sp) > 5 and sp[5] == 'missile' else ('thrown' if len(sp) > 5 and sp[5] == 'thrown' else 'melee'))
    try: cost = int(f(b, 'stat_cost').split(',')[1])
    except Exception: cost = 0
    rows.append((hit, n, f(b, 'category'), f(b, 'class'), kind, sd[0], int(sd[1]) if len(sd) > 1 and sd[1].isdigit() else 0, f(b, 'mount'), cost, 'merc' if 'mercenary_unit' in f(b, 'attributes') else '', 'BG' if 'general_unit' in f(b, 'attributes') else '', f(b, 'stat_pri').split(',')[0], len(f(b, 'armour_ug_models').split(',')) if f(b, 'armour_ug_models') else 0))
json.dump(rows, open('undead_rows.json', 'w'))
for fac in FAC.values():
    print('=====', fac)
    for r in sorted([r for r in rows if fac in r[0]], key=lambda r: (r[2], r[3], r[8])):
        print('  %-34s %-8s %-8s %-6s men %-3d cost %-5d atk %-3s %s %s %s%s' % (r[1], r[2], r[3], r[4], r[6], r[8], r[11], r[7] or '', r[9], r[10], ' (shared with ' + ','.join(x for x in r[0] if x != fac) + ')' if len(r[0]) > 1 else ''))
