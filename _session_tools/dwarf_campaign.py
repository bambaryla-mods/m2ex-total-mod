"""Section 4b: make Erebor (moors), Khazad-dum (norway) and Ered Luin (hungary) real campaign factions in SS6.3.
usage: python dwarf_campaign.py [--apply] [--restore]
"""
import re, sys, os, shutil, struct
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
CAMP = SS + r'\world\maps\campaign\imperial_campaign'
FILES = {'strat': CAMP + r'\descr_strat.txt', 'smf': SS + r'\descr_sm_factions.txt', 'regions': SS + r'\world\maps\base\descr_regions.txt',
         'dn': SS + r'\descr_names.txt', 'names': SS + r'\text\names.txt', 'exp': SS + r'\text\expanded.txt'}
RWM = SS + r'\world\maps\base\map.rwm'
BINS = [SS + r'\text\names.txt.strings.bin', SS + r'\text\expanded.txt.strings.bin']
SNAP = F + r'\snap_dwc'
APPLY = '--apply' in sys.argv

if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s):
            shutil.copy(s, p)
    for b in BINS:
        if os.path.exists(b):
            os.remove(b)
    if os.path.exists(RWM):
        os.remove(RWM)
    print('restored (map.rwm deleted so it regenerates)')
    sys.exit(0)

def rd(p, enc='latin-1'):
    return open(p, 'rb').read().decode(enc)
def wr(p, t, enc='latin-1'):
    open(p, 'wb').write(t.encode(enc))
def rd16(p):
    return open(p, 'rb').read().decode('utf-16')
def wr16(p, t):
    open(p, 'wb').write(b'\xff\xfe' + t.encode('utf-16-le'))

# ---------------- plan ----------------
REGIONS = {'moors': ['Bergen', 'Eikundarsund'], 'hungary': ['Bern', 'Staufen', 'Innsbruck'], 'norway': ['Thessalonica', 'Scopia', 'Durazzo']}
CAPITAL = {'moors': (116, 281), 'hungary': (133, 183), 'norway': (242, 139)}
LEADER_TRAITS = 'Factionleader 1 , GovernorInclination 1 , Eastern_Edu 1 , Poet 1 , PublicFaith 3 , GoodCommander 3 , Energetic 1 , ReligionStarter 1 '
HEIR_TRAITS = 'Factionheir 1 , LoyaltyStarter 1 , GovernorInclination 1 , Eastern_Edu 1 , PublicFaith 3 , Intelligent 1 , ReligionStarter 1 '
# (name, role, age, army[(unit, exp)])
CHARS = {
 'moors': [('Dain', 'leader', 64, [('Sons of the Fallen', 5), ('Erebor Infantry', 1), ('Erebor Infantry', 1), ('Kings Shields', 1), ('Erebor Axethrowers', 1)]),
           ('Thorin', 'heir', 35, [('Durins Guard', 5), ('Iron Hills Mattocks', 1), ('Kings Axes', 1), ('Stonefoot Spearmen', 1), ('Axeguard of Erebor', 3)])],
 'hungary': [('Gor', 'leader', 44, [('Gabilgathol Guard', 4), ('Dwarven Labourers', 1), ('Dwarven Labourers', 1), ('Ered Luin Militia', 1), ('Longbeard Swordsmen', 2)]),
             ('Grain', 'heir', 26, [('Broadbeam Marksmen', 3), ('Ered Luin Scouts', 1), ('Ered Luin Pikemen', 1), ('Longbeard Phalanx', 2), ('Firebeard Warriors', 1)])],
 'norway': [('Balin', 'leader', 53, [('Balins Guard', 4), ('Khazad Volunteers', 1), ('Khazad Sentries', 1), ('Dwarven Labourers', 1), ('Hithaeglir Beast Hunters', 2)]),
            ('Ori', 'heir', 30, [('Zenith Guard', 3), ('Legion Shieldguard', 2), ('Legion Deeping Guard', 2), ('Beorning Warriors', 1), ('Woodland Sentinels', 2)])],
}
WIVES = {'hungary': ('Drumba', 'Gor', 'Grain'), 'norway': ('Amma', 'Balin', 'Ori')}
COLOURS = {'moors': ('163, 30, 47', '134, 141, 125'), 'norway': ('60, 60, 60', '25, 25, 25'), 'hungary': ('40, 52, 102', '118, 135, 145')}

# ---------------- map helpers ----------------
mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read()
W, H = struct.unpack('<HH', mb[12:16])
PIX = mb[18 + mb[0]:]
rt = [re.sub(r';.*', '', l).strip() for l in rd(FILES['regions']).split('\n')]
rt = [l for l in rt if l]
LANDC = set()
i = 0
while i + 4 < len(rt):
    if rt[i].endswith('_Province') and re.match(r'^\d+\s+\d+\s+\d+$', rt[i + 4]):
        LANDC.add(tuple(int(v) for v in rt[i + 4].split()))
        i += 5
    else:
        i += 1
def klass(x, y):
    o = (y * W + x) * 3
    c = (PIX[o + 2], PIX[o + 1], PIX[o])
    if c == (0, 0, 0): return 'settlement'
    if c == (255, 255, 255): return 'port'
    return 'land' if c in LANDC else 'sea'
def near_land(x, y):
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1), (0, -2), (2, 0)):
        if klass(x + dx, y + dy) == 'land':
            return x + dx, y + dy
    raise SystemExit('no land tile near %d,%d' % (x, y))

# ---------------- descr_strat ----------------
strat = rd(FILES['strat'])
idx = strat.index('>>>> start of factions section')
header, body = strat[:idx], strat[idx:]
parts = re.split(r'\r\n(?=faction\t)', body)
section_header, blocks = parts[0], parts[1:]
FAC_RE = re.compile(r'^faction\t([A-Za-z_]+)')
SR = re.compile(r'settlement(?: castle)?\r\n\{\r\n(?:[^\r\n]*\r\n)*?\}', re.M)
bn = [FAC_RE.match(b).group(1) for b in blocks]
moved = {}
slave_i = bn.index('slave')
sb = blocks[slave_i]
for fac, regs in REGIONS.items():
    for r in regs:
        found = None
        for m in SR.finditer(sb):
            if re.search(r'region\s+' + r + r'_Province', m.group(0)):
                found = m
                break
        if fac == 'moors':
            continue
        if not found:
            raise SystemExit('settlement %s not in slave block' % r)
        moved[r] = found.group(0)
        end = found.end() + (2 if sb[found.end():found.end() + 2] == '\r\n' else 0)
        sb = sb[:found.start()] + sb[end:]
blocks[slave_i] = sb

def unit_line(n, e):
    return 'unit\t\t%s\t\t\texp %d armour 0 weapon_lvl 0' % (n.ljust(24), e)

def char_text(fac, name, role, age, army, xy):
    traits = LEADER_TRAITS if role == 'leader' else HEIR_TRAITS
    return ('character\t%s, named character, male, %s, age %d, x %d, y %d \r\ntraits %s\r\narmy\r\n%s\r\n' % (
        name, role, age, xy[0], xy[1], traits, '\r\n'.join(unit_line(n, e) for n, e in army)))

def chars_block(fac):
    cx, cy = CAPITAL[fac]
    out = []
    for k, (name, role, age, army) in enumerate(CHARS[fac]):
        xy = (cx, cy) if k == 0 else near_land(cx, cy)
        out.append(char_text(fac, name, role, age, army, xy))
    txt = '\r\n'.join(out)
    if fac in WIVES:
        w, a, b = WIVES[fac]
        txt += '\r\ncharacter_record %s, female, age %d, alive, never_a_leader\r\nrelative %s, %s, %s, end\r\n' % (w, 40 if fac == 'hungary' else 50, a, w, b)
    return txt

for fac in ('hungary', 'norway'):
    k = bn.index(fac)
    pre = ('faction\t%s, %s\r\nai_label\t\tislam\r\ndenari\t10000\r\ndenari_kings_purse\t8000\r\n' %
           (fac, re.match(r'faction\t\w+, ([^\r\n]*)', blocks[k]).group(1).strip()))
    sett = '\r\n'.join(moved[r] for r in REGIONS[fac]) + '\r\n'
    blocks[k] = pre + sett + chars_block(fac)
km = bn.index('moors')
mb_ = blocks[km]
ci = mb_.index('character\tDain')
rec = re.search(r'character_record[^\r\n]*\r\nrelative[^\r\n]*\r\n?', mb_[ci:])
blocks[km] = mb_[:ci] + '\r\n'.join(char_text('moors', n, r, a, ar, (116, 281) if r == 'leader' else (116, 280)) for n, r, a, ar in CHARS['moors']) + '\r\n' + (rec.group(0) if rec else '')
new_strat = header + section_header + '\r\n' + '\r\n'.join(blocks)

# ---------------- descr_sm_factions ----------------
smf = rd(FILES['smf'])
for fac in ('moors', 'norway', 'hungary'):
    m = re.search(r'(?ms)^faction\t+' + fac + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', smf)
    blk = m.group(0)
    nb = re.sub(r'^(faction\t+' + fac + r'),\s*spawned_on_event', r'\1', blk)
    nb = re.sub(r'(?m)^(culture\s+)\S+', r'\1middle_eastern', nb)
    nb = re.sub(r'(?m)^(religion\s+)\S+', r'\1dwarves', nb)
    p, s = COLOURS[fac]
    pr, pg, pb = [x.strip() for x in p.split(',')]
    sr, sg, sb2 = [x.strip() for x in s.split(',')]
    nb = re.sub(r'(?m)^(primary_colour\s+)red \d+, green \d+, blue \d+', r'\g<1>red %s, green %s, blue %s' % (pr, pg, pb), nb)
    nb = re.sub(r'(?m)^(secondary_colour\s+)red \d+, green \d+, blue \d+', r'\g<1>red %s, green %s, blue %s' % (sr, sg, sb2), nb)
    smf = smf.replace(blk, nb)

# ---------------- descr_regions: starting religion ----------------
regions = rd(FILES['regions'])
REL = 'religions { orcish 0 elvish 0 eneidain 0 southron 0 heretic 5 dwarves 90 polish 0 evil 0 northmen 5 rhun 0 }'
nreg = 0
for fac, regs in REGIONS.items():
    for r in regs:
        m = re.search(r'(?m)^' + r + r'_Province\r\n(?:[^\r\n]*\r\n){1,12}?(\t*)religions \{[^}]*\}', regions)
        if not m:
            raise SystemExit('region block not found: ' + r)
        old = re.search(r'religions \{[^}]*\}', m.group(0)).group(0)
        regions = regions[:m.start()] + m.group(0).replace(old, REL) + regions[m.end():]
        nreg += 1

# ---------------- names / text ----------------
dn = rd(FILES['dn'])
ddn = rd(DC + r'\descr_names.txt')
def blocks_of(t):
    ps = re.split(r'(?m)^(?=faction:\s*\S+)', t)
    return ps[0], {re.match(r'faction:\s*(\S+)', p).group(1): p for p in ps[1:]}
_, sblk = blocks_of(dn)
_, dblk = blocks_of(ddn)
eol = '\r\n'
for fac in ('norway', 'hungary'):
    nb = dblk[fac].replace('\r\n', '\n').replace('\n', eol)
    if not nb.endswith(eol):
        nb += eol
    dn = dn.replace(sblk[fac], nb)
newblk = {f: dblk[f] for f in ('norway', 'hungary')}
need_names = set()
for fac in ('norway', 'hungary'):
    for l in newblk[fac].replace('\r', '').split('\n'):
        l = l.strip()
        if l and not l.startswith(('faction', 'characters', 'surnames', 'women', ';')):
            need_names.add(l)
for fac in CHARS:
    for n, *_ in CHARS[fac]:
        pass
nk = rd16(FILES['names'])
dk = rd16(DC + r'\text\names.txt')
have = {m.group(1).lower() for m in re.finditer(r'(?m)^\{([^}]*)\}', nk)}
dkmap = {m.group(1).lower(): (m.group(1), m.group(2)) for m in re.finditer(r'(?m)^\{([^}]*)\}(.*)$', dk)}
add = []
for nme in sorted(need_names):
    if nme.lower() not in have:
        if nme.lower() in dkmap:
            k, v = dkmap[nme.lower()]
            add.append('{%s}%s' % (k, v.rstrip('\r')))
        else:
            add.append('{%s}%s' % (nme, nme.replace('_', ' ')))
nk = nk.rstrip('\r\n') + '\r\n' + '\r\n'.join(add) + '\r\n' if add else nk
# characters used in descr_strat must be in the faction's list
for fac in ('norway', 'hungary'):
    lst = set(x.strip().lower() for x in newblk[fac].replace('\r', '').split('\n'))
    for n, *_ in CHARS[fac]:
        if n.lower() not in lst:
            print('  !! %s not in %s name list' % (n, fac))
    w = WIVES[fac][0]
    if w.lower() not in lst:
        print('  !! wife %s not in %s list' % (w, fac))

ex = rd16(FILES['exp'])
dx = rd16(DC + r'\text\expanded.txt')
dxm = {m.group(1): m.group(2) for m in re.finditer(r'(?m)^\{([^}]*)\}(.*?)\r?$', dx)}
nex = 0
for k, v in dxm.items():
    if re.match(r'^(MOORS|NORWAY|HUNGARY)$', k) or re.match(r'^EMT_(MOORS|NORWAY|HUNGARY)_', k):
        pat = re.compile(r'(?m)^\{' + re.escape(k) + r'\}.*$')
        if pat.search(ex):
            ex = pat.sub(lambda m: '{%s}%s' % (k, v.rstrip('\r')), ex, count=1)
        else:
            ex = ex.rstrip('\r\n') + '\r\n{%s}%s\r\n' % (k, v.rstrip('\r'))
        nex += 1

print('settlements moved:', {r: [f for f, rs in REGIONS.items() if r in rs][0] for r in moved})
print('region religions set:', nreg, '| names added to names.txt:', len(add), '| expanded.txt keys set:', nex)
for fac in CHARS:
    for n, role, age, army in CHARS[fac]:
        print('  %-8s %-7s %-6s age %-3s units: %s' % (fac, n, role, age, ', '.join(u for u, e in army)))
if not APPLY:
    print('[DRY RUN]')
    sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k):
        shutil.copy(p, SNAP + '\\' + k)
wr(FILES['strat'], new_strat)
wr(FILES['smf'], smf)
wr(FILES['regions'], regions)
wr(FILES['dn'], dn)
wr16(FILES['names'], nk)
wr16(FILES['exp'], ex)
for b in BINS:
    if os.path.exists(b):
        os.remove(b)
if os.path.exists(RWM):
    os.remove(RWM)
print('APPLIED (map.rwm deleted: it regenerates on the next launch)')
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
