"""Step 6b: data/text/expanded.txt (items 1, 2, 4 and the faction strings that named another people).
  - battle / victory strings of every faction regenerated from one table (they still said Lórien, Mordor, Isengard,
    Aragon, Hungary, Lithuania, Norway, Timurids, "the Great Evil" ...)
  - priest-type agent titles: no Priest / Bishop / Cardinal / Imam / Patriarch / Antipope
  - the dormant papal slot: no Mordor / Sauron / Dark Lord ("Unused Realm")
  - Noldor and Galadhrim agents no longer "Lothlórien ..."; Lacon-Um no longer "Khazad-dûm ..."
  - Uruk / Yrch / Scros / Angmar / Rhudaur named-general titles: no Nazgûl, Witch-king, Sauron, Saruman, Mordor
Keys only get new VALUES; nothing is removed.   usage: python step6b_expanded.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from textedit import set_values, sub_values, read_map

APPLY = '--apply' in sys.argv
P = os.path.join(TEXT, 'expanded.txt')
M = read_map(P)

# faction id -> (name as "of <...>", verb)
OF = {
    'rhun': ('Rhûn', 'is'), 'gondor': ('Gondor', 'is'), 'rohan': ('Rohan', 'is'), 'papal_states': ('the Unused Realm', 'is'),
    'galadhrim': ('the Galadhrim', 'are'), 'eldar': ('the Eldar', 'are'), 'dale': ('Dale', 'is'), 'undead': ('the Undead', 'are'),
    'hell': ('the Hell Host', 'is'), 'silvan': ('the Sindar', 'are'), 'eriador': ('Eriador', 'is'), 'yrch': ('the Yrch', 'are'),
    'goblins': ('the Goblins', 'are'), 'uruks': ('the Uruks', 'are'), 'ondonti': ('the Ondonti', 'are'),
    'commonwealth': ('Poland', 'is'), 'arnor': ('Arnor', 'is'), 'norgebor': ('Norgebor', 'is'), 'thorns': ('Thorns', 'is'),
    'harad': ('Harad', 'is'), 'alpenluin': ('Altishar-Luin', 'is'), 'amroth': ('Dol Amroth', 'is'), 'europa': ('Europa', 'is'),
    'forest': ('the Forest Hordes', 'are'), 'dominion': ('Angmar', 'is'), 'adunaim': ('the Adunaim', 'are'),
    'laconum': ('Lacon-Um', 'is'), 'svart': ('the Svartálfar', 'are'), 'imperium': ('the Imperium', 'is'),
    'tanarukk': ('the Tanarukk', 'are'), 'lindon': ('Lindon', 'is'), 'noldor': ('the Noldor', 'are'), 'scros': ('the Scros', 'are'),
    'duergar': ('the Duergar', 'are'), 'dunland': ('Dunland', 'is'), 'variags': ('the Variags', 'are'),
    'anduin': ('Anduin Vale', 'is'), 'rhudaur': ('Rhudaur', 'is'),
}
V = {}
for f, (of, verb) in OF.items():
    F = f.upper()
    V[f'EMT_VICTORY_{F}'] = f'{of[0].upper() + of[1:]} {verb} Victorious'
    V[f'EMT_YOUR_FORCES_AMBUSH_ARMY_{F}'] = f'Your forces ambush an army of {of}'
    V[f'EMT_YOUR_FORCES_AMBUSHED_ARMY_{F}'] = f'Your forces are ambushed by an army of {of}'
    V[f'EMT_YOUR_FORCES_ATTACK_ARMY_{F}'] = f'Your forces attack an army of {of}'
    V[f'EMT_YOUR_FORCES_ATTACK_NAVY_{F}'] = f'Your forces attack a navy of {of}'
    V[f'EMT_YOUR_FORCES_ATTACKED_ARMY_{F}'] = f'Your forces are attacked by an army of {of}'
    V[f'EMT_YOUR_FORCES_ATTACKED_NAVY_{F}'] = f'Your forces are attacked by a navy of {of}'

# priest-type agents: faction -> (prefix, title triple)
MEN = ('Loremaster', 'Elder Loremaster', 'High Loremaster')
ELF = ('Lorekeeper', 'Elder Lorekeeper', 'High Lorekeeper')
ORC = ('Shaman', 'High Shaman', 'Great Shaman')
DWARF = ('Runekeeper', 'Elder Runekeeper', 'High Runekeeper')
SEER = ('Seer', 'Elder Seer', 'High Seer')
SORC = ('Sorcerer', 'Elder Sorcerer', 'High Sorcerer')
PRIESTS = {
    'rhun': ('Rhûn', SEER), 'variags': ('Variags', SEER), 'harad': ('Haradrim', SEER),
    'gondor': ('Gondor', MEN), 'arnor': ('Arnor', MEN), 'amroth': ('Amrothian', MEN), 'adunaim': ('Adûnâim', MEN),
    'rohan': ('Rohan', MEN), 'dale': ('Dale', MEN), 'eriador': ('Eriador', MEN), 'thorns': ('Thorns', MEN),
    'dunland': ('Dunland', MEN), 'anduin': ('Anduin Vale', MEN), 'commonwealth': ('Polish', MEN), 'europa': ('European', MEN),
    'galadhrim': ('Galadhrim', ELF), 'eldar': ('Eldar', ELF), 'silvan': ('Sindar', ELF), 'lindon': ('Lindon', ELF),
    'noldor': ('Noldor', ELF),
    'yrch': ('Yrch', ORC), 'goblins': ('Goblin', ORC), 'uruks': ('Uruk', ORC), 'ondonti': ('Ondonti', ORC), 'scros': ('Scros', ORC),
    'papal_states': ('Unused Realm', ORC),
    'norgebor': ('Dwarven', DWARF), 'alpenluin': ('Altishar-Luin', DWARF), 'laconum': ('Lacon-Um', DWARF), 'duergar': ('Dwarven', DWARF),
    'dominion': ('Angmarim', SORC), 'rhudaur': ('Rhudaurim', SORC),
    'undead': ('', ('Necromancer', 'Elder Necromancer', 'High Necromancer')),
    'eastern_european': ('', MEN), 'northern_european': ('', MEN), 'southern_european': ('', MEN), 'greek': ('', MEN),
    'middle_eastern': ('', MEN),
}                                               # kept as they are: imperium, forest, tanarukk, svart, hell (own fictional titles)
for f, (prefix, tri) in PRIESTS.items():
    F = f.upper()
    full = [(prefix + ' ' + x).strip() for x in tri]
    V[f'EMT_{F}_PRIEST'], V[f'EMT_{F}_PRIEST_1'], V[f'EMT_{F}_PRIEST_2'] = full
    for n in ('3', '4'):
        if f'EMT_{F}_PRIEST_{n}' in M:
            V[f'EMT_{F}_PRIEST_{n}'] = full[2]
for k in ('EMT_FOREST_PRIEST_3', 'EMT_FOREST_PRIEST_4'):
    if k in M:
        V[k] = M['EMT_FOREST_PRIEST_2']

# the dormant papal slot
for k, v in M.items():
    if 'PAPAL_STATES' in k and k not in V:
        if re.match(r"Sauron('s)? ", v):
            V[k] = re.sub(r"^Sauron('s)? ", 'Unused Realm ', v)
V.update({
    'PAPAL_STATES': 'Unused Realm', 'PAPAL_STATES_UNIT': '', 'PAPAL_STATES_STRENGTH': '', 'PAPAL_STATES_WEAKNESS': '',
    'EMT_PAPAL_STATES_FACTION_LEADER_NAME': 'Lord %S', 'EMT_PAPAL_STATES_FACTION_LEADER_TITLE': 'Faction Leader',
    'EMT_PAPAL_STATES_FACTION_LEADER': 'Unused Realm Faction Leader', 'EMT_PAPAL_STATES_FORMER_FACTION_LEADER_TITLE': 'Lord',
})

# agents and titles that named another people or a banished power
for F, name in (('GALADHRIM', 'Galadhrim'), ('NOLDOR', 'Noldor'), ('LACONUM', 'Lacon-Um')):
    for k, v in M.items():
        if k.startswith(f'EMT_{F}_') and k not in V:
            new = re.sub(r'^(Lothl?órien|Khazad-dûm) ', name + ' ', v)
            if new != v:
                V[k] = new
V.update({
    'EMT_GALADHRIM_NAMED_CHARACTER_1': 'Marchwarden of the Galadhrim', 'EMT_NOLDOR_NAMED_CHARACTER_1': 'Marchwarden of the Noldor',
    'DENMARK_DESCR': 'The Galadhrim',
    'EMT_IMPERIUM_PRINCESS': 'Imperial Princess', 'EMT_IMPERIUM_STAR_FORT': 'Imperial Star Fort',
    'EMT_TANARUKK_PRINCESS': 'Tanarukk Princess', 'EMT_TANARUKK_STAR_FORT': 'Tanarukk Star Fort',
    'EMT_FOREST_PRINCESS': 'Beastmen Princess', 'EMT_FOREST_STAR_FORT': 'Beastmen Star Fort',
    'EMT_DALE_NAMED_CHARACTER_3': 'Dale Family Member', 'EMT_DALE_NAMED_GENERAL_3': 'Dale General',
    'EMT_ANDUIN_NAMED_CHARACTER_3': 'Anduin Vale Family Member', 'EMT_ANDUIN_NAMED_GENERAL_3': 'Anduin Vale General',
    'EMT_ADUNAIM_NAMED_CHARACTER_1': 'Adûnâim Faction Heir',
    'EMT_ALPENLUIN_NAMED_GENERAL_3': 'Altishar-Luin General', 'EMT_ALPENLUIN_NAMED_GENERAL_4': 'Altishar-Luin General',
    'EMT_URUKS_NAMED_CHARACTER_1': 'Uruk General', 'EMT_URUKS_NAMED_GENERAL_1': 'Uruk Lord',
    'EMT_URUKS_NAMED_GENERAL_3': 'Uruk Black Captain', 'EMT_URUKS_NAMED_GENERAL_4': 'Uruk Warlord',
    'EMT_URUKS_NAMED_GENERAL_5': 'Uruk Overlord', 'EMT_URUKS_NAMED_GENERAL_6': 'Uruk General',
    'EMT_URUKS_NAMED_GENERAL_7': 'Uruk General', 'EMT_URUKS_ARMOUR_LEVEL_6': 'Black Steel',
    'EMT_SILVAN_ARMOUR_LEVEL_6': 'Elven Steel',
    'EMT_YRCH_NAMED_GENERAL_4': 'Yrch Warlord', 'EMT_SCROS_NAMED_GENERAL_4': 'Scros Warlord',
    'EMT_DOMINION_NAMED_CHARACTER_4': 'The Sorcerer-Lord of Angmar', 'EMT_DOMINION_NAMED_GENERAL_4': 'The Sorcerer-Lord of Angmar',
    'EMT_RHUDAUR_NAMED_CHARACTER_4': 'The Sorcerer-Lord of Rhudaur', 'EMT_RHUDAUR_NAMED_GENERAL_4': 'The Sorcerer-Lord of Rhudaur',
    'EMT_DOMINION_NAMED_CHARACTER_5': 'Agandaûr, Lieutenant of Angmar', 'EMT_DOMINION_NAMED_GENERAL_5': 'Agandaûr, Lieutenant of Angmar',
    'EMT_RHUDAUR_NAMED_CHARACTER_5': 'Agandaûr, Lieutenant of Rhudaur', 'EMT_RHUDAUR_NAMED_GENERAL_5': 'Agandaûr, Lieutenant of Rhudaur',
})
missing = [k for k in V if k not in M]
print(len(V), 'keys;', len(missing), 'new:', missing[:12])
set_values(P, V, add=True, apply=APPLY)
print('applied' if APPLY else 'dry run')
