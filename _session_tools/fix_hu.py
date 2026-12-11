import re, sys, shutil, os
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from mdb import MDB
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\unit_models\battle_models.modeldb'
os.makedirs(F + r'\snap_hu', exist_ok=True)
if not os.path.exists(F + r'\snap_hu\mdb'):
    shutil.copy(P, F + r'\snap_hu\mdb')
db = MDB('SS6.3')
i, j = db.rng['e_chivalric_knights']
t = db.t

SWAP = {  # old path -> new path (only for the merc and poland entries)
    'unit_models/_Units/EN_Pplate_Plate/textures/mtw2_EN_Pplate_poland.texture': 'unit_models/_Units/EN_Pplate_Plate/textures/mtw2_EN_Pplate_magyars.texture',
    'unit_models/_Units/EN_Pplate_Plate/textures/mtw2_EN_Pplate_normal.texture': 'unit_models/_Units/EN_Pplate_Plate/textures/mtw2_EN_Pplate_dark_normal.texture',
    'unit_sprites/poland_Polish_Knights_sprite.spr': 'unit_sprites/hungary_NE_Bodyguard_ug1_sprite.spr',
    'unit_models/AttachmentSets/Final Slavic_poland_diff.texture': 'unit_models/AttachmentSets/Final Special Heads_e_magyars_diff.texture',
    'unit_models/AttachmentSets/Final Slavic_poland_norm.texture': 'unit_models/AttachmentSets/Final Special Heads_e_magyars_norm.texture',
}
cur = None
n = 0
for k in range(i, j):
    m = re.match(r'^(\d+) ([a-z]+) ?$', t[k])
    if m and int(m.group(1)) == len(m.group(2)) and m.group(2) in ('merc', 'slave', 'poland'):
        cur = m.group(2)
        continue
    mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr))(.*)$', t[k])
    if mm and cur in ('merc', 'poland'):
        path = mm.group(2)[:int(mm.group(1))]
        if path in SWAP:
            new = SWAP[path]
            t[k] = '%d %s%s' % (len(new), new, mm.group(2)[int(mm.group(1)):] + mm.group(3))
            n += 1
open(P, 'wb').write('\r\n'.join(t).encode('latin-1'))
print('lines changed:', n)
db2 = MDB('SS6.3')
print('\n'.join(db2.block('E_Chivalric_Knights')[:30]))
