from mdb import *
for mod in ('SS6.3','SS6bkp'):
    db = MDB(mod)
    b = db.block('northern_captain')
    print(mod, type(b), len(b) if b else None)
    if b:
        for l in b: 
            if l.startswith(('merc','slave','venice','poland','england','faction')) or 'northern' in l or l[:1].isdigit(): print('  ', l[:90])
