"""Europa Individa mixed-model roster (B8.2): ~24 `soldiers`-block regiments built from SS6bkp European units that share a skeleton.
 - parts = SS6bkp units of one role+skeleton cluster (3-6 nations' models, tiers by cost); models imported from SS6bkp (merc/slave/poland/lithuania texture groups)
 - stats: average of the units each regiment covers (SS6bkp): attack/charge/armour/defence/shield/cost x1.10, men x0.85, morale/range/ammo plain average
 - cavalry: mixed mount pool from the parts' mounts (same skeleton family), imported with the `bkp_` prefix
 - armour tiers (`armour N` pools) from the parts' armour_ug_models
 - ownership: lithuania, poland
usage: python gen_euro.py [--apply] [--restore]   (backup: snap_euro)"""
import sys, re, os, json, shutil, collections, math, glob, hashlib
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F); sys.path.insert(0, F2)
from edu import *
from mdb import MDB
SS = BASE + r'\SS6.3\data'; BKP = BASE + r'\SS6bkp\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt', 'tbin': SS + r'\text\export_units.txt.strings.bin',
         'mdb': SS + r'\unit_models\battle_models.modeldb', 'mount': SS + r'\descr_mount.txt'}
SNAP = F2 + r'\snap_euro'; ADDED = SNAP + r'\added_files.txt'
APPLY = '--apply' in sys.argv; CRLF = '\r\n'
SLOTS = ['lithuania', 'poland']; NEEDF = ['merc', 'slave', 'poland', 'lithuania']
SM, CM, MENM = 1.10, 1.10, 0.85
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    sys.exit()
def tok(v): return v.split(';')[0].strip()
def csv(v): return [x.strip() for x in tok(v or '').split(',') if x.strip()]
bk, ss = MDB('SS6bkp'), MDB('SS6.3')
bt, bu = load_units('SS6bkp'); BK = {n.split(';')[0].strip(): b for n, s, e, b in bu}; bdn = display_names('SS6bkp')
st, su = load_units('SS6.3'); S = {n.split(';')[0].strip(): b for n, s, e, b in su}; sdn = display_names('SS6.3')
rows = json.load(open(F2 + r'\euro_rows.json'))
for r in rows: r['role'] = tuple(r['role'])
# ---------------- cluster -> regiments (names are the design; tiers split a big cluster by cost) ----------------
PLAN = [
 (('cavalry', 'heavy', 'melee'), 'MTW2_HR_Lance', [('European Cavalry Retainers', 0, 1 / 3), ('European Feudal Knights', 1 / 3, 2 / 3), ('European Mailed Knights', 2 / 3, 1.0)]),
 (('cavalry', 'light', 'melee'), 'MTW2_HR_Spear', [('European Mounted Sergeants', 0, 1)]),
 (('cavalry', 'missile', 'bow'), 'MTW2_HR_Bow', [('European Horse Archers', 0, 1)]),
 (('cavalry', 'skirmish', 'bow'), 'MTW2_HR_Crossbow', [('European Mounted Crossbowmen', 0, 1)]),
 (('cavalry', 'skirmish', 'gun'), 'MTW2_HR_Pistol', [('European Pistoliers', 0, 1)]),
 (('cavalry', 'skirmish', 'gun'), 'MTW2_HR_Arquebus', [('European Mounted Arquebusiers', 0, 1)]),
 (('infantry', 'spearmen', 'spear'), 'MTW2_Spear', [('European Spear Militia', 0, 0.5), ('European Spearmen', 0.5, 1)]),
 (('infantry', 'spearmen', 'pike'), 'MTW2_Pike', [('European Pikemen', 0, 1)]),
 (('infantry', 'spearmen', 'pike'), 'MTW2_Aggressive_Pike', [('European Landsknecht Pikemen', 0, 1)]),
 (('infantry', 'heavy', 'spear'), 'MTW2_Halberd_Primary', [('European Halberdiers', 0, 1)]),
 (('infantry', 'heavy', 'melee'), 'MTW2_Swordsman', [('European Men-at-Arms', 0, 0.5), ('European Dismounted Knights', 0.5, 1)]),
 (('infantry', 'heavy', 'melee'), 'MTW2_Slow_Swordsman', [('European Foot Knights', 0, 1)]),
 (('infantry', 'heavy', 'melee'), 'MTW2_2H_Axe', [('European Axemen', 0, 1)]),
 (('infantry', 'heavy', 'melee'), 'MTW2_2HSwordsman', [('European Two-Handed Swordsmen', 0, 1)]),
 (('infantry', 'light', 'melee'), 'MTW2_Swordsman', [('European Sword Militia', 0, 1)]),
 (('infantry', 'skirmish', 'bow'), 'MTW2_Fast_Bowman', [('European Levy Archers', 0, 1)]),
 (('infantry', 'missile', 'bow'), 'MTW2_Fast_Mass_Bowman', [('European Archers', 0, 1)]),
 (('infantry', 'missile', 'bow'), 'MTW2_Mass_Bowman', [('European Longbowmen', 0, 1)]),
 (('infantry', 'skirmish', 'bow'), 'MTW2_Fast_Crossbow', [('European Crossbowmen', 0, 1)]),
 (('infantry', 'skirmish', 'bow'), 'MTW2_Pavise_Crossbow', [('European Pavise Crossbowmen', 0, 1)]),
 (('infantry', 'skirmish', 'gun'), 'MTW2_Fast_Arquebus_3', [('European Arquebusiers', 0, 0.5), ('European Late Arquebusiers', 0.5, 1)]),
 (('infantry', 'skirmish', 'thrown'), 'MTW2_Fast_Javelin', [('European Skirmishers', 0, 1)]),
]
MAXP = 12
SKFIX = {'mtw2_fast_arquebus_3': 'MTW2_Fast_Arquebus', 'mtw2_fast_arquebus_2': 'MTW2_Fast_Arquebus'}       # SS6bkp-only skeletons -> nearest SS6.3 one
def canon(k): return SKFIX.get((k or '').lower(), k)
INCL = {'European Dismounted Knights': {'Dismounted Polish Knights', 'Dismounted Norman Knights', 'Dismounted Feudal Knights'}}          # extra units pulled into a regiment's parts
EXCL = {'European Dismounted Knights': {'Dismounted Knights Hospitaller', 'Dismounted Knights of Santiago', 'Dismounted Ritterbruder', 'L Regular Infantry'}, 'European Sword Militia': {'Battlefield Assassins'}, 'European Skirmishers': {'Irish Kerns'}, 'European Foot Knights': {'Dismounted E Chivalric Knights'}}   # user: ugly / unwanted models
MOUNT_OVR = {'European Pistoliers': (['Mount_Medium_Horse_Marka'], 'medium horse')}      # Reiters' own mount is a super-heavy armoured horse: use a normal one
MOUNT_DROP_ALL = {'Mount_Eastern_Armoured_Horse'}                                      # user: ugly eastern horse, never use it
MOUNT_DROP = {'European Feudal Knights': {'Mount_Eastern_Armoured_Horse'}}              # user: the Athanatoi eastern horse looks wrong
VARIANTS = None                                                                    # None = every regiment; CAP = max models per armour tier of one regiment (evenly sampled nations)
CAP = 96                                            # PoC: one model variant per owning nation (its own texture group) so the ranks are multi-coloured
FALLBACK = {'European Mounted Arquebusiers'}                                      # keep a part whose later armour tiers are unusable (reuse its last good tier)
specs = []
for role, skel, regs in PLAN:
    cl = sorted([r for r in rows if r['role'] == role and canon(r['skel']) == canon(skel)], key=lambda r: r['cost'])
    assert cl, (role, skel)
    for name, lo, hi in regs:
        a, b = int(math.floor(lo * len(cl))), int(math.ceil(hi * len(cl)))
        grp = cl[a:max(b, a + 1)]
        parts, seen = [], set()
        for r in sorted([r for r in grp + [x for x in cl if x['unit'] in INCL.get(name, ())] if r['unit'] not in EXCL.get(name, ())], key=lambda r: -len(r['nat'])):                 # most widely used first; distinct models only
            if r['model'].lower() in seen: continue
            seen.add(r['model'].lower()); parts.append(r)
            if len(parts) == MAXP: break
        specs.append(dict(name=name, dic=name.replace(' ', '_').replace('-', '_'), role=role, skel=skel, parts=parts, group=grp))
print('regiments:', len(specs))
# ---------------- mounts ----------------
bmt = open(BKP + r'\descr_mount.txt', 'rb').read().decode('cp1252'); smt = open(FILES['mount'], 'rb').read().decode('cp1252')
def mount_block(txt, name):
    m = re.search(r'(?ms)^type\s+' + re.escape(name) + r'\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', txt); return m.group(0) if m else None
def mount_model(name):
    b = mount_block(bmt, name); mm = re.search(r'(?m)^model\s+(\S+)', b) if b else None; return mm.group(1) if mm else None
for sp in specs:
    sp['mounts'] = []
    if sp['role'][0] == 'cavalry':
        byskel = collections.defaultdict(list)
        for r in sp['group']:
            mm = mount_model(r['mount'])
            if mm and bk.has(mm):
                info = bk.info(mm); byskel[tuple(info['skeleton'] or ())].append(mm)
        best = max(byskel.values(), key=lambda v: len(set(v))) if byskel else []
        sp['mounts'] = list(dict.fromkeys(best))[:6]
        sp['mount_name'] = 'mixed ' + sp['dic'].lower().replace('_', ' ')
        if sp['name'] in MOUNT_OVR: sp['mounts'] = list(MOUNT_OVR[sp['name']][0])
        sp['mounts'] = [m for m in sp['mounts'] if m not in MOUNT_DROP.get(sp['name'], ()) and m not in MOUNT_DROP_ALL]
# ---------------- stats (average of the parts) ----------------
def ci(v): return [x.strip() for x in tok(v or '').split(',')]
def avg(xs): return sum(xs) / len(xs)
def r5(x): return int(round(x / 5.0)) * 5
def fmt(x): return ('%.2f' % x).rstrip('0').rstrip('.')
def sp_of(b):
    p = ci(field(b, 'soldier')); return p[0], int(p[1]), float(p[3]) if len(p) > 3 else 1.0, p[4:]
def design(sp):
    allb = [BK[r['unit']] for r in sp['group']]                                   # whole tier slice: stats come from every unit it covers
    costs = sorted(allb, key=lambda b: int(ci(field(b, 'stat_cost'))[1]))
    base = costs[len(costs) // 2]                                                  # median-cost unit supplies the non-numeric fields
    sp['base'] = base
    pri, sec, parm = ci(field(base, 'stat_pri')), ci(field(base, 'stat_sec')), ci(field(base, 'stat_pri_armour'))
    for k in (0, 1): pri[k] = str(int(round(avg([int(ci(field(b, 'stat_pri'))[k]) for b in allb]) * SM)))
    if sec[5] != 'no':
        for k in (0, 1): sec[k] = str(int(round(avg([int(ci(field(b, 'stat_sec'))[k]) for b in allb]) * SM)))
    if pri[5] == 'missile':
        for k in (3, 4): pri[k] = str(int(round(avg([int(ci(field(b, 'stat_pri'))[k]) for b in allb]))))
    for k in (0, 1, 2): parm[k] = str(int(round(avg([int(ci(field(b, 'stat_pri_armour'))[k]) for b in allb]) * SM)))
    men = ci(field(base, 'stat_mental')); men[0] = str(int(round(avg([int(ci(field(b, 'stat_mental'))[0]) for b in allb]))))
    cost = ci(field(base, 'stat_cost'))
    for k in range(1, 6): cost[k] = str(r5(avg([int(ci(field(b, 'stat_cost'))[k]) for b in allb]) * CM))
    sp['stat'] = {'stat_pri': ', '.join(pri), 'stat_sec': ', '.join(sec), 'stat_pri_armour': ', '.join(parm), 'stat_mental': ', '.join(men), 'stat_cost': ', '.join(cost)}
    sp['men'] = max(4, int(round(avg([sp_of(b)[1] for b in allb]) * MENM)))
    sp['mass'] = avg([sp_of(b)[2] for b in allb])
    sp['extra'] = sp_of(base)[3]
    sp['cost'] = int(cost[1])
for sp in specs: design(sp)
# ---------------- armour tiers ----------------
def models_of(b):
    ug = csv(field(b, 'armour_ug_models')); return ug if ug else [sp_of(b)[0]]
def model_ok(m, want):
    if not bk.has(m): return False
    k = bk.info(m)['skeleton']; return bool(k) and canon(k[0]) == canon(want)
def skel_ok(r, want, relaxed=False):                                                # every model of the unit (all armour tiers) must share the regiment skeleton
    ml = models_of(BK[r['unit']])
    return model_ok(ml[0], want) if relaxed else all(model_ok(m, want) for m in ml)
for sp in specs:
    n0 = len(sp['parts']); sp['parts'] = [r for r in sp['parts'] if skel_ok(r, sp['skel'], sp['name'] in FALLBACK)]
    if not sp['parts']: raise SystemExit('no skeleton-clean part: ' + sp['name'])
    if len(sp['parts']) < n0: print('  %-30s dropped %d of %d parts (mixed skeletons in upgrade tiers)' % (sp['name'], n0 - len(sp['parts']), n0))
for sp in specs:
    best = max(sp['parts'], key=lambda r: len(csv(field(BK[r['unit']], 'armour_ug_levels'))))
    sp['levels'] = csv(field(BK[best['unit']], 'armour_ug_levels')) or ['0']
    T = len(sp['levels']); sp['tiers'] = []; sp['ptier'] = {}
    for r in sp['parts']:
        ml = models_of(BK[r['unit']]); lst = []
        for k in range(T):
            j = min(k, len(ml) - 1)
            while j > 0 and not model_ok(ml[j], sp['skel']): j -= 1
            lst.append(ml[j])
        sp['ptier'][r['unit']] = lst
    for k in range(T):
        pool = []
        for r in sp['parts']:
            ml = models_of(BK[r['unit']]); j = min(k, len(ml) - 1)
            while j > 0 and not model_ok(ml[j], sp['skel']): j -= 1                 # fallback tier (only reachable for FALLBACK specs)
            m = ml[j]
            if m.lower() not in [x.lower() for x in pool]: pool.append(m)
        sp['tiers'].append(pool)
# ---------------- model import plan ----------------
mapname = {}                                                                       # SS6bkp model -> SS6.3 name
def target_name(m, prefix=''):
    k = (prefix + m).lower()
    if k in mapname: return mapname[k]
    if (bk.info(m)['skeleton'] or ('',))[0].lower() in SKFIX: nm = 'eu_' + prefix + m.lower()      # skeleton missing in SS6.3: always an own copy
    elif ss.has(prefix + m):
        same = (ss.info(prefix + m)['skeleton'] or ()) == (bk.info(m)['skeleton'] or ())
        nm = prefix + m if same else 'eu_' + prefix + m.lower()
    else: nm = prefix + m
    mapname[k] = nm; return nm
imports = collections.OrderedDict()                                                # new name -> source model
def need(m, prefix=''):
    nm = target_name(m, prefix)
    if not ss.has(nm): imports[nm.lower()] = (nm, m, None)
    return nm
def need_variant(m, nat):
    nm = 'eu_%s_%s' % (m.lower(), nat); imports[nm.lower()] = (nm, m, nat); return nm
for sp in specs:
    sp['tiers_n'] = [[need(m) for m in pool] for pool in sp['tiers']]
    if VARIANTS is None or sp['name'] in VARIANTS:
        sp['tiers_n'] = [[] for _ in sp['tiers']]; nv = 0
        for r in sp['parts']:
            pt = sp['ptier'][r['unit']]
            nats = [n for n in sorted(set(r['nat'])) if all(n in bk.info(m)['factions'] for m in pt)]
            if not nats: nats = [None]
            allow = max(1, CAP // len(sp['parts']))
            if len(nats) > allow and nats != [None]: nats = [nats[int(i * len(nats) / allow)] for i in range(allow)]
            for n in nats:
                for k, m in enumerate(pt): sp['tiers_n'][k].append(need_variant(m, n) if n else need(m))
        print('  %s: %d model variants per tier' % (sp['name'], len(sp['tiers_n'][0])))
    sp['skel_n'] = sp['tiers_n'][0][0]
    sp['mounts_n'] = [need(m, 'bkp_') for m in sp['mounts']]
# ---------------- report ----------------
print('models to import: %d (reused existing: %d)' % (len(imports), len({v for v in mapname.values() if ss.has(v)})))
for sp in specs:
    pr = sp['stat']['stat_pri'].split(',')
    print('%-30s men=%-3d mass=%-5s cost=%-5d atk/chg=%s/%s arm=%-14s tiers=%s %s' % (sp['name'], sp['men'], fmt(sp['mass']), sp['cost'], pr[0], pr[1].strip(),
          sp['stat']['stat_pri_armour'], [len(t) for t in sp['tiers_n']], ('mounts=%d' % len(sp['mounts_n'])) if sp['mounts_n'] else ''))
json.dump([{k: v for k, v in sp.items() if k in ('name', 'dic', 'mounts', 'skel', 'men', 'cost', 'levels', 'tiers_n', 'mounts_n')} | {'parts': [r['unit'] for r in sp['parts']], 'role': list(sp['role'])} for sp in specs], open(F2 + r'\euro_plan.json', 'w'))
# ---------------- build blocks ----------------
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')
def bare(l): return re.match(r'^\d+\s*$', l) is not None
def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]): j += 1
    return j
def refactor(block, need_, src=None):
    hdrs = []
    for k, l in enumerate(block):
        m = HDR_RE.match(l)
        if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(block) and '/' in block[k + 1]: hdrs.append((k, m.group(2)))
    groups = {}
    for k, n in hdrs:
        c = k - 1
        while c >= 0 and not bare(block[c]): c -= 1
        groups.setdefault(c, []).append((k, n))
    for c in sorted(groups, reverse=True):
        g = groups[c]; entries = {n: block[k + 1:span_end(block, k)] for k, n in g}
        first = next((e for e in (entries[n] for _, n in g) if len(e) > 0), entries[g[0][1]]); new = []       # never an EMPTY group as the fallback
        for f in need_:
            body = (src and entries.get(src)) or entries.get(f) or entries.get('merc') or first; new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]; block[c] = '%d ' % len(need_)
    return block
def normalize(block):
    out = []
    for l in block:
        m = re.match(r'^(\d+) (.*)$', l.rstrip())
        if m and '/' in m.group(2) and int(m.group(1)) <= len(m.group(2)):
            n = int(m.group(1)); path, tail = m.group(2)[:n], m.group(2)[n:].split()
            if path.lower().endswith('.mesh'):
                out.append('%d %s %s ' % (n, path, ' '.join(tail)) if tail else l.rstrip() + ' '); continue
            keep = tail[:1] if path.lower().endswith('.texture') else []
            out.append('%d %s%s ' % (n, path, (' ' + ' '.join(keep)) if keep else '')); out += tail[len(keep):]
        else: out.append(l.rstrip() + ' ')
    return out
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
blocks, copy_jobs = [], []
for nm, src, nat_ in imports.values():
    b = refactor(normalize(list(bk.block(src))), NEEDF, nat_); b[0] = '%d %s ' % (len(nm), nm)
    b = [('%d %s ' % (len(SKFIX[m_.group(1).lower()]), SKFIX[m_.group(1).lower()])) if (m_ := re.match(r'^\d+ (MTW2_Fast_Arquebus_[23]) ?$', l)) else l for l in b]
    blocks.append(b)
    for l in b:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]; s_ = BKP + '\\' + p.replace('/', '\\'); d_ = SS + '\\' + p.replace('/', '\\')
            if os.path.exists(d_) or ('data/' + p.lower()) in packs: continue
            if os.path.exists(s_): copy_jobs.append((s_, d_))
            else: print('  WARNING asset missing everywhere:', p)
copy_jobs = list(dict.fromkeys(copy_jobs))
print('import blocks: %d | asset files to copy: %d' % (len(blocks), len(copy_jobs)))
edu_text = open(FILES['edu'], 'rb').read().decode('cp1252'); SU = set(re.findall(r'(?m)^type\s+(.+?)\s*\r?$', edu_text))
mount_text = open(FILES['mount'], 'rb').read().decode('cp1252')
new_edu, new_mounts, new_text = [], [], []
for sp in specs:
    if sp['name'] in SU: raise SystemExit('exists: ' + sp['name'])
    base = sp['base']; cav = sp['role'][0] == 'cavalry'; mount_name = None
    soldiers = ['soldiers         %d, 0, %s' % (sp['men'], fmt(sp['mass'])) + (', ' + ', '.join(sp['extra']) if sp['extra'] else ''), '{', '    skeleton  ' + sp['skel_n'], '    default', '    {'] + ['        ' + m for m in sp['tiers_n'][0]] + ['    }']
    for k in range(1, len(sp['tiers_n'])): soldiers += ['    armour %d' % k, '    {'] + ['        ' + m for m in sp['tiers_n'][k]] + ['    }']
    soldiers += ['}']
    if cav:
        mount_name = 'mixed ' + sp['dic'].lower().replace('_', ' ')
        if re.search(r'(?m)^type\s+' + re.escape(mount_name) + r'\s*$', mount_text): raise SystemExit('mount exists: ' + mount_name)
        mb = mount_block(bmt, MOUNT_OVR[sp['name']][1] if sp['name'] in MOUNT_OVR else tok(field(base, 'mount'))); assert mb, field(base, 'mount')
        out = []
        for l in mb.rstrip().split('\n'):
            l = l.rstrip('\r')
            if re.match(r'type\s', l): out.append('type\t\t\t\t' + mount_name + '\t\t;;;;; mixed mount pool')
            elif re.match(r'model\s', l): out += ['models', '{', '    skeleton    ' + sp['mounts_n'][0], '    ' + ' '.join(sp['mounts_n']), '}']
            else: out.append(l)
        new_mounts.append(CRLF.join(out) + CRLF + CRLF)
    out = []
    for l in base.rstrip().split('\r\n'):
        k = l.split()[0] if l.strip() else ''
        if k == 'type': out.append('type             ' + sp['name'])
        elif k == 'dictionary': out.append('dictionary       ' + sp['dic'])
        elif k == 'banner': continue
        elif k == 'voice_type': out += [l, 'banner faction   ' + ('main_cavalry' if cav else 'main_infantry'), 'banner holy      crusade']
        elif k == 'soldier': out += soldiers
        elif k in ('officer', 'armour_ug_models', 'armour_ug_levels', 'era', 'accent'): continue
        elif k == 'ownership': out.append('ownership        ' + ', '.join(SLOTS))
        elif k == 'mount' and mount_name: out.append('mount            ' + mount_name)
        elif k in sp['stat']: out.append('%-16s %s' % (k, sp['stat'][k]))
        elif k == 'attributes':
            at = [a.strip() for a in tok(l[len(k):]).split(',') if a.strip() and a.strip() not in ('mercenary_unit', 'general_unit')]
            out.append('attributes       ' + ', '.join(at))
        else: out.append(l.rstrip())
    out = [x for x in out if x.strip()]
    new_edu.append(CRLF.join(out) + CRLF + CRLF + CRLF)
    nat = sorted({bdn.get(tok(field(BK[r['unit']], 'dictionary')).split()[0], r['unit']) for r in sp['parts']})
    desc = 'Companies raised from every kingdom of the old West; each rank wears the arms of its own land (%s).' % ', '.join(nat[:6])
    new_text += ['{%s}%s' % (sp['dic'], sp['name']), '{%s_descr}%s' % (sp['dic'], desc), '{%s_descr_short}%s' % (sp['dic'], desc)]
OLD = ['European Survivor Foot Knights', 'European Survivor Knights', 'European Survivor Mailed Foot Knights', 'European Survivor Mailed Knights', 'Holy Knights of Europe', 'Holy Foot Knights of Europe']
for o in OLD:
    m = re.search(r'(?m)^type\s+' + re.escape(o) + r'\s*\r?$', edu_text); assert m, o
    nx = re.search(r'(?m)^type\s', edu_text[m.end():]); end = m.end() + nx.start() if nx else len(edu_text)
    edu_text = edu_text[:m.start()] + re.sub(r'(?m)^ownership[^\r\n]*', 'ownership        slave', edu_text[m.start():end]) + edu_text[end:]
print('regiments: %d | mounts: %d | old units -> slave: %d' % (len(new_edu), len(new_mounts), len(OLD)))
if not APPLY: print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
t = [l.rstrip('\r') for l in ss.raw.split('\n')]
for b in blocks: t += b
txt = '\r\n'.join(t); mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt)
open(FILES['mdb'], 'wb').write((mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]).encode('latin-1'))
open(FILES['edu'], 'wb').write((edu_text.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(new_edu)).encode('cp1252'))
open(FILES['mount'], 'wb').write((mount_text.rstrip('\r\n') + CRLF + CRLF + ''.join(new_mounts)).encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16'); rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
for sp in specs:                                                                   # cards from the median unit's SS6bkp art
    dic = tok(field(sp['base'], 'dictionary')).split()[0]
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = BKP + '\\ui\\' + sub; src = None
        for d in os.listdir(root):
            c = os.path.join(root, d, pat % dic)
            if os.path.exists(c): src = c; break
        if not src: print('NO CARD', dic, sub); continue
        troot = SS + '\\ui\\' + sub
        for d in sorted(set(os.listdir(troot)) | set(SLOTS)):
            dd = os.path.join(troot, d); os.makedirs(dd, exist_ok=True); tgt = os.path.join(dd, pat % sp['dic'])
            if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt)
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: %d regiments, %d models, %d assets, %d files added' % (len(new_edu), len(blocks), len(copy_jobs), len(added)))
