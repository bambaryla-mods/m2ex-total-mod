import re
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
raw = open(p, 'rb').read()
print('size', len(raw), '| CR', raw.count(b'\r'), '| LF', raw.count(b'\n'), '| lone LF', len(re.findall(rb'(?<!\r)\n', raw)), '| lone CR', len(re.findall(rb'\r(?!\n)', raw)))
print('non-ascii bytes:', len(re.findall(rb'[\x80-\xff]', raw)), '| NUL:', raw.count(b'\x00'), '| ctrl (excl tab/cr/lf):', len(re.findall(rb'[\x01-\x08\x0b\x0c\x0e-\x1f]', raw)))
t = raw.decode('latin-1')
i = t.index('faction\trussia')
j = t.index('faction\tspain')
print('russia block chars:', j - i)
print(repr(t[i - 260:i + 420]))
print('...')
print(repr(t[j - 200:j + 300]))
