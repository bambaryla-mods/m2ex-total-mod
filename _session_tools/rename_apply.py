"""B2 renames (text only; no slot/unit type/dictionary key changes).
 1. {SLOT} faction display name -> new name; {SLOT_STRENGTH}/{SLOT_UNIT}/{SLOT_WEAKNESS} cleared (expanded.txt)
 2. {EMT_<SLOT>_*} (cities, characters, ...) with the faction's word map (expanded.txt)
 3. unit display names in export_units.txt: place names everywhere, race words by the unit's first owner among the renamed factions
 4. goatmen: Ungor -> Goatmen, Gor -> Goat Raider, Bestigor -> Goat Berserker (unit names only)
 5. writes RENAME_MAP_2026-10-20.md (SS6.3 root)
usage: python rename_apply.py [--apply] [--restore]   (backup: snap_rename; report: rename_apply_report.md)"""
import os, re, shutil, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # prefer the project copy of rename_lib (has eriador/dominion)
from rename_lib import *
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SNAP = F2 + r'\snap_rename'
FILES = ['expanded.txt', 'export_units.txt', 'campaign_descriptions.txt']
if '--restore' in sys.argv:
    for f in os.listdir(SNAP): shutil.copy(SNAP + '\\' + f, TXT + '\\' + f)
    print('restored'); sys.exit()

PLACE = [r'\bMordor\b', r'\bIsengard\b', r'\bMisty Mountains\b', r'\bAngmar\b', r'\bL.rien\b', r'\bWoodland\b', r'\bEred Luin\b', r'\bErebor\b', r'\bKhazad[- ]D.m\b']
PLACE_NEW = {}
for f, (_, _, mp) in FACTIONS.items():
    for pat, rep in mp.items():
        if pat in PLACE: PLACE_NEW[pat] = rep
GOATW = [(r'\bBestigor\b', 'Goat Berserker'), (r'\bUngor\b', 'Goatmen'), (r'\bGor\b', 'Goat Raider')]
NEWNAME = {'Kingdom of Poland': 'Commonwealth'}

def sub_map(s, mp):
    for pat, rep in mp.items(): s = re.sub(pat, rep, s)
    return s
report = []
data = {f: read_text(f) for f in FILES}

# ---- expanded.txt
t, enc = data['expanded.txt']; out = []
for ln in t.split('\n'):
    m = re.match(r'\{([A-Z_0-9]+)\}(.*?)(\r?)$', ln)
    if m:
        k, v, cr = m.groups(); new = v
        slot = None
        mm = re.match(r'EMT_([A-Z_]+?)_(?:[A-Z_0-9]+)$', k)
        base = re.match(r'([A-Z]+)(?:_(STRENGTH|UNIT|WEAKNESS))?$', k)
        low = lambda s: s.lower()
        if base and low(base.group(1)) in FACTIONS and not any(low(base.group(1)) == x for x in ('emt',)):
            slot = low(base.group(1))
            if base.group(2): new = v if slot in ('poland', 'cumans', 'eriador', 'dominion') else ''    # Evil: keep descriptions (plan); Poland is the playable faction, left for you
            else: new = FACTIONS[slot][1]
        elif mm:
            for s in FACTIONS:
                if k.startswith('EMT_%s_' % s.upper()) and FACTIONS[s][2]:
                    new = sub_map(v, FACTIONS[s][2]); break
        if new != v:
            report.append('expanded `%s`: %s -> %s' % (k, v, new)); ln = '{%s}%s%s' % (k, new, cr)
    out.append(ln)
data['expanded.txt'] = ('\n'.join(out), enc)

# ---- export_units.txt (names only, not _descr keys)
units = edu_units(); by_dict = {}
for tname, u in units.items():
    if u['dict']: by_dict.setdefault(u['dict'], u['owners'])
t, enc = data['export_units.txt']; out = []
for ln in t.split('\n'):
    m = re.match(r'\{([^}]+)\}(.*?)(\r?)$', ln)
    if m and not re.search(r'_descr(_short)?$', m.group(1)):
        k, v, cr = m.groups()
        # "Angmar" is a place word of the old Orc slot (-> Ondonti) but is now the Dominion's own name (Angmarim units): skip it for those units
        place = {p: r for p, r in PLACE_NEW.items() if not (p == r'\bAngmar\b' and 'dominion' in by_dict.get(k, []))}
        new = sub_map(v, place)
        owner = next((o for o in by_dict.get(k, []) if o in FACTIONS), None)
        if owner: new = sub_map(new, {p: r for p, r in FACTIONS[owner][2].items() if p not in PLACE})
        if re.search(r'Ungor|Gor |Bestigor', new) or new.endswith(' Gor') or new == 'Gor':
            for pat, rep in GOATW: new = re.sub(pat, rep, new)
        if new != v:
            report.append('unit `%s` [%s]: %s -> %s' % (k, owner or '-', v, new)); ln = '{%s}%s%s' % (k, new, cr)
    out.append(ln)
data['export_units.txt'] = ('\n'.join(out), enc)

# ---- campaign_descriptions
t, enc = data['campaign_descriptions.txt']
for a, b in NEWNAME.items():
    n = t.count(a)
    if n: t = t.replace(a, b); report.append('campaign_descriptions: "%s" -> "%s" x%d' % (a, b, n))
data['campaign_descriptions.txt'] = (t, enc)

# ---- map doc
doc = ['# Faction rename map (B2, 2026-10-20)\n\nSlot = internal faction name in descr_sm_factions (unchanged). Only display text changes; unit types, dictionary keys and slots stay.\n\n',
       '| Slot | Current name | New name | Race words changed in unit/city text |\n|---|---|---|---|\n']
cur = {}
for ln in read_text('expanded.txt')[0].split('\n'):
    m = re.match(r'\{([A-Z]+)\}(.*?)\r?$', ln)
    if m and m.group(1).lower() in FACTIONS: cur[m.group(1).lower()] = m.group(2)
for s, (_, new, mp) in FACTIONS.items():
    race = ', '.join('%s -> %s' % (re.sub(r'\\b|\\', '', p), r) for p, r in mp.items() if p not in PLACE)
    doc.append('| %s | %s | %s | %s |\n' % (s, cur.get(s, '?'), new, race or '-'))
doc.append('\nGoatmen (slave faction units): Ungor -> Goatmen, Gor -> Goat Raider, Bestigor -> Goat Berserker.\n')
doc.append('\nNot renamed yet (faction not built): Svart\u00e1lfar (Dwarves of the Wastes). Faction descriptions ({SLOT_STRENGTH/UNIT/WEAKNESS}) are cleared for you to fill.\n')
doc.append('\nPlace names replaced in all unit names regardless of owner: Mordor -> Uruk, Isengard -> Yrch, Misty Mountains -> Goblin, Angmar -> Ondonti, L\u00f3rien -> Noldor, Woodland -> Sindar, Ered Luin -> Alpen Luin, Erebor -> Norgebor, Khazad-d\u00fbm -> Lacon-Um. Shared units take the rules of their first renamed owner.\n')
open(F2 + r'\rename_apply_report.md', 'w', encoding='utf-8').write('\n'.join('- ' + r for r in report))
print('changes:', len(report), '| report rename_apply_report.md')
if '--apply' not in sys.argv:
    print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for f in FILES:
    if not os.path.exists(SNAP + '\\' + f): shutil.copy(TXT + '\\' + f, SNAP + '\\' + f)
for f, (t, enc) in data.items(): write_text(f, t, enc)
open(SS.replace('\\data', '') + r'\RENAME_MAP_2026-10-20.md', 'w', encoding='utf-8').write(''.join(doc))
print('APPLIED; map written to SS6.3\\RENAME_MAP_2026-10-20.md')
