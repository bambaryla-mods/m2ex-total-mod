import re, collections, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from mixspecs import SPECS
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
C = B + r'\world\maps\campaign\imperial_campaign'
strat = open(C + r'\descr_strat.txt', 'rb').read().decode('cp1252')
merc = open(C + r'\descr_mercenaries.txt', 'rb').read().decode('cp1252')
reg = open(B + r'\world\maps\base\descr_regions.txt', 'rb').read().decode('cp1252')

rel = {}
for blk in re.split(r'\r?\n(?=\S)', reg):
    lines = [l for l in blk.split('\n')]
    name = lines[0].strip()
    m = re.search(r'religions\s*\r?\n?\s*(.*)', blk)
for m in re.finditer(r'(?m)^(\w+)\s*\r?\n\t\S+\s*\r?\n\t\S+\s*\r?\n\t\S+\s*\r?\n\t\S+\s*\r?\n(?:.*\r?\n){0,25}?\treligions\s+(.*?)\r?\n', reg):
    pass
cur = None
for l in reg.split('\n'):
    l = l.rstrip('\r')
    if l and not l[0].isspace() and not l.startswith(';'):
        cur = l.strip()
    m = re.match(r'\s+religions\s+\{(.*)\}', l)
    if m and cur:
        parts = m.group(1).split()
        rel[cur] = {parts[i]: int(parts[i + 1]) for i in range(0, len(parts) - 1, 2)}

pool_of = {}
for pm in re.finditer(r'(?m)^pool\s+(.+?)\s*\r?\n\s*regions\s+(.+?)\s*\r?\n', merc):
    for r in pm.group(2).split():
        pool_of[r] = pm.group(1)

owner = {}
for fm in re.finditer(r'(?m)^faction\s+(\w+),.*?(?=^faction\s|\Z)', strat, re.S):
    for sm in re.finditer(r'(?m)^settlement\s*\r?\n\{\s*\r?\n\s*level\s+\w+\s*\r?\n\s*region\s+(\S+)', fm.group(0)):
        owner[sm.group(1)] = fm.group(1)

# which religions does each unit allow (from the pools)
unit_rel = {}
for s in SPECS:
    unit_rel[s['name']] = s['religion']
import json
rows = collections.defaultdict(list)
for r, f in owner.items():
    key = r if r in rel else r + '_Province'
    rr = rel.get(r) or rel.get(r + '_Province') or {}
    pool = pool_of.get(r) or pool_of.get(r + '_Province')
    rows[f].append((r, pool, rr))
for f, lst in sorted(rows.items()):
    for r, pool, rr in lst:
        have = [u for u, rl in unit_rel.items() if rr.get(rl, 0) > 0]
        print('%-14s %-22s pool=%-18s rel=%s -> %d of 20 mixed units (%s)' % (f, r, pool, dict(rr), len(have), ','.join(sorted({unit_rel[u] for u in have}))))
