import re, sys
base = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def rd(p):
    b = open(p, 'rb').read()
    for e in ('utf-16', 'utf-8-sig', 'cp1252'):
        try:
            return b.decode(e)
        except Exception:
            pass
keys = set(sys.argv[2:])
t = rd(base + '\\' + sys.argv[1] + r'\data\text\expanded.txt')
for m in re.finditer(r'^\{([A-Za-z_0-9]+)\}(.*)$', t, re.M):
    if m.group(1).upper() in keys:
        print(m.group(1), '=', m.group(2).strip().encode('ascii', 'replace').decode())
