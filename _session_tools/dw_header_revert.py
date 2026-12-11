p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
t = open(p, 'rb').read().decode('latin-1')
a = '\tspain\r\n\thungary\r\n\tnorway\r\nend'
assert t.count(a) == 1
t = t.replace(a, '\tspain\r\nend', 1)
b = '\tslave\r\n\trussia\r\n\tkievan_rus'
assert t.count(b) == 1
t = t.replace(b, '\tslave\r\n\tnorway\r\n\trussia\r\n\tkievan_rus', 1)
c = '\tkwarezm\r\nend'
assert t.count(c) == 1
t = t.replace(c, '\tkwarezm\r\n\thungary\r\nend', 1)
open(p, 'wb').write(t.encode('latin-1'))
i = t.index('playable')
print(t[i:i + 460].replace('\r', ''))
