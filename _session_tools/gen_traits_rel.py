"""Traits / ancillaries revision, steps 1+2 (PROPOSAL_traits_ancillaries_2026-10-21.md; user decisions):
 religion logic:  catholic-logic = polish, imperial, european (the internal token `catholic` = the orcs now follows ISLAM logic) | islam-logic = islam, catholic(orcs), rhun
                  orthodox-logic = orthodox, northmen, dwarves | pagan-logic = pagan, beastmen, evil
   - a trigger with a POSITIVE religion atom (CharacterReligion / FactionReligion / Religion X) is kept for the first religion of the group and copied (name + _rlN) for the others;
   - a NEGATIVE atom (`not ... X`) gets `and not ...` lines for the other religions of the group (for `catholic` the old token is replaced by polish / imperial / european).
 slots: every trigger with `FactionType norway` is copied for `svarta` (the dwarves' new slot), `FactionType cumans` for `daemon` (Hell Host) - names with the slot in them are renamed.
Works from the ORIGINAL files kept in snap_traitsrel (taken on the first apply), so it is re-runnable. usage: python gen_traits_rel.py [--apply]"""
import re, sys, os, shutil, itertools
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'traits': SS + r'\export_descr_character_traits.txt', 'anc': SS + r'\export_descr_ancillaries.txt'}
SNAP = F2 + r'\snap_traitsrel'
GROUP = {'catholic': ['polish', 'imperial', 'european'], 'islam': ['islam', 'catholic', 'rhun'], 'orthodox': ['orthodox', 'northmen', 'dwarves'], 'pagan': ['pagan', 'beastmen', 'evil']}
SLOTS = {'norway': 'svarta', 'cumans': 'daemon'}
ATOM = re.compile(r'^(?P<pre>\s*(?:Condition|and)\s+)(?P<neg>not\s+)?(?P<kind>CharacterReligion|FactionReligion|Religion)\s+(?P<rel>\w+)(?P<post>[^\r\n]*)$', re.I)
EFF = re.compile(r'^\s*(Affects|AcquireAncillary|ExcludeAncillary|Remove\w*|Set\w+)\b', re.I)
stats = {'positive triggers': 0, 'copies (religion)': 0, 'negative atoms extended': 0, 'multi-positive triggers': 0, 'slot copies': 0}
def split_blocks(t):
    parts = re.split(r'(?m)^(?=Trigger\s)', t); return parts[0], parts[1:]
def cond_span(lines):
    s = next((i for i, l in enumerate(lines) if re.match(r'^\s*Condition\b', l)), None)
    if s is None: return None
    e = next((i for i in range(s + 1, len(lines)) if EFF.match(lines[i])), len(lines)); return s, e
def religion_variants(block):
    nl = '\r\n' if '\r\n' in block else '\n'; lines = block.split(nl); sp = cond_span(lines)
    if sp is None: return [block]
    s, e = sp; out_lines = []; pos_idx = []
    for i in range(s, e):
        m = ATOM.match(lines[i])
        if m and m.group('rel').lower() in GROUP and (m.group('neg') is None or True):
            rel = m.group('rel').lower()
            if m.group('neg'):
                extra = GROUP[rel][1:] if rel != 'catholic' else GROUP['catholic']
                first = [] if rel == 'catholic' else [lines[i]]
                if rel == 'catholic': first = []
                out_lines.append(first + [m.group('pre').replace('Condition', 'and', 1) + 'not ' + m.group('kind') + ' ' + x for x in extra]); stats['negative atoms extended'] += 1
                if rel == 'catholic' and lines[i].lstrip().lower().startswith('condition'):      # keep a valid first line
                    out_lines[-1][0] = lines[i].replace(m.group('neg') + m.group('kind') + ' ' + m.group('rel'), 'not ' + m.group('kind') + ' ' + GROUP['catholic'][0]); out_lines[-1][1:] = [m.group('pre').replace('Condition', 'and', 1) + 'not ' + m.group('kind') + ' ' + x for x in GROUP['catholic'][1:]]
                continue
            pos_idx.append((len(out_lines), i, m, rel)); out_lines.append(None); continue
        out_lines.append([lines[i]])
    if not pos_idx:
        new = lines[:s] + [x for grp in out_lines for x in grp] + lines[e:]; return [nl.join(new)]
    stats['positive triggers'] += 1
    if len(pos_idx) > 1: stats['multi-positive triggers'] += 1
    variants = []
    for combo in itertools.product(*[GROUP[r][:] for _, _, _, r in pos_idx]):
        ol = list(out_lines)
        for (k, i, m, rel), tok in zip(pos_idx, combo):
            ol[k] = [m.group('pre') + m.group('kind') + ' ' + tok + m.group('post')]
        variants.append(lines[:s] + [x for grp in ol for x in grp] + lines[e:])
    res = []
    for n, v in enumerate(variants):
        b = nl.join(v)
        if n:
            b = re.sub(r'^(Trigger\s+)(\S+)', lambda q: q.group(1) + q.group(2) + '_rl%d' % n, b, count=1); stats['copies (religion)'] += 1
        res.append(b)
    return res
def slot_copies(block, a, b):
    if not re.search(r'(?i)FactionType\s+' + a + r'\b', block): return []
    nb = re.sub(r'(?i)(FactionType\s+)' + a + r'\b', r'\g<1>' + b, block)
    nb = re.sub(r'^(Trigger\s+)(\S+)', lambda q: q.group(1) + (q.group(2).replace(a, b) if a in q.group(2) else q.group(2) + '_' + b), nb, count=1)
    stats['slot copies'] += 1; return [nb]
def process(t):
    head, blocks = split_blocks(t); out = [head]
    for blk in blocks:
        variants = religion_variants(blk); allv = []
        for v in variants:
            allv.append(v)
            for a, b in SLOTS.items(): allv += slot_copies(v, a, b)
        out += allv
    return ''.join(out)
def rd(p):
    b = open(p, 'rb').read(); return b, (b.decode('utf-16') if b[:2] == b'\xff\xfe' else b.decode('latin-1'))
res = {}
for k, p in FILES.items():
    src = SNAP + '\\' + os.path.basename(p) if os.path.exists(SNAP + '\\' + os.path.basename(p)) else p
    raw, t = rd(src); res[k] = (raw, process(t))
print(stats)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    d = SNAP + '\\' + os.path.basename(p)
    if not os.path.exists(d): shutil.copy(p, d)
    raw, t = res[k]
    open(p, 'wb').write((b'\xff\xfe' + t.encode('utf-16-le')) if raw[:2] == b'\xff\xfe' else t.encode('latin-1'))
print('APPLIED')
# terminology-2026-12: religion ids were renamed on 2026-12-04 (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). This one-shot tool speaks of the OLD ids and must not be run again.
