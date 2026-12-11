import re, sys, os, shutil
from edu import *
EDU = BASE + r'\SS6.3\data\export_descr_unit.txt'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_ugcount'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\edu', EDU); print('restored'); sys.exit(0)
raw = open(EDU, 'rb').read().decode('cp1252')
n = 0
def rep(m):
    global n
    a = [x.strip() for x in m.group(1).split(';')[0].split(',') if x.strip()]
    b = [x.strip() for x in m.group(3).split(';')[0].split(',') if x.strip()]
    if len(a) == len(b): return m.group(0)
    if len(b) < len(a): b += [b[-1]] * (len(a) - len(b))
    else:
        while len(a) < len(b): a.append(str(int(a[-1]) + 1))
    n += 1
    return 'armour_ug_levels ' + ', '.join(a) + m.group(2) + 'armour_ug_models ' + ', '.join(b)
out = re.sub(r'^armour_ug_levels[ \t]+([^\r\n]*)(\r?\n)armour_ug_models[ \t]+([^\r\n]*)', rep, raw, flags=re.M)
print('fixed', n)
if '--apply' in sys.argv:
    os.makedirs(SNAP, exist_ok=True)
    if not os.path.exists(SNAP + r'\edu'): shutil.copy(EDU, SNAP + r'\edu')
    open(EDU, 'wb').write(out.encode('cp1252')); print('APPLIED')
