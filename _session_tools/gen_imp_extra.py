"""Imperium extras (run after gen_imp.py + dc_recruit.py imp):
 - 'Imperial Mounted Swordsmen' (light cavalry): the mounted swordsmen models Poland already has (Swordsmen_of_Empire_ug3_ost / mid / pap / stir, skeleton MTW2_HR_Sword) as one mixed regiment on `eorlingas horse`
 - artillery: Poland's Arnor Cannon + Empire Mortar get the `jerusalem` owner and clones of their recruit lines (factions { jerusalem, }); the Gondor siege engines dc_recruit gave the Imperium are removed again
usage: python gen_imp_extra.py [--apply] [--restore]   (backup: snap_impx)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'edb': SS + r'\export_descr_buildings.txt', 'text': SS + r'\text\export_units.txt'}
TBIN = SS + r'\text\export_units.txt.strings.bin'; SNAP = F2 + r'\snap_impx'; ADDED = SNAP + r'\added.txt'; CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    if os.path.exists(TBIN): os.remove(TBIN)
    print('restored'); sys.exit(0)
NAME, DIC = 'Imperial Mounted Swordsmen', 'Imperial_Mounted_Swordsmen'
MODELS = ['Swordsmen_of_Empire_ug3_ost', 'Swordsmen_of_Empire_ug3_mid', 'Swordsmen_of_Empire_ug3_pap', 'Swordsmen_of_Empire_ug3_stir']
edu = open(FILES['edu'], 'rb').read().decode('cp1252'); assert NAME not in edu
base = re.search(r'(?ms)^type[ \t]+Swordsmen of Empire mounted[ \t]*\r?\n.*?(?=^type[ \t]|\Z)', edu).group(0)
STAT = {'stat_pri': '8, 6, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1', 'stat_pri_armour': '8, 8, 5, metal', 'stat_mental': '12, normal, trained', 'stat_cost': '1, 520, 130, 100, 100, 520, 2, 520'}
out = ['type             ' + NAME]
for l in base.replace('\r', '').rstrip('\n').split('\n')[1:]:
    k = l.split()[0] if l.strip() else ''
    if k == 'dictionary': out.append('dictionary       ' + DIC)
    elif k == 'soldier': out += ['soldiers         32, 0, 1', '{', '    skeleton  ' + MODELS[0], '    default', '    {'] + ['        ' + m for m in MODELS] + ['    }', '}']
    elif k in ('officer', 'armour_ug_levels', 'armour_ug_models'): continue
    elif k == 'ownership': out.append('ownership        jerusalem')
    elif k == 'attributes': out.append('attributes       ' + ', '.join(a.strip() for a in l[len(k):].split(',') if a.strip() not in ('mercenary_unit', 'legionary_name')))
    elif k in STAT: out.append('%-16s %s' % (k, STAT[k]))
    else: out.append(l.rstrip())
unit = CRLF.join(x for x in out if x.strip()) + CRLF + CRLF + CRLF
# ---- artillery
edb = open(FILES['edb'], 'rb').read().decode('cp1252').split('\r\n'); res = []; cl = 0; gone = 0
GONDOR = ('Gondor Ballista', 'Gondor Catapult', 'Gondor Trebuchet')
for l in edb:
    if re.search(r'^\s*recruit_pool\s+"(%s)".*factions\s*\{\s*jerusalem,' % '|'.join(GONDOR), l): gone += 1; continue
    res.append(l)
    m = re.match(r'^(\s*recruit_pool\s+")(Arnor Cannon|Empire Mortar)(".*factions\s*\{\s*)poland(,\s*\}.*)$', l)
    if m: res.append(m.group(1) + {'Arnor Cannon': 'Imperial Cannon', 'Empire Mortar': 'Imperial Mortar'}[m.group(2)] + m.group(3) + 'jerusalem' + m.group(4)); cl += 1
edu2 = edu
print('mounted swordsmen unit ready | artillery recruit lines cloned: %d | Gondor siege lines removed: %d' % (cl, gone))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edb'], 'wb').write('\r\n'.join(res).encode('cp1252'))
open(FILES['edu'], 'wb').write((edu2.rstrip('\r\n') + CRLF + CRLF + CRLF + unit).encode('cp1252'))
desc = 'Imperial riders who fight with the sword from the saddle; every rank wears the colours of its own province.'
t = open(FILES['text'], 'rb').read().decode('utf-16').rstrip('\r\n') + CRLF + CRLF.join(['{%s}%s' % (DIC, NAME), '{%s_descr}%s' % (DIC, desc), '{%s_descr_short}%s' % (DIC, desc)]) + CRLF
open(FILES['text'], 'wb').write(b'\xff\xfe' + t.encode('utf-16-le'))
if os.path.exists(TBIN): os.remove(TBIN)
added = []
for sub, src_pat, dst_pat in (('units', '#Swordsmen_of_Empire_mounted.tga', '#%s.tga'), ('unit_info', 'Swordsmen_of_Empire_mounted_info.tga', '%s_info.tga')):
    root = SS + '\\ui\\' + sub; src = None
    for d in os.listdir(root):
        c = os.path.join(root, d, src_pat)
        if os.path.exists(c): src = c; break
    if not src: print('  NO CARD', sub); continue
    for d in sorted(set(os.listdir(root)) | {'jerusalem'}):
        dd = os.path.join(root, d); os.makedirs(dd, exist_ok=True); tgt = os.path.join(dd, dst_pat % DIC)
        if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt)
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added)); print('APPLIED, cards', len(added))
