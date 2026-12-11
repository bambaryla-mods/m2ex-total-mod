import re
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
cur = open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt', 'rb').read()
old = open(F + r'\snap_dwc\strat', 'rb').read()
for name, raw in (('baseline', old), ('current', cur)):
    t = raw.decode('latin-1')
    print('==', name, 'total', len(raw), 'bytes,', t.count('\n') + 1, 'lines')
    for f in ('moors', 'russia', 'spain', 'hungary', 'slave'):
        m = re.search(r'(?m)^faction\t' + f + r'\b', t)
        print('   %-8s starts at byte %-7d (line %d)' % (f, m.start(), t.count('\n', 0, m.start()) + 1))
    print('   end of russia block (start of spain) hex: 0x%X' % re.search(r'(?m)^faction\tspain', t).start())
