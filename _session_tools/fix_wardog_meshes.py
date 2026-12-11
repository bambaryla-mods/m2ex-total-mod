"""Used modeldb blocks whose three lod mesh lines (and unit sprites) were replaced by the wardog placeholder (armored clergy, peasants, noble pikemen, ...): the real meshes live in the
vanilla packs (see unit_models\\pack_contents.txt). The real mesh / sprite lines are restored from Third_Age_3 (SS6.3's own texture groups, incl. the added poland / audit groups, stay).
usage: python fix_wardog_meshes.py [--apply] [--restore]   (backup: snap_wardog; edu / mounts decide which blocks are 'used')"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
P = B + r'\SS6.3\data\unit_models\battle_models.modeldb'; SNAP = F2 + r'\snap_wardog\battle_models.modeldb'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit(0)
def load(path):
    raw = open(path, 'rb').read().decode('latin-1'); lines = raw.split('\n'); t = [l.rstrip('\r') for l in lines]
    hdr = []
    for i in range(len(t) - 2):
        m = re.match(r'^(\d+) (.+?) ?$', t[i])
        if m and int(m.group(1)) == len(m.group(2)) and re.match(r'^[\d.]+ \d+ ?$', t[i + 1]) and re.search(r'\.mesh', t[i + 2]): hdr.append((i, m.group(2)))
    return lines, {nm.lower(): (i, (hdr[n + 1][0] if n + 1 < len(hdr) else len(t))) for n, (i, nm) in enumerate(hdr)}
cl, cr = load(P); tl, tr = load(B + r'\Third_Age_3\data\unit_models\battle_models.modeldb')
bad = [n for n, (i, j) in cr.items() if 'wardog_lod0' in cl[i + 2] and n in tr and 'wardog' not in tl[tr[n][0] + 2]]
edu = open(B + r'\SS6.3\data\export_descr_unit.txt', 'rb').read().decode('cp1252')
used = set(x.lower() for x in re.findall(r'(?m)^soldier\s+(\w+)', edu)) | set(x.strip().lower() for l in re.findall(r'(?m)^armour_ug_models\s+([^\n;]*)', edu) for x in l.split(','))
used |= set(x.lower() for x in re.findall(r'(?m)^model\s+(\w+)', open(B + r'\SS6.3\data\descr_mount.txt', 'rb').read().decode('latin-1')))
bad = [n for n in bad if n in used]
print('blocks to repair:', bad)
def sprites(lines, i, j):
    out = {}; cur = None; first = None
    for k in range(i, j):
        l = lines[k].rstrip('\r'); m = re.match(r'^\d+ ([A-Za-z_]+) ?$', l)
        if m and k + 1 < j and '/' in lines[k + 1]: cur = m.group(1)
        if re.match(r'^\d+ unit_sprites/', l): out.setdefault(cur, (k, l)); first = first or l
    return out, first
for n in bad:
    ci, cj = cr[n]; ti, tj = tr[n]
    for q in (2, 3, 4): cl[ci + q] = tl[ti + q]
    tsp, tfirst = sprites(tl, ti, tj); csp, _ = sprites(cl, ci, cj)
    for g, (k, l) in csp.items(): cl[k] = (tsp.get(g, (0, tfirst))[1]) + ('\r' if cl[k].endswith('\r') else '')
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
open(P, 'wb').write('\n'.join(cl).encode('latin-1')); print('APPLIED')
