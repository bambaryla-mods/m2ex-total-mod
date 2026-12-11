import re, collections, sys
p = sys.argv[1]
raw = open(p, encoding='latin-1', newline='').read()
lines = raw.split('\n')
c = collections.Counter()
ex = {}
for i, l in enumerate(lines):
    l = l.rstrip('\r')
    m = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))(.*)$', l)
    if m and int(m.group(1)) == len(m.group(2)):
        rest = m.group(3)
        key = re.sub(r'\d+', 'N', rest)
        c[key] += 1
        ex.setdefault(key, (i, l))
for k, v in c.most_common():
    print(repr(k), v, ex[k])
