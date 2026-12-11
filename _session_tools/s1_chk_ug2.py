from edu import *
names = ['Wargs','Handgunners Hv','Halberdmen','Dismounted Armored Clergy','Luchniki','Roman Halberdmen']
for mod in ('SS6bkp','Third_Age_3','Divide_and_Conquer'):
    try: t,u = load_units(mod)
    except Exception as ex: print(mod, ex); continue
    for n,s,e,b in u:
        if n.split(';')[0].strip() in names: print(mod, n, '|', field(b,'armour_ug_levels'), '|', field(b,'armour_ug_models'))
