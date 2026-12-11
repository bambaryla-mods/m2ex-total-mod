"""B5b: rebel garrison units must be RECRUITABLE by the rebels ('slave') - the engine fills a rebel garrison from recruit_pool lines `requires factions { slave, } and hidden_resource <tag>`
(gen_garrisons.py only set the rebel type lists -> empty garrisons). This script:
 - removes the old tag-gated slave recruit lines (Vampire skeleton / Balchoth / Corsairs ... per region tag); the pirate `holk Spawn` lines stay
 - declares 5 hidden resources gr_numenor gr_elven gr_dwarven gr_northmen gr_goat and appends the right one to the hidden_resources line of every rebel region (descr_regions)
 - writes recruit_pool lines into the capability of every core_building / core_castle_building level: initial = max = the garrison size of that settlement size
   (town 4 / large town 6 / city 10 for the lore mixes; goatmen 8 / 10 / 14; villages 2 / 4), spread over the range's units
usage: python gen_garrison_pools.py [--apply] [--restore]   (backup: snap_garrison_pools; map.rwm deleted)"""
import re, sys, os, json, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'edb': SS + r'\export_descr_buildings.txt', 'regions': SS + r'\world\maps\base\descr_regions.txt'}
RWM = SS + r'\world\maps\base\map.rwm'
SNAP = F2 + r'\snap_garrison_pools'
if '--restore' in sys.argv:
    for k, p in FILES.items(): shutil.copy(SNAP + '\\' + k, p)
    if os.path.exists(RWM): os.remove(RWM)
    print('restored'); sys.exit(0)
TAG = {'Numenor_Rebels': 'gr_numenor', 'Elven_Rebels': 'gr_elven', 'Dwarven_Rebels': 'gr_dwarven', 'Northmen_Rebels': 'gr_northmen', 'Goatmen_Rebels': 'gr_goat'}
# garrison composition per settlement class: t = town (wooden_pallisade / wooden_castle), l = large town, c = city and bigger, v = village (motte_and_bailey)
MIX = {
 'Numenor_Rebels': {'v': [('Dunedain Foot Soldiers A', 2)],
   't': [('Dunedain Foot Soldiers A', 2), ('Dunedain Foot Archers', 1), ('Dunedain Heavy Infantry B', 1)],
   'l': [('Dunedain Foot Soldiers A', 2), ('Dunedain Foot Archers', 2), ('Dunedain Heavy Infantry B', 1), ('Dunedain Heavy Infantry A', 1)],
   'c': [('Dunedain Foot Soldiers A', 3), ('Dunedain Foot Archers', 2), ('Dunedain Heavy Infantry B', 2), ('Dunedain Heavy Infantry A', 2), ('Dunedain Heavy Cavalry A', 1)]},
 'Elven_Rebels': {'v': [('Elven Light Infantry', 1), ('Elven Archers', 1)],
   't': [('Elven Light Infantry', 2), ('Elven Archers', 2)],
   'l': [('Elven Light Infantry', 3), ('Elven Archers', 3)],
   'c': [('Elven Light Infantry', 4), ('Elven Archers', 4), ('Elven Heavy Infantry A', 1), ('Elven Heavy Archers', 1)]},
 'Dwarven_Rebels': {'v': [('Dwarven Militia Mix', 1), ('Dwarven Spear Militia Mix', 1)],
   't': [('Dwarven Militia Mix', 1), ('Dwarven Spear Militia Mix', 1), ('Dwarven Crossbowmen Mix', 1), ('Dwarven Archers Mix', 1)],
   'l': [('Dwarven Militia Mix', 1), ('Dwarven Spear Militia Mix', 1), ('Dwarven Crossbowmen Mix', 1), ('Dwarven Archers Mix', 1), ('Dwarven Shieldwall Mix', 1), ('Dwarven Line Infantry Mix', 1)],
   'c': [('Dwarven Militia Mix', 2), ('Dwarven Spear Militia Mix', 2), ('Dwarven Crossbowmen Mix', 1), ('Dwarven Archers Mix', 1), ('Dwarven Shieldwall Mix', 2), ('Dwarven Line Infantry Mix', 2)]},
 'Northmen_Rebels': {'v': [('Northmen Foot Soldiers', 2)],
   't': [('Northmen Foot Soldiers', 2), ('Northmen Heavy Infantry B', 1), ('Northmen Light Cavalry', 1)],
   'l': [('Northmen Foot Soldiers', 3), ('Northmen Heavy Infantry B', 1), ('Northmen Light Cavalry', 1), ('Northmen Heavy Cavalry', 1)],
   'c': [('Northmen Foot Soldiers', 4), ('Northmen Heavy Infantry B', 3), ('Northmen Light Cavalry', 1), ('Northmen Heavy Cavalry', 1), ('Northmen Foot Archers', 1)]},
 'Goatmen_Rebels': {'v': [('Ungor Herd', 2), ('Gor Herd', 1), ('Ungor Raiders', 1)],
   't': [('Ungor Herd', 2), ('Ungor Raiders', 2), ('Ungor Spearmen', 1), ('Gor Herd', 2), ('Bestigor Herd', 1)],
   'l': [('Ungor Herd', 3), ('Ungor Raiders', 2), ('Ungor Spearmen', 1), ('Gor Herd', 2), ('Gor Shieldbearers', 1), ('Bestigor Herd', 1)],
   'c': [('Ungor Herd', 4), ('Ungor Raiders', 2), ('Ungor Spearmen', 2), ('Gor Herd', 3), ('Gor Shieldbearers', 1), ('Bestigor Herd', 2)]},
}
for r, d in MIX.items():
    want = {'t': 8, 'l': 10, 'c': 14, 'v': 4} if r == 'Goatmen_Rebels' else {'t': 4, 'l': 6, 'c': 10, 'v': 2}
    for c, us in d.items(): assert sum(n for _, n in us) == want[c] or (c == 'v' and r != 'Goatmen_Rebels' and sum(n for _, n in us) == 2), (r, c, sum(n for _, n in us))
CLASS = {'wooden_pallisade': 't', 'wooden_wall': 'l', 'stone_wall': 'c', 'large_stone_wall': 'c', 'huge_stone_wall': 'c',
         'motte_and_bailey': 'v', 'wooden_castle': 't', 'castle': 'l', 'fortress': 'c', 'citadel': 'c'}
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
edb = rd(FILES['edb'], 'cp1252')
# 1) remove tag-gated slave recruit lines
lines = edb.split('\r\n'); keep = []; removed = 0
for l in lines:
    if re.match(r'\s*recruit_pool\s', l) and re.search(r'factions\s*\{[^}]*\bslave\b[^}]*\}', l) and 'hidden_resource' in l: removed += 1; continue
    keep.append(l)
edb = '\r\n'.join(keep)
# 2) hidden resources
hm = re.search(r'(?m)^hidden_resources([^\r\n]*)', edb); assert 'gr_goat' not in hm.group(0)
edb = edb[:hm.end()] + ' ' + ' '.join(TAG.values()) + edb[hm.end():]
# 3) capability lines per core building level
added = 0
for bname in ('core_building', 'core_castle_building'):
    i = edb.index('building ' + bname + '\r\n{'); j = edb.index('\r\nbuilding ', i + 10)
    seg = edb[i:j]
    for lv, cls in CLASS.items():
        m = re.search(r'(\r\n    ' + lv + r' \w+ requires[^\r\n]*\r\n    \{\r\n(?:.*?\r\n)*?      capability\r\n      \{\r\n)', seg)
        if not m: continue
        add = ''
        for rt, tag in TAG.items():
            for u, n in MIX[rt][cls]:
                add += '        recruit_pool "%s"  %d   0.0   %d  0  requires factions { slave, } and hidden_resource %s\r\n' % (u, n, n, tag); added += 1
        seg = seg[:m.end()] + add + seg[m.end():]
    edb = edb[:i] + seg + edb[j:]
# 4) region tags
reg = rd(FILES['regions']); L = json.load(open(F2 + r'\lore_ranges.json'))
# the region -> rebel type comes from descr_regions itself (gen_garrisons.py already wrote it)
n = [0]
def tagit(m):
    rt = m.group(3)
    if rt not in TAG: return m.group(0)
    n[0] += 1
    return m.group(1) + m.group(4) + ', ' + TAG[rt]
reg = re.sub(r'(?m)^(\w+_Province\r?\n\t[^\r\n]+\r?\n\t[^\r\n]+\r?\n\t(\w+)\r?\n\t[^\r\n]+\r?\n\t)', lambda m: m.group(0), reg)
reg2 = re.sub(r'(?m)^((\w+)_Province\r?\n\t[^\r\n]+\r?\n\t[^\r\n]+\r?\n\t(\w+)\r?\n\t[^\r\n]+\r?\n\t)([^\r\n]*)', lambda m: tagit(m) if m.group(3) in TAG else m.group(0), reg)
print('slave tag-gated recruit lines removed:', removed, '| new pool lines:', added, '| regions tagged:', n[0], '| hidden resources now', len(hm.group(1).split()) + 5)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edb'], 'wb').write(edb.encode('cp1252')); open(FILES['regions'], 'wb').write(reg2.encode('latin-1'))
if os.path.exists(RWM): os.remove(RWM)
print('APPLIED')
