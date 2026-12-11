"""Strategy-map general / captain / king / princess models (descr_model_strat.txt) had no texture line for the northern-culture arrival factions -> invisible captain on the campaign map.
Adds `texture <slot>, <path of the donor faction>` to every northern_* block that lacks it: jerusalem (Imperium) uses hre (Reikland), teutonic_order (Dominion) uses england.
usage: python fix_strat_models.py [--apply] [--restore]   (backup: snap_stratmodels)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\descr_model_strat.txt'; SNAP = F2 + r'\snap_stratmodels\descr_model_strat.txt'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit(0)
DONOR = {'jerusalem': ['hre', 'england', 'scotland', 'france', 'denmark'], 'teutonic_order': ['england', 'hre', 'scotland', 'france', 'denmark']}
t = open(P, 'rb').read().decode('latin-1'); parts = re.split(r'(?m)^(?=type\s)', t); out = [parts[0]]; added = []
for b in parts[1:]:
    n = re.match(r'type\s+(\S+)', b).group(1)
    tex = re.findall(r'(?m)^(texture[ \t]+)(\w+),[ \t]*(\S+)', b)
    if n.startswith('northern_') and tex:
        for slot, ds in DONOR.items():
            if slot in [f for _, f, _ in tex]: continue
            src = next((p for d in ds for _, f, p in tex if f == d), tex[0][2])
            m = list(re.finditer(r'(?m)^texture[^\r\n]*\r?\n', b))[-1]
            b = b[:m.end()] + 'texture\t\t\t\t%s, %s\r\n' % (slot, src) + b[m.end():]; added.append((n, slot, src))
    out.append(b)
for a in added: print(a)
if '--apply' not in sys.argv: print('[DRY RUN]', len(added)); sys.exit(0)
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
open(P, 'wb').write(''.join(out).encode('latin-1')); print('APPLIED', len(added))
