import re, os, hashlib, collections
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def strs(p, n=12):
    b = open(p, 'rb').read()
    return b, [s.decode('latin-1') for s in re.findall(rb'[\x20-\x7e]{5,}', b)][:n]
for mod in ('SS6.3', 'Divide_and_Conquer', 'Third_Age_3'):
    d = B + '\\' + mod + r'\data\models_strat'
    fs = sorted(f for f in os.listdir(d) if f.lower().startswith('symbol'))
    print('==', mod, len(fs), 'symbol files:', fs[:40])
for mod, f in (('Divide_and_Conquer', 'symbol_sicily.cas'), ('Divide_and_Conquer', 'symbol_milan.cas'), ('SS6.3', 'symbol_norway.cas'), ('SS6.3', 'symbol_jerusalem.cas')):
    p = B + '\\' + mod + r'\data\models_strat\\' + f
    b, s = strs(p, 20)
    print('--', mod, f, len(b), 'bytes | md5', hashlib.md5(b).hexdigest()[:8])
    print('   strings:', s)
# are D&C symbol files different per faction?
d = B + r'\Divide_and_Conquer\data\models_strat'
h = collections.Counter(hashlib.md5(open(os.path.join(d, f), 'rb').read()).hexdigest()[:8] for f in os.listdir(d) if f.lower().startswith('symbol_'))
print('D&C distinct symbol files:', len(h), 'of', sum(h.values()))
# where are the textures the cas refer to?
for mod in ('Divide_and_Conquer', 'SS6.3'):
    d2 = B + '\\' + mod + r'\data\models_strat'
    tex = [f for f in os.listdir(d2) if f.lower().endswith(('.tga', '.dds', '.texture')) and 'flag' in f.lower() or 'symbol' in f.lower() and f.lower().endswith(('.tga', '.dds', '.texture'))]
    print(mod, 'models_strat textures:', tex[:10])
    sub = [x for x in os.listdir(d2) if os.path.isdir(os.path.join(d2, x))]
    print(mod, 'subdirs:', sub[:10])
