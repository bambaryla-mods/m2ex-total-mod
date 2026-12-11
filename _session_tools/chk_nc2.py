from mdb import *
db = MDB('SS6.3')
import re
t = db.text if hasattr(db,'text') else None
print([a for a in dir(db) if not a.startswith('_')])
