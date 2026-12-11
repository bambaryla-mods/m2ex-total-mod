"""Step 4c (tools): convert faction ids in _session_tools/**/*.py with ONE simultaneous mapping
    noldor -> galadhrim      eregion -> noldor
so no token is ever renamed twice. Each converted file gets a marker line; a file that carries the marker is refused.
Lines where `noldor` already means the new Noldor (a ruleset / gun-people key, not the Galadhrim faction id) keep that
token and only get eregion -> noldor: see KEEP.
usage: python step4c_tools.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
MARK = '# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.'
TOK = re.compile(r'(?<![A-Za-z0-9_])(noldor|eregion)(?![A-Za-z0-9_])')
MAP = {'noldor': 'galadhrim', 'eregion': 'noldor'}
SKIP_FILES = {'rename_lib.py'}                      # its two hits are the 2026-12-04 warning comment
KEEP = {                                             # file -> substrings of lines where `noldor` is not the Galadhrim faction id
    'guns_people.py': ['("noldor",   "Noldor",'],
    'guns_plan.py': ['"noldor": "gold"'],
    'guns_tests.py': ['"rhun", "isengard", "noldor", "lindon"'],
    'test_me_guns.py': ['"rhun", "isengard", "noldor", "lindon"'],
    'gen_realms.py': ['"eregion": ("noldor", "Noldor")'],
    'test_me_realm_stems.py': ['("noldor", "tribes", "horde", "norse")', '(("noldor", ["Vanguard"'],
}
total = files = 0
for p in scope_files('tools'):
    name = os.path.basename(p)
    if name in SKIP_FILES:
        continue
    t, enc = load(p)
    if not TOK.search(t):
        continue
    if MARK in t:
        print('  REFUSED (already converted):', os.path.relpath(p, TOOLS))
        continue
    nl = '\r\n' if '\r\n' in t else '\n'
    out, n, kept = [], 0, 0
    for ln in t.split('\n'):
        if TOK.search(ln):
            keep = any(k in ln for k in KEEP.get(name, []))
            def f(m):
                global total
                if keep and m.group(1) == 'noldor':
                    return m.group(0)
                return MAP[m.group(1)]
            new = TOK.sub(f, ln)
            kept += keep
            n += new != ln
            ln = new
        out.append(ln)
    new = '\n'.join(out)
    if name == 'gen_realms.py':
        a = '("noldor", "Eregion", "Eregionu", "srodziemie", ["noldor"])'
        assert new.count(a) == 1, 'dominion row'
        new = new.replace(a, '("noldor", "Noldor", "Noldoru", "srodziemie", ["noldor"])')      # owner 2026-12-04: the dominion is "Noldor"
    new = new.rstrip('\r\n') + nl + MARK + nl
    files += 1
    total += n
    print(f'  {n:3d} lines  kept-noldor lines {kept}  {os.path.relpath(p, TOOLS)}')
    if APPLY:
        save(p, new, enc)
print('applied' if APPLY else 'dry run', files, 'files,', total, 'lines')
