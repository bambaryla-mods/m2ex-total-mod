"""Forest Hordes roster part 2 (B8.3): port BOTET Chieftain's Bodyguard (bestigor bg), Minotaurs, Centigors, Centigor Raiders into SS6.3 (units, models, mount, assets, text, cards).
Stats are the BOTET numbers converted to the SS6.3 goatmen scale (BOTET Bestigor Herd 12/8/760/40 men -> SS6.3 Bestigor Herd 6/4/320/60 men): attack/charge x0.55, armour x0.5, morale x0.7,
cost/upkeep x0.42, men x1.4 (cavalry x1.15). Owners: kievan_rus (Forest Hordes slot) and slave. Models get merc/slave/kievan_rus texture groups.
Minotaur skeleton warhammer_orc_botet1.8_double_axe is merged by anim_merge_mino.py first.
usage: python gen_beast2.py [--apply] [--restore]   (backup: snap_beast2; added files in snap_beast2\\added.txt)"""
import sys, re, os, json, shutil, hashlib, glob
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, OLD)
from edu import *
from mdb import MDB, lp_tokens
from animdb import SkelIdx
BO = BASE + r'\BOTETv3\data'
SS = BASE + r'\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt', 'tbin': SS + r'\text\export_units.txt.strings.bin',
         'mdb': SS + r'\unit_models\battle_models.modeldb', 'mount': SS + r'\descr_mount.txt'}
SNAP = F + r'\snap_beast2'
ADDED = SNAP + r'\added.txt'
APPLY = '--apply' in sys.argv
CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
        print('removed added files')
    sys.exit(0)
OWNER = ['kievan_rus', 'slave']
MODEL_FACS = ['merc', 'slave', 'kievan_rus']
CARD_DIRS = ['kievan_rus', 'slave', 'mercs', 'merc']
UNITS = [
    dict(botet='bestigor herd bg', type='Chieftain Bodyguard', dic='Chieftain_Bodyguard', cat='infantry', cls='heavy', voice='Heavy', banner='main_infantry', men=1.4),
    dict(botet='minotaurs', type='Minotaurs', dic='Minotaurs', cat='infantry', cls='heavy', voice='Heavy', banner='main_infantry', men=1.5),
    dict(botet='centigors', type='Centigors', dic='Centigors', cat='cavalry', cls='light', voice='Light', banner='main_cavalry', men=1.15),
    dict(botet='centigor raiders', type='Centigor Raiders', dic='Centigor_Raiders', cat='cavalry', cls='skirmish', voice='Light', banner='main_missile', men=1.15),
]
bt, bu = load_units('BOTETv3'); BU = {n.split(';')[0].strip(): b for n, s, e, b in bu}
st, su = load_units('SS6.3'); S = {n.split(';')[0].strip(): b for n, s, e, b in su}
def csv(v): return [x.strip() for x in v.split(';')[0].split(',')]
rawb = open(BO + r'\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
rng = json.load(open(OLD + r'\botet_rng.json'))
def bblock(name):
    i, j = rng[name.lower()]; return rawb[i:j]
ss = MDB('SS6.3')
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
skel_names = {}
for r in SkelIdx(SS + r'\animations\skeletons.idx').recs:
    n = r['name'].rstrip(b'\x00').decode('latin-1'); skel_names[n.lower()] = n

def to_ss_style(block):
    b = [l.rstrip() for l in block]
    out = [b[0] + ' ', b[1] + ' ' + b[2] + ' ']
    rest = b[3:]; k = 0
    while k < len(rest):
        l = rest[k]
        if re.search(r'\.texture$', l) and k + 1 < len(rest) and re.match(r'^0$', rest[k + 1].strip()):
            out.append(l + ' 0 '); k += 2; continue
        out.append(l + ' '); k += 1
    return out
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')
def bare(l): return re.match(r'^\d+\s*$', l) is not None
def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]): j += 1
    return j
def groups_of(block):
    hdrs = []
    for k, l in enumerate(block):
        m = HDR_RE.match(l)
        if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(block) and '/' in block[k + 1]: hdrs.append((k, m.group(2)))
    groups = {}
    for k, n in hdrs:
        c = k - 1
        while c >= 0 and not bare(block[c]): c -= 1
        groups.setdefault(c, []).append((k, n))
    return groups
def refactor(block, need):
    groups = groups_of(block)
    for c in sorted(groups, reverse=True):
        g = groups[c]; entries = {n: block[k + 1:span_end(block, k)] for k, n in g}
        first = next((e for e in (entries[n] for _, n in g) if len(e) > 0), entries[g[0][1]]); new = []
        for f in need:
            body = entries.get(f) or entries.get('slave') or entries.get('merc') or first; new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]; block[c] = '%d ' % len(need)
    return block
def fix_skel_case(blk, missing):
    out = []
    for l in blk:
        if '/' not in l and '.' not in l.replace('_1.2', '').replace('scale1.1', '').replace('1.5', '').replace('1.8', ''):
            toks = lp_tokens(l)
            if toks and ' '.join('%d %s' % (len(t), t) for t in toks) == l.strip():
                fixed = []
                for t in toks:
                    if t.lower() in skel_names: fixed.append(skel_names[t.lower()])
                    else:
                        fixed.append(t)
                        if re.search(r'[a-z]', t) and t.lower() not in ('none', 'horse', 'elephant', 'camel', 'chariot', 'wardog', 'pig', 'cannon', 'engine') and (('_' in t) or t.startswith('fs_')): missing.add(t)
                l = ' '.join('%d %s' % (len(t), t) for t in fixed) + ' '
        out.append(l)
    return out

def parse(b):
    items = []
    for l in re.split(r'\r?\n', b):
        l = l.split(';')[0].rstrip()
        if l.strip():
            mm = re.match(r'(\S+)\s*(.*)', l.strip(), re.S); items.append((mm.group(1), mm.group(2).strip()))
    return items
def get(items, k):
    for a, v in items:
        if a == k: return v
def getall(items, k): return [v for a, v in items if a == k]

# ---- which models
need_models = []
for u in UNITS:
    bi = parse(BU[u['botet']]); u['bi'] = bi
    sol = csv(get(bi, 'soldier')); u['sol'] = sol
    ug = csv(get(bi, 'armour_ug_models') or '')
    for m in [sol[0]] + ug:
        if m and m.lower() not in [x.lower() for x in need_models]: need_models.append(m)
    mt = get(bi, 'mount')
    u['mount'] = mt if mt and mt.lower() != 'none' else None
mount_blocks = {}
bmt = open(BO + r'\descr_mount.txt', 'rb').read().decode('cp1252')
smt = open(FILES['mount'], 'rb').read().decode('cp1252')
for u in UNITS:
    if u['mount'] and u['mount'] not in mount_blocks:
        m = re.search(r'(?ms)^type\s+' + re.escape(u['mount']) + r'\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', bmt); assert m, u['mount']
        mount_blocks[u['mount']] = m.group(0)
        mm = re.search(r'(?m)^model\s+(\S+)', m.group(0)).group(1)
        if mm.lower() not in [x.lower() for x in need_models]: need_models.append(mm)
        assert not re.search(r'(?m)^type\s+' + re.escape(u['mount']) + r'\s*$', smt), 'mount exists in SS6.3: ' + u['mount']

blocks, copy_jobs, asset_map, missing_skel = [], [], {}, set()
for m in need_models:
    assert not ss.has(m), 'model name exists in SS6.3: ' + m
    blk = refactor(to_ss_style(bblock(m)), MODEL_FACS)
    blk = fix_skel_case(blk, missing_skel)
    for l in blk:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]
            if p in asset_map: continue
            src = BO + '\\' + p.replace('/', '\\'); dst = SS + '\\' + p.replace('/', '\\')
            if not os.path.exists(src):
                asset_map[p] = p
                if not (os.path.exists(dst) or ('data/' + p.lower()) in packs): print('  WARNING asset missing everywhere:', p)
                continue
            if os.path.exists(dst):
                if md5(src) == md5(dst): asset_map[p] = p; continue
                d, f = os.path.split(p); asset_map[p] = d + '/bt_' + f
                copy_jobs.append((src, SS + '\\' + asset_map[p].replace('/', '\\')))
            else:
                asset_map[p] = p; copy_jobs.append((src, dst))
    out = []
    for l in blk:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))(.*)$', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]; np_ = asset_map.get(p, p)
            l = '%d %s%s' % (len(np_), np_, mm.group(2)[int(mm.group(1)):] + mm.group(3))
        out.append(l)
    blocks.append(out)
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = BO + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            suf = os.path.basename(comp)[len(os.path.basename(stem)):]
            copy_jobs.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + suf))
copy_jobs = [(s, d) for s, d in dict.fromkeys(copy_jobs) if not (os.path.exists(d) and md5(s) == md5(d))]
print('models:', [b[0].strip() for b in blocks], '| asset files to copy:', len(copy_jobs))
print('skeleton-like names NOT in SS6.3 animDB yet:', sorted(missing_skel))

# ---- stats conversion
def r5(x): return max(5, int(round(x / 5.0)) * 5)
def sc_att(line, f):
    t = [x.strip() for x in line.split(',')]
    for k in (0, 1): t[k] = str(max(1 if int(t[k]) > 0 else 0, int(round(int(t[k]) * f))))
    return ', '.join(t)
def conv_arm(line):
    t = [x.strip() for x in line.split(',')]
    for k in (0, 1, 2): t[k] = str(int(round(int(t[k]) * 0.5)))
    return ', '.join(t)
def conv_mental(line):
    t = [x.strip() for x in line.split(',')]; t[0] = str(max(5, int(round(int(t[0]) * 0.7)))); return ', '.join(t)
def conv_cost(line):
    t = [x.strip() for x in line.split(',')]
    t[1] = str(r5(int(t[1]) * 0.42)); t[2] = str(r5(int(t[2]) * 0.42)); t[5] = t[1]; t[7] = t[1]
    return ', '.join(t)
VALID_ATTR = set()
for n, b in S.items():
    v = field(b, 'attributes')
    if v:
        for x in v.split(';')[0].split(','):
            x = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x.strip())
            if x: VALID_ATTR.add(x)
ssdic = set(display_names('SS6.3'))
TEXT_B = open(BO + r'\text\export_units.txt', 'rb').read().decode('utf-16')
TEXTB = {m_.group(1).lower(): m_.group(2).rstrip('\r') for m_ in re.finditer(r'(?m)^\{(\S+)\}(.*)$', TEXT_B)}
new_edu, new_text, new_mounts = [], [], []
for u in UNITS:
    assert u['type'] not in S and u['dic'] not in ssdic, 'exists: ' + u['type']
    bi, sol = u['bi'], u['sol']
    n = max(4, int(round(int(sol[1]) * u['men'])))
    attrs = ', '.join(x.strip() for x in get(bi, 'attributes').split(',') if x.strip() in VALID_ATTR)
    mname = ('beast ' + u['mount'].replace('_', ' ')) if u['mount'] else None
    out = [('type', u['type']), ('dictionary', u['dic']), ('category', u['cat']), ('class', u['cls']), ('voice_type', u['voice']),
           ('banner faction', u['banner']), ('banner holy', 'crusade'),
           ('soldier', '%s, %d, 0, %s' % (sol[0], n, ', '.join(sol[3:]) if len(sol) > 3 else '1'))]
    for v in getall(bi, 'officer'): pass
    if mname: out.append(('mount', mname))
    for v in getall(bi, 'mount_effect'): out.append(('mount_effect', v))
    out.append(('attributes', attrs))
    if get(bi, 'move_speed_mod'): out.append(('move_speed_mod', get(bi, 'move_speed_mod')))
    out.append(('formation', get(bi, 'formation')))
    out.append(('stat_health', get(bi, 'stat_health')))
    out.append(('stat_pri', sc_att(get(bi, 'stat_pri'), 0.55)))
    out.append(('stat_pri_attr', get(bi, 'stat_pri_attr') or 'no'))
    out.append(('stat_sec', sc_att(get(bi, 'stat_sec'), 0.55) if get(bi, 'stat_sec') else '0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1'))
    out.append(('stat_sec_attr', get(bi, 'stat_sec_attr') or 'no'))
    out.append(('stat_pri_armour', conv_arm(get(bi, 'stat_pri_armour'))))
    out.append(('stat_sec_armour', get(bi, 'stat_sec_armour') or '0, 0, flesh'))
    for k in ('stat_heat', 'stat_ground'): out.append((k, get(bi, k)))
    out.append(('stat_mental', conv_mental(get(bi, 'stat_mental'))))
    for k in ('stat_charge_dist', 'stat_fire_delay', 'stat_food'): out.append((k, get(bi, k)))
    out.append(('stat_cost', conv_cost(get(bi, 'stat_cost'))))
    ugl, ugm = get(bi, 'armour_ug_levels'), get(bi, 'armour_ug_models')
    if ugl and ugm and len(csv(ugl)) == len(csv(ugm)): out.append(('armour_ug_levels', ugl)); out.append(('armour_ug_models', ugm))
    out.append(('ownership', ', '.join(OWNER)))
    out.append(('recruit_priority_offset', '0'))
    new_edu.append((u, out))
    bdic = get(bi, 'dictionary') or u['botet'].replace(' ', '_')
    for suf in ('', '_descr', '_descr_short'):
        k = (bdic.split()[0] + suf).lower()
        if k in TEXTB: new_text.append('{%s}%s' % (u['dic'] + suf, TEXTB[k] if suf else u['type'].replace('Chieftain Bodyguard', "Chieftain's Bodyguard")))
        elif suf == '': new_text.append('{%s}%s' % (u['dic'], u['type']))
    u['_bdic'] = bdic.split()[0]
    if mname and mname not in [x[0] for x in new_mounts]:
        mb = mount_blocks[u['mount']]; o = []
        for l in mb.rstrip().split('\n'):
            l = l.rstrip('\r')
            o.append(('type\t\t\t\t' + mname) if re.match(r'type\s', l) else l)
        new_mounts.append((mname, CRLF.join(o) + CRLF + CRLF))
print('units:')
for u, o in new_edu:
    d = dict(o); print('  %-20s n=%-3s pri=%s arm=%s mental=%s cost=%s' % (u['type'], d['soldier'].split(',')[1].strip(), d['stat_pri'].split(',')[0:2], d['stat_pri_armour'], d['stat_mental'].split(',')[0], d['stat_cost'].split(',')[1]))
print('mounts:', [m for m, _ in new_mounts])
if not APPLY: print('[DRY RUN]'); sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
t = list(ss.t)
for b in blocks: t += b
txt = '\r\n'.join(t)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt, re.S)
txt = mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))
def emit(out): return CRLF.join('%-16s %s' % (k, v) for k, v in out if v is not None) + CRLF + CRLF + CRLF
edu = open(FILES['edu'], 'rb').read().decode('cp1252').rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(emit(o) for u, o in new_edu)
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
if new_mounts: open(FILES['mount'], 'wb').write((smt.rstrip('\r\n') + CRLF + CRLF + ''.join(b for _, b in new_mounts)).encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16'); rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
nc = 0
for u, o in new_edu:
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        src = None; root = BO + '\\ui\\' + sub
        for nm in (u['_bdic'], u['botet'].replace(' ', '_'), u['dic']):
            for d in (os.listdir(root) if os.path.isdir(root) else []):
                for cand in (pat % nm, pat % nm.lower()):
                    c = os.path.join(root, d, cand)
                    if os.path.exists(c): src = c; break
                if src: break
            if src: break
        if not src: print('  no card for', u['type'], sub); continue
        for d in CARD_DIRS:
            dd = SS + '\\ui\\' + sub + '\\' + d; os.makedirs(dd, exist_ok=True)
            tgt = os.path.join(dd, pat % u['dic'])
            if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: models %d, assets %d, cards %d, units %d, mounts %d' % (len(blocks), len(copy_jobs), nc, len(new_edu), len(new_mounts)))
