import sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
from mdb import MDB
bk = MDB('SS6bkp'); ss = MDB('SS6.3')
t, units = load_units('SS6bkp')
d = {n: b for n, s, e, b in units}
t2, units2 = load_units('SS6.3')
d2 = {n: b for n, s, e, b in units2}
def mnt(mod, name):
    p = BASE + '\\' + mod + r'\data\descr_mount.txt'
    txt = open(p, 'rb').read().decode('cp1252')
    for blk in re.split(r'(?m)^(?=type\s)', txt):
        m = re.match(r'type\s+(.+?)\s*(;.*)?\r?\n', blk)
        if m and m.group(1).strip().lower() == name.lower():
            return blk
names = sys.argv[1:]
for n in names:
    b = d[n]
    sold = field(b, 'soldier').split(',')[0].strip()
    i = bk.info(sold)
    inss = ss.has(sold)
    line = '%-34s model=%-34s skel=%s facs=%d inSS63=%s' % (n, sold, i['skeleton'], len(i['factions']), inss)
    mt = field(b, 'mount')
    if mt:
        mb = mnt('SS6bkp', mt)
        mm = field(mb, 'model').strip()
        mi = bk.info(mm)
        line += ' | mount=%s model=%s skel=%s mass=%s rad=%s inSS63=%s' % (mt, mm, mi['skeleton'], field(mb, 'mass'), field(mb, 'radius'), ss.has(mm))
    print(line)
