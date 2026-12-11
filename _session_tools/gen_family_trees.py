"""Family trees for human/elf/dwarf factions (not Poland): dead grandfather -> 2-4 sons -> their sons (grown ones = existing generals, rest underage).
usage: python gen_family_trees.py [--apply]   (dry run prints the trees; apply backs up descr_strat first and is NOT idempotent)"""
import re, sys, random, shutil, os
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\descr_strat.txt'
FACS = ['venice', 'sicily', 'milan', 'scotland', 'turks', 'byzantium', 'aragon', 'spain', 'russia',   # human
        'denmark', 'egypt', 'mongols',                                                                 # elven
        'norway', 'hungary', 'moors']                                                                  # dwarven
GRANDPA = {'sicily': 'Ecthelion', 'mongols': 'Oropher'}
GONDOR_AGES = {'Boromir': 33, 'Beregond': 27, 'Forlong': 36, 'Hallas': 29, 'Duilin': 24}
random.seed(63)
raw = open(P, 'rb').read().decode('latin-1'); NL = '\r\n' if '\r\n' in raw else '\n'
s = raw.replace('\r\n', '\n')
dn = open(SS + r'\descr_names.txt', 'rb').read().decode('latin-1').replace('\r', '')
def names(fac):
    m = re.search(r'(?m)^faction:\s*' + fac + r'\b(.*?)(?=^faction:|\Z)', dn, re.S); out, cur = {}, None
    for l in m.group(1).split('\n'):
        t = l.strip()
        if t in ('characters', 'women', 'surnames'): cur = t; out[cur] = []
        elif t and cur and not t.startswith(';'): out[cur].append(t)
    return out
used = set(re.findall(r'(?m)^character\t([^,]+),', s)) | set(re.findall(r'(?m)^character_record\t+([^,]+),', s))
def pick(fac, kind):
    pool = [n for n in NAMES[fac][kind] if n not in used and n not in BAD and re.fullmatch(r"[A-Za-z']+", n)]
    n = random.choice(pool); used.add(n); return n
BAD = {'Gandalf', 'Aragorn', 'Sauron', 'Saruman', 'Anarion', 'Isildur', 'Elendil', 'Gimli', 'Legolas'}
NAMES = {f: names(f) for f in FACS}
report = []
for fac in FACS:
    a = s.index('faction\t' + fac + ','); b = s.index('\nfaction\t', a + 10) + 1; blk = s[a:b]
    if fac == 'sicily':
        blk = blk.replace('x 133, y 212', 'x 133, y 215')
        for n, ag in GONDOR_AGES.items(): blk = re.sub(r'(character\t%s, named character, male), age \d+' % n, r'\1, age %d' % ag, blk)
    chars = re.findall(r'(?m)^character\t([^,]+), named character, male(, leader|, heir)?, age (\d+)', blk)
    L = next((n, int(g)) for n, r, g in chars if r == ', leader'); Hh = next((n, int(g)) for n, r, g in chars if r == ', heir')
    E = sorted([(n, int(g)) for n, r, g in chars if not r], key=lambda x: -x[1])
    wm = re.search(r'(?m)^character_record\t+([^,]+),\s*female, age (\d+)', blk); W = (wm.group(1), int(wm.group(2)))
    a_L = L[1]; recs = []; rels = []
    # brothers: existing generals of the leader's generation
    bro = [{'n': n, 'age': g, 'alive': True, 'kids': []} for n, g in E if a_L - 10 <= g <= a_L + 12][:3]
    rest = [(n, g) for n, g in E if n not in [x['n'] for x in bro]]
    n_sons = random.randint(2, 4)
    def dead_brother(age):
        age = min(age, 72)
        while age in [x['age'] for x in bro] + [a_L]: age -= 1
        x = {'n': pick(fac, 'characters'), 'age': age, 'alive': False, 'kids': []}; bro.append(x); return x
    while len(bro) + 1 < n_sons: dead_brother(max(25, a_L + random.randint(-8, 10)))
    LL = {'n': L[0], 'age': a_L, 'alive': True, 'kids': [Hh[0]], 'wife': W, 'ages': {Hh[0]: Hh[1]}}
    allf = [LL] + bro
    def wage_of(f): return f['wife'][1] if 'wife' in f and f['wife'] else None
    for f in allf: f.setdefault('ages', {}); f.setdefault('wife', None)
    # sons: existing younger generals pick a father (>=16 years older, wife too)
    for n, g in rest:
        el = [f for f in allf if len(f['kids']) < 4 and f['age'] >= g + 16 and (f['wife'] is None or f['wife'][1] >= g + 16)]
        if not el and len(bro) + 1 < 4: f = dead_brother(g + 17 + random.randint(0, 6)); f['ages'] = {}; f['wife'] = None; allf.append(f); el = [f]
        if not el: report.append('%s: %s (%d) unplaced' % (fac, n, g)); continue
        f = min(el, key=lambda x: (len(x['kids']) + random.random()))
        f['kids'].append(n); f['ages'][n] = g
    # underage sons (1..14)
    def underage(f, k):
        cap = min(5, f['age'] - 16, (f['wife'][1] - 16) if f['wife'] else 99)
        if cap < 1: return
        for _ in range(k):
            if len(f['kids']) >= 4: return
            free = [v for v in range(1, cap + 1) if v not in f['ages'].values()]
            if not free: return
            ag = random.choice(free); nm = pick(fac, 'characters'); f['kids'].append(nm); f['ages'][nm] = ag; recs.append((nm, 'male', ag, None))
    underage(LL, random.randint(1, 3))
    for f in bro:
        if f['wife'] is None:
            f['wife'] = None
        k = random.randint(1, 3)
        # wife age must allow the kids: set after choosing kids
        mk = max([14] if k else [0])
        wage = max(f['age'] - random.randint(0, 7), 17) if not f['ages'] else max(max(f['ages'].values()) + 16, f['age'] - random.randint(0, 7))
        f['wife'] = (pick(fac, 'women'), wage)
        underage(f, random.randint(0 if f['ages'] else 1, 2))
        if not f['kids']: report.append('%s: brother %s has no kids' % (fac, f['n']))
    # wives that are not the leader's: alive for living husbands, random for dead ones
    for f in bro:
        w = f['wife']; wd = (not f['alive']) and random.random() < 0.5
        recs.append((w[0], 'female', w[1] if not wd else w[1] + random.randint(0, 8), random.randint(1, 15) if wd else None))
        if not f['kids']: pass
    # dead brothers / grandfather
    oldest = max(f['age'] for f in allf)
    gage = min(90, oldest + random.randint(18, 28)); gw_age = gage - random.randint(0, 6)
    G = GRANDPA.get(fac) if GRANDPA.get(fac) in NAMES[fac]['characters'] and GRANDPA.get(fac) not in used else pick(fac, 'characters'); used.add(G)
    GW = pick(fac, 'women')
    for f in bro:
        if not f['alive']: recs.append((f['n'], 'male', f['age'], random.randint(1, 20)))
    recs.append((G, 'male', gage, random.randint(15, 40))); recs.append((GW, 'female', gw_age, random.randint(15, 40)))
    # emit
    out = ''
    for nm, sex, ag, d in recs:
        out += 'character_record\t%s, %s, age %d, %s, never_a_leader\n' % (nm, sex, ag, 'dead %d' % d if d else 'alive')
    out += '\nrelative \t%s,\t%s,\t%s,\tend\n' % (G, GW, ',\t'.join(f['n'] for f in sorted(allf, key=lambda x: -x['age'])))
    for f in allf:
        if f['kids']: out += 'relative \t%s,\t%s,\t%s,\tend\n' % (f['n'], f['wife'][0], ',\t'.join(sorted(f['kids'], key=lambda k: -f['ages'][k])))
    blk = re.sub(r'(?m)^relative[^\n]*\n', '', blk)
    blk = blk.rstrip('\n') + '\n\n' + out + '\n\n'
    s = s[:a] + blk + s[b:]
    print('==', fac, '| G', G, gage, '| sons', [(f['n'], f['age'], 'alive' if f['alive'] else 'dead', [(k, f['ages'].get(k)) for k in f['kids']]) for f in allf])
for r in report: print('!!', r)
if '--apply' in sys.argv:
    shutil.copy(P, P + '.pre_family.bak'); open(P, 'wb').write(s.replace('\n', NL).encode('latin-1')); print('applied')
else:
    open(os.environ['OUT'], 'wb').write(s.encode('latin-1')); print('dry run')
