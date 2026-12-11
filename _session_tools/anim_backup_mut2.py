"""Backup (and verify) SS6.3's compiled animation DB before the gors/ungors merge.
usage: python anim_backup.py          -> copies to snap_anim_mutates2 (refuses to overwrite an existing backup)
       python anim_backup.py --verify -> compares the live files with the backup (sha256)"""
import os, sys, shutil, hashlib
SSA = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\animations'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_anim_mutates2'
GEN = ['pack.dat', 'pack.idx', 'skeletons.dat', 'skeletons.idx', 'aninterp.cache']

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

if '--verify' in sys.argv:
    for f in GEN:
        a, b = os.path.join(SSA, f), os.path.join(SNAP, f)
        print('%-16s live=%s backup=%s %s' % (f, os.path.exists(a), os.path.exists(b), 'IDENTICAL' if os.path.exists(a) and os.path.exists(b) and sha(a) == sha(b) else 'differs/missing'))
    sys.exit()

os.makedirs(SNAP, exist_ok=True)
for f in GEN:
    a, b = os.path.join(SSA, f), os.path.join(SNAP, f)
    if not os.path.exists(a):
        print('skip (not present):', f); continue
    if os.path.exists(b):
        print('backup already exists, keeping:', f); continue
    shutil.copy2(a, b)
    ok = os.path.getsize(a) == os.path.getsize(b) and sha(a) == sha(b)
    print('backed up %-16s %12d bytes  sha256 match: %s' % (f, os.path.getsize(b), ok))
