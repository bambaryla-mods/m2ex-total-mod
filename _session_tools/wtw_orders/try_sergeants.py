import sys; sys.path.insert(0,'.')
from wtw_orders import paint, meshes as X
from wtw_orders.common import *
for o in sys.argv[1:] or SERGEANTS:
    paint.sergeants(o); paint.arms(o)
    for s in ("bow","sxbow","sword","spear","gun","lcav"):
        X.sergeant(o,s).save(str(STAGE/f"{o}_{s}.mesh"))
    print(o)
