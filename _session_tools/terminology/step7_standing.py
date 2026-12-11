"""Step 7 fix: data/descr_faction_standing.txt still carried the pope's standing triggers. With the papal faction off the
map, the ones with a positive `TargetFactionType papal_states` condition logged "Condition eval: TargetFactionType:
faction not found" (18 times in the 30-turn soak). Removed: every trigger with a POSITIVE papal condition
(TargetFactionType / FactionType / DiplomaticStanceFromFaction papal_states): it can never be true again.
A trigger block runs from its `Trigger <name>` line to the line before the next `;----` separator / `Trigger` line.
NOT touched: triggers that only carry a `FactionStanding factions { papal_states } ...` effect (about 150). They raise no
log error; the effect lands on a faction that is not in the game (plan 4.2b: leave).
usage: python step7_standing.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, load, save

APPLY = '--apply' in sys.argv
P = os.path.join(DATA, 'descr_faction_standing.txt')
t, enc = load(P)
lines = t.split('\n')
starts = [i for i, l in enumerate(lines) if re.match(r'^\s*Trigger\s+\S+', l)]
PAPAL_COND = re.compile(r'^\s*(?:Condition|and)\s+(?!not\s)(?:TargetFactionType|FactionType|I_FactionType|DiplomaticStanceFromFaction)\s+papal_states\b')
EFFECT = re.compile(r'^\s*FactionStanding\b')
PAPAL_EFFECT = re.compile(r'^\s*FactionStanding\s+factions\s*\{\s*papal_states\s*\}')
drop, trim, kept_names = set(), set(), []
removed = []
for n, s in enumerate(starts):
    e = starts[n + 1] if n + 1 < len(starts) else len(lines)
    # the separator line (and blank lines) that introduce the NEXT trigger stay with the next trigger
    while e > s and (lines[e - 1].strip() == '' or lines[e - 1].lstrip().startswith(';')):
        e -= 1
    body = [l.split(';')[0] for l in lines[s:e]]
    effects = [l for l in body if EFFECT.match(l)]
    papal_effects = [l for l in effects if PAPAL_EFFECT.match(l)]
    cond = any(PAPAL_COND.match(l) for l in body)
    if cond:
        # also take this trigger's own separator line above it
        b = s
        if b > 0 and re.match(r'^\s*;-+\s*$', lines[b - 1]):
            b -= 1
        drop.update(range(b, e))
        removed.append(lines[s].split()[1])
out = [l for i, l in enumerate(lines) if i not in drop and i not in trim]
# a NEGATED papal condition (`Condition not TargetFactionType papal_states`) is always true now, but its evaluation still
# logs "faction not found" and may stop the trigger: the line goes, the trigger stays (0082b_F_Alliance_Declared).
NEG = re.compile(r'^(\s*)(Condition|and)\s+not\s+(?:TargetFactionType|FactionType|I_FactionType)\s+papal_states\b')
i, negated = 0, 0
while i < len(out):
    m = NEG.match(out[i].split(';')[0])
    if m:
        if m.group(2) == 'Condition':
            j = i + 1
            while j < len(out) and out[j].strip() == '':
                j += 1
            if j < len(out) and re.match(r'^\s*and\s', out[j]):
                out[j] = re.sub(r'^(\s*)and\s+', lambda k: m.group(1) + 'Condition ', out[j], count=1)
        del out[i]
        negated += 1
        continue
    i += 1
print('negated papal condition lines removed:', negated)
new = '\n'.join(out)
print('triggers', len(starts), '| removed', len(removed), '| papal effect line trimmed in', len(kept_names), kept_names[:8])
print('removed (first 12):', removed[:12])
left = [l for l in new.split('\n') if re.search(r'\bpapal_states\b', l.split(';')[0])]
print('papal_states left outside comments:', len(left), [x.strip()[:80] for x in left[:6]])
print('triggers left', len(re.findall(r'(?m)^\s*Trigger\s+\S+', new)))
if APPLY and new != t:
    save(P, new, enc)
print('applied' if APPLY else 'dry run')
