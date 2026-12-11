"""2026-12-06: 'Yrch Chieftain's Guard' (me_guard_of_the_hand, human Orthanc crossbowmen) -> Dunland.
Same pattern as me_fixlist's Orthanc Guard move: EDU ownership yrch -> dunland, Dunland officers;
EDB: yrch lines dropped, Dunland lines cloned from Isen Sentries (the Dunland Orthanc-men missile elite);
name 'Dunland Chieftain's Guard'; cards copied to the dunland folders. Idempotent. Binary I/O (CRLF kept)."""
import os, re, shutil

D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
UNIT, DICT, TWIN = 'me_guard_of_the_hand', 'me_guard_of_the_hand', 'me_isen_sentries'
BAK = '.bak_chieftain_2026-12-06'


def backup(p):
    if not os.path.exists(p + BAK):
        shutil.copy2(p, p + BAK)


# --- EDU
p = os.path.join(D, 'export_descr_unit.txt'); backup(p)
t = open(p, 'rb').read().decode('latin-1')
m = re.search(r'(?m)^type\s+' + UNIT + r'\s*\r?\n', t)
s = m.start(); e = re.search(r'(?m)^type\s', t[m.end():]); e = m.end() + e.start() if e else len(t)
blk = t[s:e]
blk = re.sub(r'(?m)^ownership([ \t]+)yrch, slave', r'ownership\1dunland, slave', blk)
blk = re.sub(r'(?m)^officer[^\r\n]*\r?\n', '', blk)
blk = re.sub(r'(?m)^(soldier[^\r\n]*\r?\n)',
             lambda mm: mm.group(1) + 'officer          banner_dunland\r\n'
             'officer          eriador_captain_early_flag\r\nofficer          eriador_captain\r\n', blk, count=1)
assert 'dunland, slave' in blk and blk.count('officer') == 3, blk
t = t[:s] + blk + t[e:]
open(p, 'wb').write(t.encode('latin-1'))

# --- EDB
p = os.path.join(D, 'export_descr_buildings.txt'); backup(p)
lines = open(p, 'rb').read().decode('latin-1').splitlines(keepends=True)
out, dropped, added = [], 0, 0
for ln in lines:
    if f'recruit_pool "{UNIT}"' in ln:
        if 'factions { yrch, }' in ln:
            dropped += 1
            continue
        if 'factions { dunland, }' in ln:   # already cloned on an earlier run
            continue
    out.append(ln)
    if f'recruit_pool "{TWIN}"' in ln:
        out.append(ln.replace(f'"{TWIN}"', f'"{UNIT}"')); added += 1
open(p, 'wb').write(''.join(out).encode('latin-1'))
print(f'EDB: {dropped} yrch lines dropped, {added} dunland lines added')

# --- names
p = os.path.join(D, 'text', 'export_units.txt'); backup(p)
t = open(p, 'rb').read().decode('utf-16')
t = t.replace('{%s}Yrch Chieftain\'s Guard' % DICT, '{%s}Dunland Chieftain\'s Guard' % DICT)
t = t.replace('{%s_descr_short}Missile infantry of the Yrch.' % DICT, '{%s_descr_short}Missile infantry of Dunland.' % DICT)
t = re.sub(r'(\{%s_descr\})[^\r\n]*' % DICT, lambda mm: mm.group(1) +
           r"\n\nPicked from the strongest clansmen of Dunland, the Chieftain's Guard are sworn to the chief's own "
           r"hall. Wielding heavy crossbows, they keep the enemy at bay with a hail of armour-piercing bolts.", t)
open(p, 'wb').write(t.encode('utf-16'))

# --- cards
for sub, fn in (('units', '#%s.tga' % DICT), ('unit_info', '%s_info.tga' % DICT)):
    src = os.path.join(D, 'ui', sub, 'yrch', fn); dst = os.path.join(D, 'ui', sub, 'dunland', fn)
    if not os.path.exists(dst):
        shutil.copy2(src, dst)
print('done')
