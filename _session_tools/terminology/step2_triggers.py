"""Step 2 (traits / ancillaries): triggers that test for the removed papal faction.
A trigger with a POSITIVE papal condition can never fire and logs "GeneralFoughtFaction: faction not found" at every
battle, so the whole trigger goes. A NEGATED papal condition is always true, so only that line goes.
Trait and ancillary definitions are not touched (ancillaries, and probably traits, are saved by position).
usage: python step2_triggers.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
FAC = 'papal_states'
POS = re.compile(r'(?i)^\s*(Condition|and)\s+(GeneralFoughtFaction\s+%s\b|FactionType\s+%s\b|I_SettlementOwner\s+\S+\s*=\s*%s\b|'
                 r'I_NumberOfSettlements\s+%s\b|I_EventCounter\s+Ceased_%s\b|TargetFactionType\s+%s\b)' % ((FAC,) * 6))
NEG = re.compile(r'(?i)^\s*and\s+not\s+(GeneralFoughtFaction\s+%s\b|FactionType\s+%s\b|I_SettlementOwner\s+\S+\s*=\s*%s\b|'
                 r'I_NumberOfSettlements\s+%s\b|TargetFactionType\s+%s\b)' % ((FAC,) * 5))

for name in ('export_descr_character_traits.txt', 'export_descr_ancillaries.txt'):
    p = os.path.join(DATA, name)
    t, enc = load(p)
    lines = t.split('\n')
    starts = [i for i, l in enumerate(lines) if re.match(r'Trigger\s+\S', l)]
    assert starts, name
    out = lines[:starts[0]]
    gone, trimmed = [], 0
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else len(lines)
        chunk = lines[s:e]
        if any(POS.match(l) for l in chunk):
            gone.append(chunk[0].strip())
            continue
        keep = [l for l in chunk if not NEG.match(l)]
        trimmed += len(chunk) - len(keep)
        out += keep
    new = '\n'.join(out)
    left = [l.strip() for l in out[starts[0]:] if re.search(r'(?i)\b%s\b' % FAC, l) and not re.match(r'(?i)\s*(Affects|Trigger)\b', l)]
    print(name, '| triggers removed', len(gone), '| negated conditions removed', trimmed, '| papal lines left in the trigger part', len(left))
    for g in gone:
        print('    -', g)
    for l in left[:10]:
        print('    left:', l)
    if APPLY and new != t:
        save(p, new, enc)
print('applied' if APPLY else 'dry run')
