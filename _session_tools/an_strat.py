import re, collections
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def parse(mod):
    t = open(B + '\\' + mod + r'\data\descr_character.txt', encoding='latin-1').read().split('\n')
    cur = fac = None; d = collections.OrderedDict()
    for l in t:
        s = l.split(';')[0].strip()
        m = re.match(r'^type\s+(.+)$', s)
        if m: cur = m.group(1).strip(); fac = None; continue
        m = re.match(r'^faction\s+(\S+)$', s)
        if m and cur: fac = m.group(1); d[(cur, fac)] = []; continue
        if fac and re.match(r'^(strat_model|battle_model)\b', s): d[(cur, fac)].append(re.sub(r'\s+', ' ', s))
    return d
for mod in ('Third_Age_3','Divide_and_Conquer','SS6.3'):
    D = parse(mod); print('=====', mod)
    for k, v in D.items():
        if k[1] in ('moors','hungary','norway') or (mod=='Divide_and_Conquer' and any('dwar' in x.lower() for x in v)): print(k, v)
