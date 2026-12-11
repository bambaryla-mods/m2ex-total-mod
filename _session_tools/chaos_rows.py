"""Survey of the BOTET Empire units: role, skeleton(s), models per armour tier, provincial texture groups, anim availability in SS6.3 -> imp_rows.json"""
import re, sys, json, collections
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'; sys.path.insert(0, OLD)
from mdb import lp_tokens
from animdb import SkelIdx
B = r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/'
edu = open(B + 'BOTETv3/data/export_descr_unit.txt', 'rb').read().decode('latin-1').replace('\r\n', '\n')
blocks = {m.group(1).strip(): m.group(2) for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)', edu)}
def f(b, k):
    m = re.search(r'(?m)^' + k + r'\s+([^\n;]*)', b); return m.group(1).strip() if m else ''
rawb = open(B + 'BOTETv3/data/unit_models/battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
rng = json.load(open(OLD + r'\botet_rng.json'))
sk_ss = {r['name'].rstrip(b'\x00').decode('latin-1').lower() for r in SkelIdx(B + 'SS6.3/data/animations/skeletons.idx').recs}
EMP = ['denmark', 'norway', 'lithuania', 'novgorod', 'teutonic_order']
def info(m):
    i, j = rng[m.lower()]; blk = rawb[i:j]; sk = ()
    for k in range(len(blk) - 2):
        if re.match(r'^\d+ (None|Horse|Camel|Elephant|Chariot|Wardog|Pig|Cannon|Engine)\s*$', blk[k + 1].strip(), re.I) and re.match(r'^\d+\s*$', blk[k].strip()):
            names = []; q = k + 2
            while q < len(blk) and re.match(r'^(\d+) ([A-Za-z_0-9.]+)\s*$', blk[q]): names.append(blk[q].split(' ', 1)[1].strip()); q += 1
            sk = tuple(names); break
    facs = []
    for k, l in enumerate(blk):
        mm = re.match(r'^(\d+) ([A-Za-z_]+)\s*$', l)
        if mm and int(mm.group(1)) == len(mm.group(2)) and k > 3 and k + 1 < len(blk) and '/' in blk[k + 1]: facs.append(mm.group(2))
    return sk, sorted(set(facs))
C = ['marauders', 'marauders axe', 'norse marauders', 'chaos warriors', 'chaos warriors halberds', 'chosen', 'chosen khorne', 'chosen tzeentch', 'chosen slaanesh', 'chosen nurgle', 'chaos knights', 'champion knights khorne', 'champion knights tzeentch', 'champion knights slaanesh', 'champion knights nurgle', 'marauder horsemen', 'chaos warhounds', 'flesh hounds khorne', 'skullcrushers', 'bloodcrushers', 'bloodletters', 'daemonettes', 'pink horrors', 'plaguebearers', 'nurglings', 'chaos furies', 'chaos ogres', 'chaos trolls', 'shield maidens', 'huscarls', 'screamers', 'seekers slaanesh', 'plague drones', 'flamers tzeentch', 'fiends slaanesh', 'chosen bg', 'chosen khorne bg', 'hellcannon']
SKIP = set()
rows = []
for n in C:
    if n in SKIP or n not in blocks: print('NOT IN BOTET:', n); continue
    b = blocks[n]; sd = [x.strip() for x in f(b, 'soldier').split(',')]
    ug = [x.strip() for x in f(b, 'armour_ug_models').split(',') if x.strip()]
    ml = ug or [sd[0]]
    sp = [x.strip() for x in f(b, 'stat_pri').split(',')]
    kind = 'gun' if 'gun' in f(b, 'stat_pri').lower() or sp[2] in ('musket_ball', 'pistol_ball') else ('bow' if sp[5] == 'missile' else ('thrown' if sp[5] == 'thrown' else 'melee'))
    wt = sp[7] if len(sp) > 7 else ''
    sk, fc = info(sd[0])
    rows.append(dict(unit=n, cat=f(b, 'category'), cls=f(b, 'class'), model=sd[0], models=ml, skel=sk[0] if sk else None, skel2=sk, cost=int(f(b, 'stat_cost').split(',')[1]), men=int(sd[1]), mount=f(b, 'mount'),
                     nat=[x for x in fc if x in EMP], allnat=fc, wpn=sp[2], kind=kind, attr=f(b, 'attributes')))
json.dump(rows, open('chaos_rows.json', 'w'))
for r in sorted(rows, key=lambda r: (r['cat'], r['cls'], r['skel'] or '', r['cost'])):
    print('%-22s %-8s %-8s %-6s sk=%-26s %s | tiers %d | nat %s' % (r['unit'], r['cat'], r['cls'], r['kind'], r['skel'], 'OK' if r['skel'] and r['skel'].lower() in sk_ss else 'MISSING-IN-SS6.3', len(r['models']), ','.join(r['nat'])))
