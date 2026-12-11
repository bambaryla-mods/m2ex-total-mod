import re
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
t = open(p, 'rb').read().decode('latin-1')
for nm in ('Friedrich Ruesdorf', 'Mihaly'):
    j = t.index(nm)
    s = t.rfind('\r\ncharacter', 0, j) + 2
    e = t.find('\r\ncharacter', j) + 2
    assert 400 < e - s < 800, (nm, e - s)
    t = t[:s] + t[e:]
    print('removed', nm)
t = t.replace('\tpoland\r\n\tbyzantium\r\n\tmoors\r\n\tspain\r\nend', '\tpoland\r\n\tbyzantium\r\n\tmoors\r\n\tspain\r\n\thungary\r\n\tnorway\r\nend', 1)
t = t.replace('\tslave\r\n\tnorway\r\n\trussia', '\tslave\r\n\trussia', 1)
t = t.replace('\tkwarezm\r\n\thungary\r\nend', '\tkwarezm\r\nend', 1)
open(p, 'wb').write(t.encode('latin-1'))
i = t.index('playable')
print(t[i:i + 480].replace('\r', ''))
