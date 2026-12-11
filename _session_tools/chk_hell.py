import sys, re, os
sys.path.insert(0, 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools'); sys.path.insert(0, '.')
from edu import *
from mdb import MDB
SS = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/data'
ss = MDB('SS6.3')
packs = set(l.strip().lower().replace(chr(92), '/') for l in open(SS + '/unit_models/pack_contents.txt', encoding='latin-1'))
st, su = load_units('SS6.3')
names = set()
for n, s, e, b in su:
    if re.search(r'(?m)^ownership\s.*\bdaemon\b', b):
        for k in ('soldier', 'armour_ug_models', 'officer', 'mount'):
            for m in re.finditer(r'(?m)^' + k + r'\s+([^\r\n;]*)', b):
                for t in m.group(1).split(','):
                    t = t.strip()
                    if t and not re.match(r'^[\d.]+$', t): names.add(t)
mnt = open(SS + '/descr_mount.txt', 'rb').read().decode('cp1252')
for t in sorted(names):
    if ss.has(t): continue
    mm = re.search(r'(?ms)^type\s+' + re.escape(t) + r'\s*(;[^\r\n]*)?\r?\n.*?^model\s+(\S+)', mnt)
    if mm and ss.has(mm.group(2)): continue
    print('NOT a model:', t)
bad = 0
for t in sorted(names):
    mm = re.search(r'(?ms)^type\s+' + re.escape(t) + r'\s*(;[^\r\n]*)?\r?\n.*?^model\s+(\S+)', mnt)
    mname = mm.group(2) if mm and ss.has(mm.group(2)) else t
    if not ss.has(mname): continue
    b = ss.block(mname)
    # find daemon group
    idx = [k for k, l in enumerate(b) if re.match(r'^6 daemon ?$', l)]
    if not idx: print('NO daemon group:', mname); bad += 1; continue
    for k in idx:
        for l in b[k + 1:k + 6]:
            m = re.match(r'^\d+ (\S+\.(?:texture|spr))', l)
            if m:
                p = m.group(1)
                if not (os.path.exists(SS + '/' + p) or 'data/' + p.lower() in packs): print('MISSING', mname, p); bad += 1
            elif re.match(r'^\d+ [a-z_]+ ?$', l): break
print('models checked', len(names), 'problems', bad)
