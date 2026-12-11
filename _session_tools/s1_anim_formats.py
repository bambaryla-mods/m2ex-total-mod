import struct, re, os
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def hexd(b, n=96):
    return ' '.join('%02x' % x for x in b[:n])
for mod in ('SS6.3', 'BOTETv3'):
    d = B + '\\' + mod + r'\data\animations'
    print('=====', mod)
    for f in ('skeletons.idx', 'pack.idx', 'skeletons.dat'):
        b = open(d + '\\' + f, 'rb').read(4096 if f != 'skeletons.idx' else None)
        print('--', f, 'size', os.path.getsize(d + '\\' + f))
        print('   head:', hexd(b, 80))
        print('   text :', re.sub(rb'[^\x20-\x7e]', b'.', b[:160]).decode())
    idx = open(d + r'\skeletons.idx', 'rb').read()
    # try interpret: count then records
    n = struct.unpack('<I', idx[:4])[0]
    print('   skeletons.idx first uint32:', n, '| names found:', len(re.findall(rb'[A-Za-z][A-Za-z0-9_.]{5,}', idx)))
    pk = open(d + r'\pack.idx', 'rb').read()
    print('   pack.idx first uint32s:', struct.unpack('<4I', pk[:16]), '| ascii names:', len(re.findall(rb'[A-Za-z][A-Za-z0-9_./\\-]{7,}', pk)))
