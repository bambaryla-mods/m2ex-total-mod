from edu import *
text, units = load_units('SS6.3')
def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
for n,s,e,b in units:
    a = csv(field(b,'armour_ug_levels')); m = csv(field(b,'armour_ug_models'))
    if len(a)!=len(m) and (a or m): print(n,'|',a,'|',m,'|',field(b,'soldier'))
