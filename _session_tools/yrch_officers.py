"""2026-12-06: Yrch units led by the crowned Dunland chief (dunland_captain / dunland_captain_early_flag)
-> the Uruk captains every other Yrch unit uses. Only units whose ownership has yrch and no Dunland-side faction.
Idempotent; binary I/O keeps CRLF."""
import os, re, shutil, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'unit_models'))
import modeldb

D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
SWAP = {'dunland_captain_early_flag': 'isengard_captain_early_flag', 'dunland_captain': 'IS_captain'}
p = os.path.join(D, 'export_descr_unit.txt')
if not os.path.exists(p + '.bak_yrch_officers_2026-12-06'):
    shutil.copy2(p, p + '.bak_yrch_officers_2026-12-06')
t = open(p, 'rb').read().decode('latin-1')

# every faction that owns a swapped unit must have a texture in the new officer models
mt = open(os.path.join(D, 'unit_models', 'battle_models.modeldb'), 'rb').read().decode('latin-1')
TEX = {}
for e in modeldb.parse(mt)[2]:
    TEX.setdefault(e['name'].lower(), {x[0] for x in e['tex']})

parts = re.split(r'(?m)(?=^type\s)', t)
changed = []
for i, b in enumerate(parts):
    own = re.search(r'(?m)^ownership[ \t]+([^\r\n;]*)', b)
    if not own:
        continue
    facs = [f.strip() for f in own.group(1).split(',')]
    if 'yrch' not in facs or 'dunland' in facs or not re.search(r'(?m)^officer\s+dunland_captain', b):
        continue
    for f in facs:
        for new in SWAP.values():
            assert f in TEX[new.lower()], (f, new)
    nb = re.sub(r'(?m)^(officer\s+)(dunland_captain_early_flag|dunland_captain)\b',
                lambda m: m.group(1) + SWAP[m.group(2)], b)
    parts[i] = nb
    changed.append(re.match(r'type\s+([^\r\n]*)', b).group(1).strip())
open(p, 'wb').write(''.join(parts).encode('latin-1'))
print('officers swapped on', changed)
