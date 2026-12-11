"""A6: the four difficulty blocks of campaign_script.txt link every faction to an AI personality (`link_faction_ai <faction> <label>`); svarta and daemon had none -> copy the lines of their donors (norway -> svarta, cumans -> daemon).
Applied to the live script AND to snap_arrivals\campaign_script.txt (the arrival generator restores from it). Idempotent. usage: python ai_links.py [--apply]"""
import re, sys
P = ['C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/data/world/maps/campaign/imperial_campaign/campaign_script.txt', 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools/snap_arrivals/campaign_script.txt']
MAP = {'norway': 'svarta', 'cumans': 'daemon'}
out = {}
for p in P:
    t = open(p, 'rb').read().decode('latin-1'); n = 0
    for a, b in MAP.items():
        def add(m):
            global n
            line = m.group(0)
            if re.search(r'link_faction_ai\s+' + b + r'\b', t[m.end():m.end() + 400]) or False: return line
            n += 1; return line + m.group(2) + re.sub(r'(link_faction_ai\s+)' + a, r'\g<1>' + b, line.lstrip()) if False else line + m.group(1) + 'link_faction_ai ' + b + ' ' + m.group(3)
        t = re.sub(r'(?m)^([ \t]*)link_faction_ai\s+' + a + r'\s+(\S+)[ \t]*\r?$', lambda m: m.group(0) + '\n' + m.group(1) + 'link_faction_ai ' + b + ' ' + m.group(2) if (b not in t[max(0, m.end() - 0):m.end() + 200].split('link_faction_ai')[1][:12] if 'link_faction_ai' in t[m.end():m.end() + 200] else True) else m.group(0), t)
    out[p] = t
    print(p.split('/')[-2] if 'snap' in p else 'live', 'link lines now:', len(re.findall(r'link_faction_ai\s+svarta', t)), len(re.findall(r'link_faction_ai\s+daemon', t)))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
for p, t in out.items(): open(p, 'wb').write(t.encode('latin-1'))
print('APPLIED')
