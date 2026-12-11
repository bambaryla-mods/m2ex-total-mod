"""Rename the new region Lublin -> Lodz (descr_regions, descr_strat, region name text, campaign lookup, newregions_names.py)."""
import os, re, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
MD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
CAMP = MD + r'\world\maps\campaign\imperial_campaign'
SNAP = F2 + r'\snap_lodz'
os.makedirs(SNAP, exist_ok=True)
def sub(path, enc, pat):
    b = open(path, 'rb').read()
    bom = enc == 'utf16' and b[:2] == b'\xff\xfe'
    t = b[2:].decode('utf-16-le') if bom else b.decode('latin-1')
    n = len(re.findall(pat, t))
    if n and not os.path.exists(SNAP + '\\' + os.path.basename(path)): shutil.copy(path, SNAP + '\\' + os.path.basename(path))
    t = re.sub(pat, lambda m: m.group(0).replace('Lublin', 'Lodz'), t)
    open(path, 'wb').write((b'\xff\xfe' + t.encode('utf-16-le')) if bom else t.encode('latin-1'))
    print('%-60s %d' % (os.path.basename(path), n))
sub(MD + r'\world\maps\base\descr_regions.txt', 'l1', r'(?m)^(?:Lublin_Province|\tLublin)(?=\r?$)')
sub(CAMP + r'\descr_strat.txt', 'l1', r'region Lublin_Province')
tp = MD + r'\text\imperial_campaign_regions_and_settlement_names.txt'
sub(tp, 'utf16', r'\{Lublin(?:_Province)?\}Lublin')
if os.path.exists(tp + '.strings.bin'): os.remove(tp + '.strings.bin')
sub(CAMP + r'\descr_regions_and_settlement_name_lookup.txt', 'l1', r'(?m)^Lublin(?:_Province)?(?=\r?$)')
p = F2 + r'\newregions_names.py'; t = open(p, encoding='utf-8').read(); open(p, 'w', encoding='utf-8').write(t.replace("'Lublin'", "'Lodz'"))
