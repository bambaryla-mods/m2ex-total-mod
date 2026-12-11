"""Restrict the 26 new mixed mercs to Poland: ownership=poland, pools only in a new Gdansk pool + Poland pool, religions { polish }."""
import re, sys, shutil
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
import mixspecs, bkpspecs
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
EDU = D + r'\export_descr_unit.txt'
MERC = D + r'\world\maps\campaign\imperial_campaign\descr_mercenaries.txt'
SNAP = F + r'\snap_poland'
import os
os.makedirs(SNAP, exist_ok=True)
for p, n in ((EDU, 'edu'), (MERC, 'merc')):
    if not os.path.exists(SNAP + '\\' + n):
        shutil.copy(p, SNAP + '\\' + n)

names = [s['name'] for s in mixspecs.SPECS] + [s['name'] for s in bkpspecs.SPECS_BKP]

edu = open(EDU, 'rb').read().decode('cp1252')
n_own = 0
for nm in names:
    m = re.search(r'(?m)^type\s+' + re.escape(nm) + r'\s*\r?$', edu)
    assert m, nm
    nxt = re.search(r'(?m)^type\s', edu[m.end():])
    end = m.end() + nxt.start() if nxt else len(edu)
    blk = edu[m.start():end]
    nb, c = re.subn(r'(?m)^ownership\s+.*$', 'ownership        poland', blk)
    assert c == 1, nm
    edu = edu[:m.start()] + nb + edu[end:]
    n_own += 1
open(EDU, 'wb').write(edu.encode('cp1252'))

# costs from the existing pool lines
merc = open(MERC, 'rb').read().decode('cp1252')
cost = {}
for nm in names:
    m = re.search(r'(?m)^\tunit ' + re.escape(nm) + r'\s+exp 1 cost (\d+)', merc)
    cost[nm] = int(m.group(1))
merc = re.sub(r'(?m)^\tunit (?:' + '|'.join(re.escape(n) for n in names) + r')\s.*\r?\n', '', merc)
lines = ''.join('\tunit %s\t\t\texp 1 cost %d replenish 0.03 - 0.09 max 2 initial 1 religions { polish }\r\n' % (n, cost[n]) for n in names)
merc = re.sub(r'(?m)^(pool\s+Poland\s*\r?\n\s*regions\s+.+?\r?\n)', lambda m: m.group(1) + lines, merc, count=1)
assert 'Gdansk_Province' not in merc
merc = merc.rstrip('\r\n') + '\r\n\r\npool Poland_Baltic\r\n\tregions Gdansk_Province\r\n' + lines
open(MERC, 'wb').write(merc.encode('cp1252'))
print('ownership updated:', n_own, '| pool lines per pool:', len(names))
print('remaining old lines:', len(re.findall(r'religions \{ (?:northmen|eneidain|elvish|heretic polish) \}', merc)))
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
