"""Copy missing unit cards into the aragon folders (ui\\units\\aragon\\#<dict>.tga and ui\\unit_info\\aragon\\<dict>_info.tga) for aragon-owned units.
Source: the first existing card among a preferred list of faction folders (sicily first: the engines were Gondor's), else any folder.
usage: python da_cards.py [--apply] [--restore]   (added files are listed in snap_mu_cards\\added.txt; restore deletes them)"""
import os, re, sys
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
LIST = F2 + r'\snap_mu_cards\added.txt'
if '--restore' in sys.argv:
    for l in open(LIST, encoding='utf-8').read().split('\n'):
        if l and os.path.exists(l): os.remove(l)
    print('removed added cards'); sys.exit()
edu = open(D + r'\export_descr_unit.txt', 'rb').read().decode('cp1252')
units = []
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\r?\n(.*?)(?=^type\s|\Z)', edu):
    own = re.search(r'(?m)^ownership\s+([^\r\n]*)', m.group(2)); dic = re.search(r'(?m)^dictionary\s+(\S+)', m.group(2))
    if own and 'kwarezm' in [x.strip() for x in own.group(1).split(',')]: units.append((m.group(1).strip(), dic.group(1)))
PREF = ['sicily', 'byzantium', 'mercs', 'merc', 'poland', 'scotland', 'denmark']
jobs = []
for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
    root = D + r'\ui\%s' % sub
    for u, dic in units:
        dst = os.path.join(root, 'kwarezm', pat % dic)
        if os.path.exists(dst): continue
        cands = [os.path.join(root, d, pat % dic) for d in PREF] + [os.path.join(root, d, pat % dic) for d in sorted(os.listdir(root))]
        src = next((c for c in cands if os.path.exists(c)), None)
        jobs.append((u, sub, src, dst))
for u, sub, src, dst in jobs:
    print('%-22s %-9s %s' % (u, sub, ('<- ' + os.path.relpath(os.path.dirname(src), D + r'\ui')) if src else '** NO SOURCE **'))
if '--apply' not in sys.argv:
    print('[DRY RUN]', len(jobs), 'cards'); sys.exit()
import shutil
os.makedirs(os.path.dirname(LIST), exist_ok=True)
added = []
for u, sub, src, dst in jobs:
    if not src: continue
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst); added.append(dst)
open(LIST, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED', len(added), 'cards')
