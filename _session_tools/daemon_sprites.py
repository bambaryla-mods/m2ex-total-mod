r"""Hell Host logo sprites: FACTION_LOGO_DAEMON on stratpage_02 at 244,0-307,72 (free); SMALL_FACTION_LOGO_DAEMON on shieldpage_01 which is extended from 146x156 to 146x188 in all culture folders (+_mouseover) and shared.sd.xml, sprite at 0,157-25,187; daemon's logo_index / small_logo_index point at them.
usage: python daemon_sprites.py [--apply] [--restore]   (backup: snap_dmsprites)"""
import re, sys, os, shutil
from PIL import Image
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
CULT = ('southern_european', 'northern_european', 'eastern_european', 'greek', 'middle_eastern')
FILES = {'strat': D + r'\ui\strategy.sd.xml', 'shared': D + r'\ui\shared.sd.xml', 'smf': D + r'\descr_sm_factions.txt'}; SNAP = F2 + r'\snap_dmsprites'
PAGES = [D + r'\ui\%s\interface\shieldpage_01.tga%s' % (c, s) for c in CULT for s in ('', '_mouseover.tga') if os.path.exists(D + r'I%sinterfaceshieldpage_01.tga%s' % (c, s))]
if '--restore' in sys.argv:
    for k, p in FILES.items(): shutil.copy(SNAP + '/' + k, p)
    for p in PAGES:
        d = SNAP + '/' + os.path.relpath(p, D)
        if os.path.exists(d): shutil.copy(d, p)
    print('restored'); sys.exit(0)
def rd(p): return open(p, 'rb').read().decode('latin-1')
out = {}
for k, name, page, box in (('strat', 'FACTION_LOGO_DAEMON', 1, (244, 307, 0, 72)), ('shared', 'SMALL_FACTION_LOGO_DAEMON', 2, (0, 25, 157, 187))):
    t = rd(FILES[k]); assert name not in t
    m = re.search(r'<sprites count="(\d+)">', t); n = int(m.group(1)); mx = max(int(i) for i in re.findall(r'<sprite index="(\d+)"', t))
    t = t.replace(m.group(0), '<sprites count="%d">' % (n + 1), 1)
    last = list(re.finditer(r'[ \t]*<sprite [^>]*/>\r?\n', t))[-1]
    sp = '\t\t\t<sprite index="%d" name="%s" page="%d"\t\t\tleft="%d" right="%d" top="%d" bottom="%d" x_offset="0" y_offset="0" alpha="1" cursor="0"/>\r\n' % (mx + 1, name, page, box[0], box[1], box[2], box[3])
    out[k] = t[:last.end()] + sp + t[last.end():]
a = '<page file="shieldpage_01.tga" width="146" height="156"'; assert a in out['shared']
out['shared'] = out['shared'].replace(a, '<page file="shieldpage_01.tga" width="146" height="188"')
smf = rd(FILES['smf']); i = smf.index('faction\t\t\t\t\t\tdaemon'); j = smf.index('\r\nfaction', i + 10) if '\r\nfaction' in smf[i + 10:] else len(smf)
b = smf[i:j].replace('FACTION_LOGO_CUMANS', 'FACTION_LOGO_DAEMON'); out['smf'] = smf[:i] + b + smf[j:]
print('logo_index ->', re.findall(r'(?m)^(?:small_)?logo_index\s+(\S+)', b), '| pages to extend', len(PAGES))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '/' + k): shutil.copy(p, SNAP + '/' + k)
for k, t in out.items(): open(FILES[k], 'wb').write(t.encode('latin-1'))
for p in PAGES:
    d = SNAP + '/' + os.path.relpath(p, D)
    if not os.path.exists(d): os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
    im = Image.open(p).convert('RGBA'); print(os.path.relpath(p, D), im.size)
    n = Image.new('RGBA', (im.width, max(im.height, 188)), (0, 0, 0, 0)); n.paste(im, (0, 0)); n.save(p)
print('APPLIED')
