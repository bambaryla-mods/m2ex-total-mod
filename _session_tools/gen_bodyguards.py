"""General bodyguards (`general_unit`): the in-battle general figure comes from the faction's bodyguard unit; Imperium (jerusalem), Europa Individa (lithuania) and Angmar (portugal) had none -> invisible general.
 - jerusalem: Imperial Guard (clone of Imperial Greatswords), Imperial Knights Guard (clone of Imperial Knights)
 - lithuania: European Guard (clone of European Foot Knights), European Knights Guard (clone of European Mailed Knights)
 - portugal: ownership of the existing 'Angmar Bodyguards' extended
 clones: general_unit attribute, men x0.6, morale +3, no recruit lines, owner = the slot only. usage: python gen_bodyguards.py [--apply] [--restore]   (backup: snap_bodyguards; run audit_fac.py <slot> afterwards)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'text': SS + r'\text\export_units.txt'}
TBIN = SS + r'\text\export_units.txt.strings.bin'; SNAP = F2 + r'\snap_bodyguards'; ADDED = SNAP + r'\added.txt'; CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    if os.path.exists(TBIN): os.remove(TBIN)
    print('restored'); sys.exit(0)
CLONES = [('jerusalem', 'Imperial Guard', 'Imperial Greatswords'), ('jerusalem', 'Imperial Knights Guard', 'Imperial Knights'),
          ('lithuania', 'European Guard', 'European Foot Knights'), ('lithuania', 'European Knights Guard', 'European Mailed Knights')]
edu = open(FILES['edu'], 'rb').read().decode('cp1252'); text = open(FILES['text'], 'rb').read().decode('utf-16')
new_units, new_text, cards = [], [], []
def block(name):
    m = re.search(r'(?ms)^type[ \t]+' + re.escape(name) + r'[ \t]*\r?\n.*?(?=^type[ \t]|\Z)', edu); assert m, name; return m.group(0)
OFFICERS = ['im_empire_counts_champion', 'im_empire_standard_bearer_heavy', 'im_empire_musician']                       # same officer models as Poland's 'Heavy Hussars bg' (they have jerusalem / lithuania texture groups)
for slot, name, src in CLONES:
    assert name not in edu, name
    b = block(src).replace('\r', '').rstrip('\n'); dic = name.replace(' ', '_'); sdic = re.search(r'(?m)^dictionary\s+(\S+)', b).group(1)
    sol = re.search(r'(?ms)^soldiers\s+(\d+),([^\n]*)\n\{(.*?)^\}', b)
    n_men = max(8, int(int(sol.group(1)) * 0.6)); rest = sol.group(2).strip()                    # ' 0, 2.2' or ' 0, 1.5, extra'
    pools = re.findall(r'(?ms)^\s{4}(?:default|armour \d)\s*\n\s*\{(.*?)\}', sol.group(3))
    models = [pl.split()[0] for pl in pools]                                                     # first model of every armour pool = the single-model bodyguard's tiers
    out = ['type             ' + name]
    for l in b.split('\n')[1:]:
        k = l.split()[0] if l.strip() else ''
        if k == 'dictionary': out.append('dictionary       ' + dic)
        elif k == 'soldiers' or l.startswith('{') or l.startswith('}') or l.startswith('    ') : continue
        elif k == 'voice_type':
            out += [l.rstrip(), 'banner faction   ' + ('main_cavalry' if 'main_cavalry' in b else 'main_infantry'), 'banner holy      ' + ('crusade_cavalry' if 'crusade_cavalry' in b else 'crusade')]
        elif k == 'banner': continue
        elif k == 'attributes': out.append(l.rstrip() + ', general_unit')
        elif k == 'stat_mental': t = [x.strip() for x in l[len(k):].split(',')]; t[0] = str(int(t[0]) + 3); out.append('stat_mental      ' + ', '.join(t))
        elif k == 'ownership': out.append('ownership        ' + slot)
        elif k == 'recruit_priority_offset': continue
        else: out.append(l.rstrip())
    k0 = next(i for i, l in enumerate(out) if l.startswith('voice_type'))
    cav_ = 'main_cavalry' in b
    ins = ['soldier          %s, %d, %s' % (models[0], n_men, rest)] + ([] if cav_ else ['officer          ' + o for o in OFFICERS])        # BOTET cavalry bodyguards have no officers; the infantry ones use the Empire officers
    k1 = next((i for i, l in enumerate(out) if l.startswith('banner holy')), k0)
    out = out[:k1 + 1] + ins + out[k1 + 1:]
    j2 = next(i for i, l in enumerate(out) if l.startswith('ownership'))                      # armour_ug_* must sit right before `ownership` (after stat_stl), else 'Ownership missing from unit type'
    out = out[:j2] + ['armour_ug_levels 0', 'armour_ug_models ' + models[0]] + out[j2:]
    new_units.append(CRLF.join(x for x in out if x.strip()) + CRLF + CRLF + CRLF)
    desc = "The general's own household guard."
    new_text += ['{%s}%s' % (dic, name), '{%s_descr}%s' % (dic, desc), '{%s_descr_short}%s' % (dic, desc)]; cards.append((dic, sdic))
mm = re.search(r'(?m)^(type[ \t]+Angmar Bodyguards[ \t]*\r?\n(?:(?!type[ \t]).*\r?\n)*?ownership[ \t]+)([^\r\n]*)', edu); assert mm
ow = [x.strip() for x in mm.group(2).split(',')]
if 'portugal' not in ow: edu = edu[:mm.start(2)] + ', '.join(ow + ['portugal']) + edu[mm.end(2):]
print('bodyguard clones:', [c[1] for c in CLONES], '| Angmar Bodyguards owners ->', ow + ['portugal'])
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edu'], 'wb').write((edu.rstrip('\r\n') + CRLF + CRLF + CRLF + ''.join(new_units)).encode('cp1252'))
open(FILES['text'], 'wb').write(b'\xff\xfe' + (text.rstrip('\r\n') + CRLF + CRLF.join(new_text) + CRLF).encode('utf-16-le'))
if os.path.exists(TBIN): os.remove(TBIN)
added = []
for dic, sdic in cards:
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = SS + '\\ui\\' + sub; src = None
        for d in os.listdir(root):
            for cand in (pat % sdic, pat % sdic.lower()):
                c = os.path.join(root, d, cand)
                if os.path.exists(c): src = c; break
            if src: break
        if not src: print('  NO CARD', sdic, sub); continue
        for d in sorted(os.listdir(root)):
            tgt = os.path.join(root, d, pat % dic)
            if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt)
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added)); print('APPLIED, cards', len(added))
