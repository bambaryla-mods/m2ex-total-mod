import hashlib, os, collections
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def h(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else '--------'
mods = ['SS6.3', 'Third_Age_3', 'Divide_and_Conquer', 'SS6bkp']
print('== faction_banner textures (md5 prefix); rows = slot')
slots = set()
for m in mods:
    d = B + '\\' + m + r'\data\banners\textures'
    for f in os.listdir(d):
        if f.lower().startswith('faction_banner_') and f.lower().endswith('.texture') and '_trans' not in f.lower():
            slots.add(f.lower()[15:-8])
print('%-16s' % 'slot' + ''.join('%-12s' % m[:11] for m in mods))
for s in sorted(slots):
    print('%-16s' % s + ''.join('%-12s' % h(B + '\\' + m + r'\data\banners\textures\faction_banner_' + s + '.texture') for m in mods))
print('== symbols sheets')
for n in range(1, 11):
    print('%-16s' % ('symbols%d.tga' % n) + ''.join('%-12s' % h(B + '\\' + m + r'\data\banners\symbols%d.tga' % n) for m in mods))
print('%-16s' % 'strat_flag' + ''.join('%-12s' % h(B + '\\' + m + r'\data\banners\strat_flag.tga') for m in mods))
