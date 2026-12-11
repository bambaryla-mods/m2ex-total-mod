"""Port BOTET gors/ungors/bestigors into SS6.3 as test units owned by lithuania (custom battle).
usage: python gen_beast.py [--apply] [--restore]
Reuses the d916 helpers (edu.py, mdb.py, botet_rng.json). Backups: snap_beast (edu, text, modeldb); added files are listed in snap_beast\added.txt.
Animation files are NOT touched here (see anim_backup.py / anim_merge_gors*.py)."""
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
         'mdb': SS + r'\unit_models\battle_models.modeldb'}
SNAP = F + r'\snap_beast'
ADDED = SNAP + r'\added.txt'
APPLY = '--apply' in sys.argv
CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k):
            shutil.copy(SNAP + '\\' + k, p); print('restored', k)
        elif k == 'tbin' and os.path.exists(p):
            pass
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
        print('removed added files')
    sys.exit(0)

OWNER = ['lithuania']                 # test ownership for custom battle
MODEL_FACS = ['merc', 'slave', 'lithuania']
CARD_DIRS = ['lithuania', 'mercs', 'merc', 'slave']

# stats on the SS6.3 scale, see PROPOSAL_gors_ungors_2026-10-14.md (+ bestigors at the top, rating ~18)
UNITS = [
    dict(botet='ungor herd', type='Ungor Herd', dic='Ungor_Herd', model='beast_ungor', cls='light', voice='Light', banner='main_infantry', n=110,
         pri='3, 2, no, 0, 0, melee, melee_blade, blunt, mace, 25, 1', attr='no', arm='1, 5, 5, flesh', mental='8, normal, untrained', cost='1, 150, 60, 100, 100, 150, 6, 150'),
    dict(botet='ungor spearmen herd', type='Ungor Spearmen', dic='Ungor_Spearmen', model='beast_ungor_spear', cls='spearmen', voice='Light', banner='main_spear', n=110,
         pri='2, 3, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1', attr='light_spear, spear_bonus_4', arm='1, 5, 5, flesh', mental='8, normal, untrained', cost='1, 150, 60, 100, 100, 150, 6, 150'),
    dict(botet='ungor raiders', type='Ungor Raiders', dic='Ungor_Raiders', model='beast_ungor_raider', cls='missile', voice='Light', banner='main_missile', n=100,
         pri='1, 1, peasant_militia_arrow, 100, 30, missile, missile_mechanical, piercing, none, 0, 1', attr='no', arm='1, 3, 0, flesh', mental='7, normal, untrained', cost='1, 180, 70, 100, 100, 180, 4, 180',
         sec='2, 1, no, 0, 0, melee, melee_simple, piercing, spear, 25, 1'),
    dict(botet='gor herd', type='Gor Herd', dic='Gor_Herd', model='beast_gor', cls='light', voice='Light', banner='main_infantry', n=90,
         pri='5, 4, no, 0, 0, melee, melee_blade, slashing, axe, 10, 1', attr='no', arm='2, 5, 3, flesh', mental='10, normal, untrained', cost='1, 220, 80, 100, 100, 220, 4, 220'),
    dict(botet='gor herd shields', type='Gor Shieldbearers', dic='Gor_Shieldbearers', model='beast_gor_sh', cls='light', voice='Light', banner='main_infantry', n=90,
         pri='4, 3, no, 0, 0, melee, melee_blade, slashing, axe, 10, 1', attr='no', arm='3, 5, 5, flesh', mental='10, normal, untrained', cost='1, 240, 85, 100, 100, 240, 4, 240'),
    dict(botet='bestigor herd', type='Bestigor Herd', dic='Bestigor_Herd', model='beast_igor', cls='heavy', voice='Heavy', banner='main_infantry', n=60,
         pri='6, 5, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1', attr='no', arm='4, 5, 3, leather', mental='12, normal, trained', cost='2, 320, 100, 100, 100, 320, 3, 320'),
]

bt, bu = load_units('BOTETv3')
BU = {n: b for n, s, e, b in bu}
st, su = load_units('SS6.3')
S = {n: b for n, s, e, b in su}
def csv(v): return [x.strip() for x in v.split(';')[0].split(',')]

rawb = open(BO + r'\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
rng = json.load(open(OLD + r'\botet_rng.json'))
def bblock(name):
    i, j = rng[name.lower()]
    return rawb[i:j]
ss = MDB('SS6.3')
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()

# skeleton names currently in SS6.3 (case-sensitive lookup in the engine)
skel_names = {}
for r in SkelIdx(SS + r'\animations\skeletons.idx').recs:
    n = r['name'].rstrip(b'\x00').decode('latin-1')
    skel_names[n.lower()] = n

# helpers copied from gen_botet.py
def to_ss_style(block):
    b = [l.rstrip() for l in block]
    out = [b[0] + ' ', b[1] + ' ' + b[2] + ' ']
    rest = b[3:]
    k = 0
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
        if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(block) and '/' in block[k + 1]:
            hdrs.append((k, m.group(2)))
    groups = {}
    for k, n in hdrs:
        c = k - 1
        while c >= 0 and not bare(block[c]): c -= 1
        groups.setdefault(c, []).append((k, n))
    return groups
def refactor(block, need):
    groups = groups_of(block)
    for c in sorted(groups, reverse=True):
        g = groups[c]
        entries = {n: block[k + 1:span_end(block, k)] for k, n in g}
        first = entries[g[0][1]]
        new = []
        for f in need:
            body = entries.get(f) or entries.get('merc') or first
            new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]
        block[c] = '%d ' % len(need)
    return block

def fix_skel_case(blk, missing):
    out = []
    for l in blk:
        if '/' not in l and '.' not in l.replace('_1.2', '').replace('scale1.1', '').replace('1.5', ''):
            toks = lp_tokens(l)
            if toks and ' '.join('%d %s' % (len(t), t) for t in toks) == l.strip():
                fixed = []
                for t in toks:
                    if t.lower() in skel_names:
                        fixed.append(skel_names[t.lower()])
                    else:
                        fixed.append(t)
                        if re.search(r'[a-z]', t) and t.lower() not in ('none', 'horse', 'elephant', 'camel', 'chariot', 'wardog', 'pig', 'cannon', 'engine') and (('_' in t) or t.startswith('fs_')):
                            missing.add(t)
                l = ' '.join('%d %s' % (len(t), t) for t in fixed) + ' '
        out.append(l)
    return out

blocks, copy_jobs, asset_map, missing_skel = [], [], {}, set()
for u in UNITS:
    m = u['model']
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
                if not (os.path.exists(dst) or ('data/' + p.lower()) in packs):
                    print('  WARNING asset missing everywhere:', p)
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

# ---------------- units ----------------
VALID_ATTR = set()
for n, b in S.items():
    v = field(b, 'attributes')
    if v:
        for x in v.split(';')[0].split(','):
            x = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x.strip())
            if x: VALID_ATTR.add(x)
ssdic = set(display_names('SS6.3'))
def parse(b):
    items = []
    for l in b.split('\r\n'):
        l = l.split(';')[0].rstrip()
        if l.strip():
            mm = re.match(r'(\S+)\s*(.*)', l.strip(), re.S); items.append((mm.group(1), mm.group(2).strip()))
    return items
def get(items, k):
    for a, v in items:
        if a == k: return v
def getall(items, k): return [v for a, v in items if a == k]

TEXT_B = open(BO + r'\text\export_units.txt', 'rb').read().decode('utf-16')
TEXTB = {m_.group(1).lower(): m_.group(2).rstrip('\r') for m_ in re.finditer(r'(?m)^\{(\S+)\}(.*)$', TEXT_B)}
new_edu, new_text = [], []
for u in UNITS:
    assert u['type'] not in S and u['dic'] not in ssdic, 'exists: ' + u['type']
    bi = parse(BU[u['botet']])
    sol = csv(get(bi, 'soldier'))
    attrs = ', '.join(x.strip() for x in get(bi, 'attributes').split(',') if x.strip() in VALID_ATTR)
    out = [('type', u['type']), ('dictionary', u['dic']), ('category', 'infantry'), ('class', u['cls']), ('voice_type', u['voice']),
           ('banner faction', u['banner']), ('banner holy', 'crusade'),
           ('soldier', '%s, %d, 0, %s' % (u['model'], u['n'], sol[3] if len(sol) > 3 else '1'))]
    for v in getall(bi, 'mount_effect'): out.append(('mount_effect', v))
    out.append(('attributes', attrs))
    out.append(('formation', get(bi, 'formation')))
    out.append(('stat_health', get(bi, 'stat_health')))
    out.append(('stat_pri', u['pri']))
    out.append(('stat_pri_attr', u['attr']))
    out.append(('stat_sec', u.get('sec', '0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1')))
    out.append(('stat_sec_attr', 'no'))
    out.append(('stat_pri_armour', u['arm']))
    out.append(('stat_sec_armour', '0, 0, flesh'))
    for k in ('stat_heat', 'stat_ground'):
        out.append((k, get(bi, k)))
    out.append(('stat_mental', u['mental']))
    for k in ('stat_charge_dist', 'stat_fire_delay', 'stat_food'):
        out.append((k, get(bi, k)))
    out.append(('stat_cost', u['cost']))
    ugl, ugm = get(bi, 'armour_ug_levels'), get(bi, 'armour_ug_models')
    if ugl and ugm and len(csv(ugl)) == len(csv(ugm)):
        out.append(('armour_ug_levels', ugl)); out.append(('armour_ug_models', ugm))
    out.append(('ownership', ', '.join(OWNER)))
    out.append(('recruit_priority_offset', '0'))
    new_edu.append((u, out))
    bdic = get(bi, 'dictionary') or u['botet'].replace(' ', '_')
    for suf in ('', '_descr', '_descr_short'):
        k = (bdic + suf).lower()
        if k in TEXTB:
            new_text.append('{%s}%s' % (u['dic'] + suf, TEXTB[k]))
        elif suf == '':
            new_text.append('{%s}%s' % (u['dic'], u['type']))
    u['_bdic'] = bdic
print('units:', [u['type'] for u, o in new_edu], '| text lines:', len(new_text))
for u, o in new_edu:
    print('  %-18s n=%-3d pri=%s | armour=%s | mental=%s' % (u['type'], u['n'], u['pri'].split(',')[0:2], u['arm'], u['mental']))
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)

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
rawt = open(FILES['text'], 'rb').read().decode('utf-16')
rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
nc = 0
for u, o in new_edu:
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        src = None
        root = BO + '\\ui\\' + sub
        for nm in (u['_bdic'], u['botet'].replace(' ', '_'), u['dic']):
            for d in (os.listdir(root) if os.path.isdir(root) else []):
                for cand in (pat % nm, pat % nm.lower()):
                    c = os.path.join(root, d, cand)
                    if os.path.exists(c): src = c; break
                if src: break
            if src: break
        if not src: print('  no card for', u['type'], sub); continue
        for d in CARD_DIRS:
            dd = SS + '\\ui\\' + sub + '\\' + d
            if os.path.isdir(dd):
                tgt = os.path.join(dd, pat % u['dic'])
                if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: models %d, assets %d, cards %d, units %d' % (len(blocks), len(copy_jobs), nc, len(new_edu)))
