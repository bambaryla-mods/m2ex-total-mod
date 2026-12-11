"""Step 6c: menu_english.txt UI_FACTION_<ID> names / one-line descriptions (they still said DENMARK, THE PAPAL STATES,
ENGLAND, "Danes\\nHoplites and pike phalanxes ...") and the papal title in campaign_descriptions.txt.
Names come from expanded.txt {<ID>}; the one-liners follow the glossary (people and where lore.md puts them).
usage: python step6c_menu.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from textedit import set_values, read_map

APPLY = '--apply' in sys.argv
LINE = {
    'rhun': 'Easterlings of Central Asia', 'gondor': 'Eneidain of Italy', 'rohan': 'Northmen horse-lords of eastern Europe',
    'papal_states': 'Not in use', 'galadhrim': 'Elves of the Atlantic coast', 'eldar': 'Elves of France', 'dale': 'Northmen of Dale',
    'undead': 'The risen dead', 'hell': 'The host from beneath the far south', 'silvan': 'Elves of the British Isles',
    'eriador': 'Northmen of Georgia', 'yrch': 'Orcs of central Numerica', 'goblins': 'Goblins of India',
    'uruks': 'Orcs of north-eastern Numerica', 'ondonti': 'Orcs from beyond the Urals',
    'commonwealth': 'Poles of Prussia and Pomerania', 'arnor': 'Eneidain of Iberia', 'norgebor': 'Dwarves of Norway',
    'thorns': 'Northmen of the Thornlands', 'harad': 'Southmen of Arabia', 'alpenluin': 'Dwarves of the Tarim basin',
    'amroth': 'Eneidain of Dol Amroth', 'europa': 'Men of an Earth much like ours', 'forest': 'Beastmen of the deep woods',
    'dominion': 'Angmarim of the far west of Numerica', 'adunaim': 'Tall Men of Belfalas', 'laconum': 'Dwarves of Greece',
    'svart': 'Dark Dwarves of Numerica', 'imperium': 'Men of the Imperial Creed', 'tanarukk': 'Orcs of Kalmar, Gotland and Livonia',
    'lindon': 'Elves of Middle-earth', 'noldor': 'Noldor of Arthedain', 'scros': 'Orcs of the Blue Crags',
    'duergar': 'Dwarves north of the Sea of Rhûn', 'dunland': 'Hillmen of Dunland', 'variags': 'Variags of Khand',
    'anduin': 'Northmen of the Anduin Vale', 'rhudaur': 'Hillmen of Rhudaur',
}
NAMES = read_map(os.path.join(TEXT, 'expanded.txt'))
NAMES['PAPAL_STATES'] = 'Unused Realm'
V = {}
for f, line in LINE.items():
    F = f.upper()
    V[f'UI_FACTION_{F}'] = NAMES[F].upper()
    V[f'UI_FACTION_{F}_DESCRIPTION'] = line
set_values(os.path.join(TEXT, 'menu_english.txt'), V, add=True, apply=APPLY)
set_values(os.path.join(TEXT, 'campaign_descriptions.txt'), {'IMPERIAL_CAMPAIGN_PAPAL_STATES_TITLE': 'Unused Realm'}, apply=APPLY)
print('applied' if APPLY else 'dry run')
