"""Step 5 (tools): religion ids in _session_tools/*.py
    catholic -> orcish   orthodox -> elvish   islam -> eneidain   pagan -> southron
Whole-word swap in the listed tools (the ones that write or match religion ids in live data). Each converted file gets a
marker line; a file that carries the marker is refused.
Not converted on purpose:
  gen_traits_rel.py   one-shot converter whose whole subject is the ORIGINAL Stainless Steel tokens; it gets a warning line
  gen_ai_db_ex.py     its only hit is the history comment written on 2026-12-04
usage: python step5_tools.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
MARK = '# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.'
WARN = '# terminology-2026-12: religion ids were renamed on 2026-12-04 (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). This one-shot tool speaks of the OLD ids and must not be run again.'
MAP = {'catholic': 'orcish', 'orthodox': 'elvish', 'islam': 'eneidain', 'pagan': 'southron'}
TOK = re.compile(r'(?<![A-Za-z0-9_])(' + '|'.join(MAP) + r')(?![A-Za-z0-9_])')
FILES = ['add_angmari.py', 'adunaim_batch.py', 'comments_batch2.py', 'da_campaign.py', 'dc_campaign.py', 'dcfac_config.py',
         'dwarf_campaign.py', 'gen_merc_rework.py', 'gen_realms.py', 'gen_surges.py', 'make_mu_campaign.py', 'mixspecs.py',
         'mu_campaign.py', 'poland_only.py', 'region_religions.py', 's1_dwarf_campaign.py', 's1_mixspecs.py', 's1_poland_only.py',
         'tanarukk_recruit.py', 'waste_settlement.py']
WARN_FILES = ['gen_traits_rel.py']
total = 0
for name in FILES:
    p = os.path.join(TOOLS, name)
    t, enc = load(p)
    if MARK in t:
        print('  REFUSED (already converted):', name)
        continue
    nl = '\r\n' if '\r\n' in t else '\n'
    new, n = TOK.subn(lambda m: MAP[m.group(1)], t)
    assert n, name
    new = new.rstrip('\r\n') + nl + MARK + nl
    total += n
    print(f'  {n:3d} tokens  {name}')
    if APPLY:
        save(p, new, enc)
for name in WARN_FILES:
    p = os.path.join(TOOLS, name)
    t, enc = load(p)
    if WARN in t:
        continue
    nl = '\r\n' if '\r\n' in t else '\n'
    print('  warning line ', name)
    if APPLY:
        save(p, t.rstrip('\r\n') + nl + WARN + nl, enc)
print('applied' if APPLY else 'dry run', total, 'tokens')
