"""Sound pass (A7) from the refreshed SOUND_AUDIT: (1) the new gun / siege / elephant units are added to the matching `unit` lists of descr_sounds_weapons.txt (they fired in silence), (2) lower-case voice_type light/general -> Light/General,
(3) the one undeclared accent `Khorne` -> `Berserkers`. Idempotent. usage: python snd_fix.py [--apply]"""
import re, sys
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
W = D + r'\descr_sounds_weapons.txt'; E = D + r'\export_descr_unit.txt'
GUNS = ['Piechota', 'Merc Cuirassiers', 'Thunderers', 'European Pistoliers', 'European Mounted Arquebusiers', 'European Arquebusiers', 'European Late Arquebusiers', 'Imperial Handgunners', 'Imperial Ironsides', 'Imperial Pistoliers',
        'Imperial Outriders', 'Svartalf Torpedoes', 'Svartalf Thunderers', 'Svartalf Slayer Pirates', 'Wreck Zombie Gunners', 'Wreck Zombie Pistoleers', 'Wreck Deck Gunners', 'Sauron Elephants:pri', 'Sauron Elephants2:pri', 'Balrog Elephant:pri']
ADD = {  # anchor unit on the target `unit` line -> units to append
 'Handgunners Hv': GUNS,
 'NE Grand Bombard': ['Arnor Cannon', 'Arnor Serpentine', 'Empire Mortar', 'Imperial Cannon', 'Imperial Mortar', 'Svartalf Cannon', 'Svartalf Flame Cannon', 'Wreck Carronade', 'Wreck Queen Bess'],
 'Gondor Ballista': ['dol amroth Ballista', 'High Elves Ballista', 'Arnor Ballista', 'Dunland Ballista', 'Svartalf Bolt Thrower', 'Tomb Ushabti Great Bows'],
 'Gondor Catapult': ['dol amroth Catapult', 'dol amroth Trebuchet', 'High Elves Catapult', 'Arnor Catapult', 'Arnor Trebuchet', 'Dunland Catapult', 'Svartalf Grudge Thrower', 'Tomb Skull Catapult', 'Tomb Casket of Souls'],
 'AS Rocket Launcher': ['Rocket Launcher', 'Arnor Rockets'],
 'NE Ribault': ['Arnor Ribault'],
 'Elephants Mercs:sec': ['Sauron Elephants:sec', 'Sauron Elephants2:sec', 'Balrog Elephant:sec']}
w = open(W, 'rb').read().decode('latin-1'); n = 0
lines = w.split('\n')
for i, l in enumerate(lines):
    m = re.match(r'^(\s*unit\s+)(.*?)(\s*)(\r?)$', l)
    if not m: continue
    names = [x.strip() for x in m.group(2).split(',') if x.strip()]
    for anchor, add in ADD.items():
        if anchor in names:
            new = [a for a in add if a not in names]
            if new: names += new; n += len(new)
    lines[i] = m.group(1) + ', '.join(names) + m.group(3) + m.group(4)
e = open(E, 'rb').read().decode('cp1252')
e2, k1 = re.subn(r'(?m)^(voice_type\s+)light\b', r'\1Light', e); e2, k2 = re.subn(r'(?m)^(voice_type\s+)general\b', r'\1General', e2); e2, k3 = re.subn(r'(?m)^(accent\s+)Khorne\b', r'\1Berserkers', e2)
print('weapon-list entries added:', n, '| voice_type fixed:', k1 + k2, '| accent Khorne ->', k3)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
open(W, 'wb').write('\n'.join(lines).encode('latin-1')); open(E, 'wb').write(e2.encode('cp1252')); print('APPLIED')
