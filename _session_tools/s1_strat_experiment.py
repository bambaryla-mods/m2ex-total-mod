import re, shutil, os, sys
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
KEEP = F + r'\strat_with_dwarves.txt'
if '--back' in sys.argv:
    shutil.copy(KEEP, P)
    print('restored full dwarf strat'); sys.exit(0)
if not os.path.exists(KEEP):
    shutil.copy(P, KEEP)
cur = open(KEEP, 'rb').read().decode('latin-1')
old = open(F + r'\snap_dwc\strat', 'rb').read().decode('latin-1')
def split(t):
    i = t.index('>>>> start of factions section')
    parts = re.split(r'\r\n(?=faction\t)', t[i:])
    return t[:i], parts[0], parts[1:]
h1, s1, b1 = split(cur)
h0, s0, b0 = split(old)
names = [re.match(r'faction\t(\w+)', x).group(1) for x in b0]
mi = names.index('moors')
b0[mi] = b1[mi]
open(P, 'wb').write((h0 + s0 + '\r\n' + '\r\n'.join(b0)).encode('latin-1'))
print('experiment strat written: baseline + new moors block only')
