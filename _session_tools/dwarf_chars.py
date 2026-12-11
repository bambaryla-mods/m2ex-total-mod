"""Add extra characters (generals + a diplomat) to Erebor, Khazad-dum and Ered Luin. usage: python dwarf_chars.py [--apply] [--restore]"""
import re, sys, os, shutil, struct
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
SSD = BASE + r'\SS6.3\data'
P = SSD + r'\world\maps\campaign\imperial_campaign\descr_strat.txt'
SNAP = F + r'\strat_before_chars.txt'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit(0)

GEN_TRAITS = 'LoyaltyStarter 1 , GovernorInclination 1 , Eastern_Edu 1 , PublicFaith 2 , GoodCommander 2 , Brave 1 , ReligionStarter 1 '
DIP_TRAITS = 'GoodDiplomat 4 , NaturalDiplomatSkill 1 , AgentPiety 1 '
# faction: generals [(name, age, army, tile or None=auto)], diplomat (name, age, tile)
PLAN = {
 'moors': dict(gen=[('Gloin', 56, [('Durins Guard', 3), ('Dwarven Labourers', 1), ('Dwarven Labourers', 1), ('Kings Shields', 1)], (120, 269)),
                    ('Gimli', 24, [('Axeguard of Erebor', 5), ('Kings Axes', 1), ('Iron Hills Mattocks', 1)], None)],
               dip=('Bofur', 24, (116, 281)), anchor=(116, 281), record_marker='character_record\t\tAmbraka'),
 'hungary': dict(gen=[('Nar', 22, [('Tumunzahar Nobles', 3), ('Firebeard Warriors', 1), ('Ered Luin Militia', 1)], (160, 185))],
                 dip=('Anar', 24, (133, 183)), anchor=(133, 183), record_marker='character_record\t\tDrumba'),
 'norway': dict(gen=[('Oin', 52, [('Zenith Guard', 3), ('Legion Hammerguard', 1), ('Khazad Volunteers', 1)], (233, 149)),
                     ('Frar', 40, [('Khazad-dum Reclaimers', 2), ('Legion Shieldguard', 1), ('Hithaeglir Beast Hunters', 1)], (221, 143))],
                dip=('Bifur', 24, (242, 139)), anchor=(242, 139), record_marker='character_record\t\tAmma'),
}
# ---- ownership / names sanity ----
text, units = load_units('SS6.3')
OWN = {n.lower(): {x.strip() for x in (field(b, 'ownership') or '').split(',')} for n, s, e, b in units}
dn = open(SSD + r'\descr_names.txt', 'rb').read().decode('latin-1').replace('\r', '')
def male(fac):
    m = re.search(r'(?m)^faction:\s*' + fac + r'\b(.*?)(?=^faction:|\Z)', dn, re.S).group(1)
    i = m.index('characters'); j = m.index('women') if 'women' in m else len(m)
    return {x.strip() for x in m[i:j].split('\n')}
for fac, d in PLAN.items():
    ml = male(fac)
    for nm, age, army, xy in d['gen']:
        assert nm in ml, (fac, nm)
        for u, e in army:
            assert fac in OWN[u.lower()], (fac, u, 'not owned')
    assert d['dip'][0] in ml, (fac, d['dip'][0])
# ---- terrain: slope metric calibrated on existing character tiles ----
def tga(p):
    b = open(p, 'rb').read(); w, h = struct.unpack('<HH', b[12:16]); return w, h, b[18 + b[0]:]
W, H, PIX = tga(SSD + r'\world\maps\base\map_regions.tga')
HW, HH, HT = tga(SSD + r'\world\maps\base\map_heights.tga')
rt = [l for l in (re.sub(r';.*', '', x).strip() for x in open(SSD + r'\world\maps\base\descr_regions.txt', encoding='latin-1').read().split('\n')) if l]
LANDC = set(); i = 0
while i + 4 < len(rt):
    if rt[i].endswith('_Province') and re.match(r'^\d+\s+\d+\s+\d+$', rt[i + 4]):
        LANDC.add(tuple(int(v) for v in rt[i + 4].split())); i += 5
    else: i += 1
def klass(x, y):
    o = (y * W + x) * 3; c = (PIX[o + 2], PIX[o + 1], PIX[o])
    if c == (0, 0, 0): return 'settlement'
    if c == (255, 255, 255): return 'port'
    return 'land' if c in LANDC else 'sea'
def hv(x, y): return HT[((2 * y + 1) * HW + 2 * x + 1) * 3 + 2]
def slope(x, y): return max(abs(hv(x, y) - hv(x + dx, y + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
strat = open(P, 'rb').read().decode('latin-1')
tiles = [(int(a), int(b)) for a, b in re.findall(r'(?m)^character\t[^\r\n]*?, x (\d+), y (\d+)', strat)]
good = [slope(x, y) for x, y in tiles if klass(x, y) in ('land', 'settlement')]
LIMIT = sorted(good)[int(len(good) * 0.9) - 1]
print('existing character tiles: %d, slope p90 = %d (max %d)' % (len(good), LIMIT, max(good)))
used = set(tiles)
def auto_tile(cx, cy):
    best = None
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            x, y = cx + dx, cy + dy
            if (x, y) in used or klass(x, y) != 'land' or hv(x, y) < 1:
                continue
            s = slope(x, y)
            d = abs(dx) + abs(dy)
            if s <= LIMIT and (best is None or (d, s) < best[0]):
                best = ((d, s), (x, y))
    if not best:
        raise SystemExit('no calm tile near %s' % ((cx, cy),))
    return best[1]

def uline(n, e):
    return 'unit\t\t%s\t\t\texp %d armour 0 weapon_lvl 0' % (n.ljust(24), e)
out = {}
for fac, d in PLAN.items():
    txt = ''
    for nm, age, army, xy in d['gen']:
        if xy is None:
            xy = auto_tile(*d['anchor']) if fac != 'moors' else auto_tile(120, 269)
        used.add(xy)
        txt += 'character\t%s, named character, male, age %d, x %d, y %d \r\ntraits %s\r\narmy\r\n%s\r\n\r\n' % (nm, age, xy[0], xy[1], GEN_TRAITS, '\r\n'.join(uline(u, e) for u, e in army))
        print('  %-8s %-7s general at %s (%s)' % (fac, nm, xy, klass(*xy)))
    dn_, dage, dxy = d['dip']
    txt += 'character\t%s, diplomat, male, age %d, x %d, y %d \r\ntraits %s\r\n\r\n' % (dn_, dage, dxy[0], dxy[1], DIP_TRAITS)
    print('  %-8s %-7s diplomat at %s' % (fac, dn_, dxy))
    out[fac] = txt
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)
if not os.path.exists(SNAP):
    shutil.copy(P, SNAP)
body_i = strat.index('>>>> start of factions section')
for fac, d in PLAN.items():
    m = re.search(r'(?m)^faction\t' + fac + r'\b', strat[body_i:])
    s = body_i + m.start()
    nxt = re.search(r'\r\nfaction\t', strat[s + 10:])
    e = s + 10 + nxt.start()
    blk = strat[s:e]
    k = blk.index(d['record_marker'])
    blk = blk[:k] + out[fac] + blk[k:]
    strat = strat[:s] + blk + strat[e:]
open(P, 'wb').write(strat.encode('latin-1'))
print('APPLIED')
