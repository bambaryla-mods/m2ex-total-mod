"""B4: starting diplomacy (PLAN_NOVEMBER) -> `faction_relationships` + `faction_standings` section appended to descr_strat.txt.
Slots: gondor=sicily, arnor=byzantium, eriador=turks, dale=scotland, rohan=milan, rhun=venice, harad=spain, high elves=egypt, wood elves=mongols,
dol amroth=aragon, ered luin=hungary, erebor=moors, khazad-dum=norway, mordor=england, isengard=france, misty mtns=hre, angmar(old)=portugal,
mutates=kwarezm, undead=cumans, poland=poland, rebels=slave.  Not yet built (added when pulled): Dwarves of the Wastes, Imperium of Man, Hell Host,
Europa Individa, Tsardom of Thorns, Empire of Adunaim, Angmar (new), Beastmen/Forest Hordes.
Scale: wary -0.2, dislike -0.4, hate -0.8..-1.0, like +0.4, allied +0.8, war -1.0.
usage: python diplomacy.py [--apply] [--restore]   (backup: snap_diplomacy)"""
import os, re, shutil, sys
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
SNAP = F2 + r'\snap_diplomacy\descr_strat.txt'
MARK = '; >>>> start of diplomacy section <<<<'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit()
raw = open(P, 'rb').read().decode('latin-1')
ALL = [m.group(1) for m in re.finditer(r'(?m)^faction\t(\w+),', raw)]
assert len(ALL) == 31 and 'slave' in ALL, ALL
NS = [f for f in ALL if f != 'slave']          # everyone except the rebels

st = {}
def s(a, b, v):
    for x in ([a] if isinstance(a, str) else a):
        for y in ([b] if isinstance(b, str) else b):
            if x != y: st[(x, y)] = v

ORKS3 = ['england', 'france', 'hre']
DWARVES = ['hungary', 'moors', 'norway']
ALLIES = [('sicily', 'hungary'), ('byzantium', 'turks'), ('aragon', 'norway'), ('mongols', 'moors'), ('scotland', 'turks')]
WAR = [('venice', 'turks'), ('venice', 'byzantium'), ('venice', 'scotland')]

s(NS, 'poland', -0.2)                                       # everyone is wary of Poland
s('venice', 'spain', 0.4); s('spain', 'venice', 0.4)        # Rhun <-> Harad like each other
for d in DWARVES: s(d, [x for x in DWARVES if x != d], 0.4) # all dwarves like each other
s('sicily', 'byzantium', -0.4); s('byzantium', 'sicily', -0.4)   # Gondor / Arnor at odds
s(['sicily', 'byzantium'], 'aragon', 0.4)                   # both like Dol Amroth
s('sicily', 'egypt', -0.4); s('egypt', 'sicily', -0.4)      # Gondor / High Elves dislike each other
s('scotland', 'turks', 0.4); s('scotland', 'milan', -0.4)   # Dale likes Eriador, dislikes Rohan
s('milan', ['turks', 'scotland'], -0.4)                     # Rohan dislikes Eriador and Dale
# orks: wary of each other (incl. Angmar), hate everyone else
for o in ORKS3:
    s(o, NS, -0.8)
    s(o, [x for x in ORKS3 if x != o] + ['portugal', 'kwarezm'], -0.2)
s('portugal', NS, -0.1)                                     # Angmar (old): least wary, befriendable
s('portugal', 'kwarezm', -0.2)
s('kwarezm', NS, -0.9)                                      # Ork Mutates hate everyone
s(NS, 'cumans', -0.8); s('cumans', NS, -1.0)                # Undead hate everyone
NEWH = ['russia', 'timurids', 'teutonic_order']           # Tsardom of Thorns, Empire of Adunaim, Angmar: hostile to everyone except each other
s(NEWH, [x for x in NS if x not in NEWH], -0.8)
for a in NEWH: s(a, [x for x in NEWH if x != a], 0.4)
# Europa Individa (slot lithuania): wary of everyone, hates the Elves (egypt, mongols, denmark) and the Eneidain / Dunedain (sicily, byzantium, aragon, timurids), likes Poland and the Northmen (Rohan, Dale, Eriador).
# Imperium of Man (not built yet) is added when that faction is pulled.
s('lithuania', [x for x in NS if x != 'lithuania'], -0.2)
s('lithuania', ['egypt', 'mongols', 'denmark', 'sicily', 'byzantium', 'aragon', 'timurids'], -0.8)
s('lithuania', ['poland', 'milan', 'scotland', 'turks'], 0.4)
# Forest Hordes (slot kievan_rus): hate everyone
s('kievan_rus', [x for x in NS if x != 'kievan_rus'], -0.9); s([x for x in NS if x != 'kievan_rus'], 'kievan_rus', -0.8)
# Imperium of Man (slot jerusalem): wary of the human factions, hostile to every inhuman one (elves, dwarves, orks, undead, goatmen), likes Poland; Europa Individa hates it
INHUMAN = ['egypt', 'mongols', 'denmark', 'hungary', 'moors', 'norway', 'england', 'france', 'hre', 'portugal', 'kwarezm', 'cumans', 'kievan_rus']
s('jerusalem', [x for x in NS if x != 'jerusalem'], -0.2)
s('jerusalem', INHUMAN, -0.8); s('jerusalem', 'poland', 0.4); s('lithuania', 'jerusalem', -0.8)
# Svartalfar (slot svarta): hate the other dwarves, like orks (and orks like them), dislike everyone else
ORKS_ = ['england', 'france', 'hre', 'kwarezm']
s('svarta', [x for x in NS if x not in ('svarta',) + tuple(DWARVES) + tuple(ORKS_)], -0.4); s([x for x in NS if x not in ('svarta',) + tuple(DWARVES) + tuple(ORKS_) and x not in ('cumans',)], 'svarta', -0.4)
s('svarta', DWARVES, -0.8); s(DWARVES, 'svarta', -0.8); s('svarta', ORKS_, 0.4); s(ORKS_, 'svarta', 0.4)
# Hell Host (slot daemon): hates everyone (and everyone hates it), at war with all
s('daemon', [x for x in NS if x != 'daemon'], -1.0); s([x for x in NS if x != 'daemon'], 'daemon', -0.9)
for a, b in ALLIES: s(a, b, 0.8); s(b, a, 0.8)
for a, b in WAR: s(a, b, -0.8); s(b, a, -0.8)
s(NS, 'slave', -1.0); s('slave', NS, -1.0)

war = {}
def w(a, b): war.setdefault(a, []).append(b); war.setdefault(b, []).append(a)
for f in NS: w(f, 'slave')
for f in NS:
    if f != 'kievan_rus': w('kievan_rus', f)       # Forest Hordes start at war with everyone
for f in NS:
    if f != 'daemon': w('daemon', f)               # Hell Host: at war with everyone
for f in NS:
    if f != 'cumans': w('cumans', f)
for a, b in WAR: w(a, b)

out = [MARK, '']
for a in ALL:
    byv = {}
    for (x, y), v in st.items():
        if x == a: byv.setdefault(v, []).append(y)
    for v in sorted(byv, reverse=True):
        out.append('faction_standings\t%s,\t\t%.2f\t%s' % (a, v, ', '.join(sorted(byv[v], key=ALL.index))))
out.append('')
for a in ALL:
    if a in war: out.append('faction_relationships \t%s, at_war_with \t%s' % (a, ', '.join(sorted(set(war[a]), key=ALL.index))))
al = {}
for a, b in ALLIES: al.setdefault(a, []).append(b); al.setdefault(b, []).append(a)
for a in ALL:
    if a in al: out.append('faction_relationships \t%s, allied_with \t%s' % (a, ', '.join(al[a])))
sec = '\r\n'.join(out) + '\r\n'
print(sec)
print('standings:', len(st), '| war pairs:', sum(len(v) for v in war.values()) // 2, '| allies:', len(ALLIES))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
base = open(P, 'rb').read().decode('latin-1')           # current file (later steps changed it): only the diplomacy section is regenerated
if MARK in base: base = base[:base.index(MARK)]
open(P, 'wb').write((base.rstrip('\r\n') + '\r\n\r\n' + sec).encode('latin-1')); print('APPLIED')
