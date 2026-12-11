"""B5c: rebel garrisons the way descr_strat defines them: one `character sub_faction <creator>, <name>, general ...` with an `army` standing on every rebel settlement tile (faction slave).
Composition by lore range (lore_ranges.json; Rhodes/Bitlis/Malatya/Marrakesh wild) and settlement size: lore mixes 4 / 6 / 10 (village 2), goatmen 8 / 10 / 14 (village 4).
Inserted before `; >>>> start of diplomacy section <<<<` (the rebel block runs to the end of the file). Restore = backup of descr_strat.
usage: python gen_rebel_armies.py [--apply] [--restore]   (backup: snap_rebel_armies)"""
import re, sys, os, json, shutil, struct
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\descr_strat.txt'
SNAP = F2 + r'\snap_rebel_armies\descr_strat.txt'
MARK = '; >>>> start of diplomacy section <<<<'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); shutil.copy(os.path.dirname(SNAP) + chr(92) + 'descr_regions.txt', SS + chr(92).join(['', 'world', 'maps', 'base', 'descr_regions.txt'])); print('restored'); sys.exit(0)
MOVE_WILD = {'Rhodes', 'Bitlis', 'Malatya', 'Marrakesh'}
L = json.load(open(F2 + r'\lore_ranges.json'))
RT = {'1': 'Numenor_Rebels', '2': 'Elven_Rebels', '3': 'Dwarven_Rebels', '4': 'Northmen_Rebels'}
rng = {}
for k, regs in L['ranges'].items():
    for r in regs:
        if r not in MOVE_WILD: rng[r] = RT[k.split()[0]]
for r in list(L['wild']) + sorted(MOVE_WILD): rng[r] = 'Goatmen_Rebels'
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
CLS = {'village': 'v', 'town': 't', 'large_town': 'l', 'city': 'c', 'large_city': 'c'}
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
# ---- map: settlement marker tiles
mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read()
W, H = struct.unpack('<HH', mb[12:16]); PIX = mb[18 + mb[0]:]
rt_ = [l for l in (re.sub(r';.*', '', l).strip() for l in rd(SS + r'\world\maps\base\descr_regions.txt').split('\n')) if l]
REGCOL = {}; i = 0
while i + 4 < len(rt_):
    if rt_[i].endswith('_Province') and re.match(r'^\d+\s+\d+\s+\d+$', rt_[i + 4]):
        REGCOL[rt_[i][:-9]] = tuple(int(v) for v in rt_[i + 4].split()); i += 5
    else: i += 1
def px(x, y):
    o = (y * W + x) * 3; return (PIX[o + 2], PIX[o + 1], PIX[o])
def tile(region):
    col = REGCOL[region]
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if px(x, y) == (0, 0, 0) and any(px(x + dx, y + dy) == col for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))): return x, y
    return None
# ---- units must exist
edu = rd(SS + r'\export_descr_unit.txt', 'cp1252'); have = set(re.findall(r'(?m)^type\s+(.+?)\s*\r?$', edu))
for rt, d in MIX.items():
    for c, us in d.items():
        for u, n in us: assert u in have, u
# ---- names
dn = rd(SS + r'\descr_names.txt'); sm = re.search(r'(?ms)^faction:\s*slave.*?(?=^faction:|\Z)', dn).group(0)
chars = re.search(r'(?ms)characters\s*\r?\n(.*?)(?=\r?\n\s*(?:surnames|women|;|faction)|\Z)', sm).group(1)
NAMES = [x.strip() for x in chars.split('\n') if x.strip() and not x.strip().startswith(';')]
# ---- build
s = rd(P); assert MARK in s
k = s.index('faction\tslave'); head, tail = s[:k], s[k:]
assert '\r\ncharacter\t' not in tail[:tail.index(MARK)], 'slave block already has characters'
unmapped = []; out = []; skipped = []; cnt = {}; units_total = 0
for m in re.finditer(r'settlement(?: castle)?\r\n\{\r\n(.*?)\r\n\}', tail[:tail.index(MARK)], re.S):
    body = m.group(1)
    region = re.search(r'region\s+(\S+?)_Province', body).group(1); lvl = re.search(r'level\s+(\w+)', body).group(1)
    creator = re.search(r'faction_creator\s+(\w+)', body).group(1)
    t = tile(region)
    if t is None: skipped.append(region); continue
    if region not in rng: unmapped.append(region)
    rtyp = rng.get(region, 'Goatmen_Rebels'); units = MIX[rtyp][CLS[lvl]]
    name = NAMES[len(out) % len(NAMES)]
    a = '\r\n'.join('unit\t\t%s\t\t\texp 0 armour 0 weapon_lvl 0' % u.ljust(28) for u, n in units for _ in range(n))
    out.append('character\tsub_faction %s, %s, general, male, age 30, x %d, y %d\r\narmy\r\n%s\r\n' % (creator, name, t[0], t[1], a))
    cnt[(rtyp, CLS[lvl])] = cnt.get((rtyp, CLS[lvl]), 0) + 1; units_total += sum(n for u, n in units)
print('garrison armies:', len(out), '| units:', units_total, '| skipped (no marker):', skipped, '| unmapped -> wild:', unmapped)
for kk in sorted(cnt): print('  ', kk, cnt[kk])
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
RG = SS + chr(92).join(['', 'world', 'maps', 'base', 'descr_regions.txt']); RGS = os.path.dirname(SNAP) + chr(92) + 'descr_regions.txt'
if not os.path.exists(RGS): shutil.copy(RG, RGS)
rg = rd(RG)
for r in unmapped:                                                                  # regions whose names have ' or - were missed by gen_garrisons.py: wild goatmen
    pat = '(?m)^(' + re.escape(r) + '_Province\r?\n\t[^\r\n]+\r?\n\t[^\r\n]+\r?\n\t)\w+'
    rg, nn = re.subn(pat, lambda m: m.group(1) + 'Goatmen_Rebels', rg); assert nn == 1, r
open(RG, 'wb').write(rg.encode('latin-1'))
mk = tail.index(MARK)
tail = tail[:mk].rstrip('\r\n') + '\r\n\r\n' + '\r\n'.join(out) + '\r\n' + tail[mk:]
open(P, 'wb').write((head + tail).encode('latin-1'))
print('APPLIED')
