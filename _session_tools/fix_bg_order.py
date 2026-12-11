"""Hypothesis: the engine picks the general's bodyguard as the FIRST `general_unit` unit of the faction in EDU order; `tdp_ferry` (a ship with general_unit, owned by every faction, line ~12758) comes before all bodyguards appended at the end of the EDU.
Moves the new bodyguards (Imperial Guard, Imperial Knights Guard, European Guard, European Knights Guard, Chieftain Bodyguard, Angmar Bodyguards) in front of tdp_ferry.
usage: python fix_bg_order.py [--apply] [--restore]   (backup: snap_bgorder)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'; SNAP = F2 + r'\snap_bgorder\export_descr_unit.txt'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit(0)
MOVE = ['Imperial Guard', 'Imperial Knights Guard', 'European Guard', 'European Knights Guard', 'Chieftain Bodyguard', 'Angmar Bodyguards']
t = open(P, 'rb').read().decode('cp1252'); moved = []
for n in MOVE:
    m = re.search(r'(?ms)^type[ \t]+' + re.escape(n) + r'[ \t]*\r?\n.*?(?=^type[ \t]|\Z)', t); assert m, n
    blk = m.group(0); t = t[:m.start()] + t[m.end():]
    i = re.search(r'(?m)^type[ \t]+tdp_ferry[ \t]*\r?$', t).start(); t = t[:i] + blk.rstrip('\r\n') + '\r\n\r\n\r\n' + t[i:]; moved.append(n)
print('moved before tdp_ferry:', moved)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
open(P, 'wb').write(t.encode('cp1252')); print('APPLIED')
