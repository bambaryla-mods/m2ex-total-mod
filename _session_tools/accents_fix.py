import sys, shutil
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\descr_sounds_accents.txt'
BAK = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_accents\descr_sounds_accents.txt'
if len(sys.argv) > 1 and sys.argv[1] == '--restore':
    shutil.copyfile(BAK, F); print('restored'); sys.exit()

# accent -> exact faction list (matches descr_sm_factions.txt: all 29 factions, each once)
NEW = {
    'English': 'turks, scotland, milan, byzantium, teutonic_order, norway, timurids, slave, cumans',
    'Scottish': 'moors',
    'German': 'england, hre, france, portugal, papal_states',
    'Mediterranean': 'aragon, jerusalem',
    'East_European': 'russia, poland, hungary, denmark, lithuania, kievan_rus',
    'Arabic': 'spain, venice, kwarezm',
    'Mongolian': '',
    'Elven': 'egypt, mongols',
    'Gondor': 'sicily',
}
lines = open(BAK, 'r', encoding='latin-1', newline='').read().split('\r\n')
out, acc = [], None
for l in lines:
    s = l.strip()
    if s.startswith('accent '):
        acc = s.split()[1]
    if s.startswith('factions') and acc in NEW:
        l = '    factions ' + NEW[acc] if NEW[acc] else '    factions'
    out.append(l)
open(F, 'w', encoding='latin-1', newline='').write('\r\n'.join(out))
print('done')
