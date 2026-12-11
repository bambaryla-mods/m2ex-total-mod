import os, re, shutil
S2 = os.getcwd(); S1 = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools'
T = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools'
os.makedirs(T, exist_ok=True)
rows = []
for src, d in (('S2', S2), ('S1', S1)):
    for f in sorted(os.listdir(d)):
        if not f.endswith('.py'): continue
        p = os.path.join(d, f)
        txt = open(p, encoding='utf-8', errors='replace').read()
        m = re.match(r'\s*(?:r?"""|r?\'\'\')(.*?)(?:"""|\'\'\')', txt, re.S)
        purpose = (m.group(1).strip().split('\n')[0] if m else '').replace('|', '/')[:150]
        dst = os.path.join(T, ('' if src == 'S2' else 's1_') + f)
        if not os.path.exists(dst) or os.path.getmtime(p) > os.path.getmtime(dst): shutil.copy(p, dst)
        rows.append((src, f, purpose))
head = ('# Session tools index (regenerated 2026-10-21 night)\n\n'
        'Copies of every Python tool written for SS6.3. Originals: S2 = the session files folder e9dbdf01-5d6e-413e-9787-7b8576caf9a8/files, S1 = d916d803-d063-49f1-9418-8a60d54271da/files '
        '(helper libs edu.py, mdb.py, animdb.py ...), both in the old Copilot session-state folder; their paths now point here. '
        'Each generator has a dry run (default) and --apply; read TECHNICAL_NOTES.md first.\n\n| src | file | purpose |\n|---|---|---|\n')
with open(os.path.join(os.path.dirname(T), 'docs', 'SESSION_TOOLS_INDEX.md'), 'w', encoding='utf-8') as o:
    o.write(head)
    for r in rows: o.write('| %s | %s | %s |\n' % r)
print(len(rows), 'tools indexed')
