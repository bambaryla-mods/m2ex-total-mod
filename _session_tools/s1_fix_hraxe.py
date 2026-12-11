import shutil, os, sys
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\unit_models\battle_models.modeldb'
S = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_hraxe'
if '--restore' in sys.argv: shutil.copy(S, P); print('restored'); sys.exit(0)
d = open(P, 'rb').read()
print('occurrences:', d.count(b'11 MTW2_HR_Axe 0'))
if '--apply' in sys.argv:
    if not os.path.exists(S): shutil.copy(P, S)
    open(P, 'wb').write(d.replace(b'11 MTW2_HR_Axe 0', b'12 MTW2_HR_Mace 0')); print('APPLIED')
