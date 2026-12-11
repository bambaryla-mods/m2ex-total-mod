import glob, re
for p in glob.glob(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\*\data\animations\skeletons.dat'):
    d = open(p,'rb').read()
    print(p.split('mods\\')[1].split('\\')[0], [k for k in (b'MTW2_HR_Axe', b'MTW2_HR_Mace', b'MTW2_Crossbow_String', b'MTW2_Ent_Fast_Javelin') if k in d])
