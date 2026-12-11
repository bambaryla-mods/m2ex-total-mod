import re
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
t = open(p, 'rb').read().decode('latin-1')
pat = re.compile(r'(faction\t[^\r\n]*\r\n)(dead_until_resurrected\r\n)(ai_label[^\r\n]*\r\n)')
names = [re.match(r'faction\t(\w+)', m.group(1)).group(1) for m in pat.finditer(t)]
t2, n = pat.subn(r'\1\3\2', t)
open(p, 'wb').write(t2.encode('latin-1'))
print('reordered', n, 'dead-faction blocks:', names)
# verify: no block has the flag before ai_label any more
left = len(pat.findall(t2))
print('still wrong order:', left)
i = t2.index('faction\trussia')
print(repr(t2[i:i + 170]))
