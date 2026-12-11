"""B8.3: the Goatmen_Rebels settlements (descr_regions rebel type) and their garrison armies move from `slave` to the Forest Hordes (kievan_rus).
 - settlement blocks cut from the slave faction block and pasted into the kievan_rus block (which stops being dead_until_resurrected)
 - the matching garrison character (found by the settlement tile) becomes a `named character` general of kievan_rus; the first one is the faction leader, the second the heir
usage: python move_goats.py [--apply] [--restore]   (backup: snap_movegoats)"""
import re, sys, os, shutil, struct
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\descr_strat.txt'
SNAP = F2 + r'\snap_movegoats\descr_strat.txt'
MARK = '; >>>> start of diplomacy section <<<<'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit(0)
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read()
W, H = struct.unpack('<HH', mb[12:16]); PIX = mb[18 + mb[0]:]
rg = rd(SS + r'\world\maps\base\descr_regions.txt')
rt_ = [l for l in (re.sub(r';.*', '', l).strip() for l in rg.split('\n')) if l]
REGCOL = {}; TYPE = {}; i = 0
while i + 4 < len(rt_):
    if rt_[i].endswith('_Province') and re.match(r'^\d+\s+\d+\s+\d+$', rt_[i + 4]):
        REGCOL[rt_[i][:-9]] = tuple(int(v) for v in rt_[i + 4].split()); TYPE[rt_[i][:-9]] = rt_[i + 3]; i += 5
    else: i += 1
def px(x, y):
    o = (y * W + x) * 3; return (PIX[o + 2], PIX[o + 1], PIX[o])
def tile(region):
    col = REGCOL[region]
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if px(x, y) == (0, 0, 0) and any(px(x + dx, y + dy) == col for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))): return x, y
s = rd(P); assert MARK in s
k = s.index('faction\tslave'); head, tail = s[:k], s[k:]
mk = tail.index(MARK); body, rest = tail[:mk], tail[mk:]
chars = {}
for m in re.finditer(r'character\tsub_faction \w+, ([^,]+), general, male, age \d+, x (\d+), y (\d+)\r\narmy\r\n(?:unit[^\r\n]*\r\n)+', body):
    chars[(int(m.group(2)), int(m.group(3)))] = m
moved_set, moved_chr, cut = [], [], []
for m in re.finditer(r'settlement(?: castle)?\r\n\{\r\n(.*?)\r\n\}\r\n', body, re.S):
    region = re.search(r'region\s+(\S+?)_Province', m.group(1)).group(1)
    if TYPE.get(region) != 'Goatmen_Rebels': continue
    moved_set.append(m.group(0)); cut.append((m.start(), m.end()))
    c = chars.get(tile(region)); assert c, region
    moved_chr.append(c); cut.append((c.start(), c.end()))
print('settlements moved:', len(moved_set), '| garrison characters moved:', len(moved_chr))
for a, b in sorted(cut, reverse=True): body = body[:a] + body[b:]
names = []
nm = re.search(r'(?ms)^faction:\s*kievan_rus.*?characters\s*\r?\n(.*?)(?=\r?\n\s*(?:surnames|women|;|faction)|\Z)', rd(SS + r'\descr_names.txt')).group(1)
NAMES = [x.strip() for x in nm.split('\n') if x.strip() and not x.strip().startswith(';')]
chs = []
for n, c in enumerate(moved_chr):
    role = ', leader' if n == 0 else (', heir' if n == 1 else '')
    tr = {0: 'traits Factionleader 1 , GoodCommander 2 , Energetic 2 \r\n', 1: 'traits Factionheir 1 , GoodCommander 1 \r\n'}.get(n, '')
    chs.append('character\t%s, named character, male%s, age %d, x %s, y %s\r\n%sarmy\r\n%s' % (NAMES[(n * 7) % len(NAMES)], role, 45 if n == 0 else 30, c.group(2), c.group(3), tr, c.group(0).split('army\r\n', 1)[1]))
block = '\r\n'.join(chs) + '\r\n' + ''.join(moved_set)
ki = head.index('faction\tkievan_rus'); kj = head.index('faction\tteutonic_order')
kb = head[ki:kj]; assert 'dead_until_resurrected' in kb
kb = kb.replace('dead_until_resurrected\r\n', '').rstrip('\r\n') + '\r\n\r\n' + block + '\r\n'
head = head[:ki] + kb + head[kj:]
print('leader', NAMES[0], '| rebel block now', len(re.findall(r'\r\nsettlement', body)), 'settlements,', len(re.findall(r'sub_faction', body)), 'garrisons')
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
open(P, 'wb').write((head + body + rest).encode('latin-1'))
mp = SS + r'\world\maps\base\map.rwm'
if os.path.exists(mp): os.remove(mp)
print('APPLIED')
