import re, os, sys
SS = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/data/'
t = open(SS + 'descr_model_strat.txt', 'rb').read().decode('latin-1')
blocks = re.split(r'(?m)^(?=type\s)', t)[1:]
def exists(p): return os.path.exists(SS + p) or os.path.exists(SS + p + '.dds')
for slot in sys.argv[1:]:
    miss = []; badf = []
    for b in blocks:
        name = re.match(r'type\s+(\S+)', b).group(1)
        tex = re.findall(r'(?m)^texture\s+(\w+),\s*(\S+)', b)
        mine = [x for f, x in tex if f == slot]
        if tex and not mine: miss.append(name)
        for x in mine:
            if not exists(x): badf.append((name, x))
    print(slot, '| model types:', len(blocks), '| without a texture line:', miss, '| texture file missing:', badf[:6])
