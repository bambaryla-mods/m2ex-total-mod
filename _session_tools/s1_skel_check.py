import re, os, collections
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def idx(mod):
    return open(B + '\\' + mod + r'\data\animations\skeletons.idx', 'rb').read().decode('latin-1').lower()
ss, bo = idx('SS6.3'), idx('BOTETv3')
names = ['warhammer_dwarf_musket_fast', 'warhammer_dwarf_mace_fast', 'warhammer_orc_scale1.2_double_axe_slow', 'mtw2_musket_primary', 'mtw2_mace_primary', 'mtw2_sword_primary', 'fs_test_shield',
         'warhammer_dwarf_musket', 'warhammer_orc_scale1.2', 'mtw2_swordsman', 'mtw2_dwarf_mace']
for n in names:
    print('%-44s SS6.3=%-5s BOTET=%s' % (n, n in ss, n in bo))
print()
for mod in ('SS6.3', 'BOTETv3'):
    d = B + '\\' + mod + r'\data\animations'
    fs = [f for f in os.listdir(d)]
    print(mod, 'animations dir:', len(fs), 'entries;', [(f, os.path.getsize(os.path.join(d, f)) // 1024 // 1024) for f in fs if f.endswith(('.dat', '.idx', '.cache'))])
    sk = d.replace('animations', '') + 'descr_skeleton.txt'
    print('   descr_skeleton.txt:', os.path.getsize(sk) // 1024, 'KB')
# the skeleton name list in BOTET idx starting with warhammer
wh = sorted(set(re.findall(r'warhammer_[a-z0-9_.]+', bo)))
print('BOTET warhammer_* skeleton-ish names:', len(wh), wh[:30])
