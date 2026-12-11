"""Emerging ork factions: they stop starting on the map and arrive later (PLAN_NOVEMBER 'Arrival directions').
 england (Mordor) / france (Isengard) / hre (Goblins) / portugal (Ondonti) / kwarezm (Tanarukk): their start settlements go to the rebels (slave), their start characters + armies are removed, `dead_until_resurrected` is added after ai_label.
 The arrival scripts themselves are in gen_arrivals.py (PLAN).
usage: python gen_emerge.py [--apply]     (idempotent: factions that are already dead are skipped; backup: snap_emerge\\descr_strat.txt, DO NOT use it to restore, other scripts edit the same file)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
SLOTS = ['england', 'france', 'hre', 'portugal', 'kwarezm']
st = open(P, 'rb').read().decode('latin-1')
NL = chr(10)
moved = []
for f in SLOTS:
    m = re.search(r'(?m)^faction\t' + f + r',[^\r\n]*', st); assert m, f
    a = m.start(); b = st.index(NL + 'faction\t', a + 5) + len(NL) if (NL + 'faction\t') in st[a + 5:] else len(st)
    blk = st[a:b]
    if 'dead_until_resurrected' in blk: print(f, 'already dead', a, b, len(blk)); continue
    ci = re.search(r'(?m)^character\t', blk)
    head = blk[:ci.start()] if ci else blk
    sets = re.findall(r'(?ms)^settlement[^\r\n]*\r?\n\{.*?^\}\r?\n', head)
    for s_ in sets: head = head.replace(s_, '')
    head = re.sub(r'(?m)^\s*\r?\n', '', head) if False else head.rstrip() + NL
    head = re.sub(r'(ai_label[^\r\n]*)', lambda q: q.group(1) + NL + 'dead_until_resurrected', head, count=1)
    new_blk = head + NL
    st = st[:a] + new_blk + st[b:]
    moved += sets; print(f, 'settlements -> rebels:', [re.search(r'region (\S+)', s_).group(1) for s_ in sets])
if moved:
    k = re.search(r'(?m)^faction\tslave[^\r\n]*', st); ins = st.index('denari_kings_purse', k.start()); ins = st.index(NL, ins) + len(NL)
    st = st[:ins] + ''.join(s_ if s_.endswith(NL) else s_ + NL for s_ in moved) + st[ins:]
if '--apply' not in sys.argv: print('[DRY RUN]', len(moved), 'settlements'); sys.exit(0)
os.makedirs(F2 + r'\snap_emerge', exist_ok=True)
if not os.path.exists(F2 + r'\snap_emerge\descr_strat.txt'): shutil.copy(P, F2 + r'\snap_emerge\descr_strat.txt')
open(P, 'wb').write(st.encode('latin-1')); print('APPLIED')
