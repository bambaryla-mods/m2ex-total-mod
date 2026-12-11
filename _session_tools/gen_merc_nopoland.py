"""Poland hires only the mixed (European) regiments, and ONLY Poland can hire them (`religions { polish }`): every non-European merc line loses `polish` from its religions clause, and clause-less lines
(open to everyone) get an explicit clause naming every religion except polish. Run AFTER gen_merc_pools.py.
usage: python gen_merc_nopoland.py [--apply]   (backup: descr_mercenaries.txt.pre_nopoland.bak)"""
import re, sys, shutil
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
P = SS + r'\world\maps\campaign\imperial_campaign\descr_mercenaries.txt'
REL = open(SS + r'\descr_religions.txt', 'rb').read().decode('latin-1').replace('\r', '')
ALL = re.findall(r'(?m)^religion\s+(\w+)', REL); assert 'polish' in ALL
OTHERS = ' '.join(r for r in ALL if r != 'polish')
t = open(P, 'rb').read().decode('latin-1'); out = []; stripped = opened = 0; left = []
for l in t.split('\r\n'):
    if re.match(r'\s*unit\s', l):
        name = re.match(r'\s*unit\s+(.+?)\s+exp', l).group(1)
        if name.startswith('European '):
            if not re.search(r'religions', l):
                com = re.search(r'(\s*;.*)$', l); body = l[:com.start()] if com else l
                l = body.rstrip() + ' religions { polish }' + (com.group(1) if com else '')
            out.append(l); continue
        m = re.search(r'religions\s*\{([^}]*)\}', l)
        if m:
            rs = m.group(1).split()
            if 'polish' in rs:
                rs = [r for r in rs if r != 'polish']; assert rs, l
                l = l[:m.start()] + 'religions { %s }' % ' '.join(rs) + l[m.end():]; stripped += 1
        else:
            com = re.search(r'(\s*;.*)$', l); body = l[:com.start()] if com else l
            l = body.rstrip() + ' religions { %s }' % OTHERS + (com.group(1) if com else ''); opened += 1
    out.append(l)
res = '\r\n'.join(out)
poland_sees = [l for l in out if re.match(r'\s*unit\s', l) and (not re.search(r'religions', l) or re.search(r'religions\s*\{[^}]*\bpolish\b', l))]
print('polish stripped from', stripped, 'lines; clause-less lines now restricted:', opened, '| lines Poland can still see:', len(poland_sees), '| non-European among them:', [l.strip()[:50] for l in poland_sees if 'unit European ' not in l][:5])
if '--apply' in sys.argv:
    shutil.copy(P, P + '.pre_nopoland.bak'); open(P, 'wb').write(res.encode('latin-1')); print('applied')
