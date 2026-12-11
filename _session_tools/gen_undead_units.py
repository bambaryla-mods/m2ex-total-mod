"""Undead roster (slot `cumans`): 30 units + 4 engines from BOTET Vampire Counts / Tomb Kings / Vampire Coast, no monsters, no flyers (see PROPOSAL_undead_2026-10-21.md). Template: gen_hell.py.
usage: python gen_undead_units.py [--apply] [--restore]   (backup: snap_undeadu)"""
import sys, re, os, json, shutil, hashlib, glob
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, OLD); sys.path.insert(0, F2)
from edu import *
from mdb import MDB, lp_tokens
from animdb import SkelIdx
BO = BASE + r'\BOTETv3\data'; SS = BASE + r'\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt', 'tbin': SS + r'\text\export_units.txt.strings.bin', 'mdb': SS + r'\unit_models\battle_models.modeldb', 'mount': SS + r'\descr_mount.txt'}
SNAP = F2 + r'\snap_undeadu'; ADDED = SNAP + r'\added.txt'; APPLY = '--apply' in sys.argv; CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    sys.exit(0)
SLOT = 'cumans'; OWNER = [SLOT]; MODEL_FACS = ['merc', 'slave', SLOT]; SRC_LIST = ['hungary', 'timurids', 'sicily', 'portugal']
PFX = 'ud_'
K_ATK, K_ARM, K_MEN_, K_COST, K_MEN = 1.0, 1.5, 1.2, 0.9, 1.15
UNITS = [('vampire skeleton warriors', 'Undead Skeleton Warriors'), ('vampire skeleton spears', 'Undead Skeleton Spearmen'), ('tomb skeleton warriors', 'Tomb Skeleton Warriors'), ('tomb skeleton spears', 'Tomb Skeleton Spearmen'), ('tomb skeleton archers', 'Tomb Skeleton Archers'), ('zombies', 'Undead Zombies'), ('crypt ghouls', 'Undead Crypt Ghouls'), ('grave guard greatswords', 'Undead Grave Guard Greatswords'), ('grave guard halberdiers', 'Undead Grave Guard Halberdiers'), ('tomb guard', 'Tomb Guard'), ('tomb guard halberdiers', 'Tomb Guard Halberdiers'), ('cairn wraiths', 'Undead Cairn Wraiths'), ('mummies', 'Tomb Mummies'), ('ushabti', 'Tomb Ushabti'), ('scorpion legion', 'Tomb Scorpion Legion'), ('ushabti great bows', 'Tomb Ushabti Great Bows'), ('necrarchs', 'Undead Necrarchs'), ('liche priests', 'Tomb Liche Priests'), ('banshees', 'Undead Banshees'), ('zombie gunnery mob', 'Wreck Zombie Gunners'), ('zombie pistoleer mob', 'Wreck Zombie Pistoleers'), ('zombie firewater mob', 'Wreck Zombie Firewater Mob'), ('deck gunners', 'Wreck Deck Gunners'), ('men o bones', 'Wreck Men o Bones'), ('skeleton horsemen', 'Tomb Skeleton Horsemen'), ('skeleton horse archers', 'Tomb Skeleton Horse Archers'), ('black knights', 'Undead Black Knights'), ('black knights barding', 'Undead Barded Black Knights'), ('blood knights', 'Undead Blood Knights'), ('wight king bg', 'Undead Wight Guard'), ('royal tomb guard', 'Tomb Royal Guard'), ('screaming skull catapult', 'Tomb Skull Catapult'), ('casket of souls', 'Tomb Casket of Souls'), ('carronade', 'Wreck Carronade'), ('queen bess', 'Wreck Queen Bess')]
PJMAP = {'arrow_vanilla_med': 'quality_arrow', 'screaming_skull_projectile': 'catapult', 'light_of_death': 'catapult', 'carronade_projectile': 'basilisk_shot', 'queen_bess_projectile': 'grand_bombard_shot', 'gaze_of_nagash': 'greek_fire', 'sekhubis_incantation': 'greek_fire', 'ghostly_howl': 'greek_fire', 'firewater_bomb': 'greek_fire', 'ushabti_bolt': 'ballista', 'javelin_tk': 'quality_javelin', 'bullet_musket_low_waterlogged': 'musket_bullet', 'bullet_pistol_low_waterlogged': 'quality_pistol_bullet', 'bullet_sniper_low_waterlogged': 'musket_bullet', 'arrow_vanilla_cav': 'quality_cav_arrow', 'arrow_vanilla': 'quality_arrow', 'blue_fire_tzeentch': 'greek_fire', 'javelin_marauder': 'quality_javelin', 'horror_fire': 'greek_fire', 'throwing_axe_ch': 'quality_thrown_axe', 'javelin_chaos': 'quality_javelin', 'heavy_crossbow_dwarf': 'elite_crossbow_bolt', 'bullet_thunderer': 'musket_bullet', 'throwing_axe_dw': 'quality_thrown_axe', 'blasting_charges': 'quality_thrown_axe', 'cinderblast_bomb': 'quality_thrown_axe',
         'irondrakes_fire': 'greek_fire', 'trollhammer_rocket': 'mounted_arquebus_bullet', 'bullet_pistol_high': 'quality_pistol_bullet', 'dwarf_ballista_bolt': 'ballista', 'grudgethrower_projectile': 'catapult',
         'dwarf_cannon_projectile': 'basilisk_shot', 'flame_cannon_fire': 'greek_fire', 'organ_gun_projectile': 'ribault_shot'}
ENGMAP = {'tomb_catapult': 'gondor_catapult', 'casket': 'gondor_catapult', 'vampire_carronade': 'basilisk', 'queenbess': 'great_bombard', 'dwarf_bolt_thrower': 'gondor_ballista', 'grudgethrower': 'gondor_catapult', 'dwarf_fire_gun': 'basilisk', 'organ_gun': 'monster_ribault', 'great_bombard': 'great_bombard'}
SKELMAP = {'special_dwarf_2h_axe_fast': 'MTW2_Dwarf_Fast_2H_Axe', 'special_dwarf_double_axe': 'Warhammer_Double_Axe', 'warhammer_dwarf_2h_axe_fast': 'MTW2_Dwarf_Fast_2H_Axe', 'warhammer_dwarf_ballista': 'MTW2_Dwarf_Ballista', 'warhammer_dwarf_bomb': 'MTW2_Dwarf_Fast_Javelin', 'warhammer_dwarf_catapult': 'MTW2_Dwarf_Catapult', 'warhammer_dwarf_crew_culverin': 'MTW2_Crew_Culverin', 'warhammer_dwarf_crossbow_fast': 'MTW2_Dwarf_Fast_Crossbow', 'warhammer_dwarf_pavise_crossbow': 'MTW2_Dwarf_Pavise_Crossbow', 'warhammer_dwarf_pistol': 'warhammer_dwarf_musket_fast'}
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
def refactor(block, need):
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
            body = next((entries[x] for x in SRC_LIST if entries.get(x)), None) if f == SLOT and any(entries.get(x) for x in SRC_LIST) else (entries.get(f) or entries.get('slave') or entries.get('merc') or first); new += ['%d %s ' % (len(f), f)] + body     # BOTET's Dwarfs = slot poland: its textures go to svarta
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
def parse(b):
    items = []
    for l in re.split(r'\r?\n', b):
        l = l.split(';')[0].rstrip()
        if l.strip(): mm = re.match(r'(\S+)\s*(.*)', l.strip(), re.S); items.append((mm.group(1), mm.group(2).strip()))
    return items
def get(items, k):
    for a, v in items:
        if a == k: return v
def getall(items, k): return [v for a, v in items if a == k]
need_models = []
bmt = open(BO + r'\descr_mount.txt', 'rb').read().decode('cp1252'); smt = open(FILES['mount'], 'rb').read().decode('cp1252')
def want(m):
    if m and m.lower() not in [x.lower() for x in need_models]: need_models.append(m)
for bn, tn in UNITS:
    bi = parse(BU[bn]); u = dict(bn=bn, tn=tn, bi=bi); sol = csv(get(bi, 'soldier')); u['sol'] = sol
    for m in [sol[0]] + csv(get(bi, 'armour_ug_models') or '') + getall(bi, 'officer'): want(m)
    mn = tok(get(bi, 'mount') or ''); u['mount'] = mn
    if mn:
        mb = re.search(r'(?ms)^type\s+' + re.escape(mn) + r'\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', bmt); assert mb, mn
        mdl = re.search(r'(?m)^model\s+(\S+)', mb.group(0)).group(1); want(mdl); u['mdl'] = mdl; u['mblock'] = mb.group(0)
    UNITS[UNITS.index((bn, tn))] = u
blocks, copy_jobs, asset_map = [], [], {}
for m in need_models:
    nm = m if not ss.has(m) else PFX + m
    blk = refactor(to_ss_style(bblock(m)), MODEL_FACS); blk = [blk[0]] + fix_skel(blk[1:]); blk[0] = '%d %s ' % (len(nm), nm)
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
    blocks.append((nm, out))
NAME = {m.lower(): (PFX + m if ss.has(m) else m) for m in need_models}
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = BO + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            suf = os.path.basename(comp)[len(os.path.basename(stem)):]; copy_jobs.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + suf))
copy_jobs = [(s_, d_) for s_, d_ in dict.fromkeys(copy_jobs) if not (os.path.exists(d_) and md5(s_) == md5(d_))]
print('models %d | asset files %d | skeleton names missing in SS6.3: %s' % (len(blocks), len(copy_jobs), sorted(missing_skel)))
# ---- stats
def r5(x): return max(5, int(round(x / 5.0)) * 5)
MAXR = {}
for _n, _b in S.items():                                      # observed range per projectile in SS6.3: a unit's range must not exceed the projectile's own maximum
    for _k in ('stat_pri', 'stat_sec', 'stat_ter'):
        _t = [x.strip() for x in field(_b, _k).split(';')[0].split(',')] if field(_b, _k) else []
        if len(_t) > 3 and _t[2] != 'no' and _t[3].isdigit(): MAXR[_t[2]] = max(MAXR.get(_t[2], 0), int(_t[3]))
def sc_att(line):
    t = [x.strip() for x in line.split(',')]
    for k in (0, 1): t[k] = str(max(1 if int(t[k]) > 0 else 0, int(round(int(t[k]) * K_ATK))))
    t[2] = PJMAP.get(t[2], t[2])
    if t[2] in MAXR and t[3].isdigit(): t[3] = str(min(int(t[3]), MAXR[t[2]]))
    return ', '.join(t)
def conv_arm(line):
    t = [x.strip() for x in line.split(',')]
    for k in (0, 2): t[k] = str(int(round(int(t[k]) * K_ARM)))
    return ', '.join(t)
def conv_mental(line): t = [x.strip() for x in line.split(',')]; t[0] = str(min(40, max(5, int(round(int(t[0]) * K_MEN_))))); return ', '.join(t)
def conv_cost(line):
    t = [x.strip() for x in line.split(',')]; t[1] = str(r5(int(t[1]) * K_COST)); t[2] = str(r5(int(t[2]) * K_COST)); t[5] = t[1]; t[7] = t[1]; return ', '.join(t)
VALID_ATTR = set()
for n, b in S.items():
    v = field(b, 'attributes')
    for x in (v.split(';')[0].split(',') if v else []):
        x = re.sub(r'\s+[-+]?\d+(\.\d+)?$', '', x.strip())
        if x: VALID_ATTR.add(x)
TEXT_B = open(BO + r'\text\export_units.txt', 'rb').read().decode('utf-16'); TEXTB = {m_.group(1).lower(): m_.group(2).rstrip('\r') for m_ in re.finditer(r'(?m)^\{(\S+)\}(.*)$', TEXT_B)}
sproj = set(re.findall(r'(?m)^projectile\s+(\S+)', open(SS + r'\descr_projectile.txt', 'rb').read().decode('latin-1')))
seng = set(re.findall(r'(?m)^type\s+(\S+)', open(SS + r'\descr_engines.txt', 'rb').read().decode('latin-1')))
new_edu, new_text, cards = [], [], []
for u in UNITS:
    tn = u['tn']; assert tn not in S, 'exists: ' + tn
    dic = tn.replace(' ', '_'); assert dic not in ssdic, dic
    bi, sol = u['bi'], u['sol']; cat = get(bi, 'category'); siege = cat == 'siege'
    n = max(4, int(round(int(sol[1]) * (1.0 if siege else K_MEN))))
    attrs = ', '.join(x.strip() for x in get(bi, 'attributes').split(',') if x.strip() in VALID_ATTR)
    out = [('type', tn), ('dictionary', dic), ('category', cat), ('class', get(bi, 'class')), ('voice_type', get(bi, 'voice_type') or 'Heavy'),
           ('banner faction', get(bi, 'banner faction') or 'main_infantry'), ('banner holy', get(bi, 'banner holy') or 'crusade'),
           ('soldier', '%s, %d, %s, %s' % (NAME[sol[0].lower()], n, sol[2] if len(sol) > 2 else '0', ', '.join(sol[3:]) if len(sol) > 3 else '1'))]
    for o in getall(bi, 'officer'): out.append(('officer', NAME[o.lower()]))
    if u['mount']: out.append(('mount', 'undead ' + u['mount'])); out.append(('mount_effect', get(bi, 'mount_effect') or 'elephant +4, horse -4, camel -4' if cat == 'cavalry' else None))
    eng = get(bi, 'engine')
    if eng: out.append(('engine', ENGMAP.get(eng, eng)))
    out.append(('attributes', attrs))
    if get(bi, 'move_speed_mod'): out.append(('move_speed_mod', get(bi, 'move_speed_mod')))
    out.append(('formation', get(bi, 'formation'))); out.append(('stat_health', get(bi, 'stat_health')))
    out.append(('stat_pri', sc_att(get(bi, 'stat_pri')))); out.append(('stat_pri_attr', get(bi, 'stat_pri_attr') or 'no'))
    out.append(('stat_sec', sc_att(get(bi, 'stat_sec')) if get(bi, 'stat_sec') else '0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1')); out.append(('stat_sec_attr', get(bi, 'stat_sec_attr') or 'no'))
    if get(bi, 'stat_ter'): out.append(('stat_ter', sc_att(get(bi, 'stat_ter')))); out.append(('stat_ter_attr', get(bi, 'stat_ter_attr') or 'no'))
    out.append(('stat_pri_armour', conv_arm(get(bi, 'stat_pri_armour')))); out.append(('stat_sec_armour', get(bi, 'stat_sec_armour') or '0, 0, flesh'))
    for k in ('stat_heat', 'stat_ground'): out.append((k, get(bi, k)))
    out.append(('stat_mental', conv_mental(get(bi, 'stat_mental'))))
    for k in ('stat_charge_dist', 'stat_fire_delay', 'stat_food'): out.append((k, get(bi, k)))
    out.append(('stat_cost', conv_cost(get(bi, 'stat_cost'))))
    if get(bi, 'stat_stl'): out.append(('stat_stl', get(bi, 'stat_stl')))
    ugl, ugm = get(bi, 'armour_ug_levels'), get(bi, 'armour_ug_models')
    if ugl and ugm and len(csv(ugl)) == len(csv(ugm)): out.append(('armour_ug_levels', ugl)); out.append(('armour_ug_models', ', '.join(NAME[m.lower()] for m in csv(ugm))))
    out.append(('ownership', ', '.join(OWNER))); out.append(('recruit_priority_offset', get(bi, 'recruit_priority_offset') or '0'))
    for k in ('stat_pri', 'stat_sec', 'stat_ter'):
        d = dict(out).get(k)
        if d:
            pj = d.split(',')[2].strip()
            if pj not in sproj and pj != 'no': print('  PROJECTILE MISSING in SS6.3:', tn, pj)
    if eng and ENGMAP.get(eng, eng) not in seng: print('  ENGINE MISSING in SS6.3:', tn, ENGMAP.get(eng, eng))
    new_edu.append((u, out)); bdic = (get(bi, 'dictionary') or u['bn'].replace(' ', '_')).split()[0]; u['_bdic'] = bdic
    for suf in ('', '_descr', '_descr_short'):
        k = (bdic + suf).lower()
        new_text.append('{%s}%s' % (dic + suf, TEXTB[k] if (suf and k in TEXTB) else (tn if not suf else tn)))
    cards.append((dic, bdic, u['bn']))
for u, o in new_edu:
    d = dict(o); print('  %-28s n=%-3s pri=%s arm=%s mental=%s cost=%s' % (u['tn'], d['soldier'].split(',')[1].strip(), d['stat_pri'].split(',')[0:2], d['stat_pri_armour'], d['stat_mental'].split(',')[0], d['stat_cost'].split(',')[1]))
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if os.path.exists(p) and not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
new_mounts = {}
for u, o in new_edu:
    if u['mount'] and u['mount'] not in new_mounts:
        mbk = u['mblock']; mbk = re.sub(r'(?m)^type\s+' + re.escape(u['mount']) + r'[^\r\n]*', 'type\t\t\t\tundead ' + u['mount'], mbk, 1)
        new_mounts[u['mount']] = re.sub(r'(?m)^model\s+\S+', 'model\t\t\t\t' + NAME[u['mdl'].lower()], mbk, 1).rstrip() + CRLF + CRLF
open(FILES['mount'], 'wb').write((smt.rstrip('\r\n') + CRLF + CRLF + ''.join(new_mounts.values())).encode('cp1252'))
added = []
for s_, d_ in copy_jobs: os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
t = [l.rstrip('\r') for l in ss.raw.split('\n')]
for nm, b in blocks: t += b
txt = '\r\n'.join(t); mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt, re.S)
open(FILES['mdb'], 'wb').write((mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]).encode('latin-1'))
def emit(out): return CRLF.join('%-16s %s' % (k, v) for k, v in out if v is not None) + CRLF + CRLF + CRLF
edu = open(FILES['edu'], 'rb').read().decode('cp1252').rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(emit(o) for u, o in new_edu)
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
rawt = open(FILES['text'], 'rb').read().decode('utf-16').rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + rawt.encode('utf-16-le'))
if os.path.exists(FILES['tbin']): os.remove(FILES['tbin'])
nc = 0
for dic, bdic, bn in cards:
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = BO + '\\ui\\' + sub; src = None
        for nm_ in (bdic, bn.replace(' ', '_')):
            for d in (os.listdir(root) if os.path.isdir(root) else []):
                for cand in (pat % nm_, pat % nm_.lower()):
                    c = os.path.join(root, d, cand)
                    if os.path.exists(c): src = c; break
                if src: break
            if src: break
        if not src: print('  no card for', dic, sub); continue
        troot = SS + '\\ui\\' + sub
        for d in sorted(set(os.listdir(troot)) | set(OWNER)):
            dd = os.path.join(troot, d); os.makedirs(dd, exist_ok=True); tgt = os.path.join(dd, pat % dic)
            if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: models %d, assets %d, cards %d, units %d' % (len(blocks), len(copy_jobs), nc, len(new_edu)))
