"""Add a new religion (descr_religions, lookup, text/religions.txt, `<name> 0` in every `religions {}` of descr_regions) and/or rename the display name of one.
Used for: beastmen (Forest Hordes, pip copied from pip_wicked) + display rename {evil} Evil -> Undead (internal key `evil` stays everywhere).
usage: python religion_add.py [--apply] [--restore]   (backup: snap_religion_beastmen; map.rwm and religions.txt.strings.bin are deleted so they regenerate)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
REL, DISPLAY, PIPSRC = 'beastmen', 'Beastmen', 'pip_wicked.tga'
RENAME = {'evil': 'Undead'}
FILES = {'rel': SS + r'\descr_religions.txt', 'look': SS + r'\descr_religions_lookup.txt', 'reltxt': SS + r'\text\religions.txt', 'regions': SS + r'\world\maps\base\descr_regions.txt'}
RWM = SS + r'\world\maps\base\map.rwm'; BIN = SS + r'\text\religions.txt.strings.bin'; PIP = SS + r'\ui\pips\pip_%s.tga' % REL
SNAP = F2 + r'\snap_religion_' + REL
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p)
    for b in (BIN, RWM, PIP):
        if os.path.exists(b): os.remove(b)
    print('restored'); sys.exit(0)
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
rel = rd(FILES['rel']); assert REL not in rel
last = re.findall(r'(?m)^\t(\w+)\r?$', rel.split('}')[0])[-1]
rel = rel.replace('\t%s\r\n}' % last, '\t%s\r\n\t%s\r\n}' % (last, REL), 1)
rel = rel.rstrip('\r\n') + '\r\n\r\nreligion %s\r\n{\r\n\tpip_path\tui/pips/pip_%s.tga\r\n}\r\n' % (REL, REL)
look = rd(FILES['look']).rstrip('\r\n') + '\r\n' + REL + '\r\n'
txt = open(FILES['reltxt'], 'rb').read().decode('utf-16').rstrip('\r\n') + '\r\n{%s}%s\r\n' % (REL, DISPLAY)
for k, v in RENAME.items(): txt, n = re.subn(r'(?m)^\{%s\}[^\r\n]*' % k, '{%s}%s' % (k, v), txt); assert n == 1, k
regions = rd(FILES['regions']); cnt = [0]
def addrel(m): cnt[0] += 1; return m.group(0)[:-1].rstrip() + ' %s 0 }' % REL
regions = re.sub(r'religions \{[^}]*\}', addrel, regions)
print('religion %s added; %d region blocks; renamed: %s' % (REL, cnt[0], RENAME))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
for k, t in (('rel', rel), ('look', look), ('regions', regions)): open(FILES[k], 'wb').write(t.encode('latin-1'))
open(FILES['reltxt'], 'wb').write(b'\xff\xfe' + txt.encode('utf-16-le'))
shutil.copy(SS + r'\ui\pips\%s' % PIPSRC, PIP)
for b in (BIN, RWM):
    if os.path.exists(b): os.remove(b)
print('APPLIED')
