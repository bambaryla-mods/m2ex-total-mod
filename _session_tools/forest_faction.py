"""Forest Hordes faction setup (B8.3, slot kievan_rus). BOTET Beastmen (BOTET slot `milan`) -> SS6.3 slot kievan_rus.
 - descr_sm_factions: religion beastmen, colours of BOTET milan, no longer spawned_on_event
 - names: BOTET milan name list -> descr_names kievan_rus, names.txt strings; expanded.txt: every BOTET MILAN key -> KIEVAN_RUS key, display name Forest Hordes
usage: python forest_faction.py [--apply] [--restore]   (backup: snap_forestfac; *.strings.bin deleted so they regenerate)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, BK = B + r'\SS6.3\data', B + r'\BOTETv3\data'
SLOT, SRC, REL, NAME = 'kievan_rus', 'milan', 'beastmen', 'Forest Hordes'
FILES = {'smf': SS + r'\descr_sm_factions.txt', 'dn': SS + r'\descr_names.txt', 'names': SS + r'\text\names.txt', 'exp': SS + r'\text\expanded.txt'}
BINS = [SS + r'\text\names.txt.strings.bin', SS + r'\text\expanded.txt.strings.bin']
SNAP = F2 + r'\snap_forestfac'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s): shutil.copy(s, p)
    for b in BINS:
        if os.path.exists(b): os.remove(b)
    print('restored'); sys.exit(0)
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
def wr(p, t, enc='latin-1'): open(p, 'wb').write(t.encode(enc))
def rd16(p): return open(p, 'rb').read().decode('utf-16')
def wr16(p, t): open(p, 'wb').write(b'\xff\xfe' + t.encode('utf-16-le'))

smf = rd(FILES['smf']); bsm = rd(BK + r'\descr_sm_factions.txt')
bm = re.search(r'(?ms)^faction\t+' + SRC + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', bsm).group(0)
pc = re.search(r'(?m)^primary_colour\s+(red \d+, green \d+, blue \d+)', bm).group(1); sc = re.search(r'(?m)^secondary_colour\s+(red \d+, green \d+, blue \d+)', bm).group(1)
blk = re.search(r'(?ms)^faction\t+' + SLOT + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', smf).group(0)
nb = re.sub(r'(?m)^(religion\s+)\S+', r'\g<1>' + REL, blk)
nb = re.sub(r'(?m)^(faction\t+' + SLOT + r'),\s*spawned_on_event', r'\1', nb)
nb = re.sub(r'(?m)^(primary_colour\s+)red \d+, green \d+, blue \d+', lambda q: q.group(1) + pc, nb)
nb = re.sub(r'(?m)^(secondary_colour\s+)red \d+, green \d+, blue \d+', lambda q: q.group(1) + sc, nb)
smf = smf.replace(blk, nb)

dn = rd(FILES['dn']); bdn = rd(BK + r'\descr_names.txt')
def blocks_of(t):
    ps = re.split(r'(?m)^(?=faction:\s*\S+)', t); return {re.match(r'faction:\s*(\S+)', p).group(1): p for p in ps[1:]}
sblk, dblk = blocks_of(dn), blocks_of(bdn)
eol = '\r\n'
newb = re.sub(r'^faction:\s*\S+', 'faction: ' + SLOT, dblk[SRC].replace('\r\n', '\n'), count=1).replace('\n', eol)
if not newb.endswith(eol): newb += eol
dn = dn.replace(sblk[SLOT], newb)
need = set()
for l in newb.replace('\r', '').split('\n'):
    l = l.strip()
    if l and not l.startswith(('faction', 'characters', 'surnames', 'women', ';')): need.add(l)
nk = rd16(FILES['names']); dk = rd16(BK + r'\text\names.txt')
have = {m.group(1).lower() for m in re.finditer(r'(?m)^\{([^}]*)\}', nk)}
dkmap = {m.group(1).lower(): (m.group(1), m.group(2)) for m in re.finditer(r'(?m)^\{([^}]*)\}(.*)$', dk)}
add = []
for n in sorted(need):
    if n.lower() not in have:
        if n.lower() in dkmap: kk, v = dkmap[n.lower()]; add.append('{%s}%s' % (kk, v.rstrip('\r')))
        else: add.append('{%s}%s' % (n, n.replace('_', ' ')))
if add: nk = nk.rstrip('\r\n') + '\r\n' + '\r\n'.join(add) + '\r\n'

ex = rd16(FILES['exp']); bx = rd16(BK + r'\text\expanded.txt')
nex = 0
for m in re.finditer(r'(?m)^\{([^}]*)\}(.*?)\r?$', bx):
    kk, v = m.group(1), m.group(2)
    if not re.search(r'(^|_)MILAN(_|$)', kk): continue
    tk = re.sub(r'(^|_)MILAN(_|$)', lambda q: q.group(1) + 'KIEVAN_RUS' + q.group(2), kk, count=1)
    if kk == 'MILAN': v = NAME
    if kk == 'EMT_VICTORY_MILAN': v = 'The Forest Hordes are Victorious!'
    pat = re.compile(r'(?m)^\{' + re.escape(tk) + r'\}.*$')
    if pat.search(ex): ex = pat.sub(lambda mm: '{%s}%s' % (tk, v), ex, count=1)
    else: ex = ex.rstrip('\r\n') + '\r\n{%s}%s\r\n' % (tk, v)
    nex += 1
print('faction %s religion %s colours %s / %s' % (SLOT, REL, pc, sc))
print('names added to names.txt:', len(add), '| name list size', len(need), '| expanded.txt keys set:', nex)
print(' sample:', re.findall(r'\{(KIEVAN_RUS|EMT_KIEVAN_RUS_FACTION_LEADER_NAME|EMT_KIEVAN_RUS_PRIEST)\}([^\r\n]*)', ex))
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
wr(FILES['smf'], smf); wr(FILES['dn'], dn); wr16(FILES['names'], nk); wr16(FILES['exp'], ex)
for b in BINS:
    if os.path.exists(b): os.remove(b)
print('APPLIED')
