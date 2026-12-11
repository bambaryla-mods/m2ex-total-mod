"""Stage 2a: make Dol Amroth (slot aragon) a real campaign faction in SS6.3 (adapted from dwarf_campaign.py).
Moves Constantinople/Adrianople/Canakkale/Nicaea from the rebels to aragon, adds leader+heir (+wife), D&C names, text, colours, religion.
usage: python da_campaign.py [--apply] [--restore]   (backup: snap_da_campaign)"""
import re, sys, os, shutil, struct
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
CAMP = SS + r'\world\maps\campaign\imperial_campaign'
FILES = {'strat': CAMP + r'\descr_strat.txt', 'smf': SS + r'\descr_sm_factions.txt', 'regions': SS + r'\world\maps\base\descr_regions.txt',
         'dn': SS + r'\descr_names.txt', 'names': SS + r'\text\names.txt', 'exp': SS + r'\text\expanded.txt',
         'acc': SS + r'\descr_sounds_accents.txt'}
RWM = SS + r'\world\maps\base\map.rwm'
BINS = [SS + r'\text\names.txt.strings.bin', SS + r'\text\expanded.txt.strings.bin']
SNAP = F2 + r'\snap_da_campaign'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s): shutil.copy(s, p)
    for b in BINS:
        if os.path.exists(b): os.remove(b)
    if os.path.exists(RWM): os.remove(RWM)
    print('restored (map.rwm deleted so it regenerates)'); sys.exit(0)

def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
def wr(p, t, enc='latin-1'): open(p, 'wb').write(t.encode(enc))
def rd16(p): return open(p, 'rb').read().decode('utf-16')
def wr16(p, t): open(p, 'wb').write(b'\xff\xfe' + t.encode('utf-16-le'))

FAC = 'aragon'
REGIONS = ['Constantinople', 'Adrianople', 'Canakkale', 'Nicaea']
COLOURS = ('0, 32, 83', '124, 152, 200')   # D&C Dol Amroth blue/silver
LEADER_TRAITS = 'Factionleader 1 , MilitaryInclination 1 , Military_Edu 1 , NaturalMilitarySkill 2 , Handsome 1 , GoodCommander 2 , Intelligent 1 , ReligionStarter 1 '
HEIR_TRAITS = 'Factionheir 1 , LoyaltyStarter 1 , MilitaryInclination 1 , NaturalMilitarySkill 2 , Handsome 2 , Energetic 3 , GoodCommander 2 , ReligionStarter 1 '
CHARS = [
    ('Adrahil', 'leader', 63, LEADER_TRAITS, [('Royal Swan-Guard', 3), ('Knights of the Silver Swan', 2), ('Sea-ward Footmen', 1), ('Sea-ward Footmen', 1), ('Amrothian Archers', 1), ('Amrothian Archers', 1),
                                              ('Amrothian Guardsmen', 1), ('Amrothian Guardsmen', 1), ('Sea-ward Spearmen', 1), ('Coastal Wardens', 1)]),
    ('Imrahil', 'heir', 25, HEIR_TRAITS, [('Amrothian Squires', 1), ('Amrothian Squires', 1), ('Gondor Cavalry Militia', 1), ('Amrothian Pikemen', 1), ('Amrothian Pikemen', 1), ('Amrothian Archers', 1),
                                          ('Tirith Aear Wardens', 1), ('Haven Guard', 1), ('Nimrodel Mariners', 1)]),
]
WIFE = ('Laeriel', 'Adrahil', 'Imrahil', 58)

# ---------------- map helpers ----------------
mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read()
W, H = struct.unpack('<HH', mb[12:16])
PIX = mb[18 + mb[0]:]
rt = [re.sub(r';.*', '', l).strip() for l in rd(FILES['regions']).split('\n')]
rt = [l for l in rt if l]
LANDC, REGCOL = set(), {}
i = 0
while i + 4 < len(rt):
    if rt[i].endswith('_Province') and re.match(r'^\d+\s+\d+\s+\d+$', rt[i + 4]):
        c = tuple(int(v) for v in rt[i + 4].split()); LANDC.add(c); REGCOL[rt[i]] = c; i += 5
    else: i += 1
def px(x, y):
    o = (y * W + x) * 3
    return (PIX[o + 2], PIX[o + 1], PIX[o])
def klass(x, y):
    c = px(x, y)
    if c == (0, 0, 0): return 'settlement'
    if c == (255, 255, 255): return 'port'
    return 'land' if c in LANDC else 'sea'
def near_land(x, y):
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1), (0, -2), (2, 0)):
        if klass(x + dx, y + dy) == 'land': return x + dx, y + dy
    raise SystemExit('no land tile near %d,%d' % (x, y))
def settlement_tile(region):
    col = REGCOL[region + '_Province']
    cand = []
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if px(x, y) == (0, 0, 0) and any(px(x + dx, y + dy) == col for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                cand.append((x, y))
    return cand
cap = settlement_tile('Constantinople')
print('Constantinople settlement-tile candidates:', cap)
CAPITAL = cap[0]

# ---------------- descr_strat ----------------
strat = rd(FILES['strat'])
idx = strat.index('>>>> start of factions section')
header, body = strat[:idx], strat[idx:]
hm = re.search(r'(?ms)^(playable\r\n)(.*?)(end\r\n)', header)
assert hm and '\taragon\r\n' not in hm.group(2)
header = header[:hm.start()] + hm.group(1) + hm.group(2) + '\taragon\r\n' + hm.group(3) + header[hm.end():]
npm = re.search(r'(?ms)^(nonplayable\r\n.*?)\taragon\r\n(.*?end\r\n)', header)
assert npm, 'aragon not in nonplayable'
header = header[:npm.start()] + npm.group(1) + npm.group(2) + header[npm.end():]
parts = re.split(r'\r\n(?=faction\t)', body)
section_header, blocks = parts[0], parts[1:]
FAC_RE = re.compile(r'^faction\t([A-Za-z_]+)')
SR = re.compile(r'settlement(?: castle)?\r\n\{\r\n(?:[^\r\n]*\r\n)*?\}', re.M)
bn = [FAC_RE.match(b).group(1) for b in blocks]
slave_i = bn.index('slave'); sb = blocks[slave_i]
moved = {}
for r in REGIONS:
    found = None
    for m in SR.finditer(sb):
        if re.search(r'region\s+' + r + r'_Province', m.group(0)): found = m; break
    if not found: raise SystemExit('settlement %s not in slave block' % r)
    moved[r] = found.group(0)
    end = found.end() + (2 if sb[found.end():found.end() + 2] == '\r\n' else 0)
    sb = sb[:found.start()] + sb[end:]
blocks[slave_i] = sb

def unit_line(n, e): return 'unit\t\t%s\t\t\texp %d armour 0 weapon_lvl 0' % (n.ljust(26), e)
def char_text(name, role, age, traits, army, xy):
    return ('character\t%s, named character, male, %s, age %d, x %d, y %d \r\ntraits %s\r\narmy\r\n%s\r\n' % (
        name, role, age, xy[0], xy[1], traits, '\r\n'.join(unit_line(n, e) for n, e in army)))
ctxt = []
for k, (name, role, age, traits, army) in enumerate(CHARS):
    xy = CAPITAL if k == 0 else near_land(*CAPITAL)
    ctxt.append(char_text(name, role, age, traits, army, xy))
w, a, b_, wage = WIFE
chars_txt = '\r\n'.join(ctxt) + '\r\ncharacter_record\t\t%s, \tfemale, age %d, alive, never_a_leader\r\n\r\nrelative \t%s,\t%s,\t%s,\tend\r\n' % (w, wage, a, w, b_)
k = bn.index(FAC)
style = re.match(r'faction\t\w+, ([^\r\n]*)', blocks[k]).group(1).strip()
pre = 'faction\t%s, %s\r\nai_label\t\tcatholic\r\ndenari\t10000\r\ndenari_kings_purse\t8000\r\n' % (FAC, style)
blocks[k] = pre + '\r\n'.join(moved[r] for r in REGIONS) + '\r\n' + chars_txt
new_strat = header + section_header + '\r\n' + '\r\n'.join(blocks)

# ---------------- descr_sm_factions ----------------
smf = rd(FILES['smf'])
m = re.search(r'(?ms)^faction\t+' + FAC + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', smf)
blk = m.group(0)
nb = re.sub(r'^(faction\t+' + FAC + r'),\s*spawned_on_event', r'\1', blk)
nb = re.sub(r'(?m)^(religion\s+)\S+', r'\1islam', nb)
pr, pg, pb = [x.strip() for x in COLOURS[0].split(',')]; sr, sg, sb2 = [x.strip() for x in COLOURS[1].split(',')]
nb = re.sub(r'(?m)^(primary_colour\s+)red \d+, green \d+, blue \d+', r'\g<1>red %s, green %s, blue %s' % (pr, pg, pb), nb)
nb = re.sub(r'(?m)^(secondary_colour\s+)red \d+, green \d+, blue \d+', r'\g<1>red %s, green %s, blue %s' % (sr, sg, sb2), nb)
nb = re.sub(r'(?m)^(can_have_princess\s+)\S+', r'\1yes', nb)
smf = smf.replace(blk, nb)

# ---------------- descr_regions: starting religion ----------------
regions = rd(FILES['regions'])
REL = 'religions { orcish 0 elvish 0 eneidain 90 southron 0 heretic 5 dwarves 0 polish 0 evil 0 northmen 5 rhun 0 }'
nreg = 0
for r in REGIONS:
    m = re.search(r'(?m)^' + r + r'_Province\r\n(?:[^\r\n]*\r\n){1,12}?(\t*)religions \{[^}]*\}', regions)
    if not m: raise SystemExit('region block not found: ' + r)
    old = re.search(r'religions \{[^}]*\}', m.group(0)).group(0)
    regions = regions[:m.start()] + m.group(0).replace(old, REL) + regions[m.end():]; nreg += 1

# ---------------- names / text ----------------
dn = rd(FILES['dn']); ddn = rd(DC + r'\descr_names.txt')
def blocks_of(t):
    ps = re.split(r'(?m)^(?=faction:\s*\S+)', t)
    return ps[0], {re.match(r'faction:\s*(\S+)', p).group(1): p for p in ps[1:]}
_, sblk = blocks_of(dn); _, dblk = blocks_of(ddn)
eol = '\r\n'
newb = dblk['denmark'].replace('\r\n', '\n')
newb = re.sub(r'^faction:\s*denmark', 'faction: aragon', newb, count=1).replace('\n', eol)
if not newb.endswith(eol): newb += eol
dn = dn.replace(sblk[FAC], newb)
need_names = set()
for l in newb.replace('\r', '').split('\n'):
    l = l.strip()
    if l and not l.startswith(('faction', 'characters', 'surnames', 'women', ';')): need_names.add(l)
nk = rd16(FILES['names']); dk = rd16(DC + r'\text\names.txt')
have = {m.group(1).lower() for m in re.finditer(r'(?m)^\{([^}]*)\}', nk)}
dkmap = {m.group(1).lower(): (m.group(1), m.group(2)) for m in re.finditer(r'(?m)^\{([^}]*)\}(.*)$', dk)}
add = []
for nme in sorted(need_names):
    if nme.lower() not in have:
        if nme.lower() in dkmap:
            kk, v = dkmap[nme.lower()]; add.append('{%s}%s' % (kk, v.rstrip('\r')))
        else: add.append('{%s}%s' % (nme, nme.replace('_', ' ')))
if add: nk = nk.rstrip('\r\n') + '\r\n' + '\r\n'.join(add) + '\r\n'
lst = set(x.strip().lower() for x in newb.replace('\r', '').split('\n'))
for n, *_ in CHARS:
    if n.lower() not in lst: print('  !! %s not in the aragon name list' % n)
if WIFE[0].lower() not in lst: print('  !! wife %s not in the list' % WIFE[0])

ex = rd16(FILES['exp']); dx = rd16(DC + r'\text\expanded.txt')
dxm = {m.group(1): m.group(2) for m in re.finditer(r'(?m)^\{([^}]*)\}(.*?)\r?$', dx)}
nex = 0
for kk, v in dxm.items():
    if re.match(r'^DENMARK(_.*)?$', kk) or re.match(r'^EMT_DENMARK_', kk):
        tk = kk.replace('DENMARK', 'ARAGON', 1)
        pat = re.compile(r'(?m)^\{' + re.escape(tk) + r'\}.*$')
        v2 = v.rstrip('\r')
        if pat.search(ex): ex = pat.sub(lambda mm: '{%s}%s' % (tk, v2), ex, count=1)
        else: ex = ex.rstrip('\r\n') + '\r\n{%s}%s\r\n' % (tk, v2)
        nex += 1

# ---------------- sound accent: aragon -> DolAmroth ----------------
acc = rd(FILES['acc'])
def set_acc(txt, accent, facs):
    mm = re.search(r'(?ms)(^accent\s+' + accent + r'\s*\r?\n\s*factions)([^\r\n]*)', txt)
    return txt[:mm.start(2)] + (' ' + facs if facs else '') + txt[mm.end(2):]
acc = re.sub(r'(?m)^(\s*factions\s+)aragon, jerusalem\s*$', r'\1jerusalem', acc)
acc = set_acc(acc, 'DolAmroth', 'aragon')

print('settlements moved to aragon:', REGIONS)
print('region religions set:', nreg, '| names added to names.txt:', len(add), '| expanded.txt keys set:', nex)
for name, role, age, traits, army in CHARS:
    print('  %-8s %-7s age %-3s at %s units: %s' % (name, role, age, CAPITAL if role == 'leader' else near_land(*CAPITAL), ', '.join(u for u, e in army)))
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
wr(FILES['strat'], new_strat); wr(FILES['smf'], smf); wr(FILES['regions'], regions); wr(FILES['dn'], dn)
wr16(FILES['names'], nk); wr16(FILES['exp'], ex); wr(FILES['acc'], acc)
for b in BINS:
    if os.path.exists(b): os.remove(b)
if os.path.exists(RWM): os.remove(RWM)
print('APPLIED (map.rwm deleted: it regenerates on the next launch)')
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
