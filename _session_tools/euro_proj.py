"""Copy the projectiles the Europa Individa regiments need from SS6bkp descr_projectile (append; backup snap_euro\projectile). usage: [--restore]"""
import re, sys, shutil, os
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
P = B + r'\SS6.3\data\descr_projectile.txt'; K = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_euro\projectile'
if '--restore' in sys.argv: shutil.copy(K, P); sys.exit()
e = open(B + r'\SS6.3\data\export_descr_unit.txt', 'rb').read().decode('cp1252'); e = e[e.index('type             European Cavalry Retainers'):]
sp = open(P, 'rb').read().decode('cp1252'); bp = open(B + r'\SS6bkp\data\descr_projectile.txt', 'rb').read().decode('cp1252')
have = set(re.findall(r'(?m)^projectile\s+(\S+)', sp)); add = ''
for n in sorted(set(re.findall(r'(?m)^stat_pri\s+\d+,\s*\d+,\s*(\w+)', e)) - {'no'} - have):
    m = re.search(r'(?ms)^projectile\s+' + n + r'\b.*?(?=^projectile\s|\Z)', bp); add += '\r\n' + m.group(0).strip().replace('\r\n', '\n').replace('\n', '\r\n') + '\r\n'; print('added', n)
if add and not os.path.exists(K): shutil.copy(P, K)
if add: open(P, 'wb').write((sp.rstrip('\r\n') + '\r\n' + add).encode('cp1252'))
