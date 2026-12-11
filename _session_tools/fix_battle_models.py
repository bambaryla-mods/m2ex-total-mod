"""In-battle captain / general models (base data\\descr_model_battle.txt): northern_captain / northern_general / eastern_captain / eastern_general have a texture line per faction; the factions added later
(Imperium=jerusalem, Dominion=teutonic_order, Europa=lithuania, Forest Hordes=kievan_rus, ...) have none -> "no texture specified for model northern_captain and faction jerusalem" and an invisible captain.
Writes SS6.3\\data\\descr_model_battle.txt = the base file + a copy of a donor faction's texture line for every missing faction (the mod folder overrides the base data).
usage: python fix_battle_models.py [--apply] [--restore]"""
import re, sys, os
BASE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
SRC = BASE + r'\data\descr_model_battle.txt'; DST = BASE + r'\mods\SS6.3\data\descr_model_battle.txt'
if '--restore' in sys.argv:
    if os.path.exists(DST): os.remove(DST)
    print('restored (override removed)'); sys.exit(0)
DONOR = {'jerusalem': 'hre', 'teutonic_order': 'england', 'lithuania': 'hre', 'kievan_rus': 'slave', 'cumans': 'slave', 'kwarezm': 'england', 'aragon': 'hre', 'norway': 'denmark', 'russia': 'slave', 'timurids': 'turks', 'portugal': 'england'}
BLOCKS = ('northern_captain', 'northern_general', 'eastern_captain', 'eastern_general')
t = open(SRC, 'rb').read().decode('latin-1'); parts = re.split(r'(?m)^(?=type\s)', t); out = [parts[0]]; added = []
for b in parts[1:]:
    n = re.match(r'type\s+(\S+)', b).group(1)
    if n in BLOCKS:
        lines = re.findall(r'(?m)^(texture[ \t]+)(\w+)(,[^\r\n]*)', b); have = {f for _, f, _ in lines}
        last = list(re.finditer(r'(?m)^texture[^\r\n]*\r?\n', b))[-1]; ins = ''
        for slot, donor in DONOR.items():
            if slot in have: continue
            d = next((x for x in lines if x[1] == donor), None) or next((x for x in lines if x[1] in ('slave', 'merc')), lines[0])
            ins += d[0] + slot + d[2] + '\r\n'; added.append((n, slot, d[1]))
        b = b[:last.end()] + ins + b[last.end():]
    out.append(b)
for a in added: print(a)
if '--apply' not in sys.argv: print('[DRY RUN]', len(added)); sys.exit(0)
open(DST, 'wb').write(''.join(out).encode('latin-1')); print('APPLIED', len(added), '->', DST)
