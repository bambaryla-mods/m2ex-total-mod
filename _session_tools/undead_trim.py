"""Undead roster trim (user 2026-10-21): drop Undead Banshees / Blood Knights / Cairn Wraiths / Necrarchs / Tomb Liche Priests units + the Chieftain; the `liche` model becomes the Undead general and captain model.
In-place edit (idempotent, no snapshot restore): EDU unit blocks removed, EDB recruit lines removed, Chieftain loses cumans, descr_character cumans battle models -> liche.
usage: python undead_trim.py [--apply]"""
import re, sys
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
DROP = ['Undead Banshees', 'Undead Blood Knights', 'Undead Cairn Wraiths', 'Undead Necrarchs', 'Tomb Liche Priests']
def rd(p, enc): return open(p, 'rb').read().decode(enc)
edu = rd(SS + r'\export_descr_unit.txt', 'cp1252'); edb = rd(SS + r'\export_descr_buildings.txt', 'cp1252'); ch = rd(SS + r'\descr_character.txt', 'latin-1')
removed = []
def unit(m):
    n = m.group(1).strip()
    if n in DROP: removed.append(n); return ''
    if n == 'Chieftain':
        return re.sub(r'(?m)^(ownership\s+)([^\r\n;]*)', lambda q: q.group(1) + (', '.join(x.strip() for x in q.group(2).split(',') if x.strip() != 'cumans') or 'slave'), m.group(0))
    return m.group(0)
edu2 = re.sub(r'(?ms)^type\s+(.+?)\r?\n.*?(?=^type\s|\Z)', unit, edu)
k = [0]
def line(m):
    if m.group('u') in DROP: k[0] += 1; return ''
    if m.group('u') == 'Chieftain':
        fm = re.search(r'factions\s*\{([^}]*)\}', m.group(0))
        if fm and 'cumans' in [x.strip() for x in fm.group(1).split(',')]:
            left = [x.strip() for x in fm.group(1).split(',') if x.strip() and x.strip() != 'cumans']; k[0] += 1
            return '' if not left else m.group(0)[:fm.start()] + 'factions { ' + ', '.join(left) + ', }' + m.group(0)[fm.end():]
    return m.group(0)
edb2 = re.sub(r'(?m)^\s*recruit_pool\s+"(?P<u>[^"]+)".*$', line, edb)
ch2 = ch
for mm in re.finditer(r'(?ms)^faction\s+cumans\s*\r?\n.*?(?=^faction\s|\Z)', ch):
    blk = mm.group(0); nb = re.sub(r'(?m)^(battle_model\s+)(Warrior_of_chaos_of_Khorne_bg|dunland_captain)\b', r'\1liche', blk)
    if nb != blk: ch2 = ch2.replace(blk, nb, 1)
print('unit blocks removed:', removed, '| recruit lines touched:', k[0], '| descr_character changed:', ch2 != ch)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
open(SS + r'\export_descr_unit.txt', 'wb').write(edu2.encode('cp1252')); open(SS + r'\export_descr_buildings.txt', 'wb').write(edb2.encode('cp1252')); open(SS + r'\descr_character.txt', 'wb').write(ch2.encode('latin-1')); print('APPLIED')
