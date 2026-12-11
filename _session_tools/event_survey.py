import re, collections, os
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
CAMP = D + r'\world\maps\campaign\imperial_campaign'
def rd(p):
    return open(p, 'rb').read().decode('cp1252', errors='replace')
edb = rd(D + r'\export_descr_buildings.txt')
use = collections.Counter(m.group(1) for m in re.finditer(r'event_counter\s+(\w+)', edb))
print('EDB event_counter names:', len(use))
cs = rd(CAMP + r'\campaign_script.txt')
setters = collections.defaultdict(list)
for m in re.finditer(r'(?:set_event_counter|inc_event_counter)\s+(\w+)\s+(-?\d+)', cs):
    setters[m.group(1)].append(m.start())
# find which monitor sets it, with turn conditions
def ctx(pos):
    s = cs.rfind('monitor_event', 0, pos)
    e = cs.find('end_monitor', pos)
    blk = cs[s:e]
    turn = re.findall(r'I_TurnNumber\s*([<>=]+)\s*(\d+)', blk)
    ev = re.match(r'monitor_event\s+(\w+)', blk)
    return (ev.group(1) if ev else '?'), turn
print('\nname  | EDB uses | set in campaign_script (event, turn cond)')
for n, c in use.most_common():
    st = []
    for p in setters.get(n, [])[:3]:
        st.append(ctx(p))
    print('%-28s %4d | %s' % (n, c, st if st else 'NOT SET in campaign_script'))
# descr_events
ev = rd(D + r'\descr_events.txt') if os.path.exists(D + r'\descr_events.txt') else ''
print('\ndescr_events.txt size', len(ev))
for n in use:
    if re.search(r'\b' + n + r'\b', ev):
        print('  also in descr_events:', n)
