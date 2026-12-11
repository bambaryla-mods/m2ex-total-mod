import re
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
raw = open(B + r'\BOTETv3\data\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n')
lines = raw.split('\n')
# model headers in BOTET: "<len> <name> " followed by a scale line and an int line
hdr = []
for i in range(len(lines) - 3):
    m = re.match(r'^(\d+) ([A-Za-z_0-9]+) ?$', lines[i])
    if m and int(m.group(1)) == len(m.group(2)) and re.match(r'^[\d.]+ ?$', lines[i + 1]) and re.match(r'^\d+ ?$', lines[i + 2]) and re.search(r'\.mesh', lines[i + 3]):
        hdr.append((i, m.group(2)))
print('BOTET model blocks:', len(hdr))
rng = {n.lower(): (i, hdr[k + 1][0] if k + 1 < len(hdr) else len(lines)) for k, (i, n) in enumerate(hdr)}
import json
json.dump(rng, open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\botet_rng.json', 'w'))
for nm in ('thunderers', 'thunderers_ug1', 'black_orcs', 'boss_black_orcs'):
    if nm not in rng:
        print('==', nm, 'absent'); continue
    i, j = rng[nm]
    b = lines[i:j]
    print('==', nm, 'lines', len(b))
    # print mesh lines + last 16 lines (skeleton section)
    print('\n'.join(b[:8]))
    print('   ...')
    print('\n'.join(b[-16:]))
