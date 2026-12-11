import re
p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\system.log.txt'
L = open(p, encoding='utf-8', errors='replace').read().split('\n')
created = []
notsup = []
for l in L:
    m = re.search(r'setting capital\((\w+):\w+:(\w+)\) for faction\((\w+)\)', l)
    if m and m.group(3) not in created:
        created.append(m.group(3))
    m = re.search(r'New Character - Faction\((\w+)\)', l)
    if m and m.group(1) not in created:
        created.append(m.group(1))
    m = re.search(r'Faction (\w+) listed as present in header, but not supplied', l)
    if m:
        notsup.append(m.group(1))
print('created order :', created)
print('not supplied  :', notsup)
sm = ['venice', 'sicily', 'milan', 'papal_states', 'denmark', 'egypt', 'scotland', 'cumans', 'mongols', 'turks', 'france', 'hre', 'england', 'portugal', 'poland', 'byzantium', 'moors', 'russia', 'spain', 'hungary', 'aragon', 'lithuania', 'kievan_rus', 'teutonic_order', 'timurids', 'norway', 'jerusalem', 'kwarezm', 'slave']
print('never mentioned:', [f for f in sm if f not in created and f not in notsup])
for i, l in enumerate(L):
    if re.search(r'has no faction leader|will be toast|always be a slave', l):
        print(i, l.strip()[:160])
