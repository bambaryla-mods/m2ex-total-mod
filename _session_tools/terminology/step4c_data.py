"""Step 4c (tool DATA files): the same single simultaneous mapping as step4c_tools.py (noldor -> galadhrim, eregion -> noldor)
for the json / tsv inputs and install manifests that live tools read. A token followed by '.' is a file name
(textures/eregion.texture) and is left alone. Converted files are listed in converted_data_files.txt and refused next time.
Staging snapshots (map/me_stage, me_build/guns_stage, prot_draft, unit_cards/_work, _cache_*) are history and not converted.
usage: python step4c_data.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
FILES = ['me_build/unit_templates.json', 'unit_cards/doubles.json', 'province_terrain.json', 'fixtures/refill_pre_owners.json',
         'me_roster_overrides.json', 'me_build/roster_plan.json', 'faction_moves_rehome2.json', 'me_build/me_protectorates_manifest.json',
         'me_build/guns_installed.json', 'me_build/head_swap.json', 'unit_models/flag_sources/factions/sources.tsv',
         'me_build/frozen_overrides_2026-11-24.json']
TOK = re.compile(r'(?<![A-Za-z0-9_])(noldor|eregion)(?![A-Za-z0-9_.])')
MAP = {'noldor': 'galadhrim', 'eregion': 'noldor'}
DONE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'converted_data_files.txt')
done = set(open(DONE).read().split('\n')) if os.path.exists(DONE) else set()
for rel in FILES:
    p = os.path.join(TOOLS, rel.replace('/', os.sep))
    if rel in done:
        print('  REFUSED (already converted):', rel)
        continue
    t, enc = load(p)
    new, n = TOK.subn(lambda m: MAP[m.group(1)], t)
    print(f'  {n:3d} tokens  {rel}')
    if APPLY and n:
        save(p, new, enc)
        done.add(rel)
if APPLY:
    open(DONE, 'w').write('\n'.join(sorted(x for x in done if x)))
print('applied' if APPLY else 'dry run')
