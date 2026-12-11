"""Step 6f: unit display NAMES (item 5, stages 5a + 5b + 5c). Only data/text/export_units.txt changes; unit types and
dictionary keys are never renamed.
Rule (plan section 6.1): a name says who fields the unit, in that people's own word, and nothing else.
  5a  no other faction's people, no Sauron's order (Nazgul, Witch-king, Khamul, Saruman, Isengard, White Hand, Great Evil,
      Melkor ...), no book characters, no broken text
  5b  no Middle-earth place on a roster that does not live in Middle-earth; kept where the mod has the place as a
      protectorate / fief (Gondor's fiefs, Cardolan) and for the dwarf house names
  5c  swept rosters: every unit carries its people. A name that already carries the people, or one of the roster's own
      sub-people words (SUB), is kept; any other name gets the people prefix. Rosters whose convention the owner already set
      (adunaim, lindon, noldor, galadhrim, dale, dunland, variags, duergar, scros, imperium, europa, tanarukk, forest, svart)
      only get their explicit fixes.
Ships keep their names. The old -> new list is written to docs/UNIT_RENAMES_2026-12-04.md.
usage: python step6f_units.py [--apply]"""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from textedit import set_values
import unit_names as U

APPLY = '--apply' in sys.argv
# faction -> (prefix, regex of words that already say "ours" (None = explicit fixes only), {old name: new}, {type: new})
R = {}


def roster(f, prefix, sub, names=None, types=None):
    R[f] = (prefix, sub, names or {}, types or {})


roster('alpenluin', 'Altishar', r'Altishar', {
    'Dragonslayers of Ered-Mithrin': 'Altishar Dragonslayers', 'Dawi Labourers': 'Altishar Labourers',
    'Dawi Travellers': 'Altishar Travellers', 'Tumunzahar Nobles': 'Altishar Nobles',
    "Azaghâl's Tomb Protectors": 'Altishar Tomb Guard', 'Gabilgathol Guard': 'Altishar Hold Guard',
    'Beleriand Honour Guard': 'Altishar Honour Guard', 'Ered Luin Mortar': 'Altishar Mortar',
    'Gabilgathol Pikemen': 'Altishar Hold Pikemen', 'War Boars of the Blue Mountains': 'Altishar War Boars',
    'Buzra-dûm Ziraknazg': 'Altishar Hold Champions', "Durin's Warborn": 'Altishar Warborn'})
roster('amroth', 'Dol Amroth', r'Amroth', {
    'Tirith Aear Wardens': 'Dol Amroth Tower Wardens', 'Knights of the Tirith Aear': 'Dol Amroth Tower Knights',
    'Knights of the Silver Swan': 'Dol Amroth Swan Knights', 'Royal Swan-Guard': 'Dol Amroth Swan-Guard',
    'Nimrodel Mariners': 'Dol Amroth Mariners', 'Gondor Militia': 'Dol Amroth Militia'})
roster('anduin', 'Anduin Vale', r'Anduin|Beorning|Woodm[ae]n|Éothéod|Framsguard', {
    'Vale Archers': 'Anduin Vale Archers', 'Woodland Realm Axemen': 'Anduin Vale Axemen',
    'Greenwood Foresters': 'Anduin Vale Foresters'})
roster('arnor', 'Arnor', r'Arnor', {
    'Knights of Annúminas': 'Arnor Royal Knights', 'Dismounted Arnor Knights (DaC)': 'Arnor Foot Knights',
    'Arthedain Cannon': 'Arnor Cannon', 'Arthedain Riflemen': 'Arnor Riflemen'})
roster('dale', 'Dale', None, {'Bardian Marksmen': 'Dale Household Marksmen'})
roster('dominion', 'Angmar', r'Angmar', {'Angmarim Guardians of Carn Dûm': 'Angmarim Hold Guardians'})
roster('dunland', 'Dunland', None, {'Guards of the Orthanc': 'Dunland Tower Guards'})
roster('eldar', 'Eldar', r'Eldar', {
    'Nobles of Mithlond': 'Eldar Foot Nobles', 'Smiths of Eregion': 'Eldar Smiths', 'Imladris Riders': 'Eldar Riders',
    'Imladris Cannon': 'Eldar Cannon', 'Imladris Arquebusiers': 'Eldar Arquebusiers'})
roster('eriador', 'Eriador', r'Eriador|Cardolan', {
    'Greenway Guards': 'Eriador Road Guards', 'Greenway Sentries': 'Eriador Road Sentries',
    'Mounted Tharbad': 'Eriador Mounted Guard', 'Tharbad Warhammers': 'Eriador Warhammers',
    'Tharbad Hammerguard': 'Eriador Hammerguard'}, {
    'Bree Archer Militia': 'Eriador Archer Militia', 'Bree Archer Militia Spawn': 'Eriador Archer Volunteers',
    'Breeland Militia': 'Eriador Town Militia', 'Breeland Militia Spawn': 'Eriador Town Volunteers'})
roster('goblins', 'Goblin', r'Goblin', {
    'Black Pit Halberd': 'Goblin Deep Pit Halberds', 'Black Pit Spears': 'Goblin Deep Pit Spears',
    'Black Pit Crossbows': 'Goblin Deep Pit Crossbows', 'Black Pit Warg-Riders': 'Goblin Deep Pit Warg-Riders',
    'Ondonti Marauders': 'Goblin Marauders', 'Ondonti Band': 'Goblin Spear Band', 'Moria Arquebusiers': 'Goblin Arquebusiers',
    'Moria Cannon': 'Goblin Cannon', 'Uruk Overseers': 'Goblin Overseers', "Azog's Defilers": 'Goblin Defilers'}, {
    'Moria Orcs Mercs': 'Goblin Heavy Raiders'})
roster('gondor', 'Gondor', r'Gondor|Lossarnach|Lebennin|Lamedon|Pinnath Gelin|Green Hills|Ithilien|Pelargir|Blackroot|Anfalas|Ringlo', {
    'Minas Ithil Guardians': 'Gondor Citadel Guardians', 'Guards of Osgiliath': 'Gondor City Guards',
    "Boromir's Company": "Gondor Captain's Company", 'Osgiliath Veterans': 'Gondor Veterans',
    'Númenórean Marksmen': 'Gondor Marksmen', 'Pharazim Swordmasters': 'Gondor Swordmasters'})
roster('harad', 'Harad', r'Harad|Southron', {})
roster('hell', 'Hell', r'\bHell', {'The Touched of the Great Evil': 'Hell Touched'})
roster('laconum', 'Lacon-Um', r'Lacon-Um', {
    'Khazad-dûm Guardians': 'Lacon-Um Guardians', 'Hammers of Gundabad': 'Lacon-Um Hammers', "Balin's Guard": 'Lacon-Um Guard',
    'Khazad Volunteers': 'Lacon-Um Volunteers', 'Khazad Sentries': 'Lacon-Um Sentries',
    'Hithaeglir Beast Hunters': 'Lacon-Um Beast Hunters', 'Khazad-dûm Reclaimers': 'Lacon-Um Reclaimers',
    'Khazad-dum Mortar': 'Lacon-Um Mortar', 'Khazad War-Goat Spearguard': 'Lacon-Um War-Goat Spearguard'})
roster('norgebor', 'Norgebor', r'Norgebor', {
    "Durin's Guard": 'Norgebor Guard', 'Iron Hills Mattocks': 'Norgebor Mattocks', 'Erebor Mortar': 'Norgebor Mortar',
    'Legionaries of Erebor': 'Norgebor Legionaries'})
roster('ondonti', 'Ondonti', r'Ondonti', {
    'Angmarim Mount Gram Marauders': 'Ondonti Mountain Marauders', 'Angmarim Mount Gram Raiders': 'Ondonti Mountain Raiders',
    'Pale Uruks': 'Ondonti Pale Orcs', 'Pale Uruk Glaives': 'Ondonti Pale Orc Glaives', 'Pale Uruk Spears': 'Ondonti Pale Orc Spears',
    'Pale Uruk Archers': 'Ondonti Pale Orc Archers', 'Gundabad Cannon': 'Ondonti Cannon',
    'Gundabad Arquebusiers': 'Ondonti Arquebusiers'})
roster('rhudaur', 'Rhudaur', r'Rhudaur', {
    'Angmarim Warriors': 'Rhudaur Warriors', 'Angmarim Pikemen': 'Rhudaur Pikemen', 'Angmarim Archers': 'Rhudaur Archers',
    'Black Hammerguard of Angmar': 'Rhudaur Black Hammerguard', 'Black Pikeguard of Angmar': 'Rhudaur Black Pikeguard',
    'Dreadguard Of Carn-Dûm': 'Rhudaur Dreadguard', 'Angmar Shadowmaces': 'Rhudaur Shadowmaces',
    'Angmar Shadowswords': 'Rhudaur Shadowswords', 'Angmar Shadowkights': 'Rhudaur Shadowknights',
    'Guardians of Carn Dûm': 'Rhudaur Hold Guardians', 'Witch-Realm Inquisitors': 'Rhudaur Dread Wardens'})
roster('rhun', 'Rhûn', r'Rhûn|Easterling|Balchoth', {
    'Dismounted Variags': 'Rhûn Dismounted Raiders', 'Variag Raiders': 'Rhûn Steppe Raiders',
    'Khamûl’s Shadowguard': 'Rhûn Shadowguard', 'Khamûl’s Shadow Rangers': 'Rhûn Shadow Rangers',
    "Khamûl's Shadowknights": 'Rhûn Shadowknights', 'Rhun Cannon': 'Rhûn Cannon', 'Rhun Arquebusiers': 'Rhûn Arquebusiers',
    'Rhun Riflemen': 'Rhûn Riflemen', 'Rhûnnic Spearmen': 'Rhûn Spearmen', 'Rhûnnic Warriors': 'Rhûn Warriors'}, {
    'Scythed Chariot': 'Rhûn Scythed Chariots'})
roster('rohan', 'Rohan', r'Rohan|Rohirrim|Eorling|Éored', {
    'Riddermark Axemen': 'Rohan Axemen', 'Riddermark Skirmishers': 'Rohan Skirmishers', 'Riddermark Cavalry': 'Rohan Cavalry',
    'Helmingas': 'Rohan Archers', 'Dwarven Warriors': 'Rohan Dwarf Auxiliaries', 'Riders of the Westfold': 'Rohan Border Riders',
    "Theoden's regiment": "Rohan King's Guard", 'Guard of the Golden Hall': 'Rohan Hall Guard',
    'Guard of the Caves': 'Rohan Hold Guard', 'Mearas Horse Guards': 'Rohan Mearas Horse Guards',
    'The Red Shields of Erkenbrand': 'Rohan Red Shields'})
roster('scros', 'Scros', None, {
    'Crag Goblin Axemen': 'Crag Axemen', 'Crag Goblin Ravagers': 'Crag Ravagers', 'Crag Goblin Spearmen': 'Crag Spearmen',
    'Crag Goblin Slingers': 'Crag Slingers', 'Crag Goblin Warg Riders': 'Crag Warg Riders'})
roster('silvan', 'Sindar', r'Sindar|Nandor', {
    'Knights of Erynnor': 'Sindar Knights', 'Sentries of Erynnor': 'Sindar Sentries', 'Wardens of Erynnor': 'Sindar Wardens',
    'Erynnor Horsearchers': 'Sindar Horse Archers', 'Erynnor Guard Swordsmen': 'Sindar Guard Swordsmen',
    'Erynnor Guard Spearmen': 'Sindar Guard Spearmen', 'Erynnor Guard Archers': 'Sindar Guard Archers',
    'Erynnor Riflemen': 'Sindar Riflemen', 'Woodland Serpentine': 'Sindar Serpentine', 'Woodland Cannon': 'Sindar Cannon',
    'Woodland Arquebusiers': 'Sindar Arquebusiers', 'Hunters of Oromë': 'Sindar Hunters'}, {
    'Elf Bodyguard': "Sindar Lord's Guard"})
roster('thorns', 'Thornland', r'Thorn|Vintner|Moriquendi', {
    'Dorwinion Cannon': 'Thorn Cannon', 'Dorwinion Arquebusiers': 'Thorn Arquebusiers'}, {
    'Moriquendi Protectors': 'Moriquendi Sworn Protectors', 'Moriquendi Sentinels': 'Moriquendi Sworn Sentinels'})
roster('undead', 'Undead', r'Undead|Tomb|Wreck|Draugr', {
    'The Warriors of the Great Evil': 'Undead Warriors', 'The Dead Lances of the Great Evil': 'Undead Lances',
    'The Dead Mounted Axes of the Great Evil': 'Undead Mounted Axes', 'The Unchosen of the Great Evil': 'Undead Unchosen',
    'The Dead Longswords of the Great Evil': 'Undead Longswords', 'The Dead Bows of the Great Evil': 'Undead Bows',
    'The Dead Spears of the Great Evil': 'Undead Spears', 'The Dead Swords of the Great Evil': 'Undead Swords',
    'The Untouched of the Great Evil': 'Undead Untouched'})
roster('uruks', 'Uruk', r'\bUruk', {
    'Morannon Guard': 'Uruk Gate Guard', 'Nazgûl': 'Uruk Black Captains', 'Mounted Nazgûl': 'Uruk Mounted Black Captains',
    'Dismounted Black Númenóreans': 'Uruk Black Guard', 'Black Númenóreans': 'Uruk Black Guard Riders',
    'The Chosen of the Great Evil': 'Uruk Chosen', 'The Brushed of the Great Evil': 'Uruk Marked',
    'Temple Knights': 'Uruk Shrine Knights', 'Temple Wards': 'Uruk Shrine Wards', 'Temple Marksmen': 'Uruk Shrine Marksmen',
    'Corsairs': 'Uruk Sea Raiders', 'Southron Warband': 'Uruk Auxiliary Spearmen', 'Haradrim Archers': 'Uruk Auxiliary Archers',
    'Witch kings regiment': "Uruk Chieftain's Guard", 'Názgul regiment': "Uruk Warlord's Guard",
    'Minas Morgul Guardians': 'Uruk Tower Guardians', 'Guldur Slayers': 'Uruk Slayers', 'Mordor Cannon': 'Uruk Cannon',
    "Melkor's Chosen": 'Uruk Black Chosen', 'Olog-Hai': 'Uruk Olog-hai', 'Uruks': 'Uruks'}, {
    'Mordor Archers': 'Uruk Snaga Archers', 'Mordor Archers Mercs': 'Uruk Snaga Bowmen', 'Orc Band': 'Uruk Band'})
roster('yrch', 'Yrch', r'Yrch', {
    'Orthanc Axe Guard': 'Yrch Axe Guard', 'Nazg-hai': "Yrch Warlord's Guard", 'Isengard Cannon': 'Yrch Cannon',
    'Isengard Mortar': 'Yrch Mortar', 'Isengard Arquebusiers': 'Yrch Arquebusiers', "Lurtz's Hunting Pack": 'Yrch Hunting Pack',
    'Guard of the Hand': "Yrch Chieftain's Guard", 'Uruk-hai Spearguard': 'Yrch Spearguard', 'Uruk-hai Crossbow': 'Yrch Crossbows',
    'Orthanc Guard': 'Yrch Tower Guard', 'Champions of the White-Hand': 'Yrch Champions',
    'Trolls of the White-Hand': 'Yrch Trolls', 'Half-Trolls of the White-Hand': 'Yrch Half-Trolls'}, {
    'Dunlendings': 'Yrch Wildmen Clansmen', 'Dunlendings Mercs': 'Yrch Wildmen Raiders'})
# units shared by two peoples: one people-neutral name (type -> name)
SHARED = {'Variag Lancers': 'Steppe Lancers', 'Athala Rangers': 'Athala Rangers'}

# review fixes 2026-12-04, by unit type, whoever owns it: the lesser orcs of the Uruks are "Snaga" (not "Uruk Orc ..."),
# no doubled own-language word, and the rebel-only units that carried a Middle-earth place
FINAL = {'me_orc_band': 'Uruk Snaga Band', 'me_orc_host': 'Uruk Snaga Host', 'Mordor Orcs': 'Uruk Snaga Raiders',
         'me_rhalkhun_dragonpikes': 'Rhûn Dragonpikes', 'Khazad Guard': 'Dwarven Hall Guards',
         'Mattocks Iron': 'Dwarven Mattock Warriors', 'Gundabad Hammers': 'Mountain Orc Hammers'}

units = U.load_units()
assert set(FINAL) <= {u['type'] for u in units}, set(FINAL) - {u['type'] for u in units}
new = {}                                   # type -> new name
for u in units:
    if u['type'] in FINAL:
        new[u['type']] = FINAL[u['type']]
        continue
    if u['type'] in SHARED:
        new[u['type']] = SHARED[u['type']]
        continue
    if len(u['real']) != 1 or u['real'][0] not in R:
        continue
    prefix, sub, names, types = R[u['real'][0]]
    n = u['name']
    if u['type'] in types:
        new[u['type']] = types[u['type']]
    elif n in names:
        new[u['type']] = names[n]
    elif sub is None or u['cat'] == 'ship' or re.search(sub, n):
        continue
    else:
        new[u['type']] = prefix + ' ' + re.sub(r'^The ', '', n)
# every explicit entry must have been used
used = set(new.values()) | {u['name'] for u in units}          # a second run finds the new names already in place
for f, (prefix, sub, names, types) in R.items():
    for old, nn in list(names.items()) + list(types.items()):
        assert nn in used, ('unused entry', f, old)
V, rows, addkeys = {}, [], {}
for u in units:
    nn = new.get(u['type'])
    if nn is None or nn == u['name']:
        continue
    rows.append((','.join(u['real']), u['name'], nn, u['type']))
    if u['key'] is None:                    # no text entry at all (Scythed Chariot)
        addkeys[u['dict']] = nn
        addkeys[u['dict'] + '_descr'] = '\\n\\nHeavy war chariots with scythed wheels, driven into packed infantry to break it apart.'
        addkeys[u['dict'] + '_descr_short'] = 'Scythed war chariots that break formed infantry.'
    else:
        V[u['key']] = nn
# uniqueness inside each roster after the change
final = collections.defaultdict(list)
for u in units:
    if u['cat'] == 'ship':
        continue
    for o in u['real']:
        final[(o, new.get(u['type'], u['name']))].append(u['type'])
dups = {k: v for k, v in final.items() if len(v) > 1}
print(len(rows), 'names change;', len(addkeys), 'keys added; duplicates inside a roster after the change:', len(dups))
for k, v in sorted(dups.items()):
    print('   DUP', k, v)
P = os.path.join(TEXT, 'export_units.txt')
set_values(P, V, apply=APPLY)
if addkeys:
    set_values(P, addkeys, add=True, apply=APPLY)
if '--list' in sys.argv:
    for r in sorted(rows):
        print(f'{r[0]:10s} {r[1]:42s} -> {r[2]}')
if APPLY:
    # the list is the difference between the pre-migration backup and the file now, so a second run rewrites it in full
    orig = {k.lower(): v.strip() for k, v, _ in text_entries(os.path.join(BACKUP, 'data', 'text', 'export_units.txt'))}
    by = collections.defaultdict(list)
    for u in U.load_units():
        was = orig.get(u['dict'].lower(), '(no text)')
        if (u['real'] or u['own'] == ['slave']) and was != u['name']:
            by[(','.join(u['real']) or 'rebels only') if len(u['real']) < 6 else 'shared'].append((was, u['name'], u['type']))
    out = os.path.join(MOD, 'docs', 'UNIT_RENAMES_2026-12-04.md')
    NL = chr(10)
    with open(out, 'w', encoding='utf-8', newline=NL) as fh:
        fh.write('# Unit display renames, 2026-12-04 (terminology migration, item 5)' + NL + NL +
                 'Only the shown name changed (`data/text/export_units.txt`). The internal type in the last column is unchanged.' + NL +
                 'Rule and stages: `docs/TERMINOLOGY_MIGRATION_PLAN.md` section 6. Tool: `_session_tools/terminology/step6f_units.py`.' + NL +
                 'Check: `python _session_tools/terminology/unit_names.py` (classes A, B, C, E must be empty).' + NL)
        for f in sorted(by):
            fh.write(NL + f'## {f} ({len(by[f])})' + NL + NL + '| Was | Now | Internal type |' + NL + '|---|---|---|' + NL)
            for r in sorted(by[f]):
                fh.write(f'| {r[0]} | {r[1]} | `{r[2]}` |' + NL)
    print('wrote', out, sum(len(v) for v in by.values()), 'rows')
print('applied' if APPLY else 'dry run')
