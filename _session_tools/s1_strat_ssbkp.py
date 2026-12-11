import re
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
p = B + r'\SS6bkp\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
import os
if not os.path.exists(p):
    import glob
    cands = glob.glob(B + r'\SS6bkp\data\**\descr_strat.txt', recursive=True)
    print('candidates', cands[:5]); p = cands[0]
t = open(p, 'rb').read().decode('latin-1')
i = t.index('\r\nfaction\t')
parts = re.split(r'\r?\n(?=faction\t)', t[i:])
print(p.split('mods')[1], '| blocks', len(parts) - 1)
order = [re.match(r'faction\t+(\w+)', b).group(1) for b in parts[1:]]
print('order:', order)
for blk in parts[1:]:
    name = re.match(r'faction\t+(\w+)', blk).group(1)
    nchar = len(re.findall(r'(?m)^character\t', blk))
    nset = len(re.findall(r'(?m)^settlement', blk))
    head = blk.split('settlement')[0].split('character')[0]
    dead = 'dead_until_resurrected' in head
    if dead or nchar == 0:
        print('  %-14s dead=%s settlements=%d chars=%d head=%r' % (name, dead, nset, nchar, head[:150]))
# how many blocks have the dead flag before ai_label
cnt = collections = 0
