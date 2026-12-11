import re
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
t = open(F + r'\snap_dwc\strat', 'rb').read().decode('latin-1')
body = t[t.index('>>>> start of factions section'):]
parts = re.split(r'\r\n(?=faction\t)', body)
blk = [p for p in parts[1:] if re.match(r'faction\tspain\b', p)][0]
SR = re.compile(r'settlement(?: castle)?\r\n\{\r\n(?:[^\r\n]*\r\n)*?\}\r?\n?', re.M)
rest = SR.sub('<SETTLEMENT>\r\n', blk)
print(rest.replace('\r', '').replace('\t', ' '))
print('-----  region names in spain settlements:', re.findall(r'region (\w+)', blk))
