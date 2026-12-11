"""Build mu_campaign.py (Ork Mutates faction setup, slot kwarezm) from da_campaign.py with explicit replacements."""
SRC = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\da_campaign.py'
DST = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\mu_campaign.py'
t = open(SRC, 'rb').read().decode('utf-8').replace('\r\n', '\n')
def rep(a, b):
    global t
    assert t.count(a) == 1, 'count %d for: %s' % (t.count(a), a[:90])
    t = t.replace(a, b)
rep('"""Stage 2a: make Dol Amroth (slot aragon) a real campaign faction in SS6.3 (adapted from dwarf_campaign.py).',
    '"""Ork Mutates faction setup (slot kwarezm), adapted from da_campaign.py (Dol Amroth).')
rep("usage: python da_campaign.py [--apply] [--restore]   (backup: snap_da_campaign)", "usage: python mu_campaign.py [--apply] [--restore]   (backup: snap_mu_campaign)")
rep("SNAP = F2 + r'\\snap_da_campaign'", "SNAP = F2 + r'\\snap_mu_campaign'")
rep("FAC = 'aragon'", "FAC = 'kwarezm'")
rep("REGIONS = ['Constantinople', 'Adrianople', 'Canakkale', 'Nicaea']", "REGIONS = ['Alexandria', 'Cairo', 'Damietta']")
rep("COLOURS = ('0, 32, 83', '124, 152, 200')   # D&C Dol Amroth blue/silver", "COLOURS = ('38, 105, 39', '199, 59, 44')   # BOTET orc green/red")
# characters
i0 = t.index("LEADER_TRAITS = "); i1 = t.index("WIFE = ")
new_chars = '''LEADER_TRAITS = 'Factionleader 1 , MilitaryInclination 1 , NaturalMilitarySkill 2 , GoodCommander 2 , BattleDread 1 , HarshJustice 2 , ReligionStarter 1 '
HEIR_TRAITS = 'Factionheir 1 , LoyaltyStarter 1 , ReligionStarter 1 , GovernorInclination 1 , GoodCommander 1 '
CHARS = [
    ('Gorbad', 'leader', 50, LEADER_TRAITS, [("Mutate Warlord's Guard", 2), ('Black Orcs', 1), ('Black Orcs', 1), ('Mutate Big Uns', 1), ('Mutate Big Uns', 1),
                                              ('Mutate Boyz', 1), ('Mutate Boyz', 1), ('Mutate Stabbas', 1), ('Mutate Arrer Boyz', 1), ('Mutate Arrer Boyz', 1)]),
    ('Morglum', 'heir', 22, HEIR_TRAITS, [('Mutate Boar Big Uns', 1), ('Mutate Boar Boyz', 1), ('Mutate Boar Boyz', 1), ('Savage Mutates', 1), ('Savage Mutates', 1),
                                          ('Savage Big Uns', 1), ('Mutate Boyz', 1), ('Mutate Arrer Boyz', 1)]),
]
'''
t = t[:i0] + new_chars + t[i1:]
rep("WIFE = ('Laeriel', 'Adrahil', 'Imrahil', 58)", "WIFE = ('Nar', 'Gorbad', 'Morglum', 44)")
rep("cap = settlement_tile('Constantinople')\nprint('Constantinople settlement-tile candidates:', cap)", "cap = settlement_tile('Cairo')\nprint('Cairo settlement-tile candidates:', cap)")
rep("pre = 'faction\\t%s, %s\\r\\nai_label\\t\\tcatholic\\r\\ndenari\\t10000\\r\\ndenari_kings_purse\\t8000\\r\\n' % (FAC, style)",
    "pre = 'faction\\t%s, %s\\r\\nai_label\\t\\tcatholic\\r\\ndenari\\t10000\\r\\ndenari_kings_purse\\t8000\\r\\n' % (FAC, style)")
rep("nb = re.sub(r'(?m)^(religion\\s+)\\S+', r'\\1islam', nb)", "nb = re.sub(r'(?m)^(religion\\s+)\\S+', r'\\1catholic', nb)")
rep("nb = re.sub(r'(?m)^(can_have_princess\\s+)\\S+', r'\\1yes', nb)", "nb = re.sub(r'(?m)^(can_have_princess\\s+)\\S+', r'\\1no', nb)")
rep("REL = 'religions { orcish 0 elvish 0 eneidain 90 southron 0 heretic 5 dwarves 0 polish 0 evil 0 northmen 5 rhun 0 }'",
    "REL = 'religions { orcish 90 elvish 0 eneidain 0 southron 0 heretic 5 dwarves 0 polish 0 evil 0 northmen 5 rhun 0 }'")
# names: source = BOTET turks
rep("ddn = rd(DC + r'\\descr_names.txt')", "ddn = rd(DC + r'\\descr_names.txt')")
rep("SS, DC = B + r'\\SS6.3\\data', B + r'\\Divide_and_Conquer\\data'", "SS, DC = B + r'\\SS6.3\\data', B + r'\\BOTETv3\\data'")
rep("newb = dblk['denmark'].replace('\\r\\n', '\\n')\nnewb = re.sub(r'^faction:\\s*denmark', 'faction: aragon', newb, count=1).replace('\\n', eol)",
    "newb = dblk['turks'].replace('\\r\\n', '\\n')\nnewb = re.sub(r'^faction:\\s*turks', 'faction: kwarezm', newb, count=1).replace('\\n', eol)")
rep("    if re.match(r'^DENMARK(_.*)?$', kk) or re.match(r'^EMT_DENMARK_', kk):\n        tk = kk.replace('DENMARK', 'ARAGON', 1)",
    "    if re.match(r'^TURKS(_.*)?$', kk) or re.match(r'^EMT_TURKS_', kk):\n        tk = kk.replace('TURKS', 'KWAREZM', 1)")
rep("acc = re.sub(r'(?m)^(\\s*factions\\s+)aragon, jerusalem\\s*$', r'\\1jerusalem', acc)\nacc = set_acc(acc, 'DolAmroth', 'aragon')",
    "acc = re.sub(r'(?m)^(\\s*factions\\s+)spain, venice, kwarezm\\s*$', r'\\1spain, venice', acc)\nacc = set_acc(acc, 'Uruks', 'kwarezm')")
rep("print('settlements moved to aragon:', REGIONS)", "print('settlements moved to kwarezm:', REGIONS)")
rep("print('  !! %s not in the aragon name list' % n)", "print('  !! %s not in the kwarezm name list' % n)")
t = t.replace("'\\taragon\\r\\n'", "'\\tkwarezm\\r\\n'").replace("\\taragon\\r\\n(.*?end", "\\tkwarezm\\r\\n(.*?end").replace("'aragon not in nonplayable'", "'kwarezm not in nonplayable'")
open(DST, 'wb').write(t.encode('utf-8'))
print('written', DST)
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
