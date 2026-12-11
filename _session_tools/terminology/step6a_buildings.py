"""Step 6a: building display text (item 1). data/text/export_buildings.txt only; building / level ids are not touched.
Every temple level gets ONE plain name for every culture variant (the engine picks the variant by culture, and several
peoples had no variant for their own culture, e.g. the orcs are `middle_eastern` and the orc line had none).
No real religion (church, masjid, Dievas, Perkunas, Tengir ...) and no Tolkien deity (Melkor, Valar, Elbereth, Eru, Mahal):
owner 2026-12-04. The knightly-order chapter houses keep their names (owner's answer 3).
usage: python step6a_buildings.py [--apply]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from textedit import set_values, sub_values

APPLY = '--apply' in sys.argv
CULTURES = ['eastern_european', 'northern_european', 'southern_european', 'middle_eastern', 'greek']
# chain -> (chain display name, people, {level id: name})
TEMPLES = {
    'temple_catholic': ('Blood Shrines', 'Orcs', {
        'small_church': 'Totem Pit', 'church': 'Blood Shrine', 'abbey': 'Hall of Skulls', 'cathedral': 'War Temple',
        'huge_cathedral': 'Great War Temple', 'small_chapel': 'Camp Totem', 'chapel': 'Fort Shrine'}),
    'temple_orthodox': ('Groves of Song', 'Elves', {
        'small_church_o': 'Starlit Glade', 'church_o': 'Grove of Song', 'abbey_o': 'Hall of Lore',
        'cathedral_o': 'House of Starlight', 'huge_cathedral_o': 'High Sanctuary of the Stars',
        'small_chapel_o': 'Watch Grove', 'chapel_o': 'Moonlit Hall'}),
    'temple_muslim': ('Temples of the Faithful', 'Eneidain', {
        'small_masjid': 'Wayside Shrine', 'masjid': 'Hall of Remembrance', 'minareted_masjid': 'Temple of the Faithful',
        'jama': 'Great Temple of the West', 'great_jama': 'Temple of the Star', 'c_small_masjid': 'Watch Shrine',
        'c_masjid': 'Hall of the Faithful'}),
    'temple_dievas': ('Hearth Shrines', 'Northmen', {
        'dievas_altar': 'Hearth Altar', 'dievas_sanctuary': 'Hall of the Fathers', 'dievas_temple': 'Great Rite-Hall',
        'c_dievas_altar': 'Hall Altar'}),
    'temple_perkunas': ('Shrines of the East', 'Easterlings', {
        'perkunas_altar': 'Altar of the East', 'perkunas_sanctuary': 'Sanctuary of the Sun',
        'perkunas_temple': 'Great Temple of the East', 'c_perkunas_altar': 'Standing Stones'}),
    'temple_giltine': ('Dark Altars', 'Undead', {
        'giltine_altar': 'Dark Altar', 'giltine_sanctuary': 'Sanctuary of Shadow', 'giltine_temple': 'Temple of the Black Flame',
        'c_giltine_altar': 'Black Altar'}),
    'temple_tengir': ('Halls of the Ancestors', 'Dwarves', {
        'tengir_altar': 'Ancestor Altar', 'tengir_sanctuary': 'Hall of Ancestors', 'tengir_temple': 'Great Halls of the Ancestors',
        'c_tengir_altar': 'Forge Altar'}),
    'temple_southmen': ('Sun Shrines', 'Southmen', {
        'southmen_altar': 'Desert Altar', 'southmen_sanctuary': 'Southron Sanctuary', 'southmen_temple': 'Temple of the Sun',
        'c_southmen_altar': 'Oasis Altar'}),
    'temple_polish': ('Village Shrines', 'Poles', {
        'polish_altar': 'Village Shrine', 'polish_sanctuary': 'Sanctuary of the Ancestors',
        'polish_temple': 'Great Temple of the Realm', 'c_polish_altar': 'Fortress Shrine'}),
}
SHORT = 'Spreads the faith, public order, population growth.'
V = {}
for chain, (cname, people, levels) in TEMPLES.items():
    V[chain + '_name'] = cname
    V[chain + '_castle_name'] = cname
    for lv, name in levels.items():
        art = 'An' if name[0] in 'AEIOU' else 'A'
        desc = f'{art} {name[0].lower() + name[1:]} of the {people}. It spreads their faith, raises public order and grows the population.'
        for c in CULTURES:
            V[f'{lv}_{c}'] = name
            V[f'{lv}_{c}_desc'] = desc
            V[f'{lv}_{c}_desc_short'] = SHORT

# guilds, hospitals, schools that carried a real-religion word
OTHER = {
    'guild_theologians_guild_name': "Loremasters' Guild",
    'hospital_name': 'Houses of Healing',
}
for c in CULTURES:
    OTHER[f'theologians_guild_{c}'] = "Loremasters' Guild"
    OTHER[f'm_theologians_guild_{c}'] = "Master Loremasters' Guild"
    OTHER[f'gm_theologians_guild_{c}'] = "Loremasters' Guild Headquarters"
    for lv, nm, sh in (('theologians_guild', "A Loremasters' Guild house", 'improves the learning of the realm\'s envoys and lords.'),
                       ('m_theologians_guild', "A Master Loremasters' Guild house", 'further improves the learning of the realm\'s envoys and lords.'),
                       ('gm_theologians_guild', "The Loremasters' Guild Headquarters", 'greatly improves the learning of the realm\'s envoys and lords.')):
        OTHER[f'{lv}_{c}_desc'] = ('Rather than a place of worship, the house of the Loremasters is a place of study, contemplation and '
                                   'very careful debate: old texts, relics and their meanings are examined here, and little is concluded in haste.')
        OTHER[f'{lv}_{c}_desc_short'] = f'{nm} {sh}'
OTHER.update({
    'bimaristan_middle_eastern': 'House of Healing',
    'bimaristan_middle_eastern_desc': 'A house of healing takes in the sick and the wounded. It is built where the air is clean, and each sickness is treated in its own hall, so that it does not spread.',
    'bimaristan_middle_eastern_desc_short': 'A House of Healing improves public health and lowers retraining costs in its host city.',
    'great_bimaristan_middle_eastern': 'Great House of Healing',
    'great_bimaristan_middle_eastern_desc': 'A great house of healing, with gardens, baths and many halls, where the best healers of the realm teach as well as treat.',
    'great_bimaristan_middle_eastern_desc_short': 'A Great House of Healing improves public health markedly, and also significantly lowers retraining costs in its host city.',
    'school_middle_eastern': 'School',
})
# wonders standing in the real cities of the map (7 are placed in descr_strat): no real church / mosque names
WONDERS = {
    ('wonders2_name', 'wonder_hagia_sophia'): ('The Great Dome', 'A vast domed hall raised by builders long gone. No one living could build its like, and travellers cross seas to stand under it.'),
    ('wonders3_name', 'wonder_holy_sepulchre'): ('The Tomb on the Hill', 'An ancient tomb on a hill above the city, older than any record. Many peoples have held it, and each has left something behind.'),
    ('wonders4_name', 'wonder_dome_rock'): ('The Golden Dome', 'A dome sheathed in gold above a bare rock. Whoever holds the city holds the dome, and guards it jealously.'),
    ('wonders5_name', 'wonder_kaaba'): ('The Black Stone', 'A plain square house of stone in a desert valley, with a black stone set in its corner. The tribes of the south have gathered here longer than anyone remembers.'),
    ('wonders6_name', 'wonder_st_marks_basilica'): ('The Lagoon Hall', 'A hall of five domes and gilded walls, built with the spoils of a hundred voyages. It shows what a city of merchants can afford.'),
    ('wonders7_name', 'wonder_notre_dame'): ('The River Towers', 'Twin towers and a great hall of glass and stone on an island in the river. Generations of masons spent their lives on it.'),
    ('wonders8_name', 'wonder_cordoba_mosque'): ('Hall of a Thousand Arches', 'A hall of a thousand arches in jasper, onyx, marble and granite. Each master of the city has added to it.'),
}
for (chain, lv), (name, desc) in WONDERS.items():
    OTHER[chain] = name
    OTHER[lv] = name
    OTHER[lv + '_desc'] = desc
    OTHER[lv + '_desc_short'] = 'The people of the city are happy to have such a wonder within their walls.'
for c in ('eastern_european', 'greek'):
    OTHER[f'ikoner_studio_{c}'] = "Artists' Studio"
    OTHER[f'master_ikoner_studio_{c}'] = "Master Artists' Studio"
    OTHER[f'ikoner_studio_{c}_desc'] = "A city that is home to an artists' studio attracts enough competent painters and carvers to beautify the halls and shrines of the region."
    OTHER[f'ikoner_studio_{c}_desc_short'] = "An Artists' Studio reduces squalor, and amplifies the effects of shrines."
    OTHER[f'master_ikoner_studio_{c}_desc'] = "A master artists' studio is essentially an art school, where an old master passes on the craft to the next generation."
    OTHER[f'master_ikoner_studio_{c}_desc_short'] = "A Master Artists' Studio reduces squalor, and amplifies the effects of shrines."
OTHER['kings_stables_middle_eastern'] = 'Royal Stables'
V.update(OTHER)
print(len(V), 'keys')
set_values(os.path.join(TEXT, 'export_buildings.txt'), V, add=True, apply=APPLY)
# vanilla prose of other buildings that names a real faith (shown to elves and orcs, who are `middle_eastern`)
PROSE = [
    (r'the natural affinity the Islamic people have with the horse', 'a natural affinity with the horse'),
    (r'The Qur.an instructs the followers of Islam that intoxication is wrong, but this does not mean that Muslims will not gather to drink, it simply dictates what they choose to avoid consuming\.\s*', ''),
    (r'The larger cities in the Islamic world', 'The larger cities of the realm'),
    (r'upright men of Islam', 'upright folk'),
    (r'"A mighty fortress is our God\.\.\." but large', 'Faith is a mighty fortress, but large'),
    (r'a large Islamic town', 'a large town'),
    (r'All Islamic factions have', 'All realms have'),
    (r'the ruling class in Islam', 'the ruling class'),
    (r'the Catholic church and royal courts', 'temples and royal courts'),
    (r"the Caliph's Stables", 'the Royal Stables'),
    (r"feared by Islam's enemies", 'feared by their enemies'),
    (r" and an understanding of the Qur.an", ''),
]
sub_values(os.path.join(TEXT, 'export_buildings.txt'), PROSE, key_rx=r'_desc', apply=APPLY)
print('applied' if APPLY else 'dry run')
