"""Gondor (slot sicily) buff + Poland money in descr_strat. Idempotence: run once; backup first. usage: python gondor_poland_boost.py [--apply]"""
import re, sys, json, struct
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\descr_strat.txt'
raw = open(P, 'rb').read().decode('latin-1'); NL = '\r\n' if '\r\n' in raw else '\n'
s = raw.replace('\r\n', '\n')
a = s.index('faction\tsicily,'); b = s.index('faction\t', a + 10); blk = s[a:b]
blk = blk.replace('denari_kings_purse\t8000', 'denari_kings_purse\t15000', 1)
LV = {'town': 'large_town', 'large_town': 'city'}
POP = {'Magdeburg': 3400, 'Nuremburg': 4200, 'Frankfurt': 6800, 'Cologne': 3800, 'Groningen': 3400}
CORE = {'wooden_pallisade': 'wooden_wall', 'wooden_wall': 'stone_wall', 'wooden_castle': 'castle'}
ROADS = 'building\n\t{\n\t\ttype hinterland_roads roads\n\t}\n'
FARMS = 'building\n\t{\n\t\ttype hinterland_farms farms\n\t}\n'
def ind(t): return ''.join('\t' + l + '\n' if l else '\n' for l in t.rstrip('\n').split('\n'))
for reg, pop in POP.items():
    m = re.search(r'settlement[^\n]*\n\{\n\tlevel (\w+)\n\tregion ' + reg + r'_Province\n.*?\n\}\n', blk, re.S); assert m, reg
    t = m.group(0); castle = t.startswith('settlement castle')
    t = re.sub(r'level \w+', lambda x: 'level ' + LV[m.group(1)], t, 1)
    t = re.sub(r'population \d+', 'population %d' % pop, t, 1)
    t = re.sub(r'(type core_(?:castle_)?building )(\w+)', lambda x: x.group(1) + CORE.get(x.group(2), x.group(2)), t, 1)
    for key, add, cast in (('hinterland_roads', 'hinterland_roads roads', 'hinterland_castle_roads c_roads'), ('hinterland_farms', 'hinterland_farms farms', None)):
        if key not in t and 'hinterland_castle_roads' not in t:
            typ = cast if (castle and cast) else add
            t = t[:-2] + '\tbuilding\n\t{\n\t\ttype ' + typ + '\n\t}\n}\n'
    blk = blk.replace(m.group(0), t)
# generals
import os
mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read(); W, H = struct.unpack('<HH', mb[12:16]); PIX = mb[18 + mb[0]:]
def px(x, y): o = (y * W + x) * 3; return (PIX[o + 2], PIX[o + 1], PIX[o])
rt_ = [l for l in (re.sub(r';.*', '', l).strip() for l in open(SS + r'\world\maps\base\descr_regions.txt', 'rb').read().decode('latin-1').split('\n')) if l]
REGCOL = {}; i = 0
while i + 4 < len(rt_):
    o = 5 if rt_[i + 1].startswith('legion') else 4
    if rt_[i].endswith('_Province') and i + o < len(rt_) and re.match(r'^\d+\s+\d+\s+\d+$', rt_[i + o]): REGCOL[rt_[i][:-9]] = tuple(int(v) for v in rt_[i + o].split()); i += o + 1
    else: i += 1
TAB = json.load(open(F2 + '/region_table.json')); ALLSET = [(x, y) for n, o, l, x, y in TAB]; POS = {n: (x, y) for n, o, l, x, y in TAB}
taken = {(162, 218), (161, 218)}
def near(region):
    tx, ty = POS[region]; best = None
    for dy in range(-9, 10):
        for dx in range(-9, 10):
            x, y = tx + dx, ty + dy
            if px(x, y) != REGCOL[region] or (x, y) in taken or any(max(abs(x - p), abs(y - q)) < 3 for p, q in ALLSET): continue
            if any(max(abs(x - p), abs(y - q)) < 2 for p, q in taken): continue
            d = abs(dx) + abs(dy)
            if best is None or d < best[0]: best = (d, x, y)
    taken.add(best[1:]); return best[1:]
GEN = [('Boromir', 'Magdeburg', [('Gondor Bodyguard', 3, 1), ('Gondor Cavalry', 3, 2), ('Riders of Lossarnach', 2, 2), ('Lossarnach Nobles', 3, 2), ('Gondor Infantry', 4, 2), ('Master Rangers', 2, 2)]),
       ('Beregond', 'Nuremburg', [('Minas Ithil Guardians', 4, 2), ('Lossarnach Axeguards', 3, 2), ('Gondor Pikemen', 3, 2), ('Master Rangers', 2, 2), ('Gondor Archers', 2, 2)]),
       ('Forlong', 'Cologne', [('Riders of Lossarnach', 3, 2), ('Gondor Cavalry', 3, 2), ('Axemen of Lossarnach', 4, 2), ('Gondor Infantry', 3, 2), ('Gondor Archers', 2, 2)]),
       ('Hallas', 'Frankfurt', [('Lossarnach Nobles', 3, 2), ('Lossarnach Axeguards', 3, 2), ('Gondor Pikemen', 3, 2), ('Master Rangers', 2, 2), ('Ithilien Rangers', 2, 2)]),
       ('Duilin', 'Groningen', [('Axemen of Lossarnach', 4, 2), ('Gondor Infantry', 3, 2), ('Gondor Archers', 3, 2), ('Gondor Pikemen', 2, 2)])]
edu = open(SS + r'\export_descr_unit.txt', 'rb').read().decode('latin-1')
new = ''
for name, reg, us in GEN:
    assert not re.search(r'character\t' + name + ',', s), name
    x, y = near(reg)
    new += 'character\t%s, named character, male, age 34, x %d, y %d\ntraits GoodCommander 2 , NaturalMilitarySkill 2\narmy\n' % (name, x, y)
    for u, n, e in us:
        assert re.search(r'(?m)^type\s+' + re.escape(u) + r'\s*$', edu), u
        new += ('unit\t\t%s\t\t\texp %d armour 0 weapon_lvl 0\n' % (u, e)) * n
    new += '\n'
    print(name, reg, x, y)
m = re.search(r'character_record\t\tIvriniel', blk); assert m
blk = blk[:m.start()] + new + blk[m.start():]
s = s[:a] + blk + s[b:]
# Poland
a = s.index('faction\tpoland,'); b = s.index('faction\t', a + 10); pb = s[a:b]
pb = pb.replace('denari\t10000', 'denari\t1000000', 1).replace('denari_kings_purse\t8000', 'denari_kings_purse\t50000', 1)
s = s[:a] + pb + s[b:]
if '--apply' in sys.argv:
    open(P, 'wb').write(s.replace('\n', NL).encode('latin-1')); print('applied')
else: open(os.environ.get('OUT', 'out.txt'), 'wb').write(s.encode('latin-1')); print('dry run')
