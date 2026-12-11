import re
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def blk(path, fac):
    t = open(path, 'rb').read().decode('latin-1').replace('\r', '')
    m = re.search(r'(?m)^faction:\s*' + fac + r'\b(.*?)(?=^faction:|\Z)', t, re.S)
    return m.group(1)
def sections(b):
    out = {}
    cur = None
    for l in b.split('\n'):
        s = l.strip()
        if s in ('characters', 'women', 'surnames') or re.match(r'^(characters|women|surnames)\b', s):
            cur = s.split()[0]; out[cur] = []
        elif s and cur:
            out[cur].append(s)
    return out
for mod, path in (('DC', B + r'\Divide_and_Conquer\data\descr_names.txt'), ('SS6.3 now', B + r'\SS6.3\data\descr_names.txt')):
    for fac in ('hungary', 'norway', 'moors'):
        s = sections(blk(path, fac))
        print('==', mod, fac, {k: len(v) for k, v in s.items()})
        for n in ('Gor', 'Grain', 'Drumba', 'Balin', 'Ori', 'Amma', 'Ambraka', 'Dain', 'Thorin', 'Nar', 'Anar'):
            where = [k for k, v in s.items() if n in v]
            if where: print('    %-8s in %s' % (n, where))
