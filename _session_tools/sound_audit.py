import re, os, collections, sys
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
OUT = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\SOUND_AUDIT_2026-10-21.md'

def rd(n):
    return open(os.path.join(D, n), 'r', encoding='latin-1').read().splitlines()

# ---------- EDU ----------
units = collections.OrderedDict()
cur = None
for l in rd('export_descr_unit.txt'):
    t = l.split(';')[0].strip()
    if not t:
        continue
    m = re.match(r'(\w+)\s+(.*)', t)
    if not m:
        continue
    k, v = m.group(1), m.group(2).strip()
    if k == 'type':
        cur = {'type': v, 'pri': None, 'sec': None, 'own': [], 'soldier': ''}
        units[v] = cur
    elif cur is not None:
        if k in ('stat_pri', 'stat_sec'):
            cur[k[5:]] = [x.strip() for x in v.split(',')]
        elif k == 'ownership':
            cur['own'] = [x.strip() for x in v.split(',')]
        elif k in ('voice_type', 'accent', 'category', 'class', 'dictionary'):
            cur[k] = v
        elif k == 'soldier':
            cur['soldier'] = v
        elif k == 'soldiers':
            cur['soldier'] = 'mixed'
        elif k == 'attributes':
            cur['attr'] = v
        elif k == 'mount':
            cur['mount'] = v
print('EDU units', len(units))

# ---------- factions ----------
sm = []
for l in rd('descr_sm_factions.txt'):
    m = re.match(r'faction\s+(\w+)', l.strip())
    if m:
        sm.append(m.group(1))
acc_decl = collections.OrderedDict()
cur_a = None
for l in rd('descr_sounds_accents.txt'):
    t = l.split(';')[0].strip()
    m = re.match(r'accent\s+(\S+)', t)
    if m:
        cur_a = m.group(1)
        acc_decl[cur_a] = []
    m = re.match(r'factions\s*(.*)', t)
    if m and cur_a:
        acc_decl[cur_a] = [x.strip() for x in m.group(1).split(',') if x.strip()]
fac_acc = {}
for a, fs in acc_decl.items():
    for f in fs:
        fac_acc.setdefault(f, []).append(a)

# ---------- voice banks ----------
def voice_bank(n):
    acc = None
    res = collections.OrderedDict()
    for l in rd(n):
        t = l.strip()
        ind = len(l) - len(l.lstrip())
        m = re.match(r'(accent|unit|class)\s+(.*)', t)
        if m and ind <= 20:
            if m.group(1) == 'accent':
                acc = m.group(2).strip()
                res[acc] = {'class': set(), 'unit': set()}
            elif acc:
                res[acc][m.group(1)].add(m.group(2).strip())
    return res
vb1 = voice_bank('export_descr_sounds_units_voice.txt')
vb2 = voice_bank('export_descr_sounds_soldier_voice.txt')

# ---------- weapons ----------
wtxt = rd('descr_sounds_weapons.txt')
w_types = set()
w_units = {}
for l in wtxt:
    t = l.strip()
    m = re.match(r'weapon_type\s+(\S+)', t)
    if m:
        w_types.add(m.group(1))
    m = re.match(r'unit\s+(.*)', t)
    if m:
        for x in m.group(1).split(','):
            x = x.strip()
            if x:
                name, _, slot = x.partition(':')
                w_units.setdefault(name.strip(), set()).add(slot or 'both')

rep = []
def h(s): rep.append('\n## ' + s + '\n')
def p(s=''): rep.append(s)

rep.append('# Sound audit (report only), 2026-10-14\n')
rep.append('Source: `SS6.3\\data` (EDU %d units). Sound files live in packed `.dat/.idx` banks, so this audit checks '
           '**references between tables**, not whether each .wav exists.' % len(units))

# A. accents
h('A. Accents')
used_units_acc = collections.Counter(u.get('accent') for u in units.values() if u.get('accent'))
bad = [(a, n) for a, n in used_units_acc.items() if a not in acc_decl]
p('- EDU `accent` values not declared in `descr_sounds_accents.txt`: ' + (', '.join('`%s` (%d units)' % x for x in bad) or 'none'))
for a, n in bad:
    p('  - `%s`: %s' % (a, ', '.join(u['type'] for u in units.values() if u.get('accent') == a)))
noblock = [a for a in used_units_acc if a in acc_decl and (a not in vb1 or a not in vb2)]
p('- Used accents lacking a block in units_voice or soldier_voice: ' + (', '.join(noblock) or 'none'))
decl_noblock = [a for a in acc_decl if a not in vb1 or a not in vb2]
p('- Declared accents without a voice block (units_voice / soldier_voice): ' + (', '.join('%s (%s%s)' % (a, '' if a in vb1 else 'units_voice ', '' if a in vb2 else 'soldier_voice') for a in decl_noblock) or 'none'))
p('- Accents listed by faction: %d factions assigned.' % len(fac_acc))
nofac = [f for f in sm if f not in fac_acc]
p('- **Factions in `descr_sm_factions.txt` (%d) with NO accent**: `%s`  (probable cause of log error "accent_types: wrong number of factions (28 vs 29)")' % (len(sm), ', '.join(nofac)))
extra = [f for f in fac_acc if f not in sm]
p('- Factions listed in accents but absent from `descr_sm_factions.txt`: `%s`' % ', '.join(extra))
multi = {f: a for f, a in fac_acc.items() if len(a) > 1}
p('- Factions listed under several accents: ' + (str(multi) if multi else 'none'))

# B. voice_type
h('B. voice_type / class coverage')
vt = collections.Counter(u.get('voice_type', '<none>') for u in units.values())
p('- voice_type values: ' + ', '.join('`%s` x%d' % x for x in vt.items()))
lower = [u['type'] for u in units.values() if u.get('voice_type') in ('light', 'general')]
p('- lower-case `light`/`general` (blocks use `Light`/`General`; the parser may be case-sensitive): %d units, e.g. %s' % (len(lower), ', '.join(lower[:8])))
missing_vt = [u['type'] for u in units.values() if 'voice_type' not in u]
p('- Units without voice_type: %d %s' % (len(missing_vt), ', '.join(missing_vt[:15])))
# faction-accent fallback: units without own accent need an accent for every owner faction
p('')
p('Units without own `accent` whose owner faction has no accent (would play no voice):')
cnt = 0
for u in units.values():
    if u.get('accent'):
        continue
    ms = [o for o in u['own'] if o not in fac_acc]
    if ms:
        cnt += 1
        if cnt <= 40:
            p('  - %s: owners without accent -> %s' % (u['type'], ', '.join(ms)))
p('  - total: %d units' % cnt)
# per-accent unit-specific entries pointing at missing units
p('')
p('`unit <name>` overrides in the voice banks that name a unit not in the EDU:')
stale = collections.OrderedDict()
for bank in (vb1, vb2):
    for a, d in bank.items():
        for un in d['unit']:
            for name in un.split(','):
                name = name.strip()
                if name and name not in units:
                    stale.setdefault(name, set()).add(a)
for n, a in stale.items():
    p('  - `%s` (accent %s)' % (n, ', '.join(sorted(a))))
if not stale:
    p('  - none')

# C. weapon types
h('C. Melee / missile weapon sound types')
ct = collections.Counter()
nones = []
for u in units.values():
    for slot in ('pri', 'sec'):
        f = u[slot]
        if f and len(f) > 9 and f[5] in ('melee', 'thrown'):
            st = f[8]
            ct[st] += 1
            if st not in w_types and st != 'none':
                nones.append((u['type'], slot, st))
            if st == 'none' and slot == 'pri' and f[0] not in ('0', '') and f[5] == 'melee':
                nones.append((u['type'], slot, 'none'))
p('- `descr_sounds_weapons.txt` weapon_type banks: ' + ', '.join(sorted(w_types)))
p('- EDU melee/thrown sound types: ' + ', '.join('%s x%d' % x for x in ct.items()))
p('- Units whose attack uses an undeclared sound type or **primary melee with sound type `none`** (silent hits): %d' % len(nones))
for x in nones[:60]:
    p('  - %s (%s): `%s`' % x)

# D. guns, artillery, elephants -> unit-name lists
h('D. Guns / artillery / elephants vs `unit` lists in descr_sounds_weapons.txt')
gun_re = re.compile(r'bullet|_shot|rocket|ribault|bomb|cannon|culverin|basilisk|serpentine|mortar|grape|banana|mine|fire|naphtha|nahptha|oil', re.I)
siege_re = re.compile(r'ballista|catapult|trebuchet|scorpion|mangonel|stone|bolt$|tarred|carcass', re.I)
guns, sieges, eles = [], [], []
for u in units.values():
    pri = u['pri'] or []
    proj = pri[2] if len(pri) > 2 else 'no'
    cat = u.get('category', '')
    mnt = u.get('mount', '')
    if cat == 'siege' or pri[:1] and len(pri) > 5 and pri[5] == 'siege_missile':
        (guns if gun_re.search(proj) else sieges).append((u['type'], proj))
    elif proj != 'no' and re.search(r'bullet', proj, re.I):
        guns.append((u['type'], proj))
    if 'elephant' in (mnt + u['type']).lower() or 'mumak' in u['type'].lower():
        eles.append((u['type'], proj))
def chk(lst, title):
    miss = [(n, pj) for n, pj in lst if n not in w_units]
    p('- **%s**: %d units, %d NOT in any weapons `unit` list' % (title, len(lst), len(miss)))
    for n, pj in miss[:80]:
        p('  - `%s` (projectile `%s`, owners %s)' % (n, pj, ','.join(units[n]['own'])))
chk(guns, 'Gunpowder (projectile bullet/shot/rocket..., or siege category with such projectile)')
chk(sieges, 'Siege engines (ballista/catapult/trebuchet type projectiles)')
chk(eles, 'Elephants')
stale = sorted(n for n in w_units if n not in units)
p('')
p('Names in weapons `unit` lists with no EDU unit (%d stale): %s' % (len(stale), ', '.join('`%s`' % s for s in stale)))
hand = [(u['type'], (u['pri'] or ['', '', ''])[2]) for u in units.values() if u['pri'] and len(u['pri']) > 2 and re.search(r'bullet', u['pri'][2], re.I)]
p('')
p('All units firing a `*_bullet` projectile (hand guns): %d' % len(hand))
for n, pj in hand:
    p('  - %s (%s) in weapons list: %s' % (n, pj, 'yes' if n in w_units else 'NO'))

# E. Mixed / misc
h('E. Other notes')
p('- Mixed-model units (`soldiers` block): %d' % sum(1 for u in units.values() if u['soldier'] == 'mixed'))
p('- Units sharing no `dictionary` / ownership: not a sound issue, skipped.')
p('- Not checked: existence of each .wav/.mp3 inside the packed sound banks; strat-map voices (`export_descr_sounds_stratmap_voice.txt`); battle events notifications.')

open(OUT, 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
print('\n'.join(rep))
