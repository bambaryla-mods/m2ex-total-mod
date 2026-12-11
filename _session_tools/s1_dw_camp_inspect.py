import re, sys
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def rd16(p):
    return open(p, 'rb').read().decode('utf-16')
for m in ('SS6.3', 'Divide_and_Conquer'):
    t = rd16(B + '\\' + m + r'\data\text\expanded.txt')
    print('== expanded.txt', m)
    for k in re.finditer(r'(?m)^\{([^}]*(?:MOORS|NORWAY|HUNGARY)[^}]*)\}(.*)$', t):
        print('  {%s} %s' % (k.group(1), k.group(2).strip()[:70].encode('ascii', 'replace').decode()))
    n = open(B + '\\' + m + r'\data\descr_names.txt', 'rb').read().decode('latin-1')
    for f in ('moors', 'norway', 'hungary'):
        mm = re.search(r'(?m)^faction:\s*' + f + r'\b(.*?)(?=^faction:|\Z)', n, re.S)
        blk = mm.group(1) if mm else ''
        print('== descr_names', m, f, len(blk), 'chars | male:', re.search(r'characters(.*?)women', blk, re.S).group(1).split()[:14] if re.search(r'characters(.*?)women', blk, re.S) else '?')
# SS6.3 moors tail
C = B + r'\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
t = open(C, 'rb').read().decode('latin-1')
body = t[t.index('>>>> start of factions section'):]
parts = re.split(r'\r\n(?=faction\t)', body)
blk = [p for p in parts[1:] if re.match(r'faction\tmoors\b', p)][0]
i = blk.index('character\tDain')
print('=== SS6.3 moors tail'); print(blk[i:].replace('\r', '')[:2600])
print('--- raw first settlement of moors'); j = blk.index('settlement'); print(blk[j:j + 700].replace('\r', ''))
