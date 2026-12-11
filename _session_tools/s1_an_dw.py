from edu import *
text, units = load_units('SS6.3')
dn = display_names('SS6.3')
def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
rows = []
for n,s,e,b in units:
    own = csv(field(b,'ownership'))
    f = [x for x in own if x in ('moors','hungary','norway')]
    if f and 'Mix' not in n:
        c = csv(field(b,'stat_cost'))
        rows.append((n, dn.get(field(b,'dictionary'), n).encode('ascii','replace').decode(), ''.join({'moors':'E','hungary':'L','norway':'K'}[x] for x in f), field(b,'category').split()[0], field(b,'class'), c[1], field(b,'ownership')[:0]))
rows.sort(key=lambda r: (r[2], int(r[5])))
print(len(rows))
for r in rows: print('%-3s %-30s %-28s %-9s %5s' % (r[2], r[0][:30], r[1][:28], r[3], r[5]))
