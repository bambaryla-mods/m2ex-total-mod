"""Faction setup for a pulled D&C faction (B8.1), generalised from mu_campaign.py.
 - descr_sm_factions: religion, colours (D&C), no spawned_on_event for factions that start with land
 - names: D&C name list + strings (expanded.txt keys <DC>_* / EMT_<DC>_* -> <SLOT>_*), faction display name
 - descr_strat (thorns only): settlements moved from the rebels / Dale to the faction, leader + heir + generals + wife with armies, dead_until_resurrected removed;
   Dale is relocated to Sofia/Targoviste/Brasov (plan B9 'Dale -> Bulgaria/Romania'), Polotsk goes to the rebels.
 - region religion of the faction's regions -> northmen 90
 Adunaim / Dominion stay dead until their arrival scripts (no land, no characters here).
usage: python dc_campaign.py <thorns|adunaim|dominion> [--apply] [--restore]   (backup: snap_dccamp_<key>)"""
import re, sys, os, shutil, struct
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
SS, DC = B + r'\SS6.3\data', B + r'\Divide_and_Conquer\data'
CAMP = SS + r'\world\maps\campaign\imperial_campaign'
sys.path.insert(0, F2)
from dcfac_config import CFG
KEY = sys.argv[1]; C = CFG[KEY]; SLOT = C['slot']
FILES = {'strat': CAMP + r'\descr_strat.txt', 'smf': SS + r'\descr_sm_factions.txt', 'regions': SS + r'\world\maps\base\descr_regions.txt',
         'dn': SS + r'\descr_names.txt', 'names': SS + r'\text\names.txt', 'exp': SS + r'\text\expanded.txt', 'acc': SS + r'\descr_sounds_accents.txt'}
RWM = SS + r'\world\maps\base\map.rwm'
BINS = [SS + r'\text\names.txt.strings.bin', SS + r'\text\expanded.txt.strings.bin']
SNAP = F2 + r'\snap_dccamp_' + KEY
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in FILES.items():
        s = SNAP + '\\' + k
        if os.path.exists(s): shutil.copy(s, p)
    for b in BINS:
        if os.path.exists(b): os.remove(b)
    if os.path.exists(RWM): os.remove(RWM)
    print('restored'); sys.exit(0)
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
def wr(p, t, enc='latin-1'): open(p, 'wb').write(t.encode(enc))
def rd16(p): return open(p, 'rb').read().decode('utf-16')
def wr16(p, t): open(p, 'wb').write(b'\xff\xfe' + t.encode('utf-16-le'))

LEADER_TRAITS = 'Factionleader 1 , MilitaryInclination 1 , NaturalMilitarySkill 2 , GoodCommander 2 , BattleDread 1 , HarshJustice 2 , ReligionStarter 1 '
HEIR_TRAITS = 'Factionheir 1 , LoyaltyStarter 1 , ReligionStarter 1 , GovernorInclination 1 , GoodCommander 1 '
GEN_TRAITS = 'GoodCommander 2 , Loyal 3 , LoyaltyStarter 1 , ReligionStarter 1 '
SETUP = {
    'thorns': dict(dc_sm='byzantium', dc_names='byzantium', dc_str='BYZANTIUM', name='Tsardom of Thorns', land=True,
                   from_slave=['Reval', 'Turku'], from_other={'Novgorod': 'scotland', 'Pskov': 'scotland'}, capital='Novgorod', religion='northmen',
                   chars=[('Hawin', 'leader', 39, LEADER_TRAITS, 'Novgorod', [('High Paladins', 2), ('Regent Spearguard', 2), ('Thorn Bladesmen', 2), ('Regent Bowguard', 1), ('Vineyard Bowmen', 2), ('Vintner-Court Knights', 1), ('Thorn Guard', 1)]),
                          ('Swain', 'heir', 18, HEIR_TRAITS, 'Novgorod', [('Vintner-Court Paladins', 2), ('Thorn Riders', 1), ('Thorn Patrolers', 1), ('Thorn Guard', 2), ('Thorn Crossbowmen', 2)]),
                          ('Forthwin', None, 27, GEN_TRAITS, 'Pskov', [('Regent Spearguard', 2), ('Thorn Bladesmen', 2), ('Thorn Guard', 2), ('Vineyard Levies', 2)]),
                          ('Athalhere', None, 20, GEN_TRAITS, 'Reval', [('Athala Rangers', 2), ('Vineyard Bowmen', 2), ('Thorn Crossbowmen', 2), ('Vineyard Levies', 2)]),
                          ('Nurwe', None, 18, GEN_TRAITS, 'Turku', [('Moriquendi Sentinels', 2), ('Avari Warriors', 2), ('Avari Spearmen', 2), ('Avari Shadows', 2)])],
                   wife=('Asta', 'Hawin', 'Swain', 26)),
    'adunaim': dict(dc_sm='russia', dc_names='russia', dc_str='RUSSIA', name='Empire of Adunaim', land=False, religion='eneidain'),
    'dominion': dict(dc_sm='portugal', dc_names='portugal', dc_str='PORTUGAL', name='Angmar', land=False, religion='northmen'),
}
SU = SETUP[KEY]
REL_N = 'religions { orcish 0 elvish 0 eneidain 0 southron 0 heretic 5 dwarves 0 polish 0 evil 0 northmen 95 rhun 0 }'

# ---------------- map helpers ----------------
mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read()
W, H = struct.unpack('<HH', mb[12:16]); PIX = mb[18 + mb[0]:]
rt = [l for l in (re.sub(r';.*', '', l).strip() for l in rd(FILES['regions']).split('\n')) if l]
LANDC, REGCOL = set(), {}
i = 0
while i + 4 < len(rt):
    if rt[i].endswith('_Province') and re.match(r'^\d+\s+\d+\s+\d+$', rt[i + 4]):
        c = tuple(int(v) for v in rt[i + 4].split()); LANDC.add(c); REGCOL[rt[i]] = c; i += 5
    else: i += 1
def px(x, y):
    o = (y * W + x) * 3; return (PIX[o + 2], PIX[o + 1], PIX[o])
def klass(x, y):
    c = px(x, y)
    if c == (0, 0, 0): return 'settlement'
    if c == (255, 255, 255): return 'port'
    return 'land' if c in LANDC else 'sea'
def near_land(x, y):
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1), (0, -2), (2, 0), (0, 2), (-2, 0)):
        if klass(x + dx, y + dy) == 'land': return x + dx, y + dy
    raise SystemExit('no land tile near %d,%d' % (x, y))
def settlement_tile(region):
    col = REGCOL[region + '_Province']
    return [(x, y) for y in range(1, H - 1) for x in range(1, W - 1) if px(x, y) == (0, 0, 0) and any(px(x + dx, y + dy) == col for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
def strat_xy(x, y): return x, y            # descr_strat y runs bottom-up like the TGA rows (same convention as mu_campaign)

# ---------------- descr_strat (land factions) ----------------
new_strat = None; regions = rd(FILES['regions']); moved_info = []
strat = rd(FILES['strat'])
if SU['land']:
    idx = strat.index('>>>> start of factions section') if '>>>> start of factions section' in strat else strat.index('\r\nfaction\t')
    header, body = strat[:idx], strat[idx:]
    parts = re.split(r'\r\n(?=faction\t)', body)
    section_header, blocks = parts[0], parts[1:]
    FAC_RE = re.compile(r'^faction\t([A-Za-z_]+)')
    SR = re.compile(r'settlement(?: castle)?\r\n\{\r\n(?:[^\r\n]*\r\n)*?\}', re.M)
    bn = [FAC_RE.match(b).group(1) for b in blocks]
    def take(owner, region):
        k = bn.index(owner); sb = blocks[k]
        for m in SR.finditer(sb):
            if re.search(r'region\s+' + region + r'_Province', m.group(0)):
                end = m.end() + (2 if sb[m.end():m.end() + 2] == '\r\n' else 0)
                blocks[k] = sb[:m.start()] + sb[end:]; return m.group(0)
        raise SystemExit('settlement %s not in %s block' % (region, owner))
    got = {}
    for r in SU['from_slave']: got[r] = take('slave', r)
    for r, o in SU['from_other'].items(): got[r] = take(o, r)
    # Dale relocation
    DALE_NEW = ['Sofia', 'Targoviste', 'Brasov']
    dale_got = {r: take('slave', r) for r in DALE_NEW}
    polotsk = take('scotland', 'Polotsk')
    ks = bn.index('slave'); sbk = blocks[ks]
    mk = sbk.index('; >>>> start of diplomacy section <<<<')          # the rebel block runs to the end of the file: keep settlements before the diplomacy section
    blocks[ks] = sbk[:mk].rstrip('\r\n') + '\r\n' + polotsk + '\r\n\r\n' + sbk[mk:]
    # Dale: new settlements + characters moved to the new capital
    kd = bn.index('scotland'); db = blocks[kd]
    dcap = settlement_tile('Sofia')[0]
    def move_char(m):
        t = m.group(0); k_ = move_char.n; move_char.n += 1
        xy = dcap if k_ == 0 else near_land(*dcap)
        return re.sub(r'x \d+, y \d+', 'x %d, y %d' % xy, t, count=1)
    move_char.n = 0
    db = re.sub(r'(?m)^character\t[^\r\n]*x \d+, y \d+[^\r\n]*', move_char, db)
    head_end = db.index('\r\n', db.index('denari_kings_purse')) + 2
    db = db[:head_end] + '\r\n'.join(dale_got[r] for r in DALE_NEW) + '\r\n' + db[head_end:]
    blocks[kd] = db
    # the faction block
    kf = bn.index(SLOT); style = re.match(r'faction\t\w+, ([^\r\n]*)', blocks[kf]).group(1).strip()
    cap_tiles = {r: settlement_tile(r) for r in list(got)}
    def unit_line(n, e): return 'unit\t\t%s\t\t\texp %d armour 0 weapon_lvl 0' % (n.ljust(26), e)
    ctxt = []; used = {}
    for name, role, age, traits, where, army in SU['chars']:
        base = cap_tiles[where][0]; n_at = used.get(where, 0); used[where] = n_at + 1
        xy = base if n_at == 0 else near_land(*base)
        a = '\r\n'.join(unit_line(u, 1) for u, k in army for _ in range(k))
        rl = ', %s' % role if role else ''
        ctxt.append('character\t%s, named character, male%s, age %d, x %d, y %d \r\ntraits %s\r\narmy\r\n%s\r\n' % (name, rl, age, xy[0], xy[1], traits, a))
    w, a_, b_, wage = SU['wife']
    chars_txt = '\r\n'.join(ctxt) + '\r\ncharacter_record\t\t%s, \tfemale, age %d, alive, never_a_leader\r\n\r\nrelative \t%s,\t%s,\t%s,\tend\r\n' % (w, wage, a_, w, b_)
    pre = 'faction\t%s, %s\r\nai_label\t\tdefault\r\ndenari\t10000\r\ndenari_kings_purse\t8000\r\n' % (SLOT, style)
    blocks[kf] = pre + '\r\n'.join(got[r] for r in got) + '\r\n' + chars_txt
    new_strat = header + section_header + '\r\n' + '\r\n'.join(blocks)
    for r in list(got) + DALE_NEW:
        m = re.search(r'(?m)^' + r + r'_Province\r\n(?:[^\r\n]*\r\n){1,12}?(\t*)religions \{[^}]*\}', regions)
        if not m: raise SystemExit('region block not found: ' + r)
        old = re.search(r'religions \{[^}]*\}', m.group(0)).group(0)
        regions = regions[:m.start()] + m.group(0).replace(old, REL_N) + regions[m.end():]
    moved_info = ['%s <- %s' % (r, 'slave' if r in SU['from_slave'] else SU['from_other'][r]) for r in got] + ['Dale -> %s (Sofia capital %s)' % (DALE_NEW, dcap), 'Polotsk -> slave']

# ---------------- descr_sm_factions ----------------
smf = rd(FILES['smf']); dsm = rd(DC + r'\descr_sm_factions.txt')
dm = re.search(r'(?ms)^faction\t+' + SU['dc_sm'] + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', dsm).group(0)
pc = re.search(r'(?m)^primary_colour\s+(red \d+, green \d+, blue \d+)', dm).group(1); sc = re.search(r'(?m)^secondary_colour\s+(red \d+, green \d+, blue \d+)', dm).group(1)
m = re.search(r'(?ms)^faction\t+' + SLOT + r'\b[^\r\n]*\r\n.*?(?=^faction\t|\Z)', smf); blk = m.group(0)
nb = re.sub(r'^(faction\t+' + SLOT + r'),\s*spawned_on_event', r'\1', blk) if SU['land'] else blk
nb = re.sub(r'(?m)^(religion\s+)\S+', r'\g<1>' + SU['religion'], nb)
nb = re.sub(r'(?m)^(primary_colour\s+)red \d+, green \d+, blue \d+', lambda q: q.group(1) + pc, nb)
nb = re.sub(r'(?m)^(secondary_colour\s+)red \d+, green \d+, blue \d+', lambda q: q.group(1) + sc, nb)
nb = re.sub(r'(?m)^(can_have_princess\s+)\S+', r'\1no', nb)
smf = smf.replace(blk, nb)

# ---------------- names / text ----------------
dn = rd(FILES['dn']); ddn = rd(DC + r'\descr_names.txt')
def blocks_of(t):
    ps = re.split(r'(?m)^(?=faction:\s*\S+)', t)
    return ps[0], {re.match(r'faction:\s*(\S+)', p).group(1): p for p in ps[1:]}
_, sblk = blocks_of(dn); _, dblk = blocks_of(ddn)
eol = '\r\n'
newb = re.sub(r'^faction:\s*\S+', 'faction: ' + SLOT, dblk[SU['dc_names']].replace('\r\n', '\n'), count=1).replace('\n', eol)
if not newb.endswith(eol): newb += eol
dn = dn.replace(sblk[SLOT], newb)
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
        if nme.lower() in dkmap: kk, v = dkmap[nme.lower()]; add.append('{%s}%s' % (kk, v.rstrip('\r')))
        else: add.append('{%s}%s' % (nme, nme.replace('_', ' ')))
if add: nk = nk.rstrip('\r\n') + '\r\n' + '\r\n'.join(add) + '\r\n'
lst = set(x.strip().lower() for x in newb.replace('\r', '').split('\n'))
if SU['land']:
    for n, *_ in SU['chars']:
        if n.lower() not in lst: print('  !! %s not in the %s name list' % (n, SLOT))
    if SU['wife'][0].lower() not in lst: print('  !! wife %s not in the list' % SU['wife'][0])
ex = rd16(FILES['exp']); dx = rd16(DC + r'\text\expanded.txt')
dxm = {m.group(1): m.group(2) for m in re.finditer(r'(?m)^\{([^}]*)\}(.*?)\r?$', dx)}
nex = 0; DS = SU['dc_str']
for kk, v in dxm.items():
    if re.match(r'^%s(_.*)?$' % DS, kk) or re.match(r'^EMT_%s_' % DS, kk):
        tk = kk.replace(DS, SLOT.upper(), 1); v2 = v.rstrip('\r')
        pat = re.compile(r'(?m)^\{' + re.escape(tk) + r'\}.*$')
        if pat.search(ex): ex = pat.sub(lambda mm: '{%s}%s' % (tk, v2), ex, count=1)
        else: ex = ex.rstrip('\r\n') + '\r\n{%s}%s\r\n' % (tk, v2)
        nex += 1
ex = re.sub(r'(?m)^\{%s\}[^\r\n]*' % SLOT.upper(), lambda q: '{%s}%s' % (SLOT.upper(), SU['name']), ex, count=1)
assert '{%s}%s' % (SLOT.upper(), SU['name']) in ex

print('%s (%s): religion %s, colours %s / %s' % (SU['name'], SLOT, SU['religion'], pc, sc))
print('descr_strat changes:', moved_info or 'none (stays dead until its arrival script)')
print('names added to names.txt:', len(add), '| expanded.txt keys set:', nex)
if SU['land']:
    for name, role, age, traits, where, army in SU['chars']: print('  %-9s %-6s age %-3s at %-9s %d units' % (name, role or 'general', age, where, sum(k for u, k in army)))
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
if new_strat: wr(FILES['strat'], new_strat); wr(FILES['regions'], regions)
wr(FILES['smf'], smf); wr(FILES['dn'], dn); wr16(FILES['names'], nk); wr16(FILES['exp'], ex)
for b in BINS:
    if os.path.exists(b): os.remove(b)
if os.path.exists(RWM): os.remove(RWM)
print('APPLIED (map.rwm deleted: it regenerates on the next launch)')
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
