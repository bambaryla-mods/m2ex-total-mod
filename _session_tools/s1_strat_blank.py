import re
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
for name, p in (('baseline snapshot', F + r'\snap_dwc\strat'), ('test file now', r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt')):
    t = open(p, 'rb').read().decode('latin-1')
    body = t[t.index('>>>> start of factions section'):]
    parts = re.split(r'\r\n(?=faction\t)', body)
    print('==', name)
    SR = re.compile(r'settlement(?: castle)?\r\n\{\r\n(?:[^\r\n]*\r\n)*?\}', re.M)
    for blk in parts[1:]:
        f = re.match(r'faction\t(\w+)', blk).group(1)
        n_blank = 0; n_set = 0; regs = []
        for m in SR.finditer(blk):
            n_set += 1
            if re.search(r'\r\n\r\n', m.group(0)):
                n_blank += 1
        # the unusual: blank line inside settlement before year_founded
        odd = re.findall(r'region \w+_Province\r\n\r\n', blk)
        print('  %-14s settlements=%-3d with-blank-inside=%-3d  odd(region+blank)=%d' % (f, n_set, n_blank, len(odd)))
