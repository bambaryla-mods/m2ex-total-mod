import re, sys, os, shutil, collections
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SNAP = F + r'\snap_strat'
APPLY = '--apply' in sys.argv
SS = B + r'\SS6.3\data'
if '--restore' in sys.argv:
    for n, p in (('chars', SS + r'\descr_character.txt'), ('dms', SS + r'\descr_model_strat.txt')): shutil.copy(SNAP + '\\' + n, p)
    for line in open(SNAP + r'\added.txt', encoding='utf-8').read().split('\n'):
        if line and os.path.exists(line): os.remove(line)
    print('restored'); sys.exit(0)
def rd(p): return open(p, 'rb').read().decode('latin-1')

def parse_chars(mod):
    t = rd(B + '\\' + mod + r'\data\descr_character.txt').split('\n')
    cur = fac = None; d = collections.OrderedDict()
    for l in t:
        s = l.split(';')[0].strip()
        m = re.match(r'^type\s+(.+)$', s)
        if m: cur = m.group(1).strip(); fac = None; continue
        m = re.match(r'^faction\s+(\S+)$', s)
        if m and cur: fac = m.group(1); d[(cur, fac)] = []; continue
        m = re.match(r'^strat_model\s+(\S+)', s)
        if m and fac: d[(cur, fac)].append(m.group(1))
    return d
def parse_dms(mod):
    t = rd(B + '\\' + mod + r'\data\descr_model_strat.txt').split('\n')
    blocks = collections.OrderedDict(); order = []; cur = None; head = []
    for l in t:
        m = re.match(r'^type\s+(\S+)', l)
        if m: cur = m.group(1); blocks[cur.lower()] = [cur, [l]]; continue
        if cur is None: head.append(l)
        else: blocks[cur.lower()][1].append(l)
    return head, blocks
TA, DC, SC = parse_chars('Third_Age_3'), parse_chars('Divide_and_Conquer'), parse_chars('SS6.3')
Th, TB = parse_dms('Third_Age_3'); Dh, DB = parse_dms('Divide_and_Conquer'); Sh, SB = parse_dms('SS6.3')
DWARF = ('hungary', 'norway')
ALIAS = {'denmark': 'saxons', 'cumans': 'dunland'}
want = collections.OrderedDict()   # (type,fac) -> (src, [names])
for k in SC:
    t, f = k
    if f == 'poland': continue
    if f in DWARF:
        if t in ('named character', 'general', 'spy', 'diplomat') and DC.get(k): want[k] = ('D', DC[k])
    elif f == 'moors':
        if t == 'diplomat' and DC.get(k): want[k] = ('D', DC[k])
        elif TA.get(k): want[k] = ('T', TA[k])
    elif f in ALIAS and TA.get((t, ALIAS[f])): want[k] = ('T', TA[(t, ALIAS[f])])
    elif TA.get(k): want[k] = ('T', TA[k])
print('character keys to rewrite:', len(want))
# model -> factions needing it, preferred source
need = collections.OrderedDict()
for (t, f), (src, names) in want.items():
    for n in names:
        e = need.setdefault(n.lower(), {'name': n, 'facs': set(), 'src': set()}); e['facs'].add(f); e['src'].add(src)
def tex_lines(b): return [(i, re.match(r'^texture\s+(\S+?),\s*(\S+)', l)) for i, l in enumerate(b)]
added_blocks = []; ensured = 0; missing_src = []
new_SB = collections.OrderedDict((k, [v[0], list(v[1])]) for k, v in SB.items())
for key, e in need.items():
    srcs = []
    if 'D' in e['src']: srcs.append(DB)
    srcs += [TB, DB]
    srcblk = next((s[key] for s in srcs if key in s), None)
    dcblk = DB.get(key)
    if key not in new_SB:
        if not srcblk: missing_src.append(e['name']); continue
        new_SB[key] = [srcblk[0], list(srcblk[1])]; added_blocks.append(key)
    blk = new_SB[key][1]
    have = {m.group(1) for i, m in tex_lines(blk) if m}
    for f in sorted(e['facs']):
        if f in have: continue
        pick = None
        for sb in (dcblk if 'D' in e['src'] else None, srcblk, dcblk):
            if sb:
                for i, m in tex_lines(sb[1]):
                    if m and m.group(1) == f: pick = sb[1][i]; break
                    if m and ALIAS.get(f) == m.group(1) and not pick: pick = re.sub(r'^(texture\s+)\S+?,', lambda x: x.group(1) + f + ',', sb[1][i], 1)
            if pick: break
        if not pick:
            for i, m in tex_lines(blk):
                if m: pick = re.sub(r'^(texture\s+)\S+?,', lambda x: x.group(1) + f + ',', blk[i], 1); break
        if not pick: continue
        last = max(i for i, m in tex_lines(blk) if m)
        blk.insert(last + 1, pick); ensured += 1
print('new descr_model_strat blocks:', len(added_blocks), '| texture lines added:', ensured, '| models without a source:', missing_src)
# assets
assets = set()
for key in need:
    if key not in new_SB: continue
    for l in new_SB[key][1]:
        m = re.match(r'^(texture\s+\S+?,|model_flexi\w*|shadow_model_flexi\w*|model_sprite\w*)\s*(\S+\.\w+)', l, re.I)
        if m and '/' in m.group(2): assets.add(m.group(2).replace('/', '\\'))
def find(rel):
    for mod in ('SS6.3', 'Third_Age_3', 'Divide_and_Conquer', 'SS6bkp'):
        for r in (rel, rel + '.dds'):
            p = B + '\\' + mod + r'\data\\' + r
            if os.path.exists(p): return mod, p
    return None, None
copy = []; lost = []
for rel in sorted(assets):
    targ = SS + '\\' + rel
    for r, tg in ((rel, targ), (rel + '.dds', targ + '.dds')):
        if os.path.exists(tg): continue
        got = None
        for mod in ('Third_Age_3', 'Divide_and_Conquer', 'SS6bkp'):
            p = B + '\\' + mod + r'\data' + '\\' + r
            if os.path.exists(p): got = p; break
        if got: copy.append((got, tg))
        elif r == rel: lost.append(rel)
print('assets referenced:', len(assets), '| files to copy:', len(copy), '| missing everywhere:', lost[:12], len(lost))
# skeletons
sk_have = {re.match(r'^skeleton\s+(\S+)', l).group(1) for v in SB.values() for l in v[1] if re.match(r'^skeleton\s+(\S+)', l)}
sk_new = {re.match(r'^skeleton\s+(\S+)', l).group(1) for k in added_blocks for l in new_SB[k][1] if re.match(r'^skeleton\s+(\S+)', l)}
print('new skeletons not seen in SS6.3 dms:', sk_new - sk_have)
# descr_character rewrite
raw = rd(SS + r'\descr_character.txt').split('\n')
out = []; cur = fac = None; i = 0; nrew = 0
while i < len(raw):
    l = raw[i]; s = l.split(';')[0].strip()
    m = re.match(r'^type\s+(.+)$', s)
    if m: cur = m.group(1).strip(); fac = None
    m = re.match(r'^faction\s+(\S+)$', s)
    if m: fac = m.group(1)
    if re.match(r'^strat_model\b', s) and (cur, fac) in want:
        eol = '\r' if l.endswith('\r') else ''
        j = i
        while j < len(raw) and re.match(r'^\s*strat_model\b', raw[j]): j += 1
        for n in want[(cur, fac)][1]: out.append('\t\tstrat_model\t\t' + n + eol)
        nrew += 1; i = j; continue
    out.append(l); i += 1
print('descr_character blocks rewritten:', nrew)
dms = Sh + []
txt = '\n'.join(Sh + ['\n'.join(v[1]) for v in new_SB.values()]) if False else None
parts = list(Sh)
for k, v in new_SB.items():
    parts += v[1]
dms_out = '\n'.join(parts)
pc = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
really = [r for r in lost if 'data/' + r.lower().replace('\\', '/') not in pc and 'data/' + r.lower().replace('\\', '/') + '.dds' not in pc and not os.path.exists(SS + '\\' + r + '.dds') and not any(os.path.exists(B + '\\' + m + r'\data' + '\\' + r + '.dds') for m in ('Third_Age_3','Divide_and_Conquer','SS6bkp'))]
print('missing and NOT in vanilla packs:', len(really), really[:20])

if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\chars'):
    shutil.copy(SS + r'\descr_character.txt', SNAP + r'\chars'); shutil.copy(SS + r'\descr_model_strat.txt', SNAP + r'\dms')
for a, tg in copy:
    os.makedirs(os.path.dirname(tg), exist_ok=True); shutil.copy(a, tg)
prev = open(SNAP + r'\added.txt', encoding='utf-8').read().split('\n') if os.path.exists(SNAP + r'\added.txt') else []
open(SNAP + r'\added.txt', 'w', encoding='utf-8').write('\n'.join([x for x in prev if x] + [tg for a, tg in copy]))
open(SS + r'\descr_character.txt', 'wb').write('\n'.join(out).encode('latin-1'))
open(SS + r'\descr_model_strat.txt', 'wb').write(dms_out.encode('latin-1'))
print('APPLIED')
