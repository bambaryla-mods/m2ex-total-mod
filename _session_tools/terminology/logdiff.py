"""Compare the current game log with the baseline taken before the migration.
usage: python logdiff.py save        copy the current system.log.txt to baseline_log.txt
       python logdiff.py [name]      print log lines whose normalised form the baseline does not have (TERM: lines are skipped);
                                     with a name, also keep a copy of the log as log_<name>.txt
Normalised = timestamp dropped, digits collapsed, so counts and coordinates do not make a line "new"."""
import os, re, sys, shutil, glob

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
LOG = os.path.join(GAME, 'system.log.txt')
BASE = os.path.join(HERE, 'baseline_log.txt')


def norm(ln):
    ln = re.sub(r'^\d\d:\d\d:\d\d\.\d+\s*', '', ln.strip())
    return re.sub(r'\d+', '#', ln)


def lines(p):
    return open(p, 'rb').read().decode('latin-1').split('\n')


if len(sys.argv) > 1 and sys.argv[1] == 'save':
    shutil.copy2(LOG, BASE)
    print('baseline saved,', len(lines(BASE)), 'lines')
    sys.exit()
base = {norm(l) for l in lines(BASE)}
new, seen = [], set()
for l in lines(LOG):
    n = norm(l)
    if not n or n in base or n in seen or 'TERM:' in l:
        continue
    seen.add(n)
    new.append(l.strip())
if len(sys.argv) > 1:
    shutil.copy2(LOG, os.path.join(HERE, 'log_' + sys.argv[1] + '.txt'))
print('log lines', len(lines(LOG)), '| baseline', len(lines(BASE)), '| new kinds of line:', len(new))
for l in new[:80]:
    print('  ', l[:260].encode('ascii', 'replace').decode())
reports = sorted(glob.glob(os.path.join(GAME, 'report-*')), key=os.path.getmtime)
print('newest report file:', os.path.basename(reports[-1]) if reports else None)
