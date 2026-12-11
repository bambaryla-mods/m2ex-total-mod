import re, json, collections
SS = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/data/'
s = open(SS + 'world/maps/campaign/imperial_campaign/campaign_script.txt', 'rb').read().decode('latin-1').replace('\r', '')
edu = open(SS + 'export_descr_unit.txt', 'rb').read().decode('cp1252').replace('\r', '')
units = set(m.group(1).strip() for m in re.finditer(r'(?m)^type\s+(.+?)\s*$', edu)); units_l = {u.lower() for u in units}
sm = open(SS + 'descr_sm_factions.txt', 'rb').read().decode('latin-1'); facs = set(re.findall(r'(?m)^faction\s+(\w+)', sm)) | {'slave'}
RT = json.load(open('region_table.json')); towns = {r[0] for r in RT}
issues = collections.defaultdict(set)
code = '\n'.join(l.split(';')[0] for l in s.split('\n'))
for m in re.finditer(r'(?m)^\s*unit\s+(.+?)\s{2,}exp', code):
    n = m.group(1).strip()
    if n.lower() not in units_l: issues['unknown unit in spawn_army'].add(n)
for m in re.finditer(r'create_unit\s+(\S+),\s*([^,]+),', code):
    if m.group(2).strip().lower() not in units_l: issues['unknown unit in create_unit'].add(m.group(2).strip())
    if m.group(1) not in towns: issues['unknown town in create_unit'].add(m.group(1))
for m in re.finditer(r'(?:FactionType|faction|spawn_character|give_settlement)\s+(\w+)', code):
    if m.group(1) not in facs and m.group(1) not in ('slave', 'random_name', 'default', 'random', 'sub_faction'): issues['faction-like token not a faction'].add(m.group(1))
for m in re.finditer(r'I_SettlementOwner\s+(\S+)\s*=\s*(\w+)', code):
    if m.group(1) not in towns: issues['I_SettlementOwner: unknown town'].add(m.group(1))
    if m.group(2) not in facs: issues['I_SettlementOwner: unknown faction'].add(m.group(2))
for m in re.finditer(r'give_settlement\s+(\w+)\s+(\S+)', code):
    if m.group(2) not in towns: issues['give_settlement: unknown town'].add(m.group(2))
ev = open(SS + 'world/maps/campaign/imperial_campaign/descr_events.txt', 'rb').read().decode('latin-1').lower()
for m in re.finditer(r'historic_event\s+(\S+)', code):
    if m.group(1).lower() not in ev and m.group(1).lower() not in open(SS + 'text/historic_events.txt', 'rb').read().decode('utf-16').lower(): issues['historic_event not defined'].add(m.group(1))
mons = re.findall(r'(?m)^monitor_event\s+(\S+)', code); print('monitors', len(mons), collections.Counter(mons).most_common(6))
labels_def = set(re.findall(r'label\s+(\w+)', code)); labels_use = set(re.findall(r'I_CharacterExists\s+(\w+)', code)) | set(re.findall(r'\bmove\s+(\w+),', code))
issues['label used but never defined'] = {x for x in labels_use if x not in labels_def and not x.startswith('random')}
print('end_script' in code, 'wait_monitors' in code)
for k, v in issues.items():
    if v: print(k, ':', sorted(v)[:25], len(v))
