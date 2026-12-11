"""One-off repair: in the units a pull added, move `stat_mental` to directly after `stat_ground` (EDU field order). usage: python fix_mental_order.py <key> [--apply]"""
import json, re, shutil, sys, os
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'
plan = json.load(open(F2 + r'\dc_%s_plan.json' % sys.argv[1]))
t = open(P, 'rb').read().decode('cp1252'); n = 0
for u in plan['ported']:
    m = re.search(r'(?ms)^type\s+' + re.escape(u) + r'\s*\r?\n.*?(?=^type\s|\Z)', t)
    blk = m.group(0)
    mm = re.search(r'(?m)^stat_mental[^\r\n]*\r\n', blk); sg = re.search(r'(?m)^stat_ground[^\r\n]*\r\n', blk)
    if not mm or not sg or sg.end() == mm.start() or blk.index(mm.group(0)) < blk.index(sg.group(0)) + len(sg.group(0)) - 1 and blk.index(mm.group(0)) == sg.end(): continue
    line = mm.group(0); blk2 = blk.replace(line, '', 1); sg2 = re.search(r'(?m)^stat_ground[^\r\n]*\r\n', blk2)
    blk2 = blk2[:sg2.end()] + line + blk2[sg2.end():]
    if blk2 != blk: t = t.replace(blk, blk2, 1); n += 1
print('units repaired:', n, 'of', len(plan['ported']))
if '--apply' in sys.argv:
    bak = F2 + r'\snap_dc_%s\edu_before_mental_fix' % sys.argv[1]
    if not os.path.exists(bak): shutil.copy(P, bak)
    open(P, 'wb').write(t.encode('cp1252')); print('APPLIED')
