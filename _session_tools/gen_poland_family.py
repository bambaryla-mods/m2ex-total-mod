"""Poland: 4 unrelated dead grandfathers -> 2 sons each (the 8 generals, 30-40) -> 4 underage sons each. One school line per grandfather
(Polonus / Burgensis / Romanus / Britonus), 7-unit single-school armies, inheritable lineage traits (no effect).
usage: python gen_poland_family.py [--apply]   (apply backs up descr_strat / traits / vnvs first and is NOT idempotent for descr_strat; restore the .pre_polfam.bak to rerun)"""
import re, sys, os, json, random, shutil, struct
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\descr_strat.txt'
TR = SS + r'\export_descr_character_traits.txt'
VN = SS + r'\text\export_vnvs.txt'
random.seed(1066)
ARMY = {  # lineage: (bodyguard, mounted swordsmen, handgunners, halberdmen, archers)
    'Polonus': ('Heavy Hussars bg', 'Polish Swordsmen of Empire mounted', 'Polish Handgunners', 'Polish Halberdmen', 'Polish Empire archers'),
    'Burgensis': ('Reiksguard bg', 'Swordsmen of Empire mounted', 'Handgunners', 'Halberdmen', 'Empire archers'),
    'Romanus': ('Pretorian Guard bg', 'Roman Swordsmen of Empire mounted', 'Roman Handgunners', 'Roman Halberdmen', 'Roman Empire archers'),
    'Britonus': ('Cuirassiers bg', 'British Swordsmen of Empire mounted', 'British Handgunners', 'British Halberdmen', 'British Empire archers')}
LORE = {'Polonus': 'the Polish nation', 'Burgensis': 'the burgher cities', 'Romanus': 'the Roman tradition', 'Britonus': 'the British tradition'}
def rd(p, enc='latin-1'): return open(p, 'rb').read().decode(enc)
edu = rd(SS + r'\export_descr_unit.txt')
for k, v in ARMY.items():
    for n in v: assert re.search(r'(?m)^type\s+' + re.escape(n) + r'\s*$', edu), n
def army(lin):
    bg, mo, hg, hb, ar = ARMY[lin]
    us = [(bg, 1), (mo, 0), (hg, 0), (hg, 0), (hb, 0), (hb, 0), (ar, 0)]
    return 'army\n' + ''.join('unit\t\t%s\t\t\texp %d armour 0 weapon_lvl 0\n' % (n, e) for n, e in us)

# ---------- descr_strat ----------
raw = rd(P); NL = '\r\n' if '\r\n' in raw else '\n'; s = raw.replace('\r\n', '\n')
a = s.index('faction\tpoland,'); b = s.index('\nfaction\t', a + 10) + 1; blk = s[a:b]
k = blk.index('character\t'); head, old = blk[:k], blk[k:]
oldchars = {}
for m in re.finditer(r'(?m)^character\t([^,]+), named character, male(, leader|, heir)?, age (\d+), x (\d+), y (\d+)[^\n]*\n(traits[^\n]*\n)(ancillaries[^\n]*\n)?', old):
    oldchars[m.group(1)] = dict(role=(m.group(2) or '').strip(', '), x=int(m.group(4)), y=int(m.group(5)), traits=m.group(6).strip(), anc=(m.group(7) or '').strip())
assert set(oldchars) == {'Wladyslaw Piast', 'Boleslaw Piast', 'Dargorad', 'Jarogniew'}, oldchars.keys()

mb = open(SS + r'\world\maps\base\map_regions.tga', 'rb').read(); W, H = struct.unpack('<HH', mb[12:16]); PIX = mb[18 + mb[0]:]
FE = open(SS + r'\world\maps\base\map_features.tga', 'rb').read(); FEP = FE[18 + FE[0]:]
def feat(x, y): o = (y * W + x) * 3; return FEP[o:o + 3]
def px(x, y): o = (y * W + x) * 3; return (PIX[o + 2], PIX[o + 1], PIX[o])
rt_ = [l for l in (re.sub(r';.*', '', l).strip() for l in rd(SS + r'\world\maps\base\descr_regions.txt').split('\n')) if l]
REGCOL = {}; i = 0
while i + 4 < len(rt_):
    o = 5 if rt_[i + 1].startswith('legion') else 4
    if rt_[i].endswith('_Province') and i + o < len(rt_) and re.match(r'^\d+\s+\d+\s+\d+$', rt_[i + o]): REGCOL[rt_[i][:-9]] = tuple(int(v) for v in rt_[i + o].split()); i += o + 1
    else: i += 1
TAB = json.load(open(F2 + '/region_table.json')); ALLSET = [(x, y) for n, o, l, x, y in TAB]; POS = {n: (x, y) for n, o, l, x, y in TAB}
taken = {(v['x'], v['y']) for v in oldchars.values()}
def near(region):
    tx, ty = POS[region]; best = None
    for dy in range(-9, 10):
        for dx in range(-9, 10):
            x, y = tx + dx, ty + dy
            if px(x, y) != REGCOL[region] or any(feat(x, y)) or (x, y) in taken or any(max(abs(x - p), abs(y - q)) < 3 for p, q in ALLSET): continue
            if any(max(abs(x - p), abs(y - q)) < 2 for p, q in taken): continue
            d = abs(dx) + abs(dy)
            if best is None or d < best[0]: best = (d, x, y)
    taken.add(best[1:]); return best[1:]

dn = rd(SS + r'\descr_names.txt').replace('\r', '')
m = re.search(r'(?m)^faction:\s*poland\b(.*?)(?=^faction:|\Z)', dn, re.S); NM, cur = {}, None
for l in m.group(1).split('\n'):
    t = l.strip()
    if t in ('characters', 'women', 'surnames'): cur = t; NM[cur] = []
    elif t and cur and not t.startswith(';'): NM[cur].append(t)
used = set(re.findall(r'(?m)^character\t([^,]+),', s)) | set(re.findall(r'(?m)^character_record\s+([^,]+),', s))
def pick(kind):
    pool = [n for n in NM[kind] if n not in used and re.fullmatch(r"[A-Za-z]+", n)]
    n = random.choice(pool); used.add(n); return n

# (lineage, general, role) ; ages 30-40, older brother first
LINES = [('Polonus', [('Wladyslaw Piast', 38), ('Boleslaw Piast', 34)]),
         ('Burgensis', [(None, 40), (None, 31)]),
         ('Romanus', [('Dargorad', 36), (None, 32)]),
         ('Britonus', [('Jarogniew', 35), (None, 30)])]
out_chars, out_recs, out_rel, report = '', '', '', []
for lin, gens in LINES:
    sons = []
    for nm, ag in gens:
        if nm is None:
            nm = pick('characters'); region = 'Gdansk' if lin == 'Britonus' else 'Thorn'; x, y = near(region)
            sons.append(dict(n=nm, age=ag, x=x, y=y, traits='GoodCommander 1 , NaturalMilitarySkill 1', anc='', role=''))
        else:
            o = oldchars[nm]; sons.append(dict(n=nm, age=ag, x=o['x'], y=o['y'], traits=o['traits'][len('traits '):], anc=o['anc'], role=o['role']))
    gage = sons[0]['age'] + random.randint(20, 30); G = pick('characters'); GW = pick('women'); gwage = gage - random.randint(0, 6)
    for sn in sons:
        sn['kids'] = sorted(random.sample(range(0, 6), 4), reverse=True)
        sn['kidn'] = [pick('characters') for _ in sn['kids']]
        sn['wife'] = pick('women'); sn['wage'] = max(sn['kids'][0] + 17, sn['age'] - random.randint(0, 6))
        role = (', ' + sn['role']) if sn['role'] else ''
        out_chars += 'character\t%s, named character, male%s, age %d, x %d, y %d\ntraits %s , %s 1\n%s%s\n' % (
            sn['n'], role, sn['age'], sn['x'], sn['y'], sn['traits'], lin, (sn['anc'] + '\n') if sn['anc'] else '', army(lin))
        out_recs += 'character_record\t%s, female, age %d, alive, never_a_leader\n' % (sn['wife'], sn['wage'])
        for kn, ka in zip(sn['kidn'], sn['kids']): out_recs += 'character_record\t%s, male, age %d, alive, never_a_leader\n' % (kn, ka)
        out_rel += 'relative \t%s,\t%s,\t%s,\tend\n' % (sn['n'], sn['wife'], ',\t'.join(sn['kidn']))
    out_recs += 'character_record\t%s, male, age %d, dead %d, never_a_leader\n' % (G, gage, random.randint(10, 30))
    out_recs += 'character_record\t%s, female, age %d, dead %d, never_a_leader\n' % (GW, gwage, random.randint(10, 30))
    out_rel += 'relative \t%s,\t%s,\t%s,\tend\n' % (G, GW, ',\t'.join(sn['n'] for sn in sons))
    print(lin, '| grandpa', G, gage, '|', [(sn['n'], sn['age'], (sn['x'], sn['y']), list(zip(sn['kidn'], sn['kids']))) for sn in sons])
blk = head + out_chars + '\n' + out_recs + '\n' + out_rel + '\n\n'
s = s[:a] + blk + s[b:]

# ---------- traits + text ----------
tr = rd(TR); vn = rd(VN, 'utf-16')
NEWTR = ''; NEWTRIG = ''; NEWVN = ''
for lin in ARMY:
    NEWTR += ';------------------------------------------\r\nTrait %s\r\n Characters family\r\n\r\n Level %s\r\n   Description %s_desc\r\n   EffectsDescription %s_effects_desc\r\n   Threshold 1\r\n\r\n' % (lin, lin, lin, lin)
    NEWTRIG += ';------------------------------------------\r\nTrigger %s_inherit\r\n WhenToTest CharacterComesOfAge\r\n\r\n Condition FatherTrait %s > 0\r\n\r\n Affects %s 1 Chance 100\r\n\r\n' % (lin, lin, lin)
    NEWVN += '{%s}\t%s lineage\r\n{%s_desc}\tHis house descends from %s and passes the line on to its sons.\r\n{%s_effects_desc}\tNo effect\r\n' % (lin, lin, lin, LORE[lin], lin)
assert 'Trait Polonus\r' not in tr
i = tr.index('\r\nTrigger ')
tr2 = tr[:i + 2] + NEWTR + tr[i + 2:] + '\r\n' + NEWTRIG
vn2 = vn + NEWVN
if '--apply' in sys.argv:
    for f in (P, TR, VN):
        shutil.copy(f, f + '.pre_polfam.bak')
    open(P, 'wb').write(s.replace('\n', NL).encode('latin-1')); open(TR, 'wb').write(tr2.encode('latin-1')); open(VN, 'wb').write(vn2.encode('utf-16'))
    print('applied')
else:
    d = os.environ.get('OUT', '.'); open(d + '/pf_strat.txt', 'wb').write(s.encode('latin-1')); open(d + '/pf_tr.txt', 'wb').write(tr2.encode('latin-1')); print('dry run')
