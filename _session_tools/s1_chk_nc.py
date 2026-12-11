from edu import *
text, units = load_units('SS6.3')
for n,s,e,b in units:
    if 'northern_captain' in b: print(n, '|', field(b,'ownership')[:70])

