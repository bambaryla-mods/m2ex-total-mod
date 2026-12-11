import struct, re
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
for mod in ('SS6.3', 'BOTETv3'):
    d = B + '\\' + mod + r'\data\animations'
    idx = open(d + r'\pack.idx', 'rb').read()
    dat_size = __import__('os').path.getsize(d + r'\pack.dat')
    print('=====', mod, 'idx', len(idx), 'dat', dat_size)
    print('header 40 bytes:', ' '.join('%02x' % x for x in idx[:40]), '| u32 at 12,16,20,24:', struct.unpack('<4I', idx[12:28]))
    starts = [m.start() for m in re.finditer(rb'mods/', idx)]
    print('path starts:', len(starts), starts[:4])
    # bytes between consecutive entries
    for k in range(3):
        a = starts[k]
        e = idx.index(b'.cas', a) + 4
        nxt = starts[k + 1]
        print('  entry', k, 'path', idx[a:e].decode(), '| gap bytes before next path:', ' '.join('%02x' % x for x in idx[e:nxt]), '(%d)' % (nxt - e))
        print('     bytes before path:', ' '.join('%02x' % x for x in idx[a - 10:a]))
