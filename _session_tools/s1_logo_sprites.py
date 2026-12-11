import re, json
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
out = {}
for m in ('SS6.3', 'Divide_and_Conquer'):
    d = {}
    for fn, key in (('strategy', 'big'), ('shared', 'small')):
        t = open(B + '\\' + m + r'\data\ui\%s.sd.xml' % fn, encoding='latin-1').read()
        for mm in re.finditer(r'<sprite index="(\d+)" name="((?:SMALL_)?FACTION_LOGO_\w+)"\s+page="(\d+)"\s+left="(\d+)" right="(\d+)" top="(\d+)" bottom="(\d+)"', t):
            d[mm.group(2)] = dict(file=fn, page=int(mm.group(3)), l=int(mm.group(4)), r=int(mm.group(5)), t=int(mm.group(6)), b=int(mm.group(7)))
    out[m] = d
    print(m, len(d), 'sprites')
json.dump(out, open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\logo_sprites.json', 'w'), indent=0)
for m in out:
    print('==', m)
    for k, v in out[m].items():
        print(' %-34s %s p%d (%d,%d)-(%d,%d)  %dx%d' % (k, v['file'][:5], v['page'], v['l'], v['t'], v['r'], v['b'], v['r'] - v['l'] + 1, v['b'] - v['t'] + 1))
