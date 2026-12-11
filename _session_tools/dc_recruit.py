"""Recruit lines for a pulled D&C faction (B8.1): each new unit clones the recruit_pool lines of one comparable SS6.3 unit of the family factions
(same building chains / levels / religion rule) with `factions { <slot>, }`. Siege engines the family factions recruit are cloned for the slot as well.
Template choice: ladder by role and cost percentile (the D&C cost of the new unit among all D&C units of the same role); 2nd+ unit on the same template gets
initial 0 and 0.7x replenish.
usage: python dc_recruit.py <thorns|adunaim|dominion|euro> [--apply] [--restore]   (backup: snap_dcrec_<key>)"""
import os, re, sys, json, shutil, math, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F); sys.path.insert(0, F2)
from edu import *
from dcfac_config import CFG
KEY = sys.argv[1]; C = CFG[KEY]; SLOT = C['slot']; FAMILY = C['family']
D = BASE + r'\SS6.3\data'
FILES = {'edb': D + r'\export_descr_buildings.txt', 'edu': D + r'\export_descr_unit.txt'}
SNAP = F2 + r'\snap_dcrec_' + KEY
if '--restore' in sys.argv:
    for k, p in FILES.items(): shutil.copy(SNAP + '\\' + k, p)
    print('restored'); sys.exit()
plan = json.load(open(F2 + r'\dc_%s_plan.json' % KEY))
NEWU, REUSE = plan['ported'], plan['reuse']
st, su = load_units('SS6.3'); dt, du = load_units('Divide_and_Conquer')
S = {n.split(';')[0].strip(): b for n, s, e, b in su}; DD = {n.split(';')[0].strip(): b for n, s, e, b in du}
def tok(v): return v.split(';')[0].strip()
def csv(v): return [x.strip() for x in tok(v).split(',')]
def cost_of(b): return int(csv(field(b, 'stat_cost'))[1])
def role(b):
    sp = csv(field(b, 'stat_pri'))
    return ((field(b, 'category') or '').split()[0], sp[5] if sp[5] in ('missile', 'thrown') else 'melee', bool(field(b, 'mount')))

LINE = re.compile(r'^(?P<pre>\s*recruit_pool\s+")(?P<u>[^"]+)(?P<mid>"\s+)(?P<ini>\S+)(?P<s1>\s+)(?P<rep>\S+)(?P<s2>\s+)(?P<max>\S+)(?P<s3>\s+)(?P<exp>\S+)(?P<s4>\s+requires\s+)(?P<rest>.*)$')
FAC = re.compile(r'factions\s*\{([^}]*)\}')
def facs(rest):
    m = FAC.search(rest); return [x.strip() for x in m.group(1).split(',') if x.strip()] if m else []
def with_factions(rest, new):
    r = FAC.sub('factions { %s, }' % new, rest, count=1)
    if C.get('religion_rule'): r = re.sub(r'(region_religion\s+)\w+(\s+\d+)', lambda m: m.group(1) + C['religion_rule'] + m.group(2), r)       # same rule as the family's lines, with the faction's own religion
    return r
edb = open(FILES['edb'], 'rb').read().decode('cp1252').split('\r\n')
by_unit = collections.defaultdict(collections.Counter)      # unit -> family faction -> number of lines
for l in edb:
    m = LINE.match(l)
    if not m: continue
    for f in facs(m.group('rest')):
        if f in FAMILY: by_unit[m.group('u')][f] += 1
dom = {u: c.most_common(1)[0][0] for u, c in by_unit.items()}      # unit -> family faction whose lines are cloned
# ladder of SS6.3 template units (have lines for a family faction), by role and cost
dc_all = collections.defaultdict(list)
for n, b in DD.items():
    if field(b, 'soldiers') or 'mercenary_unit' in (field(b, 'attributes') or '') or not field(b, 'soldier') or (field(b, 'category') or '').split()[0] not in ('infantry', 'cavalry'): continue
    dc_all[role(b)].append(cost_of(b))
ladder = collections.defaultdict(list)
for u in dom:
    b = S.get(u)
    if not b or field(b, 'soldiers') or ('mercenary_unit' in (field(b, 'attributes') or '') and not C.get('allow_merc')) or not field(b, 'soldier') or (field(b, 'category') or '').split()[0] not in ('infantry', 'cavalry'): continue
    mt = (field(b, 'mount') or '').lower()
    if any(w in mt for w in ('chariot', 'elephant', 'mumak', 'camel')) or cost_of(b) > C.get('cost_cap', 2800 if role(b)[2] else 2300): continue
    ladder[role(b)].append((cost_of(b), u))
for r in ladder: ladder[r].sort()
def template_for(u):
    b = S[u]; r = role(b); c = cost_of(b) / C['cost_mult']          # the ported unit's own SS6.3 price (base, without the faction cost multiplier)
    key_r = next((k for k in (r, (r[0], 'missile', r[2]), (r[0], 'melee', r[2]), (r[0], 'missile', False), (r[0], 'melee', False)) if ladder.get(k)), None) or next(k for k in ladder if k[0] == r[0])
    pool = ladder[key_r]
    return min(pool, key=lambda x: abs(math.log(x[0] / max(c, 100))) + (0 if field(S[x[1]], 'class') == field(b, 'class') else 0.25))[1]
tpl = {u: template_for(u) for u in NEWU}
by_tpl = collections.defaultdict(list)
for u in NEWU: by_tpl[tpl[u]].append(u)
siege = [] if C.get('no_siege') else sorted(u for u in dom if S.get(u) and (field(S[u], 'category') or '').startswith('siege') and dom[u] == FAMILY[0])
print('templates:', {u: tpl[u] for u in NEWU}); print('siege engines of the family:', siege)

out, stats = [], collections.Counter()
for l in edb:
    m = LINE.match(l)
    if m:
        u = m.group('u'); fl = facs(m.group('rest'))
        src_f = dom.get(u)
        if src_f and src_f in fl and u in by_tpl:
            for k, n in enumerate(by_tpl[u]):
                ini, rep = m.group('ini'), m.group('rep')
                if k > 0: ini = '0'; rep = ('%.4f' % (float(rep) * 0.7)).rstrip('0').rstrip('.')
                out.append(m.group('pre') + n + m.group('mid') + ini + m.group('s1') + rep + m.group('s2') + m.group('max') + m.group('s3') + m.group('exp') + m.group('s4') + with_factions(m.group('rest'), SLOT)); stats['new:' + n] += 1
        if src_f and src_f in fl and (u in REUSE or u in siege):
            out.append(l.replace(m.group('rest'), with_factions(m.group('rest'), SLOT)))   # same unit, slot as the faction (factions replaced by the slot)
            stats[('reuse:' if u in REUSE else 'siege:') + u] += 1
    out.append(l)
for n in NEWU:
    if stats['new:' + n] == 0: print('WARNING: no recruit lines cloned for', n, '(template', tpl[n], ')')
# EDU: ownership of reused / siege units gets the slot
edu = open(FILES['edu'], 'rb').read().decode('cp1252'); chg = []
for u in REUSE + siege:
    pat = re.compile(r'(?m)^(type\s+' + re.escape(u) + r'\s*\r?\n(?:(?!type\s).*\r?\n)*?ownership\s+)([^\r\n]*)')
    mm = pat.search(edu)
    if not mm: continue
    owners = [x.strip() for x in mm.group(2).split(',') if x.strip()]
    if SLOT not in owners:
        edu = edu[:mm.start(2)] + ', '.join(owners + [SLOT]) + edu[mm.end(2):]; chg.append(u)
print('EDB lines %d -> %d' % (len(edb), len(out)))
for k in sorted(stats): print('  %-48s %d' % (k, stats[k]))
print('ownership extended with %s: %s' % (SLOT, chg))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edb'], 'wb').write('\r\n'.join(out).encode('cp1252')); open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
print('APPLIED')
