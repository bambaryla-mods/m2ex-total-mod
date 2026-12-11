"""Poland's starting armies (user spec): four armies of 10 units, one per sub-nation school: bodyguard first, then 2 mounted swordsmen, 2 handgunners, 4 halberdmen, 1 archers.
 leader (Thorn) = Polonus, heir = Burger, two new named generals: Roman (Thorn) and British (Gdansk). The old leader / heir armies are replaced.
usage: python gen_poland_armies.py [--apply] [--restore]   (backup: snap_polarmies)"""
import re, sys, os, shutil, struct
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\descr_strat.txt'; SNAP = F2 + r'\snap_polarmies\descr_strat.txt'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit(0)
ARMY = {  # school: (bodyguard, mounted swordsmen, handgunners, halberdmen, archers)
    'Polonus': ('Heavy Hussars bg', 'Polish Swordsmen of Empire mounted', 'Polish Handgunners', 'Polish Halberdmen', 'Polish Empire archers'),
    'Burger': ('Reiksguard bg', 'Swordsmen of Empire mounted', 'Handgunners', 'Halberdmen', 'Empire archers'),
    'Roman': ('Pretorian Guard bg', 'Roman Swordsmen of Empire mounted', 'Roman Handgunners', 'Roman Halberdmen', 'Roman Empire archers'),
    'British': ('Cuirassiers bg', 'British Swordsmen of Empire mounted', 'British Handgunners', 'British Halberdmen', 'British Empire archers')}
def units(s):
    bg, sw, hg, hb, ar = ARMY[s]
    return [(bg, 1)] + [(sw, 0)] * 2 + [(hg, 0)] * 2 + [(hb, 0)] * 4 + [(ar, 0)]
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
edu = rd(SS + r'\export_descr_unit.txt', 'cp1252')
for s in ARMY:
    for n, _ in units(s): assert re.search(r'(?m)^type\s+' + re.escape(n) + r'\s*$', edu), n
# free land tiles next to the two Poland towns
mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read(); W, H = struct.unpack('<HH', mb[12:16]); PIX = mb[18 + mb[0]:]
def px(x, y): o = (y * W + x) * 3; return (PIX[o + 2], PIX[o + 1], PIX[o])
rt_ = [l for l in (re.sub(r';.*', '', l).strip() for l in rd(SS + r'\world\maps\base\descr_regions.txt').split('\n')) if l]
REGCOL = {}; i = 0
while i + 4 < len(rt_):
    if rt_[i].endswith('_Province') and re.match(r'^\d+\s+\d+\s+\d+$', rt_[i + 4]): REGCOL[rt_[i][:-9]] = tuple(int(v) for v in rt_[i + 4].split()); i += 5
    else: i += 1
import json
ALLSET = [(x, y) for n, o, l, x, y in json.load(open(F2 + '/region_table.json'))]
def near(region, tx, ty, taken):                      # a tile of the town's own region at least 3 tiles from every settlement (the 1-2 tile ones were rejected as 'invalid tile'), as close to the town as possible
    best = None
    for dy in range(-9, 10):
        for dx in range(-9, 10):
            x, y = tx + dx, ty + dy
            if px(x, y) != REGCOL[region] or (x, y) in taken or any(max(abs(x - a), abs(y - b)) < 3 for a, b in ALLSET): continue
            if any(max(abs(x - a), abs(y - b)) < 2 for a, b in taken): continue
            d = abs(dx) + abs(dy)
            if best is None or d < best[0]: best = (d, x, y)
    return best[1:] if best else None
taken = {(211, 228), (212, 228)}
t3 = near('Thorn', 213, 228, taken); taken.add(t3); t4 = near('Gdansk', 204, 234, taken)
print('new generals at', t3, t4)
s = rd(P); a = s.index('faction\tpoland,'); b = s.index('faction\t', a + 10); blk = s[a:b]
def armyblock(sc):
    return 'army\r\n' + '\r\n'.join('unit\t\t%s\t\t\texp %d armour 0 weapon_lvl 0' % (n, e) for n, e in units(sc)) + '\r\n'
def replace_army(blk, namepat, sc):
    m = re.search(r'(character\t' + namepat + r'[^\r\n]*\r\ntraits[^\r\n]*\r\n)army\r\n(?:unit[^\r\n]*\r\n)+', blk); assert m, namepat
    return blk[:m.start()] + m.group(1) + armyblock(sc) + blk[m.end():]
blk = replace_army(blk, 'Wladyslaw Piast', 'Polonus'); blk = replace_army(blk, 'Boleslaw Piast', 'Burger')
d = rd(SS + r'\descr_names.txt'); nm = re.search(r'(?ms)^faction:\s*poland\b.*?characters\s*\r?\n(.*?)(?=\r?\n\s*(?:surnames|women|;|faction)|\Z)', d).group(1)
NAMES = [x.strip() for x in nm.split('\n') if x.strip()]
new = ''
for (x, y), sc, name in ((t3, 'Roman', NAMES[20 % len(NAMES)]), (t4, 'British', NAMES[40 % len(NAMES)])):
    new += 'character\t%s, named character, male, age 34, x %d, y %d\r\ntraits GoodCommander 1 , NaturalMilitarySkill 1\r\n%s\r\n' % (name, x, y, armyblock(sc))
k = blk.index('character_record'); blk = blk[:k] + new + blk[k:]
print('generals:', re.findall(r'character\t([^,]+), named character', blk))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
open(P, 'wb').write((s[:a] + blk + s[b:]).encode('latin-1')); print('APPLIED')
