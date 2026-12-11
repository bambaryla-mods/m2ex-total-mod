from mdb import *
db = MDB('SS6.3'); dc = MDB('Divide_and_Conquer')
for m in ('ered_general','ered_captain','khazad_general','Dwarf_General','Dwarf_Captain'):
    print(m, 'SS6.3:', db.has(m), db.has(m) and db.info(m)['factions'], '| D&C:', dc.has(m), dc.has(m) and dc.info(m)['factions'])
