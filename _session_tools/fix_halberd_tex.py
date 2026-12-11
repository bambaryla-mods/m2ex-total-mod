"""Halberdmen_mid (Pospolite Ruszenie with Halberds, BOTET Middenheim): the normal-map slot of both texture groups held midden_capitan.texture (the captain's DIFFUSE map).
Replace it with the matching Middenheim infantry normal map midden_infantry_norm.texture (same one Swordsmen_of_Empire_mid uses).
usage: python fix_halberd_tex.py [--apply] [--restore]   (backup: snap_halberd_tex)"""
import re, sys, os, shutil
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
MDB = D + r'\unit_models\battle_models.modeldb'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_halberd_tex'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\battle_models.modeldb', MDB); print('restored'); sys.exit()
PRE = 'unit_models/_Units/warhammer/empire/model/PROVINCES/textures/'
OLD = '%d %smidden_capitan.texture' % (len(PRE) + len('midden_capitan.texture'), PRE)
NEW = '%d %smidden_infantry_norm.texture' % (len(PRE) + len('midden_infantry_norm.texture'), PRE)
assert os.path.exists(D + '\\' + (PRE + 'midden_infantry_norm.texture').replace('/', '\\'))
raw = open(MDB, encoding='latin-1', newline='').read(); t = raw.split('\r\n')
hdr = []
for i in range(len(t) - 2):
    m = re.match(r'^(\d+) (.+?) ?$', t[i])
    if m and int(m.group(1)) == len(m.group(2)) and re.match(r'^[\d.]+ \d+ ?$', t[i + 1]) and re.search(r'\.mesh', t[i + 2]): hdr.append((i, m.group(2)))
n = 0
for k, (i, name) in enumerate(hdr):
    if name.lower() != 'halberdmen_mid': continue
    j = hdr[k + 1][0] if k + 1 < len(hdr) else len(t)
    for x in range(i, j):
        if t[x].strip() == OLD: t[x] = NEW + ' '; n += 1
print('lines changed:', n)
if '--apply' in sys.argv:
    os.makedirs(SNAP, exist_ok=True)
    if not os.path.exists(SNAP + r'\battle_models.modeldb'): shutil.copy(MDB, SNAP + r'\battle_models.modeldb')
    open(MDB, 'wb').write('\r\n'.join(t).encode('latin-1')); print('APPLIED')
else: print('[DRY RUN]')
