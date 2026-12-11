"""Make every upgrade link keep at least 90% of the previous step's men (EDU `soldier` count). Only the count and the
price (stat_cost recruit cost, upkeep, custom-battle cost) change, scaled by new/old count; stats are untouched.
Run without args = dry run, with --apply = write data/export_descr_unit.txt (backup first)."""
import re, os, sys, math
ROOT = os.path.join(os.path.dirname(__file__), '..')
MINFRAC = 0.9
nut = open(os.path.join(ROOT, 'script/ss63/unit_upgrade_data.nut'), encoding='utf8').read()
nxt = dict(re.findall(r'"([^"]+)" : "([^"]+)"', nut.split('cost = {')[0]))
p = os.path.join(ROOT, 'data/export_descr_unit.txt')
raw = open(p, 'rb').read().decode('latin-1')
blocks = {}
for m in re.finditer(r'^type[ \t]+(.+?)[ \t]*\r?$', raw, re.M):
    blocks[m.group(1)] = m.start()
starts = sorted(blocks.values())
def span(n):
    s = blocks[n]; i = starts.index(s)
    return s, (starts[i + 1] if i + 1 < len(starts) else len(raw))
SOL = re.compile(r'^(soldier[ \t]+\S+,[ \t]*|soldiers[ \t]+)(\d+)(,.*)$', re.M)
def count(n):
    s, e = span(n); m = SOL.search(raw, s, e); return int(m.group(2)) if m else None
# chain order: process from chain heads so raised counts propagate
pre = set(nxt.values()); need = {}
for head in [a for a in nxt if a not in pre]:
    cur = head; c = count(cur)
    while cur in nxt:
        b = nxt[cur]; cb = count(b)
        if c is None or cb is None: print('SKIP (no soldier line):', cur, '->', b); break
        want = max(cb, math.ceil(c * MINFRAC)); need[b] = max(need.get(b, 0), want); c = need[b]; cur = b
changes = {b: (count(b), w) for b, w in need.items() if w > count(b)}
for b, (o, w) in sorted(changes.items()): print(f'{b}: {o} -> {w} men')
print(len(changes), 'units change; max new count', max([w for _, w in changes.values()] or [0]))
if '--apply' in sys.argv:
    out = raw
    for b, (o, w) in changes.items():
        s, e = span(b); blk = out[s:e]; k = w / o
        blk = SOL.sub(lambda m: f'{m.group(1)}{w}{m.group(3)}', blk, count=1)
        def cost(m):
            f = [x.strip() for x in m.group(2).split(',')]
            for i in (1, 2, 5): f[i] = str(int(round(int(f[i]) * k)))
            return m.group(1) + ', '.join(f)
        blk = re.sub(r'^(stat_cost[ \t]+)(.*?)(?=\r?$)', cost, blk, count=1, flags=re.M)
        out = out[:s] + blk + out[e:]
        starts = sorted(set(starts)); 
        # offsets shift, recompute
        blocks = {m.group(1): m.start() for m in re.finditer(r'^type[ \t]+(.+?)[ \t]*\r?$', out, re.M)}; starts = sorted(blocks.values())
    open(p, 'wb').write(out.encode('latin-1')); print('written')
