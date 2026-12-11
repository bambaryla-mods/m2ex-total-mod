import re, sys
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def rd16(p):
    return open(p, 'rb').read().decode('utf-16')
def names(m):
    t = rd16(B + '\\' + m + r'\data\text\expanded.txt')
    return {k.upper(): v.strip().encode('ascii', 'replace').decode().replace('?', 'e') for k, v in re.findall(r'(?m)^\{(\w+)\}(.*)$', t)}
def facs(m):
    t = open(B + '\\' + m + r'\data\descr_sm_factions.txt', 'rb').read().decode('cp1252')
    out = {}
    for blk in re.split(r'(?m)^(?=faction\s)', t):
        mm = re.match(r'faction\s+(\w+)', blk)
        if not mm:
            continue
        f = {}
        for key in ('culture', 'logo_index', 'small_logo_index', 'standard_index', 'loading_logo', 'symbol'):
            x = re.search(r'(?m)^' + key + r'\s+(\S+)', blk)
            f[key] = x.group(1) if x else None
        out[mm.group(1)] = f
    return out
for m in ('SS6.3', 'Divide_and_Conquer'):
    n = names(m)
    print('==', m)
    for f, v in facs(m).items():
        print('%-15s %-34s %-24s %-24s %s' % (f, n.get(f.upper(), '?'), v['logo_index'], v['small_logo_index'], v['culture']))
