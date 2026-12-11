"""Imperium of Man roster, stage 1 (infantry): mixed-model `soldiers`-block regiments built from BOTET Empire units (Reikland, Stirland, Middenland, Averland ... provincial texture groups).
 - each regiment = 2-6 BOTET units of one role + skeleton; models imported from BOTET with one variant per provincial texture group (ranks in several provincial colours), `armour N` pools = the parts' armour_ug models
 - BOTET skeletons missing in SS6.3 are mapped to the nearest SS6.3 one (SKELMAP)
 - stats: average of the parts, light conversion to the SS6.3 scale (attack x1.0, armour x1.5, morale x1.0, cost x1.0, men x1.25), between Dunedain and Northmen quality
 - ownership: jerusalem (the Imperium slot). usage: python gen_imp.py [--apply] [--restore]   (backup: snap_imp; added files in snap_imp\\added.txt)"""
import sys, re, os, json, shutil, hashlib, glob, collections, math
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, OLD); sys.path.insert(0, F2)
from edu import *
from mdb import MDB, lp_tokens
from animdb import SkelIdx
BO = BASE + r'\BOTETv3\data'; SS = BASE + r'\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt', 'tbin': SS + r'\text\export_units.txt.strings.bin', 'mdb': SS + r'\unit_models\battle_models.modeldb', 'mount': SS + r'\descr_mount.txt'}
SNAP = F2 + r'\snap_imp'; ADDED = SNAP + r'\added.txt'
APPLY = '--apply' in sys.argv; CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    sys.exit(0)
OWNER = ['jerusalem']; NEEDF = ['merc', 'slave', 'jerusalem']
PROV = ['hre', 'saxons', 'france', 'sicily', 'milan', 'scotland', 'byzantium', 'portugal', 'spain', 'venice']       # BOTET texture groups = provincial colours (Reikland, Stirland, Ostermark, Nordland, Hochland, Middenland, Ostland ...)
CAP = 24; MAXP = 6
SM_ATK, SM_ARM, SM_MEN_I, SM_MEN_C = 1.0, 1.5, 1.25, 1.1
PJMAP = {'bullet_sniper_low': 'musket_bullet', 'bullet_musket_med': 'musket_bullet', 'arrow_default_med': 'militia_mass_arrow', 'heavy_crossbow_med': 'quality_heavy_crossbow_bolt', 'bullet_pistol_med': 'quality_pistol_bullet', 'bullet_repeater_cav': 'mounted_arquebus_bullet'}      # BOTET projectiles -> the same-kind SS6.3 projectile
SKELMAP = {'mtw2_crossbow_string': 'MTW2_Crossbow', 'warhammer_halberd_primary': 'MTW2_Halberd_Primary', 'warhammer_halberd_primary_1': 'MTW2_Halberd_Primary', 'warhammer_halberd_secondary': 'MTW2_Halberd_Secondary',
           'mtw2_spare': 'MTW2_Spear', 'warhammer_musket_rest': 'MTW2_Musket', 'mtw2_cr_arquebus_noreload': 'MTW2_CR_Arquebus', 'warhammer_scale1.1_hr_mace': 'MTW2_HR_Mace', 'warhammer_hr_2h_nostab': 'warhammer_hr_2h'}
PLAN = [  # name, parts (BOTET units), skeleton (canonical lowercase), role
    ('Imperial Swordsmen', ['empire swordsmen', 'sigmars sons'], 'mtw2_swordsman', ('infantry', 'light', 'melee')),
    ('Imperial Doublehanders', ['swords of ulric', 'free company militia'], 'warhammer_double_sword', ('infantry', 'light', 'melee')),
    ('Imperial Halberdiers', ['empire halberdiers', 'drakwald patrol', 'helhuntens redeemers'], 'mtw2_halberd_primary', ('infantry', 'heavy', 'melee')),
    ('Imperial State Halberdiers', ['von kragsburg guard', 'deaths heads', 'company of honour'], 'mtw2_halberd_primary', ('infantry', 'heavy', 'melee')),
    ('Imperial Spearmen', ['ostland spearmen', 'empire spearmen'], 'mtw2_spear', ('infantry', 'spearmen', 'melee')),
    ('Imperial Pikemen', ['pikemen', 'marienburg guards'], 'mtw2_pike', ('infantry', 'spearmen', 'melee')),
    ('Imperial Greatswords', ['greatswords', 'carroburg greatswords', 'ostland black guard'], 'mtw2_2hswordsman', ('infantry', 'heavy', 'melee')),
    ('Imperial Handgunners', ['empire handgunners', 'hochland jaegerkorps'], 'mtw2_musket', ('infantry', 'missile', 'gun')),
    ('Imperial Ironsides', ['nuln ironsides'], 'mtw2_musket', ('infantry', 'missile', 'gun')),
    ('Imperial Archers', ['empire archers', 'marienburg archers', 'huntsmen', 'stir river patrol'], 'mtw2_shortbowman_string', ('infantry', 'missile', 'bow')),
    ('Imperial Crossbowmen', ['crossbowmen', 'nordland crossbowmen'], 'mtw2_crossbow', ('infantry', 'missile', 'bow')),
    ('Imperial Knights', ['knights bull', 'knights panther', 'knights blazing sun', 'knights gold lion'], 'mtw2_hr_lance', ('cavalry', 'heavy', 'melee')),
    ('Imperial Black Knights', ['knights morr', 'knights encarmine'], 'mtw2_hr_mace', ('cavalry', 'heavy', 'melee')),
    ('Imperial Wolf Knights', ['knights wolf'], 'warhammer_hr_2h', ('cavalry', 'heavy', 'melee')),
    ('Imperial Spear Knights', ['knights manann'], 'mtw2_hr_spear', ('cavalry', 'heavy', 'melee')),
    ('Imperial Pistoliers', ['pistoliers'], 'mtw2_hr_pistol', ('cavalry', 'missile', 'gun')),
    ('Imperial Outriders', ['outriders'], 'mtw2_cr_arquebus', ('cavalry', 'missile', 'gun')),
]
ARTY = [('Imperial Cannon', 'Arnor Cannon', 'empire_crew'), ('Imperial Mortar', 'Empire Mortar', 'nuln_crew')]     # SS6.3 artillery (stats, engine, projectiles) with the BOTET Empire crew models
def tok(v): return v.split(';')[0].strip()
def csv(v): return [x.strip() for x in tok(v or '').split(',') if x.strip()]
st, su = load_units('SS6.3'); S = {n.split(';')[0].strip(): b for n, s, e, b in su}; ssdic = set(display_names('SS6.3'))
bt, bu = load_units('BOTETv3'); BU = {n.split(';')[0].strip(): b for n, s, e, b in bu}
rawb = open(BO + r'\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
rng = json.load(open(OLD + r'\botet_rng.json'))
ss = MDB('SS6.3')
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
skel_names = {r['name'].rstrip(b'\x00').decode('latin-1').lower(): r['name'].rstrip(b'\x00').decode('latin-1') for r in SkelIdx(SS + r'\animations\skeletons.idx').recs}
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
def bblock(name): i, j = rng[name.lower()]; return rawb[i:j]
def to_ss_style(block):
    b = [l.rstrip() for l in block]; out = [b[0] + ' ', b[1] + ' ' + b[2] + ' ']; rest = b[3:]; k = 0
    while k < len(rest):
        l = rest[k]
        if re.search(r'\.texture$', l) and k + 1 < len(rest) and re.match(r'^0$', rest[k + 1].strip()): out.append(l + ' 0 '); k += 2; continue
        out.append(l + ' '); k += 1
    return out
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')
def bare(l): return re.match(r'^\d+\s*$', l) is not None
def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]): j += 1
    return j
def refactor(block, need, src=None):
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
        first = next((e for e in (entries[n] for _, n in g) if len(e) > 0), entries[g[0][1]]); new = []
        for f in need:
            body = (src and entries.get(src)) or entries.get(f) or entries.get('slave') or entries.get('merc') or first; new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]; block[c] = '%d ' % len(need)
    return block
missing_skel = set()
def fix_skel(blk):
    out = []
    for l in blk:
        if '/' not in l and '.' not in l.replace('_1.2', '').replace('scale1.1', '').replace('1.5', '').replace('1.8', ''):
            toks = lp_tokens(l)
            if toks and ' '.join('%d %s' % (len(t), t) for t in toks) == l.strip():
                fixed = []
                for t in toks:
                    t2 = SKELMAP.get(t.lower(), t)
                    if t2.lower() in skel_names: fixed.append(skel_names[t2.lower()])
                    else:
                        fixed.append(t2)
                        if re.search(r'[a-z]', t2) and t2.lower() not in ('none', 'horse', 'elephant', 'camel', 'chariot', 'wardog', 'pig', 'cannon', 'engine') and (('_' in t2) or t2.startswith('fs_')): missing_skel.add(t2)
                l = ' '.join('%d %s' % (len(t), t) for t in fixed) + ' '
        out.append(l)
    return out
def binfo(m):
    blk = bblock(m); sk = ()
    for k in range(len(blk) - 2):
        if re.match(r'^\d+ (None|Horse|Camel|Elephant|Chariot|Wardog|Pig|Cannon|Engine)\s*$', blk[k + 1].strip(), re.I) and re.match(r'^\d+\s*$', blk[k].strip()):
            q = k + 2; names = []
            while q < len(blk) and re.match(r'^(\d+) ([A-Za-z_0-9.]+)\s*$', blk[q]): names.append(blk[q].split(' ', 1)[1].strip()); q += 1
            sk = tuple(names); break
    facs = sorted({mm.group(2) for k, l in enumerate(blk) for mm in [re.match(r'^(\d+) ([A-Za-z_]+)\s*$', l)] if mm and int(mm.group(1)) == len(mm.group(2)) and k > 3 and k + 1 < len(blk) and '/' in blk[k + 1]})
    return sk, facs
def canon(s): return SKELMAP.get((s or '').lower(), s or '').lower()
def ci(v): return [x.strip() for x in tok(v or '').split(',')]
def avg(xs): return sum(xs) / len(xs)
def r5(x): return int(round(x / 5.0)) * 5
def fmt(x): return ('%.2f' % x).rstrip('0').rstrip('.')
# ---------------- specs ----------------
specs = []
for name, parts, skel, role in PLAN:
    sp = dict(name=name, dic=name.replace(' ', '_'), skel=skel, role=role, units=parts, parts=[])
    for u in parts:
        b = BU[u]; ug = csv(field(b, 'armour_ug_models')); sd = ci(field(b, 'soldier')); ml = ug or [sd[0]]
        sk, facs = binfo(ml[0])
        bad = [m for m in ml if canon((binfo(m)[0] or ('',))[0]) != skel]
        if bad: print('  %-28s %-22s DROPPED: skeleton of %s is %s, want %s' % (name, u, bad, [binfo(m)[0][:1] for m in bad], skel)); continue
        sp['parts'].append(dict(unit=u, models=ml, groups=[g for g in PROV if all(g in binfo(m)[1] for m in ml)]))
    assert sp['parts'], name
    specs.append(sp)
# ---------------- stats ----------------
def design(sp):
    allb = [BU[p['unit']] for p in sp['parts']]
    base = sorted(allb, key=lambda b: int(ci(field(b, 'stat_cost'))[1]))[len(allb) // 2]; sp['base'] = base
    pri, sec, parm = ci(field(base, 'stat_pri')), ci(field(base, 'stat_sec')), ci(field(base, 'stat_pri_armour'))
    for k in (0, 1): pri[k] = str(int(round(avg([int(ci(field(b, 'stat_pri'))[k]) for b in allb]) * SM_ATK)))
    pri[2] = PJMAP.get(pri[2], pri[2])
    if sec[5] != 'no':
        for k in (0, 1): sec[k] = str(int(round(avg([int(ci(field(b, 'stat_sec'))[k]) for b in allb]) * SM_ATK)))
    if pri[5] == 'missile':
        for k in (3, 4): pri[k] = str(int(round(avg([int(ci(field(b, 'stat_pri'))[k]) for b in allb]))))
    for k in (0, 1, 2): parm[k] = str(int(round(avg([int(ci(field(b, 'stat_pri_armour'))[k]) for b in allb]) * SM_ARM)))
    men = ci(field(base, 'stat_mental')); men[0] = str(int(round(avg([int(ci(field(b, 'stat_mental'))[0]) for b in allb]))))
    cost = ci(field(base, 'stat_cost'))
    for k in range(1, 6): cost[k] = str(r5(avg([int(ci(field(b, 'stat_cost'))[k]) for b in allb])))
    sp['stat'] = {'stat_pri': ', '.join(pri), 'stat_sec': ', '.join(sec), 'stat_pri_armour': ', '.join(parm), 'stat_mental': ', '.join(men), 'stat_cost': ', '.join(cost)}
    sp['men'] = max(8, int(round(avg([int(ci(field(b, 'soldier'))[1]) for b in allb]) * (SM_MEN_C if sp['role'][0] == 'cavalry' else SM_MEN_I))))
    sp['mass'] = avg([float(ci(field(b, 'soldier'))[3]) if len(ci(field(b, 'soldier'))) > 3 else 1.0 for b in allb])
    sp['extra'] = ci(field(base, 'soldier'))[4:]; sp['cost'] = int(cost[1])
for sp in specs: design(sp)
# ---------------- tiers / variants ----------------
imports = collections.OrderedDict()
def lvl(m):
    mm = re.search(r'_ug(\d)$', m.lower()); return min(2, int(mm.group(1))) if mm else 0
def variant(m, g):
    nm = 'im_%s_%s' % (m.lower(), g); imports[nm.lower()] = (nm, m, g); return nm
for sp in specs:
    T = 3; sp['T'] = T; sp['tiers_n'] = [[] for _ in range(T)]
    allow = max(1, CAP // len(sp['parts']))
    for p in sp['parts']:
        gs = p['groups'] or ['hre']
        if len(gs) > allow: gs = [gs[int(i * len(gs) / allow)] for i in range(allow)]
        for g in gs:
            for k in range(T):                                                          # tier k = the best model of this part whose armour level is <= k (never an already-armoured model in a lower tier)
                lv = [(lvl(m), m) for m in p['models'] if lvl(m) <= k]
                if not lv and sp['role'][0] == 'cavalry': lv = [min(((lvl(m), m) for m in p['models']), key=lambda x: x[0])]      # knight orders only exist in plate: they stay available at every tier
                if lv: sp['tiers_n'][k].append(variant(max(lv, key=lambda x: x[0])[1], g))
    for k in range(T):
        if not sp['tiers_n'][k]: sp['tiers_n'][k] = list(sp['tiers_n'][k - 1]) if k else [variant(min(p['models'], key=lvl), (p['groups'] or ['hre'])[0]) for p in sp['parts']]
    sp['skel_n'] = sp['tiers_n'][0][0]
bmt = open(BO + r'\descr_mount.txt', 'rb').read().decode('cp1252'); smt = open(FILES['mount'], 'rb').read().decode('cp1252')
MOUNT_RENAME = {'mount_horse_marka': 'bkp_Mount_Medium_Horse_Marka'}        # BOTET marka horse -> the SS6.3 model already in use for the European pistoliers
def mount_block(txt, name):
    m = re.search(r'(?ms)^type\s+' + re.escape(name) + r'\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', txt); return m.group(0) if m else None
for sp in specs:
    sp['mounts_n'] = []
    if sp['role'][0] != 'cavalry': continue
    names = list(dict.fromkeys(tok(field(BU[p['unit']], 'mount')) for p in sp['parts']))
    for mn in names:
        mb = mount_block(bmt, mn); assert mb, mn
        mdl = re.search(r'(?m)^model\s+(\S+)', mb).group(1)
        if mdl.lower() in MOUNT_RENAME: sp['mounts_n'].append(MOUNT_RENAME[mdl.lower()]); continue
        nm = 'im_' + mdl.lower()
        if not ss.has(mdl) or True: imports[nm.lower()] = (nm, mdl, None)
        sp['mounts_n'].append(nm)
    sp['mount_first'] = mount_block(bmt, names[0])
for an, base_u, crew in ARTY: imports['im_' + crew.lower()] = ('im_' + crew.lower(), crew, None)
OFFICER_MODELS = ['empire_counts_champion', 'empire_standard_bearer_heavy', 'empire_musician']       # BOTET Empire bodyguard officers (the Imperial / European infantry guards)
for om in OFFICER_MODELS: imports['im_' + om] = ('im_' + om, om, None)
print('regiments %d | model blocks to import %d' % (len(specs), len(imports)))
for sp in specs:
    pr = sp['stat']['stat_pri'].split(',')
    print('  %-28s men=%-3d cost=%-5d atk/chg=%s/%s arm=%-14s mental=%s tiers=%s parts=%s' % (sp['name'], sp['men'], sp['cost'], pr[0], pr[1].strip(), sp['stat']['stat_pri_armour'], sp['stat']['stat_mental'].split(',')[0], [len(t) for t in sp['tiers_n']], [p['unit'] for p in sp['parts']]))
# ---------------- blocks + assets ----------------
blocks, copy_jobs, asset_map = [], [], {}
for nm, src, g in imports.values():
    if ss.has(nm): continue
    blk = refactor(to_ss_style(bblock(src)), NEEDF, g); blk = [blk[0]] + fix_skel(blk[1:]); blk[0] = '%d %s ' % (len(nm), nm)
    for l in blk:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]
            if p in asset_map: continue
            s_ = BO + '\\' + p.replace('/', '\\'); d_ = SS + '\\' + p.replace('/', '\\')
            if not os.path.exists(s_):
                asset_map[p] = p
                if not (os.path.exists(d_) or ('data/' + p.lower()) in packs): print('  WARNING asset missing everywhere:', p)
                continue
            if os.path.exists(d_):
                if md5(s_) == md5(d_): asset_map[p] = p; continue
                d, f = os.path.split(p); asset_map[p] = d + '/bt_' + f; copy_jobs.append((s_, SS + '\\' + asset_map[p].replace('/', '\\')))
            else: asset_map[p] = p; copy_jobs.append((s_, d_))
    out = []
    for l in blk:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))(.*)$', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]; np_ = asset_map.get(p, p); l = '%d %s%s' % (len(np_), np_, mm.group(2)[int(mm.group(1)):] + mm.group(3))
        out.append(l)
    blocks.append(out)
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = BO + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            suf = os.path.basename(comp)[len(os.path.basename(stem)):]; copy_jobs.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + suf))
copy_jobs = [(s_, d_) for s_, d_ in dict.fromkeys(copy_jobs) if not (os.path.exists(d_) and md5(s_) == md5(d_))]
print('asset files to copy: %d | skeleton names still missing in SS6.3: %s' % (len(copy_jobs), sorted(missing_skel)))
# ---------------- projectiles ----------------
proj = open(SS + r'\descr_projectile.txt', 'rb').read().decode('latin-1')
SP = set(re.findall(r'(?m)^projectile\s+(\S+)', proj))
for sp in specs:
    pj = sp['stat']['stat_pri'].split(',')[2].strip()
    if pj not in SP and pj != 'no': print('  PROJECTILE MISSING in SS6.3:', sp['name'], pj)
# ---------------- EDU / text ----------------
VALID_ATTR = set()
for n, b in S.items():
    v = field(b, 'attributes')
    for x in (v.split(';')[0].split(',') if v else []):
        x = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x.strip())
        if x: VALID_ATTR.add(x)
edu_text = open(FILES['edu'], 'rb').read().decode('cp1252'); SU = set(re.findall(r'(?m)^type\s+(.+?)\s*\r?$', edu_text))
new_edu, new_text, new_mounts = [], [], []
for sp in specs:
    assert sp['name'] not in SU and sp['dic'] not in ssdic, 'exists: ' + sp['name']
    soldiers = ['soldiers         %d, 0, %s' % (sp['men'], fmt(sp['mass'])) + (', ' + ', '.join(sp['extra']) if sp['extra'] else ''), '{', '    skeleton  ' + sp['skel_n'], '    default', '    {'] + ['        ' + m for m in sp['tiers_n'][0]] + ['    }']
    for k in range(1, len(sp['tiers_n'])): soldiers += ['    armour %d' % k, '    {'] + ['        ' + m for m in sp['tiers_n'][k]] + ['    }']
    soldiers += ['}']
    cav = sp['role'][0] == 'cavalry'; mount_name = None
    if cav:
        mount_name = 'mixed imperial ' + sp['dic'].lower().replace('_', ' ')
        assert not re.search(r'(?m)^type\s+' + re.escape(mount_name) + r'\s*$', smt), mount_name
        mo = []
        for l in sp['mount_first'].rstrip().split('\n'):
            l = l.rstrip('\r')
            if re.match(r'type\s', l): mo.append('type\t\t\t\t' + mount_name + '\t\t;;;;; mixed mount pool')
            elif re.match(r'model\s', l): mo += ['models', '{', '    skeleton    ' + sp['mounts_n'][0], '    ' + ' '.join(sp['mounts_n']), '}']
            else: mo.append(l)
        new_mounts.append(CRLF.join(mo) + CRLF + CRLF)
    out = []
    for l in sp['base'].rstrip('\n').split('\n'):
        l = l.rstrip('\r'); k = l.split()[0] if l.strip() else ''
        if k == 'type': continue
        if k == 'dictionary': out.append('dictionary       ' + sp['dic'])
        elif k == 'banner': continue
        elif k == 'voice_type': out += [l, 'banner faction   ' + ('main_cavalry' if cav else 'main_infantry'), 'banner holy      ' + ('crusade_cavalry' if cav else 'crusade')]
        elif k == 'soldier': out += soldiers
        elif k in ('officer', 'armour_ug_models', 'armour_ug_levels', 'era', 'accent'): continue
        elif k == 'mount':
            if cav: out.append('mount            ' + mount_name)
        elif k == 'mount_effect':
            if cav: out.append(l.rstrip())
        elif k == 'ownership': out.append('ownership        ' + ', '.join(OWNER))
        elif k in sp['stat']: out.append('%-16s %s' % (k, sp['stat'][k]))
        elif k == 'attributes':
            at = [a.strip() for a in tok(l[len(k):]).split(',') if a.strip() and a.strip() in VALID_ATTR and a.strip() not in ('mercenary_unit', 'general_unit')]
            out.append('attributes       ' + ', '.join(at))
        else: out.append(l.rstrip())
    out = [x for x in out if x.strip()]; out.insert(0, 'type             ' + sp['name'])
    new_edu.append(CRLF.join(out) + CRLF + CRLF + CRLF)
    desc = 'Regiments of the Imperium of Man, raised in every province of the old Empire; each rank wears the colours of its own homeland.'
    new_text += ['{%s}%s' % (sp['dic'], sp['name']), '{%s_descr}%s' % (sp['dic'], desc), '{%s_descr_short}%s' % (sp['dic'], desc)]
art_cards = []
for an, base_u, crew in ARTY:
    dic = an.replace(' ', '_'); assert an not in SU and dic not in ssdic, 'exists: ' + an
    out = ['type             ' + an]
    for l in S[base_u].rstrip('\n').split('\n'):
        l = l.rstrip('\r'); k = l.split()[0] if l.strip() else ''
        if k == 'type': continue
        elif k == 'dictionary': out.append('dictionary       ' + dic)
        elif k == 'soldier': out.append('soldier          im_%s, 20, 6, 1' % crew.lower())
        elif k == 'armour_ug_models': out.append('armour_ug_models im_' + crew.lower())
        elif k == 'ownership': out.append('ownership        jerusalem')
        elif k == 'attributes': out.append('attributes       ' + ', '.join(a.strip() for a in tok(l[len(k):]).split(',') if a.strip() not in ('mercenary_unit', 'legionary_name', 'general_unit')))
        else: out.append(l.rstrip())
    new_edu.append(CRLF.join(x for x in out if x.strip()) + CRLF + CRLF + CRLF)
    d2 = 'Imperial gunners bring the cannons of Nuln to the field.' if 'Cannon' in an else 'Imperial gunners lob shells over walls and ranks alike.'
    new_text += ['{%s}%s' % (dic, an), '{%s_descr}%s' % (dic, d2), '{%s_descr_short}%s' % (dic, d2)]
    art_cards.append((dic, S[base_u].split('dictionary')[1].split()[0]))
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs: os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
t = [l.rstrip('\r') for l in ss.raw.split('\n')]
for b in blocks: t += b
txt = '\r\n'.join(t); mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt, re.S)
open(FILES['mdb'], 'wb').write((mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]).encode('latin-1'))
open(FILES['mount'], 'wb').write((smt.rstrip('\r\n') + CRLF + CRLF + ''.join(new_mounts)).encode('cp1252'))
open(FILES['edu'], 'wb').write((edu_text.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(new_edu)).encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16'); rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
nc = 0
for sp in specs:                                                                   # cards from the median unit's BOTET art
    bd = tok(field(sp['base'], 'dictionary')).split()[0]
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = BO + '\\ui\\' + sub; src = None
        for d in (os.listdir(root) if os.path.isdir(root) else []):
            for cand in (pat % bd, pat % bd.lower()):
                c = os.path.join(root, d, cand)
                if os.path.exists(c): src = c; break
            if src: break
        if not src: print('  NO CARD', bd, sub); continue
        troot = SS + '\\ui\\' + sub
        for d in sorted(set(os.listdir(troot)) | set(OWNER)):
            dd = os.path.join(troot, d); os.makedirs(dd, exist_ok=True); tgt = os.path.join(dd, pat % sp['dic'])
            if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
for dic, bdic in art_cards:
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = SS + '\\ui\\' + sub; src = None
        for d in os.listdir(root):
            for cand in (pat % bdic, pat % bdic.lower()):
                c = os.path.join(root, d, cand)
                if os.path.exists(c): src = c; break
            if src: break
        if not src: print('  NO CARD', bdic, sub); continue
        for d in sorted(set(os.listdir(root)) | set(OWNER)):
            dd = os.path.join(root, d); os.makedirs(dd, exist_ok=True); tgt = os.path.join(dd, pat % dic)
            if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: %d regiments, %d models, %d assets, %d cards' % (len(new_edu), len(blocks), len(copy_jobs), nc))
