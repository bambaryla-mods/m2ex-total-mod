import difflib
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
a = open(F + r'\snap_dwc\smf', 'rb').read().decode('cp1252').split('\r\n')
b = open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\descr_sm_factions.txt', 'rb').read().decode('cp1252').split('\r\n')
print(len(a), '->', len(b))
for l in difflib.unified_diff(a, b, lineterm='', n=0):
    print(' '.join(l.split()))
