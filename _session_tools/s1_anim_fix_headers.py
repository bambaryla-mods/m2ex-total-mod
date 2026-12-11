import struct, sys
SSA = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\animations'
for dat, idx in (('pack.dat', 'pack.idx'), ('skeletons.dat', 'skeletons.idx')):
    cnt = struct.unpack('<I', open(SSA + '\\' + idx, 'rb').read(20)[16:20])[0]
    with open(SSA + '\\' + dat, 'r+b') as f:
        f.seek(16)
        old = struct.unpack('<I', f.read(4))[0]
        f.seek(16)
        f.write(struct.pack('<I', cnt))
    print(dat, 'header count', old, '->', cnt)
