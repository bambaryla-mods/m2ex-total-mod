"""Add BOTET's orc strat-map general skeleton (descr_skeleton block + 38 pack clips) to SS6.3.
usage: python strat_orc_anim.py [--apply] [--restore]"""
import sys, os, re, shutil, struct
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from animdb import PackIdx, B
SSA = B + r'\SS6.3\data\animations'
BOA = B + r'\BOTETv3\data\animations'
SK_S = B + r'\SS6.3\data\descr_skeleton.txt'
SK_B = B + r'\BOTETv3\data\descr_skeleton.txt'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_stratorc'
GEN = [SSA + '\\' + f for f in ('pack.dat', 'pack.idx', 'aninterp.cache')] + [SK_S]
TYPE = 'strat_named_with_army_orc_0.6_jog'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for f in GEN:
        s = SNAP + '\\' + os.path.basename(f)
        if os.path.exists(s):
            shutil.copy(s, f); print('restored', os.path.basename(f))
    sys.exit(0)

raw = open(SK_B, 'rb').read().decode('latin-1')
lines = raw.replace('\r', '').split('\n')
i = next(k for k, l in enumerate(lines) if re.match(r'type\s+' + re.escape(TYPE) + r'\s*$', l))
j = next((k for k in range(i + 1, len(lines)) if re.match(r'type\s', lines[k])), len(lines))
block = lines[i:j]
while block and not block[-1].strip():
    block.pop()
refs = set()
for l in block:
    for m in re.finditer(r'data/animations/([^\s]+\.cas)', l, re.I):
        refs.add(m.group(1).lower())
tail = lambda n: n.decode('latin-1').lower().split('/data/animations/', 1)[-1]
bp = PackIdx(BOA + r'\pack.idx'); sp = PackIdx(SSA + r'\pack.idx')
have = {tail(r['name']) for r in sp.recs}
need = []
for r in bp.recs:
    t = tail(r['name'])
    if t in refs and t not in have:
        have.add(t); need.append(r)
print('block lines:', len(block), '| clip refs:', len(refs), '| pack records to append:', len(need),
      '| bytes:', sum(r['size'] for r in need))
print('SS6.3 descr_skeleton already has block:', bool(re.search(r'(?m)^type\s+' + re.escape(TYPE) + r'\s*$', open(SK_S, 'rb').read().decode('latin-1'))))
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for f in GEN:
    if os.path.exists(f) and not os.path.exists(SNAP + '\\' + os.path.basename(f)):
        shutil.copy(f, SNAP + '\\' + os.path.basename(f))
dat_size = os.path.getsize(SSA + r'\pack.dat')
bpd = open(BOA + r'\pack.dat', 'rb')
with open(SSA + r'\pack.dat', 'ab') as out:
    pos = dat_size
    for r in need:
        bpd.seek(r['off']); chunk = bpd.read(r['size'])
        assert len(chunk) == r['size']
        out.write(chunk)
        sp.recs.append(dict(A=r['A'], off=pos, size=r['size'], flt=r['flt'], five=r['five'], name=r['name']))
        pos += r['size']
open(SSA + r'\pack.idx', 'wb').write(sp.dump())
with open(SSA + r'\pack.dat', 'r+b') as fh:
    fh.seek(16); fh.write(struct.pack('<I', len(sp.recs)))
if os.path.exists(SSA + r'\aninterp.cache'):
    os.remove(SSA + r'\aninterp.cache')

s = open(SK_S, 'rb').read().decode('latin-1')
if not re.search(r'(?m)^type\s+' + re.escape(TYPE) + r'\s*$', s):
    s = s.rstrip('\r\n') + '\r\n\r\n' + '\r\n'.join(block) + '\r\n'
    open(SK_S, 'wb').write(s.encode('latin-1'))
print('APPLIED: +%d pack records, descr_skeleton block added' % len(need))
