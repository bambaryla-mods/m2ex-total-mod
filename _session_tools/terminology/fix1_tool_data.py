"""Review fix 1 + 2 (2026-12-04): tool data that stores modeldb text.
step4c_data.py swapped the id tokens blindly. modeldb strings carry a length prefix ("6 noldor"), so the stored text in
me_build/head_swap.json and me_build/me_protectorates_manifest.json became malformed ("6 galadhrim"); a rerun of
me_protectorates.py / head_swap.py --revert would splice that into battle_models.modeldb.
  A. the two json files are rebuilt from their pre-migration backup with a LENGTH-AWARE conversion
     (only if the current file is exactly what the blind conversion produced - nothing else has written it since);
     the manifest's hr_before / hr_after hidden-resource lists get `slot_denmark` (the hidden resource `noldor` was renamed
     to that in step 3a, it never became `galadhrim`)
  B. me_build/guns_stage/*.json|txt|md (read by guns_install.py) was not converted at all while guns_installed.json was:
     converted now with the same length-aware mapping, so a reinstall gives the Galadhrim guns to `galadhrim`.
One simultaneous mapping: noldor -> galadhrim, eregion -> noldor. A token followed by '.' is a file name and stays.
usage: python fix1_tool_data.py [--apply]"""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, BACKUP, load, save

APPLY = '--apply' in sys.argv
TOK = re.compile(r'(?<![A-Za-z0-9_])(noldor|eregion)(?![A-Za-z0-9_.])')
MAP = {'noldor': 'galadhrim', 'eregion': 'noldor'}
# the number may follow a JSON escape (the two characters backslash + n / r) or any non-word character
PRE = r'(?:(?<=\\n)|(?<=\\r)|(?<![A-Za-z0-9_.\\]))'
# a length-prefixed modeldb string ("<n> <token>") OR a bare id token; one pass, so nothing is mapped twice
BOTH = re.compile(PRE + r'(\d+) ([^\s"\\]+)|' + TOK.pattern)
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'converted_data_files.txt')


def swap(s):
    return TOK.sub(lambda k: MAP[k.group(1)], s)


def convert(t):
    fixed = [0]

    def rep(m):
        if m.group(1) is None:
            return MAP[m.group(3)]
        n, tok = int(m.group(1)), m.group(2)
        new = swap(tok)
        if new != tok and n == len(tok):
            fixed[0] += 1
            return '%d %s' % (len(new), new)
        return m.group(1) + ' ' + new
    return BOTH.sub(rep, t), fixed[0]


def bad_prefixes(t):
    """length-prefixed tokens that contain a faction id and whose prefix is wrong"""
    out = []
    for m in re.finditer(PRE + r'(\d+) ([^\s"\\]+)', t):
        tok = m.group(2)
        if re.fullmatch(r'(?:galadhrim|noldor|eregion)', tok) and int(m.group(1)) != len(tok) and int(m.group(1)) in (6, 7, 9):
            out.append(m.group(0))
    return out


# A. the two converted json files
for rel in ('me_build/head_swap.json', 'me_build/me_protectorates_manifest.json'):
    p = os.path.join(TOOLS, rel.replace('/', os.sep))
    bak = os.path.join(BACKUP, '_session_tools', rel.replace('/', os.sep))
    cur, enc = load(p)
    old, _ = load(bak)
    blind = swap(old)
    new, n = convert(old)
    if rel.endswith('manifest.json'):
        # hidden-resource lists: the hidden resource noldor -> slot_denmark (step 3a)
        def hr(m):
            return re.sub(r'(?<![A-Za-z0-9_])galadhrim(?![A-Za-z0-9_])', 'slot_denmark', m.group(0))
        new, k = re.subn(r'"hr_(?:before|after)"\s*:\s*"[^"]*"', hr, new)
        print('   hr lists seen:', k)
    json.loads(new)
    state = 'current == blind conversion' if cur == blind else ('already fixed' if cur == new else 'CHANGED SINCE - not touched')
    print(f'A  {rel}: {n} length prefixes fixed | bad prefixes now {len(bad_prefixes(cur))} -> {len(bad_prefixes(new))} | {state}')
    if APPLY and cur == blind:
        save(p, new, enc)

# B. the guns stage
STAGE = os.path.join(TOOLS, 'me_build', 'guns_stage')
done = set(open(MARK).read().split('\n')) if os.path.exists(MARK) else set()
for name in sorted(os.listdir(STAGE)):
    p = os.path.join(STAGE, name)
    rel = 'me_build/guns_stage/' + name
    if not os.path.isfile(p) or not name.lower().endswith(('.json', '.txt', '.md')):
        continue
    if rel in done:
        print('B  already converted:', rel)
        continue
    t, enc = load(p)
    new, n = convert(t)
    hits = len(TOK.findall(t))
    if new == t:
        continue
    if name.endswith('.json'):
        json.loads(new)
    print(f'B  {rel}: {hits} tokens, {n} length prefixes | bad prefixes after: {len(bad_prefixes(new))}')
    if APPLY:
        save(p, new, enc)
        done.add(rel)
if APPLY:
    open(MARK, 'w').write('\n'.join(sorted(x for x in done if x)))
print('applied' if APPLY else 'dry run')
