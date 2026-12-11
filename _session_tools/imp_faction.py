"""Imperium of Man faction setup (slot jerusalem; BOTET Reikland (`hre`) as the source). Generalised from euro_faction.py + forest_faction.py.
 - new religion `imperial`: descr_religions.txt (+pip_imperial.tga), descr_religions_lookup.txt, text/religions.txt, `imperial 0` in every `religions {}` of descr_regions.txt
 - descr_sm_factions: religion imperial, colours of BOTET Reikland, no longer spawned_on_event
 - names: BOTET hre name list -> descr_names jerusalem, names.txt strings; expanded.txt: every BOTET HRE key -> JERUSALEM key, display name Imperium of Man
usage: python imp_faction.py [--apply] [--restore]   (backup: snap_impfac; map.rwm and *.strings.bin are deleted so they regenerate)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, BK = B + r'\SS6.3\data', B + r'\BOTETv3\data'
SLOT, SRC, REL, NAME = 'jerusalem', 'hre', 'imperial', 'Imperium of Man'
FILES = {'rel': SS + r'\descr_religions.txt', 'look': SS + r'\descr_religions_lookup.txt', 'reltxt': SS + r'\text\religions.txt', 'regions': SS + r'\world\maps\base\descr_regions.txt',
         'smf': SS + r'\descr_sm_factions.txt', 'dn': SS + r'\descr_names.txt', 'names': SS + r'\text\names.txt', 'exp': SS + r'\text\expanded.txt'}
RWM = SS + r'\world\maps\base\map.rwm'
BINS = [SS + r'\text\names.txt.strings.bin', SS + r'\text\expanded.txt.strings.bin', SS + r'\text\religions.txt.strings.bin']
PIP = SS + r'\ui\pips\pip_imperial.tga'
SNAP = F2 + r'\snap_impfac'; APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s): shutil.copy(s, p)
    for b in BINS + [RWM, PIP]:
        if os.path.exists(b): os.remove(b)
    print('restored'); sys.exit(0)
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
def wr(p, t, enc='latin-1'): open(p, 'wb').write(t.encode(enc))
def rd16(p): return open(p, 'rb').read().decode('utf-16')
def wr16(p, t): open(p, 'wb').write(b'\xff\xfe' + t.encode('utf-16-le'))
# ---- religion
rel = rd(FILES['rel']); assert REL not in rel
last = re.findall(r'(?m)^(\t\w+)\r\n\}', rel)
m = re.search(r'(?ms)^religions\r\n\{\r\n(.*?)\r\n\}', rel); assert m, 'religions block'
rel = rel[:m.end(1)] + '\r\n\t%s' % REL + rel[m.end(1):]
rel = rel.rstrip('\r\n') + '\r\n\r\nreligion %s\r\n{\r\n\tpip_path\tui/pips/pip_%s.tga\r\n}\r\n' % (REL, REL)
look = rd(FILES['look']).rstrip('\r\n') + '\r\n' + REL + '\r\n'
reltxt = rd16(FILES['reltxt']).rstrip('\r\n') + '\r\n{%s}Imperial Creed\r\n' % REL
regions = rd(FILES['regions']); nreg = [0]
def addrel(m): nreg[0] += 1; return m.group(0)[:-1].rstrip() + ' %s 0 }' % REL
regions = re.sub(r'religions \{[^}]*\}', addrel, regions)
# ---- descr_sm_factions
smf = rd(FILES['smf']); bsm = rd(BK + r'\descr_sm_factions.txt')
bm = re.search(r'(?ms)^faction\t+' + SRC + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', bsm).group(0)
pc = re.search(r'(?m)^primary_colour\s+(red \d+, green \d+, blue \d+)', bm).group(1); sc = re.search(r'(?m)^secondary_colour\s+(red \d+, green \d+, blue \d+)', bm).group(1)
blk = re.search(r'(?ms)^faction\t+' + SLOT + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', smf).group(0)
nb = re.sub(r'(?m)^(religion\s+)\S+', r'\g<1>' + REL, blk)
nb = re.sub(r'(?m)^(faction\t+' + SLOT + r'),\s*spawned_on_event', r'\1, spawned_on_event', nb)      # keeps the arrival flag like the other arriving factions
nb = re.sub(r'(?m)^(primary_colour\s+)red \d+, green \d+, blue \d+', lambda q: q.group(1) + pc, nb)
nb = re.sub(r'(?m)^(secondary_colour\s+)red \d+, green \d+, blue \d+', lambda q: q.group(1) + sc, nb)
smf = smf.replace(blk, nb)
# ---- names / strings
dn = rd(FILES['dn']); bdn = rd(BK + r'\descr_names.txt')
def blocks_of(t):
    ps = re.split(r'(?m)^(?=faction:\s*\S+)', t); return {re.match(r'faction:\s*(\S+)', p).group(1): p for p in ps[1:]}
sblk, dblk = blocks_of(dn), blocks_of(bdn); eol = '\r\n'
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
ex = rd16(FILES['exp']); bx = rd16(BK + r'\text\expanded.txt'); nex = 0; TOK = SRC.upper(); NT = SLOT.upper()
for m in re.finditer(r'(?m)^\{([^}]*)\}(.*?)\r?$', bx):
    kk, v = m.group(1), m.group(2)
    if not re.search(r'(^|_)' + TOK + r'(_|$)', kk): continue
    tk = re.sub(r'(^|_)' + TOK + r'(_|$)', lambda q: q.group(1) + NT + q.group(2), kk, count=1)
    v = v.replace('Reikland', 'Imperial')
    if kk == TOK: v = NAME
    if kk == 'EMT_VICTORY_' + TOK: v = 'The Imperium of Man is Victorious!'
    pat = re.compile(r'(?m)^\{' + re.escape(tk) + r'\}.*$')
    if pat.search(ex): ex = pat.sub(lambda mm: '{%s}%s' % (tk, v), ex, count=1)
    else: ex = ex.rstrip('\r\n') + '\r\n{%s}%s\r\n' % (tk, v)
    nex += 1
print('religion %s: %d region blocks | faction %s colours %s / %s' % (REL, nreg[0], SLOT, pc, sc))
print('names added to names.txt: %d (list %d) | expanded.txt keys set: %d' % (len(add), len(need), nex))
print(' sample:', re.findall(r'\{(JERUSALEM|EMT_JERUSALEM_FACTION_LEADER_NAME|EMT_JERUSALEM_PRIEST)\}([^\r\n]*)', ex))
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
wr(FILES['rel'], rel); wr(FILES['look'], look); wr16(FILES['reltxt'], reltxt); wr(FILES['regions'], regions); wr(FILES['smf'], smf); wr(FILES['dn'], dn); wr16(FILES['names'], nk); wr16(FILES['exp'], ex)
shutil.copy(SS + r'\ui\pips\pip_polish.tga', PIP)
for b in BINS:
    if os.path.exists(b): os.remove(b)
if os.path.exists(RWM): os.remove(RWM)
print('APPLIED (map.rwm and strings.bin deleted: they regenerate on the next launch)')
