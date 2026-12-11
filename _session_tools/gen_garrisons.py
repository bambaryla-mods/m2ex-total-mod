"""B5 rebel garrisons by lore range (approved 2026-10-21). Rebel-held regions get one of five NEW rebel types, which fill the garrison of the settlement at the start:
  Numenor_Rebels (Dunedain-mix), Elven_Rebels (Elven-mix), Dwarven_Rebels (Dwarven-mix), Northmen_Rebels (Northmen-mix), Goatmen_Rebels (wild: gor/ungor/bestigor; later Forest Hordes).
 - regions per range: lore_ranges.json (user moved Rhodes, Bitlis, Malatya, Marrakesh from Dwarven to wild; Northmen trimmed to 11 regions)
 - descr_rebel_factions.txt: appends the 5 types (unit lines repeated = weights); text/rebel_faction_descr.txt: display names; descr_regions.txt: the region's rebel type
 - EDU: `slave` added to the ownership of the mix units used by rebels
 NOTE: the engine decides HOW MANY units a rebel garrison gets (settlement level); the requested 4/6/10 and 8/10/14 can not be set in data - see the report.
usage: python gen_garrisons.py [--apply] [--restore]   (backup: snap_garrisons; map.rwm is deleted)"""
import re, sys, os, json, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'reb': SS + r'\descr_rebel_factions.txt', 'regions': SS + r'\world\maps\base\descr_regions.txt', 'txt': SS + r'\text\rebel_faction_descr.txt', 'edu': SS + r'\export_descr_unit.txt'}
BINS = [SS + r'\text\rebel_faction_descr.txt.strings.bin', SS + r'\world\maps\base\map.rwm']
SNAP = F2 + r'\snap_garrisons'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p)
    for b in BINS:
        if os.path.exists(b): os.remove(b)
    print('restored'); sys.exit(0)
L = json.load(open(F2 + r'\lore_ranges.json'))
names = list(L['ranges'])
MOVE_WILD = {'Rhodes', 'Bitlis', 'Malatya', 'Marrakesh'}
rng = {}
for k, regs in L['ranges'].items():
    for r in regs:
        if r not in MOVE_WILD: rng[r] = k.split()[0]
wild = list(L['wild']) + sorted(MOVE_WILD)
for r in wild: rng[r] = 'W'
TYPE = {'1': 'Numenor_Rebels', '2': 'Elven_Rebels', '3': 'Dwarven_Rebels', '4': 'Northmen_Rebels', 'W': 'Goatmen_Rebels'}
DISPLAY = {'Numenor_Rebels': 'Numenorean Remnants', 'Elven_Rebels': 'Elven Remnants', 'Dwarven_Rebels': 'Dwarven Holdouts', 'Northmen_Rebels': 'Northmen Settlers', 'Goatmen_Rebels': 'Goatmen Herds'}
# (unit, weight): tier 1/2 garrison mixes
UNITS = {
 'Numenor_Rebels': [('Dunedain Foot Soldiers A', 4), ('Dunedain Foot Archers', 3), ('Dunedain Heavy Infantry B', 3), ('Dunedain Heavy Infantry A', 2), ('Dunedain Heavy Cavalry A', 1)],
 'Elven_Rebels': [('Elven Light Infantry', 4), ('Elven Archers', 4), ('Elven Heavy Infantry A', 1), ('Elven Heavy Archers', 1)],
 'Dwarven_Rebels': [('Dwarven Militia Mix', 3), ('Dwarven Spear Militia Mix', 3), ('Dwarven Crossbowmen Mix', 2), ('Dwarven Archers Mix', 2), ('Dwarven Shieldwall Mix', 2), ('Dwarven Line Infantry Mix', 2)],
 'Northmen_Rebels': [('Northmen Foot Soldiers', 4), ('Northmen Heavy Infantry B', 3), ('Northmen Light Cavalry', 2), ('Northmen Heavy Cavalry', 1), ('Northmen Foot Archers', 1)],
 'Goatmen_Rebels': [('Ungor Herd', 3), ('Ungor Raiders', 2), ('Ungor Spearmen', 2), ('Gor Herd', 3), ('Gor Shieldbearers', 1), ('Bestigor Herd', 2)],
}
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
reb = rd(FILES['reb']); assert 'Numenor_Rebels' not in reb
add = ''
for t, us in UNITS.items():
    add += '\r\nrebel_type\t\t\t%s\r\ncategory\t\t\tpeasant_revolt\r\nchance\t\t\t\t3\r\ndescription\t\t\t%s\r\n' % (t, t)
    for u, w in us: add += ''.join('unit\t\t\t\t%s\r\n' % u for _ in range(w))
reb = reb.rstrip('\r\n') + '\r\n' + add
txt = open(FILES['txt'], 'rb').read().decode('utf-16').rstrip('\r\n') + '\r\n' + '\r\n'.join('{%s}%s' % (k, v) for k, v in DISPLAY.items()) + '\r\n'
regions = rd(FILES['regions']); n = 0; miss = []
def setrebel(m):
    global n
    reg = m.group(1)
    if reg not in rng: return m.group(0)
    n += 1
    return m.group(0).replace(m.group(2), TYPE[rng[reg]], 1) if False else m.group(0)[:m.start(2) - m.start(0)] + TYPE[rng[reg]] + m.group(0)[m.end(2) - m.start(0):]
regions = re.sub(r'(?m)^(\w+)_Province\r?\n\t[^\r\n]+\r?\n\t[^\r\n]+\r?\n\t(\w+)', setrebel, regions)
edu = rd(FILES['edu'], 'cp1252'); changed = []
for t, us in UNITS.items():
    for u, w in us:
        m = re.search(r'(?ms)^type\s+' + re.escape(u) + r'\s*\r?\n.*?^(ownership\s+)([^\r\n]*)', edu)
        assert m, u
        owners = [x.strip() for x in m.group(2).split(',')]
        if 'slave' not in owners:
            edu = edu[:m.start(2)] + ', '.join(owners + ['slave']) + edu[m.end(2):]; changed.append(u)
cnt = {}
for r, k in rng.items(): cnt[TYPE[k]] = cnt.get(TYPE[k], 0) + 1
print('regions re-typed in descr_regions:', n, 'of', len(rng), '| per type:', cnt)
print('slave added to ownership of:', changed)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['reb'], 'wb').write(reb.encode('latin-1')); open(FILES['regions'], 'wb').write(regions.encode('latin-1')); open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
open(FILES['txt'], 'wb').write(b'\xff\xfe' + txt.encode('utf-16-le'))
for b in BINS:
    if os.path.exists(b): os.remove(b)
print('APPLIED')
