import re, sys
C = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Divide_and_Conquer\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
t = open(C, 'rb').read().decode('latin-1')
t = t.replace('\r\n', '\n')
parts = re.split(r'\n(?=faction\t)', t[t.index('>>>> start of factions section') if '>>>> start of factions section' in t else 0:])
for f in sys.argv[1:]:
    for blk in parts:
        if re.match(r'faction\t' + f + r'\b', blk):
            lines = blk.split('\n')
            out = []
            keep = True
            for l in lines:
                if l.startswith('settlement'):
                    keep = False
                if l.startswith('character') or l.startswith('faction') or l.startswith('ai_label') or l.startswith('denari'):
                    keep = True
                if keep and l.strip():
                    out.append(l)
            print('=====', f)
            print('\n'.join(out)[:4200])
