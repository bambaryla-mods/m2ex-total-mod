"""Unit display names: loader + classifier (read-only). This is the verification gate of item 5 of the terminology
migration (docs/TERMINOLOGY_MIGRATION_PLAN.md section 6) and the list maker for name reviews.
Classes:
  A  the name carries another faction's people
  B  the name carries Sauron's order or a power that is not in lore.md (Sauron, Mordor as a master, Nazgul, Witch-king,
     Khamul, Saruman, Isengard, White Hand, Great Evil, a Tolkien deity)
  C  the name carries a Middle-earth place or book character while the owners do not live in Middle-earth
  E  broken text: missing entry, "(DaC)", "Mercs2", "BG", or one name on two unit types of one roster
  P  (with --people) a single-people unit whose name does not carry its people (rule 5)
usage: python unit_names.py                 summary + flagged units
       python unit_names.py <faction>       only that roster
       python unit_names.py --roster <faction>   every unit of the roster: name | type | owners
       python unit_names.py --people        also list class P
Faction ids are the ones after the 2026-12 rename (galadhrim = Galadhrim, noldor = the Noldor)."""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

IGN = {'commonwealth', 'slave', 'papal_states'}
# faction -> regex of the words that count as "its own people" in a unit name
OWN = {
    'rhun': r'Rh[uû]n|Easterling', 'gondor': r'Gondor', 'rohan': r'Rohan|Rohirrim', 'galadhrim': r'Galadhrim',
    'eldar': r'Eldar', 'dale': r'\bDale\b', 'undead': r'Undead|\bDead\b|Skeleton|Wight|Zombie|Ghoul|Wraith|Vampire|Bone',
    'hell': r'\bHell|Daemon|Demon|Chaos', 'silvan': r'Sindar', 'eriador': r'Eriador', 'yrch': r'Yrch', 'goblins': r'Goblin',
    'uruks': r'\bUruk', 'ondonti': r'Ondonti', 'arnor': r'Arnor', 'norgebor': r'Norgebor', 'thorns': r'Thorn|Vintner',
    'harad': r'Harad', 'alpenluin': r'Altishar', 'amroth': r'Amroth', 'europa': r'Europ', 'forest': r'Beast|Gor\b|Ungor|Herd|Minotaur|Centigor',
    'dominion': r'Angmar', 'adunaim': r'Ad[uû]n[aâ]im', 'laconum': r'Lacon-Um', 'svart': r'Svart|Dawi', 'imperium': r'Imperial|Imperium',
    'tanarukk': r'Tanarukk', 'lindon': r'Lindon', 'noldor': r'Noldor', 'scros': r'Scros', 'duergar': r'Duergar',
    'dunland': r'Dunland', 'variags': r'Variag', 'anduin': r'Anduin', 'rhudaur': r'Rhudaur',
}
# people word -> factions that may carry it (class A)
PEOPLE = {
    r'Gondor': {'gondor'}, r'Arnor|Arnorian': {'arnor'}, r'Amroth|Amrothian': {'amroth'},
    r'Rohan|Rohirrim|Eorling|Riddermark': {'rohan'}, r'\bDale\b': {'dale'},
    r'Eriador|Bree|Cardolan|Tharbad': {'eriador'}, r'Thorn|Thornland|Vintner|Dorwinion': {'thorns'},
    r'Rh[uû]n|Easterling': {'rhun'}, r'Variag|Khand': {'variags'},
    r'Harad|Haradrim|Southron': {'harad'}, r'Dunland|Dunlending': {'dunland'},
    r'Anduin|Beorning|Woodm[ae]n': {'anduin'}, r'Angmar|Angmarim|Carn[ -]D[uû]m': {'dominion'},
    r'Rhudaur': {'rhudaur'}, r'Ad[uû]n[aâ]im|N[uú]men[oó]rean': {'adunaim'},
    r'Eldar|Imladris': {'eldar'}, r'Sindar|Woodland': {'silvan'},
    r'Galadhrim|L[oó]rien': {'galadhrim'}, r'Noldor': {'noldor'}, r'Lindon|Mithlond': {'lindon'},
    r'Yrch': {'yrch'}, r'Goblin': {'goblins'}, r'\bUruks?\b|Uruk-hai': {'uruks'},
    r'Ondonti': {'ondonti'}, r'Tanarukk': {'tanarukk'}, r'Norgebor': {'norgebor'},
    r'Altishar': {'alpenluin'}, r'Lacon-Um': {'laconum'}, r'Svart': {'svart'}, r'Duergar': {'duergar'}, r'Scros': {'scros'},
    r'Imperial': {'imperium'}, r'Europ': {'europa'},
}
B = (r'Sauron|Mordor|Morgul|Morannon|Guldur|Nazg|N[áa]zgul|Witch[ -]?king|Witch-Realm|Kham[uû]l|Saruman|Isengard|Orthanc|'
     r'White[ -]Hand|White Wizard|Melkor|Morgoth|Great Evil|Dark Lord|Orom[eë]|Elbereth|Valar|Mahal|Mandos|Tulkas|Yavanna|'
     r'(?<![A-Za-z])Eru(?![A-Za-z])')
C = (r'Lurtz|Azog|Moria|Gundabad|Mount Gram|Erebor|Iron Hills|Khazad|Balin|Durin|Azagh|Beleriand|'
     r'Gabilgathol|Tumunzahar|Ered|Blue Mountains|Hithaeglir|Mithlond|Eregion|Imladris|Boromir|Theoden|Erkenbrand|Helm|Golden Hall|'
     r'Pharazim|Ann[uú]minas|Arthedain|Minas|Osgiliath|Buzra|Zirak|Breeland|Greenway|Woodland Realm|Tirith|Nimrodel')
ME_HOME = {'adunaim', 'lindon', 'noldor', 'dunland', 'variags', 'anduin', 'duergar', 'scros'}


def load_units():
    """-> list of dicts: type, dict, own (list), cat, cls, attrs, key (actual text key or None), name."""
    t, _ = load(os.path.join(DATA, 'export_descr_unit.txt'))
    keys = {}
    for k, v, _ in text_entries(os.path.join(TEXT, 'export_units.txt')):
        keys[k.lower()] = (k, v.strip())
    units, cur = [], None
    for line in t.split('\n'):
        s = line.split(';')[0].rstrip()
        m = re.match(r'^type\s+(.+?)\s*$', s)
        if m:
            cur = {'type': m.group(1).strip(), 'dict': '', 'own': [], 'cat': '', 'cls': '', 'attrs': ''}
            units.append(cur)
            continue
        m = re.match(r'^(\w+)\s+(.*)$', s)
        if cur is None or not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if k == 'dictionary':
            cur['dict'] = v.split()[0]
        elif k == 'ownership':
            cur['own'] = [x.strip() for x in v.split(',') if x.strip()]
        elif k == 'category':
            cur['cat'] = v
        elif k == 'class':
            cur['cls'] = v
        elif k == 'attributes':
            cur['attrs'] = v
    for u in units:
        u['key'], u['name'] = keys.get(u['dict'].lower(), (None, '?'))
        u['real'] = [o for o in u['own'] if o not in IGN]
    return units


def classify(units, people=False):
    """-> list of (unit, [class strings])."""
    seen = collections.defaultdict(set)
    for u in units:
        for o in u['real']:
            seen[(o, u['name'])].add(u['type'])
    out = []
    for u in units:
        own, n, cls = u['real'], u['name'], []
        if not own:
            # review fix 2026-12-04: units of the rebels only and of the Commonwealth only are seen in play too.
            # They carry no people rule (class A / P), but no banished power, and rebels no Middle-earth place.
            # A rebel / mercenary copy that shares its name with the roster unit it copies is by design (no class E).
            m = re.search(B, n, re.I)
            if m:
                cls.append('B:' + m.group(0))
            if 'slave' in u['own']:
                m = re.search(C, n)
                if m:
                    cls.append('C:' + m.group(0))
            if cls:
                out.append((u, cls))
            continue
        for rx, facs in PEOPLE.items():
            m = re.search(rx, n)
            if m and not (set(own) & facs):
                cls.append('A:' + m.group(0))
        m = re.search(B, n, re.I)
        if m:
            cls.append('B:' + m.group(0))
        m = re.search(C, n)
        if m and not (set(own) <= ME_HOME):
            cls.append('C:' + m.group(0))
        if n == '?' or re.search(r'\(DaC\)|Mercs?\d|\bBG\b', n):
            cls.append('E:broken')
        if u['cat'] != 'ship' and any(len(seen[(o, n)]) > 1 for o in own):      # ships share hull names by design
            cls.append('E:duplicate')
        if people and len(own) == 1 and not re.search(OWN[own[0]], n):
            cls.append('P:no people')
        if cls:
            out.append((u, cls))
    return out


if __name__ == '__main__':
    units = load_units()
    a = sys.argv[1:]
    if '--roster' in a:
        f = a[a.index('--roster') + 1]
        for u in units:
            if f in u['own']:
                print(f"{u['name']} | {u['type']} | {','.join(u['own'])}")
        sys.exit()
    want = next((x for x in a if not x.startswith('-')), None)
    rows = classify(units, '--people' in a)
    tot = collections.Counter(c[0] for _, cl in rows for c in cl)
    print('units', len(units), '| flagged', len(rows), dict(tot))
    byf = collections.defaultdict(list)
    for u, cl in rows:
        byf[','.join(u['real']) or ','.join(u['own'])].append((u, cl))
    for f in sorted(byf):
        if want and want not in f.split(','):
            continue
        print(f'### {f} ({len(byf[f])})')
        for u, cl in sorted(byf[f], key=lambda r: r[1]):
            print(f"  {u['name']:40s} | {u['type']:34s} | {' '.join(cl)}")
