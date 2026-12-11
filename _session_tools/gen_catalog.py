"""Markdown catalogs of the ancillaries and traits (ANCILLARIES_CATALOG.md / TRAITS_CATALOG.md in the SS6.3 root).
Definitions come from the current files, the acquisition summaries from the ORIGINAL trigger files (snap_traitsrel, without the generated religion/slot copies).
usage: python gen_catalog.py"""
import re, os, collections
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
ROOT = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3'
D = ROOT + r'\data'
def load(p):
    b = open(p, 'rb').read(); return (b.decode('utf-16') if b[:2] == b'\xff\xfe' else b.decode('latin-1')).replace('\r\n', '\n')
def texts(p): return {m.group(1): m.group(2).strip().replace('\\n', ' ').replace('|', '/') for m in re.finditer(r'(?m)^\{([^}]*)\}\s*(.*)$', load(p))}
TA = texts(D + r'\text\export_ancillaries.txt'); TV = texts(D + r'\text\export_vnvs.txt')
anc = load(D + r'\export_descr_ancillaries.txt'); trt = load(D + r'\export_descr_character_traits.txt')
anc0 = load(F2 + r'\snap_traitsrel\export_descr_ancillaries.txt'); trt0 = load(F2 + r'\snap_traitsrel\export_descr_character_traits.txt')
def eff(lines):
    out = []
    for l in lines:
        m = re.match(r'\s*Effect\s+(\w+)\s+(-?\d+)', l)
        if m: out.append('%s %+d' % (m.group(1), int(m.group(2))))
    return ', '.join(out)
def cond_summary(cond):
    parts = []
    f = re.findall(r'(?<!not )FactionType\s+(\w+)', cond); r = re.findall(r'(?<!not )(?:Character|Faction)?Religion\s+(\w+)', cond)
    st = re.findall(r'(?:SettlementName|I_SettlementOwner)\s*=?\s*(\w+)', cond); a = re.findall(r'AgentType\s*=\s*(\w+)', cond)
    if f: parts.append('faction ' + '/'.join(sorted(set(f))))
    if r: parts.append('religion ' + '/'.join(sorted(set(r))))
    if st: parts.append('towns ' + ', '.join(sorted(set(st))[:4]) + (' (+%d)' % (len(set(st)) - 4) if len(set(st)) > 4 else ''))
    if a: parts.append('agent ' + '/'.join(sorted(set(a))))
    if re.search(r'IsFactionLeader', cond): parts.append('faction leader')
    for k in ('Piety', 'Command', 'Loyalty', 'Authority', 'Influence', 'Management', 'Chivalry', 'Dread', 'Law'): pass
    return '; '.join(parts)
# ---- ancillaries
trig_a = collections.defaultdict(list)
for g in re.split(r'(?m)^(?=Trigger\s)', anc0)[1:]:
    cond = g.split('AcquireAncillary')[0]; cs = cond_summary(cond)
    for m in re.finditer(r'AcquireAncillary\s+(\S+)\s+chance\s+(\d+)', g): trig_a[m.group(1)].append((cs, int(m.group(2))))
rows = []
for g in re.split(r'(?m)^(?=Ancillary\s)', anc)[1:]:
    name = re.match(r'Ancillary\s+(\S+)', g).group(1)
    typ = (re.search(r'\n\s*Type\s+(\S+)', g) or [None, ''])[1]; tr = (re.search(r'\n\s*Transferable\s+(\d)', g) or [None, ''])[1]
    disp = TA.get(name, ''); how = trig_a.get(name, [])
    acq = ' / '.join(sorted({(c or 'any') + ' (%d%%)' % ch for c, ch in how}))[:230] if how else '-'
    rows.append((name, disp, typ, 'yes' if tr == '1' else 'no', eff(g.split('\n')), acq))
with open(ROOT + r'\docs\ANCILLARIES_CATALOG.md', 'w', encoding='utf-8') as o:
    o.write('# Ancillaries (%d)\n\nGenerated from `export_descr_ancillaries.txt` / `export_ancillaries.txt`; "How acquired" summarises the original triggers (faction / religion / towns / agent, chance per test).\n\n' % len(rows))
    o.write('| Name | Display name | Type | Transferable | Effects | How acquired |\n|---|---|---|---|---|---|\n')
    for r in rows: o.write('| %s |\n' % ' | '.join(x.replace('|', '/') for x in r))
# ---- traits
trig_t = collections.defaultdict(list)
for g in re.split(r'(?m)^(?=Trigger\s)', trt0)[1:]:
    cond = g.split('Affects')[0]; cs = cond_summary(cond)
    for m in re.finditer(r'Affects\s+(\S+)\s+(-?\d+)\s+Chance\s+(\d+)', g): trig_t[m.group(1)].append((cs, int(m.group(2)), int(m.group(3))))
trows = []
for g in re.split(r'(?m)^(?=Trait\s)', trt)[1:]:
    name = re.match(r'Trait\s+(\S+)', g).group(1); ch = (re.search(r'\n\s*Characters\s+([^\n]+)', g) or [None, ''])[1].strip()
    lv = re.split(r'(?m)^\s*Level\s+', g)[1:]; lnames = []; last = ''
    for L in lv:
        ln = L.split('\n')[0].strip(); lnames.append(TV.get(ln, ln) or ln)
        last = eff(L.split('\n'))
    how = trig_t.get(name, []); fs = collections.Counter(c for c, _, _ in how if c)
    acq = '%d triggers' % len(how) + (': ' + ' / '.join('%s' % c for c, _ in fs.most_common(2)) if fs else '') if how else '-'
    trows.append((name, ch, ' > '.join(lnames[:6]) + (' ...' if len(lnames) > 6 else ''), str(len(lv)), last, acq[:200]))
with open(ROOT + r'\docs\TRAITS_CATALOG.md', 'w', encoding='utf-8') as o:
    o.write('# Traits (%d)\n\nGenerated from `export_descr_character_traits.txt` / `export_vnvs.txt`. "Top-level effects" = effects of the strongest level; "How gained" summarises the original triggers.\n\n' % len(trows))
    o.write('| Name | Applies to | Levels (display names) | # | Top-level effects | How gained |\n|---|---|---|---|---|---|\n')
    for r in trows: o.write('| %s |\n' % ' | '.join(x.replace('|', '/') for x in r))
print(len(rows), 'ancillaries,', len(trows), 'traits')
