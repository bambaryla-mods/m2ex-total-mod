import re, sys, os, shutil
from edu import *
D = BASE + r'\SS6.3\data'; EDU = D + r'\export_descr_unit.txt'; EDB = D + r'\export_descr_buildings.txt'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_move'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\edu', EDU); shutil.copy(SNAP + r'\edb', EDB); print('restored'); sys.exit(0)
MOVES = {'Khazad-dum Guardians': ('moors', 'norway'), 'Hammers of Gundabad': ('moors', 'norway'), 'Dragonslayers': ('moors', 'hungary'), 'Blacklock Engineers': ('moors', 'hungary')}
edu = open(EDU, 'rb').read().decode('cp1252'); edb = open(EDB, 'rb').read().decode('cp1252')
for u, (a, b) in MOVES.items():
    m = re.search(r'(?m)^type\s+' + re.escape(u) + r'[ \t]*\r?$', edu)
    nx = re.search(r'(?m)^type\s', edu[m.end():]); end = m.end() + nx.start() if nx else len(edu)
    blk = edu[m.start():end]
    blk2, n = re.subn(r'(?m)^(ownership\s+)([^\r\n]*)', lambda x: x.group(1) + ', '.join(sorted({(b if f == a else f) for f in re.split(r'\s*,\s*', x.group(2).strip()) if f})), blk, 1)
    edu = edu[:m.start()] + blk2 + edu[end:]
    cnt = [0]
    def fix(l):
        mm = re.match(r'^(.*recruit_pool\s+"' + re.escape(u) + r'".*?requires\s+factions\s*\{)([^}]*)(\}.*)$', l)
        if not mm: return l
        fs = [f.strip() for f in mm.group(2).split(',') if f.strip()]
        fs = [b if f == a else f for f in fs]; cnt[0] += 1
        return mm.group(1) + ' ' + ', '.join(dict.fromkeys(fs)) + ', ' + mm.group(3)
    edb = '\r\n'.join(fix(l) for l in edb.split('\r\n'))
    print(u, ':', a, '->', b, '| EDB lines:', cnt[0])
if '--apply' in sys.argv:
    os.makedirs(SNAP, exist_ok=True)
    if not os.path.exists(SNAP + r'\edu'): shutil.copy(EDU, SNAP + r'\edu'); shutil.copy(EDB, SNAP + r'\edb')
    open(EDU, 'wb').write(edu.encode('cp1252')); open(EDB, 'wb').write(edb.encode('cp1252')); print('APPLIED')
