import re, difflib
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
a = open(F + r'\snap_dwc\strat', 'rb').read().decode('latin-1')
b = open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt', 'rb').read().decode('latin-1')
def faction_blocks(t):
    body = t[t.index('>>>> start of factions section'):]
    parts = re.split(r'\r\n(?=faction\t)', body)
    return parts[0], parts[1:]
ha, ba = faction_blocks(a)
hb, bb = faction_blocks(b)
print('blocks', len(ba), len(bb), '| header same:', ha == hb)
na = [re.match(r'faction\t(\w+)', x).group(1) for x in ba]
nb = [re.match(r'faction\t(\w+)', x).group(1) for x in bb]
print('order same:', na == nb)
for n, x, y in zip(na, ba, bb):
    if x != y:
        print('changed block:', n, len(x), '->', len(y))
# what comes right after the last block / before first
print('tail of file after last faction block (orig):', repr(ba[-1][-300:]))
print('tail (new):', repr(bb[-1][-300:]))
print('russia orig:', repr(ba[na.index('russia')]))
print('russia new :', repr(bb[nb.index('russia')]))
# unchanged region before factions section?
print('pre-faction header equal:', a[:a.index('>>>> start of factions section')] == b[:b.index('>>>> start of factions section')])
ia = a.index('>>>> start of factions section'); ib = b.index('>>>> start of factions section')
print('section marker line orig:', repr(a[ia - 40:ia + 90])); print('section marker line new :', repr(b[ib - 40:ib + 90]))
