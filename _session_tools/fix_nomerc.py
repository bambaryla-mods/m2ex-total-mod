"""One-off repair: drop the `mercenary_unit` attribute from units a pull added. usage: python fix_nomerc.py <key> [--apply]"""
import json, re, sys
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'
plan = json.load(open(F2 + r'\dc_%s_plan.json' % sys.argv[1]))
t = open(P, 'rb').read().decode('cp1252'); n = 0
for u in plan['ported']:
    m = re.search(r'(?ms)^type\s+' + re.escape(u) + r'\s*\r?\n.*?(?=^type\s|\Z)', t); blk = m.group(0)
    am = re.search(r'(?m)^(attributes\s+)([^\r\n]*)', blk)
    if not am or 'mercenary_unit' not in am.group(2): continue
    new = ', '.join(x.strip() for x in am.group(2).split(',') if x.strip() and x.strip() != 'mercenary_unit')
    t = t.replace(blk, blk[:am.start(2)] + new + blk[am.end(2):], 1); n += 1
print('units changed:', n, 'of', len(plan['ported']))
if '--apply' in sys.argv: open(P, 'wb').write(t.encode('cp1252')); print('APPLIED')
