import os, shutil
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\text'
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_menu'
os.makedirs(F, exist_ok=True)
p = D + r'\menu_english.txt'
if not os.path.exists(F + r'\menu_english.txt'):
    shutil.copy(p, F + r'\menu_english.txt')
    if os.path.exists(p + '.strings.bin'):
        shutil.copy(p + '.strings.bin', F + r'\menu_english.txt.strings.bin')
raw = open(p, 'rb').read()
t = raw.decode('utf-16')
old = '{UI_FACTION_SELECT_TITLE}\r\n'
assert t.count(old) == 1
t = t.replace(old, '{UI_FACTION_SELECT_TITLE}Select Faction\r\n')
open(p, 'wb').write(raw[:2] + t.encode('utf-16-le'))
if os.path.exists(p + '.strings.bin'):
    os.remove(p + '.strings.bin')
chk = open(p, 'rb').read()
print('BOM', chk[:2], '| size', len(raw), '->', len(chk))
print([l for l in chk.decode('utf-16').split('\r\n') if 'FACTION_SELECT_TITLE' in l])
