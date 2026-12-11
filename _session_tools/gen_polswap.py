"""Poland model comparison units (B8.2): for each Warhammer-derived Poland unit, a NEW unit 'Orig <type>' = exact clone (stats, men, costs, attributes, recruit lines) with ONLY the
models replaced by the original SS6bkp Poland-style units (soldier model, armour-upgrade models, cavalry mount model). Nothing is swapped: both versions stay recruitable so they can be compared in game.
 - models imported from SS6bkp as pl_<name> with the SS6bkp `poland` texture group in every faction slot (merc/slave/poland/lithuania); skeleton fix for SS6bkp-only arquebus skeletons
 - mounts: clone of the current mount type with the model replaced (bkp_ prefix models are reused when gen_euro imported them already)
 - EDB: every recruit_pool line of the current unit is duplicated for the new unit; cards from SS6bkp; texts '<display> (original)'
 - Orig Piechota / Orig Halberdmen / Orig Empire archers are `soldiers` units with armour-upgrade pools (`armour 1`, `armour 2`); the current Piechota gets Handgunners_mid after its 2nd armour upgrade
 - the mounted levy uses the sword animations (skeleton MTW2_HR_Sword instead of MTW2_HR_Lance)
 - in-place (tag '!'): Piechota gets Musketeers -> Musketeers upgrade 1 -> Arquebusiers; Polish Handgunners gets Piechota's old models, then its own old model after the 2nd upgrade; Polish Halberdmen / Polish Empire archers themselves get the approved tiers (original Halberd Militia / Levy Archers models first, their old model after the 2nd armour upgrade); no duplicate unit
usage: python gen_polswap.py [--apply] [--restore]   (backup: snap_polswap)"""
import sys, re, os, shutil, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F); sys.path.insert(0, F2)
from edu import *
from mdb import MDB
SS = BASE + r'\SS6.3\data'; BKP = BASE + r'\SS6bkp\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt', 'tbin': SS + r'\text\export_units.txt.strings.bin', 'mdb': SS + r'\unit_models\battle_models.modeldb',
         'mount': SS + r'\descr_mount.txt', 'edb': SS + r'\export_descr_buildings.txt'}
SNAP = F2 + r'\snap_polswap'; ADDED = SNAP + r'\added_files.txt'
APPLY = '--apply' in sys.argv; CRLF = '\r\n'
NEEDF = ['merc', 'slave', 'poland', 'lithuania']
SKFIX = {'mtw2_fast_arquebus_3': 'MTW2_Fast_Arquebus', 'mtw2_fast_arquebus_2': 'MTW2_Fast_Arquebus'}
# current SS6.3 Poland type -> SS6bkp display name of the original unit (user excluded Husaria, Polish Nobles, Dismounted Polish Knights/Nobles: already SS models)
PAIRS = [('Piechota', 'Arquebusiers', '!'), ('Polish Swordsmen of Empire', 'Light Men at Arms', '!'), ('Polish Halberdmen', 'Halberd Militia', '!'),
         ('Polish Empire archers', 'Levy Archers', '!'), ('Polish Knights', 'Men At Arms', ' CJZ')]
# user: Polonus Knights (Polish Knights), Husaria, Polish Nobles, Dismounted Polish Knights/Nobles and the Sejmguard are already SS models / stay untouched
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
bydisp = collections.defaultdict(list)
for n, b in BK.items(): bydisp[bdn.get(tok(field(b, 'dictionary')).split()[0], '?')].append(n)
mount_text = open(FILES['mount'], 'rb').read().decode('cp1252')
def mount_block(txt, name):
    m = re.search(r'(?ms)^type\s+' + re.escape(name) + r'\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', txt); return m.group(0) if m else None
# ---- plan
plan = []
for cur, disp, *tg in PAIRS:
    cb = S[cur]; cands = bydisp[disp]
    assert cands, disp
    src = next((c for c in cands if 'poland' in csv(field(BK[c], 'ownership'))), cands[0])      # prefer the one Poland owns in SS6bkp
    sb = BK[src]; ml = csv(field(sb, 'armour_ug_models')) or [csv(field(sb, 'soldier'))[0]]
    n_cur = len(csv(field(cb, 'armour_ug_levels'))) if field(cb, 'armour_ug_levels') else 0
    ugs = [ml[min(k, len(ml) - 1)] for k in range(n_cur)] if n_cur else []
    plan.append(dict(cur=cur, inplace=(tg == ['!']), tag=('' if tg == ['!'] else (tg[0] if tg else '')), src=src, disp=disp, sold=csv(field(sb, 'soldier'))[0], ug=ugs, cb=cb, sb=sb, mount_src=tok(field(sb, 'mount') or ''), mount_cur=tok(field(cb, 'mount') or '')))
INPLACE_TIERS = {'Polish Swordsmen of Empire': [('ss', 'Swordsmen_of_Empire_mid'), ('ss', 'Swordsmen_of_Empire_mid'), ('src', 'Light_Swordsmen'), ('src', 'Dismounted_Armats')],
                'Piechota': [('src', 'Musketeers'), ('src', 'Musketeers_ug1'), ('src', 'SOLD'), ('src', 'Latin_Handgunners')],
                'Polish Halberdmen': [('src', 'SOLD'), ('src', 'Halberd_Militia_ug2'), ('ss', 'Halberdmen_mid')],
                'Polish Empire archers': [('src', 'SOLD'), ('src', 'SOLD'), ('ss', 'Empire_archers_mid')]}
TIERS = {'Orig Piechota': [('src', 'Musketeers'), ('src', 'Musketeers_ug1'), ('src', 'SOLD')],
         'Orig Polish Halberdmen': [('src', 'SOLD'), ('src', 'Halberd_Militia_ug2'), ('ss', 'Halberdmen_mid')],
         'Orig Polish Empire archers': [('src', 'SOLD'), ('src', 'SOLD'), ('ss', 'Empire_archers_mid')]}
OVR = {' CJZ': dict(type='Ciezka Jazda Zawodowa', dic='Ciezka_Jazda_Zawodowa', disp='Ci\u0119\u017cka Jazda Zawodowa', men=44, dmg=0.9, morale=0.9,
                   descr='Professional heavy horse of the Commonwealth: more numerous than the Polonus Knights, but hitting a little softer and standing a little less firm.')}
SWORD = 'MTW2_HR_Sword'; SWORD_MODELS = set()                                       # imported models whose lance animations are replaced by the sword ones
names = {}                                                                         # SS6bkp model -> new SS6.3 model name
imports = collections.OrderedDict()
def mdl(m):
    if m.lower() in names: return names[m.lower()]
    nm = 'pl_' + m.lower(); names[m.lower()] = nm; imports[nm] = m; return nm
mounts_to_import = {}
for p in plan:
    p['sold_n'] = mdl(p['sold']); p['ug_n'] = [mdl(m) for m in p['ug']]
    p['ovr'] = OVR.get(p['tag']); p['new_type'] = p['ovr']['type'] if p['ovr'] else 'Orig ' + p['cur'] + p['tag']; p['new_dic'] = p['ovr']['dic'] if p['ovr'] else 'Orig_' + field(p['cb'], 'dictionary').split()[0] + p['tag'].replace(' ', '_')
    T_ = INPLACE_TIERS[p['cur']] if p['inplace'] else TIERS.get(p['new_type'])
    if T_:
        p['tiers_n'] = [(mdl(p['sold'] if m == 'SOLD' else m) if k == 'src' else m) for k, m in T_]
        p['sold_n'] = p['tiers_n'][0]
    if p['cur'] == 'Polish Swordsmen of Empire mounted':
        SWORD_MODELS.update([p['sold_n']] + p['ug_n'])
    if p['mount_cur']:
        mm = re.search(r'(?m)^model\s+(\S+)', mount_block(open(BKP + r'\descr_mount.txt', 'rb').read().decode('cp1252'), p['mount_src']) or '')
        assert mm, ('mount', p['mount_src']); bm = mm.group(1); nm = 'bkp_' + bm.lower()
        if not ss.has(nm): mounts_to_import[nm] = bm
        p['mount_model'] = nm if ss.has(nm) else nm; p['mount_new'] = ('ciezka jazda horse' if p['ovr'] else 'orig ' + p['mount_cur'] + p['tag'].lower())
# ---- model blocks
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
        first = next((e for e in (entries[n] for _, n in g) if len(e) > 0), entries[g[0][1]]); new = []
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
def add_block(nm, srcm, nat):
    if ss.has(nm): return
    b = refactor(normalize(list(bk.block(srcm))), NEEDF, nat); b[0] = '%d %s ' % (len(nm), nm)
    b = [('%d %s ' % (len(SKFIX[m_.group(1).lower()]), SKFIX[m_.group(1).lower()])) if (m_ := re.match(r'^\d+ (MTW2_Fast_Arquebus_[23]) ?$', l)) else l for l in b]
    if nm in SWORD_MODELS:
        b = [('%d %s ' % (len(SWORD), SWORD)) if re.match(r'^\d+ MTW2_HR_Lance ?$', l) else l for l in b]
        b = [re.sub(r'^\d+ MTW2_HR_Lance_Primary\b', '%d MTW2_Sword_Primary' % len('MTW2_Sword_Primary'), l) for l in b]          # the lance itself is the primary weapon rig
    blocks.append(b)
    for l in b:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            pth = mm.group(2)[:int(mm.group(1))]; s_ = BKP + '\\' + pth.replace('/', '\\'); d_ = SS + '\\' + pth.replace('/', '\\')
            if os.path.exists(d_) or ('data/' + pth.lower()) in packs: continue
            if os.path.exists(s_): copy_jobs.append((s_, d_))
            else: print('  WARNING asset missing everywhere:', pth)
for nm, m in imports.items(): add_block(nm, m, 'poland')
for nm, m in mounts_to_import.items(): add_block(nm, m, None)
copy_jobs = list(dict.fromkeys(copy_jobs))
# ---- EDU / mounts / text / EDB
edu_text = open(FILES['edu'], 'rb').read().decode('cp1252'); SU = set(re.findall(r'(?m)^type\s+(.+?)\s*\r?$', edu_text))
def to_soldiers(lines, tiers):
    """turn the `soldier` line into a `soldiers` block with armour pools; drop officer / armour_ug_* lines (soldiers units may not have them)"""
    out = []
    for l in lines:
        k = l.split()[0] if l.strip() else ''
        if k == 'soldier':
            f = [x.strip() for x in tok(l[len(k):]).split(',')]
            out += ['soldiers         ' + ', '.join(f[1:]), '{', '    skeleton  ' + tiers[0], '    default', '    {', '        ' + tiers[0], '    }']
            for i in range(1, len(tiers)): out += ['    armour %d' % i, '    {', '        ' + tiers[i], '    }']
            out.append('}')
        elif k in ('officer', 'armour_ug_levels', 'armour_ug_models'): continue         # the engine REJECTS armour_ug_* on `soldiers` units ("Ownership missing"): tiers are only the `armour N` pools
        else: out.append(l)
    return out
new_edu, new_mounts, new_text = [], [], []
for p in plan:
    if p['inplace']:
        m_ = re.search(r'(?ms)^type\s+' + re.escape(p['cur']) + r'\s*\r?\n.*?(?=^type\s|\Z)', edu_text); assert m_, p['cur']
        pb = m_.group(0); eol_ = '\r\n' if '\r\n' in pb else '\n'
        lines_ = to_soldiers(pb.rstrip().splitlines(), p['tiers_n'])
        edu_text = edu_text[:m_.start()] + eol_.join(x for x in lines_ if x.strip()) + eol_ + eol_ + eol_ + edu_text[m_.end():]
        print('in place:', p['cur'], '->', p['tiers_n']); continue
    if p['new_type'] in SU: raise SystemExit('exists: ' + p['new_type'])
    out = []
    for l in p['cb'].rstrip().splitlines():
        k = l.split()[0] if l.strip() else ''
        if k == 'type': out.append('type             ' + p['new_type'])
        elif k == 'dictionary': out.append('dictionary       ' + p['new_dic'])
        elif k == 'soldier':
            f = [x.strip() for x in tok(l[len(k):]).split(',')]; f[0] = p['sold_n']
            if p['ovr']: f[1] = str(p['ovr']['men'])
            out.append('soldier          ' + ', '.join(f))
        elif p['ovr'] and k in ('stat_pri', 'stat_sec'):
            f = [x.strip() for x in tok(l[len(k):]).split(',')]
            for j in (0, 1): f[j] = str(int(round(int(f[j]) * p['ovr']['dmg'])))
            out.append('%-16s %s' % (k, ', '.join(f)))
        elif p['ovr'] and k == 'stat_mental':
            f = [x.strip() for x in tok(l[len(k):]).split(',')]; f[0] = str(int(round(int(f[0]) * p['ovr']['morale']))); out.append('stat_mental      ' + ', '.join(f))
        elif k == 'armour_ug_models' and p['ug_n']: out.append('armour_ug_models ' + ', '.join(p['ug_n']))
        elif k == 'mount' and p['mount_cur']: out.append('mount            ' + p['mount_new'])
        else: out.append(l.rstrip())
    if 'tiers_n' in p: out = to_soldiers(out, p['tiers_n'])
    new_edu.append(CRLF.join(x for x in out if x.strip()) + CRLF + CRLF + CRLF)
    if p['mount_cur']:
        mb = mount_block(mount_text, p['mount_cur']); assert mb, p['mount_cur']; o = []
        for l in mb.rstrip().split('\n'):
            l = l.rstrip('\r')
            if re.match(r'type\s', l): o.append('type\t\t\t\t' + p['mount_new'] + '\t\t;;;;; model swap of ' + p['mount_cur'])
            elif re.match(r'model\s', l): o.append('model\t\t\t\t' + p['mount_model'])
            else: o.append(l)
        new_mounts.append(CRLF.join(o) + CRLF + CRLF)
    dic = field(p['cb'], 'dictionary').split()[0]
    if p['ovr']: new_text += ['{%s}%s' % (p['new_dic'], p['ovr']['disp']), '{%s_descr}%s' % (p['new_dic'], p['ovr']['descr']), '{%s_descr_short}%s' % (p['new_dic'], p['ovr']['descr'])]
    else: new_text += ['{%s}%s (orig: %s)' % (p['new_dic'], sdn.get(dic, p['cur']), p['disp']), '{%s_descr}%s' % (p['new_dic'], sdn.get(dic + '_descr', '')), '{%s_descr_short}%s' % (p['new_dic'], sdn.get(dic + '_descr_short', ''))]
m_ = re.search(r'(?ms)^type\s+Polish Handgunners\s*\r?\n.*?(?=^type\s|\Z)', edu_text); assert m_
pb = m_.group(0); eol_ = '\r\n' if '\r\n' in pb else '\n'
pl_ = to_soldiers([l for l in pb.rstrip().splitlines()], ['wybraniecka', 'hajducy', 'Handgunners_mid', 'strzelcy_lit'])
edu_text = edu_text[:m_.start()] + eol_.join(x for x in pl_ if x.strip()) + eol_ + eol_ + eol_ + edu_text[m_.end():]
print('Polish Handgunners (Pospolite Ruszenie with Bandolety): wybraniecka -> hajducy -> Handgunners_mid (its own old model, 2nd armour upgrade) -> strzelcy_lit (3rd)')
edb = open(FILES['edb'], 'rb').read().decode('cp1252').split('\r\n'); out = []; cnt = collections.Counter()
LINE = re.compile(r'^(\s*recruit_pool\s+")([^"]+)(".*)$')
byname = collections.defaultdict(list)
for p in plan:
    if not p['inplace']: byname[p['cur']].append(p)
for l in edb:
    out.append(l); m = LINE.match(l)
    if m and m.group(2) in byname:
        for q in byname[m.group(2)]: out.append(m.group(1) + q['new_type'] + m.group(3)); cnt[q['new_type']] += 1
print('models to import: %d + %d mounts | asset files to copy: %d | EDB lines added: %d' % (len(imports), len(mounts_to_import), len(copy_jobs), sum(cnt.values())))
for p in plan:
    print('%-36s <- %-22s soldier %s | ug %s | mount %s | recruit lines %d' % (p['new_type'], p['disp'], p['sold_n'], p['ug_n'], p.get('mount_model', '-'), cnt[p['new_type']]))
if not APPLY: print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p_ in FILES.items():
    if os.path.exists(p_) and not os.path.exists(SNAP + '\\' + k): shutil.copy(p_, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
t = [l.rstrip('\r') for l in ss.raw.split('\n')]
for b in blocks: t += b
txt = '\r\n'.join(t); mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt)
open(FILES['mdb'], 'wb').write((mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]).encode('latin-1'))
open(FILES['edu'], 'wb').write((edu_text.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(new_edu)).encode('cp1252'))
if new_mounts: open(FILES['mount'], 'wb').write((mount_text.rstrip('\r\n') + CRLF + CRLF + ''.join(new_mounts)).encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16'); rawt = rawt.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
open(FILES['edb'], 'wb').write(CRLF.join(out).encode('cp1252'))
for p in plan:                                                                     # cards: the original unit's SS6bkp card
    if p['inplace']: continue
    dic = tok(field(p['sb'], 'dictionary')).split()[0]
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = BKP + '\\ui\\' + sub; src = None
        for d in os.listdir(root):
            c = os.path.join(root, d, pat % dic)
            if os.path.exists(c): src = c; break
        if not src: print('NO CARD', dic, sub); continue
        troot = SS + '\\ui\\' + sub
        for d in sorted(set(os.listdir(troot)) | {'poland'}):
            dd = os.path.join(troot, d); os.makedirs(dd, exist_ok=True); tgt = os.path.join(dd, pat % p['new_dic'])
            if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt)
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: %d units, %d models, %d assets, %d files added' % (len(plan), len(blocks), len(copy_jobs), len(added)))
