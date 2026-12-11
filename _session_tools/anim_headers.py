import struct, os, sys
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SSA = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\animations'
for f in ('pack.dat', 'skeletons.dat'):
    for label, p in (('orig', F + r'\snap_anim\\' + f), ('now ', SSA + '\\' + f)):
        h = open(p, 'rb').read(20)
        print(f, label, ' '.join('%02x' % x for x in h), '| u32@16 =', struct.unpack('<I', h[16:20])[0])
for f in ('pack.idx', 'skeletons.idx'):
    for label, p in (('orig', F + r'\snap_anim\\' + f), ('now ', SSA + '\\' + f)):
        h = open(p, 'rb').read(20)
        print(f, label, ' '.join('%02x' % x for x in h), '| u32@16 =', struct.unpack('<I', h[16:20])[0])
