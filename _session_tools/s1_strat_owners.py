import re, sys
C = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
t = open(C, 'rb').read().decode('latin-1')
idx = t.index('>>>> start of factions section')
body = t[idx:]
parts = re.split(r'\r\n(?=faction\t)', body)
SR = re.compile(r'settlement(?: castle)?\r\n\{\r\n(?:[^\r\n]*\r\n)*?\}', re.M)
occ = {}
for blk in parts[1:]:
    f = re.match(r'faction\t([A-Za-z_]+)', blk).group(1)
    for m in SR.finditer(blk):
        r = re.search(r"region\s+([\w'-]+)_Province", m.group(0)).group(1)
        lv = re.search(r'level\s+(\w+)', m.group(0)).group(1)
        occ.setdefault(r, []).append((f, lv))
for r in ['Bergen', 'Eikundarsund', 'Staufen', 'Bern', 'Innsbruck', 'Thessalonica', 'Scopia', 'Durazzo']:
    print(r, occ.get(r))
for f in sys.argv[1:]:
    blk = [p for p in parts[1:] if re.match(r'faction\t' + f + r'\b', p)][0]
    m = SR.search(blk)
    pre = blk[:m.start()] if m else blk
    tail = blk[[x for x in SR.finditer(blk)][-1].end():] if m else ''
    print('=====', f, 'preamble chars', len(pre), '| settlements', len(SR.findall(blk)), '| tail chars', len(tail))
    print(pre.replace('\r', '')[:1500])
    print('--- tail head'); print(tail.replace('\r', '')[:600])
