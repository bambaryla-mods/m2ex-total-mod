import re, sys, collections
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
dn = open(B + r'\descr_names.txt', 'rb').read().decode('latin-1').replace('\r', '')
def lists(fac):
    m = re.search(r'(?m)^faction:\s*' + fac + r'\b(.*?)(?=^faction:|\Z)', dn, re.S)
    b = m.group(1)
    out, cur = {}, None
    for l in b.split('\n'):
        s = l.strip()
        if s in ('characters', 'women', 'surnames'):
            cur = s; out[cur] = []
        elif s and cur:
            out[cur].append(s)
    return out
cand = {'moors': ['Gloin', 'Gimli', 'Rurin', 'Oin', 'Nori', 'Dwalin', 'Bifur', 'Bofur', 'Fili', 'Kili'],
        'hungary': ['Nar', 'Anar', 'Dwalin', 'Gloin', 'Bifur', 'Bofur', 'Nori', 'Oin'],
        'norway': ['Oin', 'Ori', 'Frar', 'Floi', 'Loni', 'Nali', 'Lofar', 'Anar', 'Bifur', 'Bofur', 'Bombur', 'Fundin', 'Dwalin']}
for f, ns in cand.items():
    l = lists(f)
    print(f, 'male list %d:' % len(l['characters']), [n for n in ns if n in l['characters']], '| missing:', [n for n in ns if n not in l['characters']])
tr = open(B + r'\export_descr_character_traits.txt', 'rb').read().decode('latin-1')
for t in ('GoodDiplomat', 'NaturalDiplomatSkill', 'AgentPiety', 'GoodCommander', 'Brave', 'Loyal', 'Energetic', 'Intelligent', 'Eastern_Edu', 'GovernorInclination', 'PublicFaith', 'ReligionStarter', 'LoyaltyStarter', 'Poet', 'Factionleader', 'GoodAttacker', 'GoodDefender', 'HaleAndHearty', 'Drink'):
    print('  trait %-22s %s' % (t, bool(re.search(r'(?m)^Trait\s+' + t + r'\s*$', tr))), end='')
print()
ec = open(B + r'\export_descr_character_types.txt', 'rb').read().decode('latin-1') if True else ''
print('diplomat type defined:', bool(re.search(r'(?m)^type\s+diplomat', ec)) if ec else None)
