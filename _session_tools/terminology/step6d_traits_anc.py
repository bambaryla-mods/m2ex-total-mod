"""Step 6d: displayed text of traits and ancillaries (item 2; owner's "no Tolkien deity in names").
export_vnvs.txt       the seven *_Papal_States traits (they cannot fire any more): no "Dark Lord"
export_ancillaries.txt ta_sauron and the Dark Lord trophies (their triggers were removed in step 2) are neutralised IN PLACE;
                      the other companions of Sauron's order (Witch-king, Khamul, Saruman, Gothmog of Morgul) get lore-neutral
                      names; Galadriel / Celeborn keep their names but belong to the Galadhrim; no Elbereth.
Ids, order and effects are not touched (ancillaries are saved by position).
usage: python step6d_traits_anc.py [--apply]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from textedit import set_values, sub_values

APPLY = '--apply' in sys.argv
sub_values(os.path.join(TEXT, 'export_vnvs.txt'), [
    (r"the servants of the Dark Lord", "an old enemy"),
    (r"The Dark Lord's shadow", "An old enemy's shadow"),
    (r"The Dark Lord's servants", "An old enemy's servants"),
], key_rx=r'Papal_States', apply=APPLY)
# review fix 2026-12-04: the Hates / Loathes the Yrch traits still showed the White Hand
sub_values(os.path.join(TEXT, 'export_vnvs.txt'), [(r"The White Hand banners of the Yrch", "The banners of the Yrch")], apply=APPLY)
A = {
    'helm_elbereth': 'Helmet of Starlight',
    'darklord_blade': 'Black Blade', 'darklord_blade_desc': 'A trophy taken from a dark host.\\n',
    'darklord_shield': 'Black Shield', 'darklord_shield_desc': 'A trophy taken from a dark host.\\n',
    'darklord_armour': 'Black Armour', 'darklord_armour_desc': 'A trophy of a clear victory over a dark host.\\n',
    'darklord_banner': 'Black Banner', 'darklord_banner_desc': 'A trophy of a crushing victory over a dark host.\\n',
    'ta_aragorn_effects_desc': '+3 Command, +2 Authority, +2 Troop Morale, +2 Chivalry',
    'ta_galadriel': 'Galadriel, Lady of the Galadhrim',
    'ta_galadriel_desc': 'Lady of the Galadhrim, who keeps a power from the first days to defend her people.',
    'ta_celeborn': 'Celeborn of the Galadhrim',
    'ta_celeborn_desc': 'A silver-haired lord of the Galadhrim, patient and wise in counsel.',
    'ta_gothmog': 'Gothmog, Uruk Warlord', 'ta_gothmog_desc': 'A brutal warlord, commander of countless uruks.',
    'ta_saruman': 'The White Counsellor',
    # review fix 2026-12-04: the descriptions no longer quote the book characters (prophecy, "head of his order",
    # "dark lord")
    'ta_saruman_desc': 'A silver-tongued counsellor whose voice bends the will of others.',
    'ta_witchking': 'The Sorcerer-Lord of the North',
    'ta_witchking_desc': 'A sorcerer-lord of the north who rules by fear.',
    'ta_sauron': 'The Nameless Shadow', 'ta_sauron_desc': 'A shadow that follows its bearer and answers to no one.',
    'ta_khamul': 'The Shadow of the East', 'ta_khamul_desc': 'A sorcerer-lord of Rhûn, feared from the steppe to the sea.',
}
set_values(os.path.join(TEXT, 'export_ancillaries.txt'), A, apply=APPLY, keep_lead=True)
# character names in the pools of the Uruks, Yrch, Scros, Angmar and Rhudaur (descr_names.txt keys stay; only the shown name)
N = {
    'Nazgula': 'Gorthak', 'Nazgulb': 'Dulgash', 'Nazgulc': 'Ashburz', 'Nazguld': 'Ulrak the Easterner', 'Nazgule': 'Horgrim',
    'Nazgulf': 'Zagdush', 'Nazgulg': 'Rukhal', 'Nazgulh': 'Uvrak the Rider', 'Nazguli': 'Akhrash',
    'Sauron': 'Azgurth', 'The_Dark_Lord': 'Azgurth', 'Saruman': 'Mauhak',
}
set_values(os.path.join(TEXT, 'names.txt'), N, apply=APPLY, keep_lead=True)
print('applied' if APPLY else 'dry run')
