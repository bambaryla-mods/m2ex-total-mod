"""Adds the Svartalfar logo sprites (FACTION_LOGO_SVARTA on stratpage_02 at 64,439-127,511; SMALL_FACTION_LOGO_SVARTA on shieldpage_01 at 120,124-145,154) to strategy.sd.xml / shared.sd.xml and points svarta's logo_index / small_logo_index at them.
usage: python svarta_sprites.py [--apply] [--restore]   (backup: snap_svsprites)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'strat': D + r'\ui\strategy.sd.xml', 'shared': D + r'\ui\shared.sd.xml', 'smf': D + r'\descr_sm_factions.txt'}; SNAP = F2 + r'\snap_svsprites'
if '--restore' in sys.argv:
    for k, p in FILES.items(): shutil.copy(SNAP + chr(92) + k, p)
    print('restored'); sys.exit(0)
def rd(p): return open(p, 'rb').read().decode('latin-1')
out = {}
for k, name, page, box in (('strat', 'FACTION_LOGO_SVARTA', 1, (64, 127, 439, 511)), ('shared', 'SMALL_FACTION_LOGO_SVARTA', 2, (120, 145, 124, 154))):
    t = rd(FILES[k]); assert name not in t
    m = re.search(r'<sprites count="(\d+)">', t); n = int(m.group(1)); mx = max(int(i) for i in re.findall(r'<sprite index="(\d+)"', t))
    t = t.replace(m.group(0), '<sprites count="%d">' % (n + 1), 1)
    last = list(re.finditer(r'[ \t]*<sprite [^>]*/>\r?\n', t))[-1]
    sp = '\t\t\t<sprite index="%d" name="%s" page="%d"\t\t\tleft="%d" right="%d" top="%d" bottom="%d" x_offset="0" y_offset="0" alpha="1" cursor="0"/>\r\n' % (mx + 1, name, page, box[0], box[1], box[2], box[3])
    out[k] = t[:last.end()] + sp + t[last.end():]
smf = rd(FILES['smf']); i = smf.index('faction\t\t\t\t\t\tsvarta'); j = smf.index('\r\nfaction', i + 10) if '\r\nfaction' in smf[i + 10:] else len(smf)
b = smf[i:j].replace('FACTION_LOGO_NORWAY', 'FACTION_LOGO_SVARTA'); out['smf'] = smf[:i] + b + smf[j:]
print('sprites added; svarta logo_index ->', re.findall(r'(?m)^(?:small_)?logo_index\s+(\S+)', b))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + chr(92) + k): shutil.copy(p, SNAP + chr(92) + k)
for k, t in out.items(): open(FILES[k], 'wb').write(t.encode('latin-1'))
print('APPLIED')
