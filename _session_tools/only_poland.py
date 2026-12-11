"""B7: only Poland playable. Moves every other faction from `playable` to `nonplayable` in descr_strat.txt.
usage: python only_poland.py [--apply] [--restore]   (backup: snap_only_poland)"""
import os, re, shutil, sys
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
SNAP = F2 + r'\snap_only_poland\descr_strat.txt'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit()
raw = open(P, 'rb').read(); t = raw.decode('latin-1'); nl = '\r\n' if '\r\n' in t else '\n'
mp = re.search(r'(?m)^playable\r?\n(.*?)^end', t, re.S); mn = re.search(r'(?m)^nonplayable\r?\n(.*?)^end', t, re.S)
play = [x.strip() for x in mp.group(1).split() if x.strip()]; non = [x.strip() for x in mn.group(1).split() if x.strip()]
moved = [f for f in play if f != 'poland']
print('playable now (%d): %s' % (len(play), ' '.join(play)))
print('moving to nonplayable (%d): %s' % (len(moved), ' '.join(moved)))
if 'poland' not in play: print('PROBLEM: poland not in playable'); sys.exit(1)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
new_play = 'playable' + nl + '\tpoland' + nl + 'end'
new_non = 'nonplayable' + nl + ''.join('\t%s%s' % (f, nl) for f in non + moved) + 'end'
# replace later block first so offsets stay valid
t = t[:mn.start()] + new_non + t[mn.end():]
t = t[:mp.start()] + new_play + t[mp.end():]
open(P, 'wb').write(t.encode('latin-1')); print('APPLIED')
