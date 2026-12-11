"""B2 dry run: report which unit display names would change, per owning faction. Writes rename_units_report.md in this folder."""
import re, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from rename_lib import *
text, enc = read_text('export_units.txt')
lines = text.splitlines()
names = {}
for ln in lines:
    m = re.match(r'\{([^}]+)\}(.*)$', ln)
    if m and not re.search(r'_descr(_short)?$', m.group(1)): names[m.group(1)] = m.group(2)
units = edu_units()
by_dict = {}
for t, u in units.items():
    if u['dict']: by_dict.setdefault(u['dict'], []).append((t, u['owners']))
rows = {}; unowned = []
for k, nm in names.items():
    own = sorted({o for _, os_ in by_dict.get(k, []) for o in os_})
    hits = {f: re.sub('|'.join('(?:%s)' % p for p in FACTIONS[f][2]), '', nm) != nm for f in FACTIONS if own and f in own}
    for f in own:
        if f in FACTIONS:
            new = nm
            for pat, rep in FACTIONS[f][2].items(): new = re.sub(pat, rep, new)
            if new != nm: rows.setdefault(f, []).append((k, nm, new, own))
    # names that mention an old term but are not owned by that faction
    for f, (_, _, mp) in FACTIONS.items():
        for pat in mp:
            if pat in (r'\bOrcs\b', r'\bOrc\b', r'\bGoblins\b', r'\bGoblin\b', r'\bElves\b', r'\bElf\b', r'\bElven\b', r'\bDwarves\b', r'\bDwarf\b', r'\bDwarven\b', r'\bUruks\b', r'\bUruk\b', r'\bUruk-Hai\b', r'\bOrks\b', r'\bOrk\b'): continue
            if re.search(pat, nm) and f not in own: unowned.append((k, nm, f, own))
out = ['# B2 unit-name rename report (dry run)\n']
for f, rs in rows.items():
    out.append('\n## %s (%s -> %s): %d units\n' % (f, FACTIONS[f][0], FACTIONS[f][1], len(rs)))
    for k, a, b, own in rs: out.append('- `%s`: %s -> **%s**   (owners: %s)\n' % (k, a, b, ', '.join(own)))
out.append('\n## names containing a faction name but not owned by that faction (need a decision)\n')
for k, nm, f, own in unowned: out.append('- `%s`: %s  [term of %s; owners: %s]\n' % (k, nm, f, ', '.join(own) or 'none'))
out.append('\n## goatmen unit names\n')
for old, new in GOAT.items():
    hit = [k for k, n in names.items() if n == old]
    out.append('- %s -> %s  (keys: %s)\n' % (old, new, ', '.join(hit) or 'NOT FOUND'))
open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\rename_units_report.md', 'w', encoding='utf-8').write(''.join(out))
print({f: len(r) for f, r in rows.items()}, 'unowned-term hits:', len(unowned), '| names:', len(names), '| encoding', enc)
