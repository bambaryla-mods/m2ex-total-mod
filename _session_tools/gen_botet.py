"""Section 5: port BOTET 'Thunderers' (dwarf gunners) and 'Black Orcs' into SS6.3 (units, models, assets, text, cards, recruit lines).
Skeleton/animation data is merged separately by anim_merge.py.
usage: python gen_botet.py [--apply] [--restore]"""
import sys, re, os, json, shutil, hashlib, glob, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
BO = BASE + r'\BOTETv3\data'
SS = BASE + r'\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt', 'tbin': SS + r'\text\export_units.txt.strings.bin',
         'mdb': SS + r'\unit_models\battle_models.modeldb', 'edb': SS + r'\export_descr_buildings.txt'}
SNAP = F + r'\snap_bt'
ADDED = SNAP + r'\added.txt'
APPLY = '--apply' in sys.argv
CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k):
            shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
        print('removed added files')
    sys.exit(0)

# ---------------- plan ----------------
UNITS = [
    dict(botet='thunderers', type='Thunderers', dic='Thunderers', models=['thunderers', 'thunderers_ug1', 'thunderers_ug2', 'thunderers_ug3'],
         facs=['moors', 'norway', 'hungary'], template='Iron Crossbowmen', slot='Blacklock Engineers', cardfacs=['moors', 'norway', 'hungary', 'mercs', 'merc', 'slave']),
    dict(botet='black orcs', type='Black Orcs', dic='Black_Orcs', models=['black_orcs'],
         facs=['england', 'papal_states'], template='Mordor Uruks', slot='Mordor Uruks', cardfacs=['england', 'papal_states', 'mercs', 'merc', 'slave']),
]
MODEL_FACS = {'thunderers': ['merc', 'slave', 'moors', 'norway', 'hungary'], 'black_orcs': ['merc', 'slave', 'england', 'papal_states']}

dc_ = None
bt, bu = load_units('BOTETv3')
BU = {n: b for n, s, e, b in bu}
st, su = load_units('SS6.3')
S = {n: b for n, s, e, b in su}
def csv(v): return [x.strip() for x in v.split(';')[0].split(',')]
def tok(s): return s.split(';')[0].strip()

# ---------------- BOTET modeldb access ----------------
rawb = open(BO + r'\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
rng = json.load(open(F + r'\botet_rng.json'))
def bblock(name):
    i, j = rng[name.lower()]
    return rawb[i:j]
ss = MDB('SS6.3')
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()

def to_ss_style(block):
    """BOTET writes scale and lod count on separate lines and attachment-texture trailing zeros on their own line."""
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

# ---------------- models + assets ----------------
blocks = []
copy_jobs = []
asset_map = {}
rename = {}
for u in UNITS:
    for m in u['models']:
        nm = m if not ss.has(m) else 'bt_' + m
        rename[m] = nm
        blk = to_ss_style(bblock(m))
        key = 'thunderers' if m.startswith('thunderers') else m
        blk = refactor(blk, MODEL_FACS[key])
        # SS6.3's animation DB is case-sensitive and names these weapon skeletons in mixed case
        for lo, ex in (('mtw2_musket_primary', 'MTW2_Musket_Primary'), ('mtw2_mace_primary', 'MTW2_Mace_Primary'), ('mtw2_sword_primary', 'MTW2_Sword_Primary')):
            blk = [re.sub(r'^(\d+) ' + lo + r'( ?\d*) ?$', lambda mo, ex=ex: '%d %s%s ' % (len(ex), ex, mo.group(2)), l) for l in blk]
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
        out[0] = '%d %s ' % (len(nm), nm)
        blocks.append(out)
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = BO + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            suf = os.path.basename(comp)[len(os.path.basename(stem)):]
            copy_jobs.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + suf))
copy_jobs = [(s, d) for s, d in dict.fromkeys(copy_jobs) if not (os.path.exists(d) and md5(s) == md5(d))]
print('models to add:', [b[0].strip() for b in blocks], '| asset files to copy:', len(copy_jobs))

# ---------------- units ----------------
valid = {}
def tokset(k):
    c = set()
    for n, b in S.items():
        v = field(b, k)
        if v:
            for x in v.split(';')[0].split(','):
                x = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x.strip())
                if x: c.add(x)
    return c
VALID_ATTR = tokset('attributes')
def fattr(v):
    keep = [x.strip() for x in v.split(',') if x.strip() in VALID_ATTR]
    return ', '.join(keep)
def parse(b):
    items = []
    for l in b.split('\r\n'):
        l = l.split(';')[0].rstrip()
        if l.strip():
            m = re.match(r'(\S+)\s*(.*)', l.strip(), re.S); items.append((m.group(1), m.group(2).strip()))
    return items
def get(items, k):
    for a, v in items:
        if a == k: return v
def getall(items, k): return [v for a, v in items if a == k]

new_edu, new_text, ntext = [], [], 0
TEXT_B = open(BO + r'\text\export_units.txt', 'rb').read().decode('utf-16')
TEXTB = {m.group(1).lower(): m.group(2).rstrip('\r') for m in re.finditer(r'(?m)^\{(\S+)\}(.*)$', TEXT_B)}
ssdic = set(display_names('SS6.3'))
for u in UNITS:
    if u['type'] in S:
        print('SKIP exists', u['type']); continue
    bi = parse(BU[u['botet']])
    T = parse(S[u['template']])
    sol = csv(get(bi, 'soldier'))
    out = []
    dic = u['dic']
    if dic in ssdic: dic = 'BT_' + dic
    out += [('type', u['type']), ('dictionary', dic), ('category', 'infantry'), ('class', get(bi, 'class')), ('voice_type', get(bi, 'voice_type') or 'Heavy')]
    for v in getall(bi, 'banner'): out.append(('banner', v))
    out.append(('soldier', ', '.join([rename[sol[0]]] + sol[1:])))
    if u['botet'] == 'black orcs':
        for v in getall(T, 'officer'): out.append(('officer', v))
    for v in getall(T, 'mount_effect'): out.append(('mount_effect', v))
    out.append(('attributes', fattr(get(bi, 'attributes'))))
    out.append(('formation', get(bi, 'formation')))
    out.append(('stat_health', get(T, 'stat_health')))
    bpri, tpri = csv(get(bi, 'stat_pri')), csv(get(T, 'stat_pri'))
    if bpri[5] == 'missile':
        # SS6.3 gun definition (musket_bullet / musket_shot_set), BOTET range and ammo, template's attack numbers
        newpri = [tpri[0], '0', 'musket_bullet', bpri[3], bpri[4], 'missile', 'missile_gunpowder', 'piercing', 'none', 'musket_shot_set', '0', '1']
    else:
        newpri = list(bpri); newpri[0], newpri[1] = tpri[0], tpri[1]
    out.append(('stat_pri', ', '.join(newpri)))
    out.append(('stat_pri_attr', get(bi, 'stat_pri_attr') or 'no'))
    out.append(('stat_sec', get(T, 'stat_sec')))
    out.append(('stat_sec_attr', get(T, 'stat_sec_attr') or 'no'))
    out.append(('stat_pri_armour', get(T, 'stat_pri_armour')))
    out.append(('stat_sec_armour', get(T, 'stat_sec_armour') or '0, 0, flesh'))
    for k in ('stat_heat', 'stat_ground', 'stat_mental', 'stat_charge_dist', 'stat_fire_delay', 'stat_food', 'stat_cost'):
        out.append((k, get(T, k)))
    ugl, ugm = get(bi, 'armour_ug_levels'), get(bi, 'armour_ug_models')
    if ugl and ugm and len(csv(ugl)) == len(csv(ugm)):
        out.append(('armour_ug_levels', ugl)); out.append(('armour_ug_models', ', '.join(rename[x] for x in csv(ugm))))
    out.append(('ownership', ', '.join(u['facs'])))
    out.append(('recruit_priority_offset', get(bi, 'recruit_priority_offset') or '0'))
    new_edu.append((u, out))
    for suf in ('', '_descr', '_descr_short'):
        k = u['dic'].lower() + suf if (u['dic'].lower() + suf) in TEXTB else (u['botet'].replace(' ', '_') + suf).lower()
        if k in TEXTB:
            new_text.append('{%s}%s' % (dic + suf, TEXTB[k])); ntext += 1
    u['_dic'] = dic
print('units:', [u['type'] for u, o in new_edu], '| text keys:', ntext)
for u, o in new_edu:
    print('  ', u['type'], '| soldier', get(o, 'soldier') if isinstance(get(o, 'soldier'), str) else '', '| attr', [v for k, v in o if k == 'attributes'][0])
    print('     stat_pri', [v for k, v in o if k == 'stat_pri'][0])

# ---------------- EDB recruit lines ----------------
EDB = open(FILES['edb'], 'rb').read().decode('cp1252')
lines = EDB.split('\r\n')
LINE = re.compile(r'^(?P<ind>[ \t]*)recruit_pool\s+"(?P<u>[^"]+)"(?P<nums>[^{\r\n]*?)\s+requires\s+factions\s*\{(?P<f>[^}\r\n]*)\}(?P<rest>[^\r\n]*)$')
inserts = collections.defaultdict(list)
for u, o in new_edu:
    n = 0
    for i, l in enumerate(lines):
        m = LINE.match(l)
        if m and m.group('u') == u['slot']:
            tf = [x.strip() for x in m.group('f').split(',') if x.strip()]
            fs = [f for f in u['facs'] if f in tf] or []
            if u['botet'] == 'thunderers' and 'moors' in tf: fs = u['facs']
            if not fs: continue
            inserts[i].append('%srecruit_pool "%s"%s  requires factions { %s}%s' % (m.group('ind'), u['type'], m.group('nums'), ', '.join(fs) + ', ', m.group('rest')))
            n += 1
    print('recruit lines cloned for', u['type'], ':', n)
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
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt)
txt = mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))
def emit(out): return CRLF.join('%-16s %s' % (k, v) for k, v in out if v is not None) + CRLF + CRLF + CRLF
edu = open(FILES['edu'], 'rb').read().decode('cp1252').rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(emit(o) for u, o in new_edu)
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16')
rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
out_lines = []
for i, l in enumerate(lines):
    out_lines.append(l)
    for x in inserts.get(i, []): out_lines.append(x)
open(FILES['edb'], 'wb').write('\r\n'.join(out_lines).encode('cp1252'))
nc = 0
for u, o in new_edu:
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        src = None
        root = BO + r'\ui\\'.rstrip('\\') + '\\' + sub
        for nm in (u['botet'].replace(' ', '_'), u['dic']):
            for d in (os.listdir(root) if os.path.isdir(root) else []):
                c = os.path.join(root, d, pat % nm)
                if os.path.exists(c): src = c; break
            if src: break
        if not src: print('  no card for', u['type'], sub); continue
        for d in u['cardfacs']:
            dd = SS + r'\ui\\'.rstrip('\\') + '\\' + sub + '\\' + d
            if os.path.isdir(dd):
                tgt = os.path.join(dd, pat % u['_dic'])
                if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: models %d, assets %d, cards %d, units %d' % (len(blocks), len(copy_jobs), nc, len(new_edu)))
