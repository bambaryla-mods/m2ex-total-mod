"""Undead roster step: the old Dunland-based units leave the Undead (slot cumans): ownership / era lines lose `cumans` (a unit left with no owner goes to `slave` = the trash), recruit_pool lines lose `cumans` from their factions list.
Run AFTER dc_recruit.py undead --apply (which uses those units' recruit lines as templates).
usage: python retire_dunland.py [--apply]   (idempotent; no snapshot, re-run is a no-op)"""
import re, sys
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
OLD = ['Clansmen Spearmen', 'Tribal Axemen', 'Dunland Spearmen', 'Dunlending Bersekers', 'Tribal Pikemen', 'Noble Swordsmen', 'Dunland Huntsmen', 'Dunland Hunters', 'Enedwaith Stalkers', 'Isenmach Axemen',
       'Dunland Horsemen', 'Isenmach Raiders', 'Dunland Catapult', 'Dunland Ballista', 'Dunland Slayers']
def rd(p, enc): return open(p, 'rb').read().decode(enc)
edu = rd(SS + r'\export_descr_unit.txt', 'cp1252'); edb = rd(SS + r'\export_descr_buildings.txt', 'cp1252')
n_own = [0]
def fix_unit(m):
    name = m.group(1).strip()
    if name not in OLD: return m.group(0)
    b = m.group(0)
    def own(mm):
        facs = [x.strip() for x in mm.group(2).split(',') if x.strip() and x.strip() != 'cumans']
        if mm.group(2).strip() and not facs and mm.group(1).startswith('ownership'): facs = ['slave']
        n_own[0] += 1
        return mm.group(1) + ', '.join(facs)
    return re.sub(r'(?m)^((?:ownership|era \d+)\s+)([^\r\n;]*)', own, b)
edu2 = re.sub(r'(?ms)^type\s+(.+?)\r?\n.*?(?=^type\s|\Z)', fix_unit, edu)
cnt = [0]; dropped = [0]
def fix_line(m):
    if m.group('u') not in OLD: return m.group(0)
    fm = re.search(r'factions\s*\{([^}]*)\}', m.group(0))
    if not fm or 'cumans' not in [x.strip() for x in fm.group(1).split(',')]: return m.group(0)
    left = [x.strip() for x in fm.group(1).split(',') if x.strip() and x.strip() != 'cumans']
    cnt[0] += 1
    if not left: dropped[0] += 1; return ''
    return m.group(0)[:fm.start()] + 'factions { ' + ', '.join(left) + ', }' + m.group(0)[fm.end():]
edb2 = re.sub(r'(?m)^\s*recruit_pool\s+"(?P<u>[^"]+)".*$', fix_line, edb)
print('unit lines changed:', n_own[0], '| recruit lines stripped of cumans:', cnt[0], '| lines removed (cumans was the only faction):', dropped[0])
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
open(SS + r'\export_descr_unit.txt', 'wb').write(edu2.encode('cp1252')); open(SS + r'\export_descr_buildings.txt', 'wb').write(edb2.encode('cp1252')); print('APPLIED')
