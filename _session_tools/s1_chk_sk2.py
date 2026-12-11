d=open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\animations\skeletons.dat','rb').read()
import re
print(sorted(set(x.decode() for x in re.findall(rb'MTW2_HR_[A-Za-z_]+',d))))
