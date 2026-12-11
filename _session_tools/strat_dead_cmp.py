import re
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
for mod in ('Third_Age_3', 'Divide_and_Conquer', 'SS6.3'):
    p = B + '\\' + mod + r'\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
    t = open(p, 'rb').read().decode('latin-1')
    i = t.index('start of factions section') if 'start of factions section' in t else t.index('\r\nfaction\t')
    body = t[i:]
    parts = re.split(r'\r?\n(?=faction\t)', body)
    print('==', mod, 'faction blocks:', len(parts) - 1)
    shown = 0
    for blk in parts[1:]:
        name = re.match(r'faction\t+(\w+)', blk).group(1)
        dead = 'dead_until_resurrected' in blk.split('settlement')[0].split('character')[0]
        nchar = len(re.findall(r'(?m)^character\t', blk))
        nset = len(re.findall(r'(?m)^settlement', blk))
        if dead and shown < 3:
            print('  dead block sample:', name, 'settlements', nset, 'chars', nchar)
            print('   ', repr(blk[:260]))
            shown += 1
    # leaderless factions
    leaderless = [re.match(r'faction\t+(\w+)', b).group(1) for b in parts[1:] if not re.search(r'(?m)^character\t', b)]
    print('  factions with NO character blocks:', leaderless)
    print('  slave last?', re.match(r'faction\t+(\w+)', parts[-1]).group(1))
