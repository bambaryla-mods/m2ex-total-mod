"""Shared helpers for B2 renames (faction/unit display text). Text files are UTF-16 LE with BOM; delete the matching .strings.bin after writing."""
import os, re
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
TXT = SS + r'\text'

def read_text(name):
    b = open(TXT + '\\' + name, 'rb').read()
    if b[:2] == b'\xff\xfe': return b[2:].decode('utf-16-le'), 'utf16'
    if b[:3] == b'\xef\xbb\xbf': return b[3:].decode('utf-8'), 'utf8bom'
    return b.decode('latin-1'), 'latin1'

def write_text(name, text, enc):
    p = TXT + '\\' + name
    if enc == 'utf16': b = b'\xff\xfe' + text.encode('utf-16-le')
    elif enc == 'utf8bom': b = b'\xef\xbb\xbf' + text.encode('utf-8')
    else: b = text.encode('latin-1')
    open(p, 'wb').write(b)
    sb = p + '.strings.bin'
    if os.path.exists(sb): os.remove(sb)

def edu_units():
    """type -> dict(dictionary, owners[list]) from export_descr_unit.txt"""
    t = open(SS + r'\export_descr_unit.txt', 'rb').read().decode('latin-1')
    out = {}
    for blk in re.split(r'(?m)^(?=type\s)', t):
        m = re.match(r'type\s+(.+?)\s*[\r\n]', blk)
        if not m: continue
        d = re.search(r'(?m)^dictionary\s+(\S+)', blk); o = re.search(r'(?m)^ownership\s+(.+?)\s*[\r\n]', blk)
        out[m.group(1)] = {'dict': d.group(1) if d else None, 'owners': [x.strip() for x in o.group(1).split(',')] if o else []}
    return out

# slot -> (old display name, new faction name, {old word regex: new word}) ; plural forms handled explicitly in the word maps
FACTIONS = {
    'england':  ('Hordes of Mordor',                      'Clans of Uruks',                          {r'\bMordor\b': 'Uruk', r'\bOrcs\b': 'Uruks', r'\bOrc\b': 'Uruk', r'\bGoblins\b': 'Uruks', r'\bGoblin\b': 'Uruk'}),
    'france':   ('Uruk-Hai Legions',                      'Legions of Yrch',                         {r'\bIsengard\b': 'Yrch', r'\bUruk-Hai\b': 'Yrch', r'\bUruks\b': 'Yrchs', r'\bUruk\b': 'Yrch'}),
    'hre':      ('Orcs of the Misty Mountains',           'Goblins',                                 {r'\bMisty Mountains\b': 'Goblin', r'\bOrcs\b': 'Goblins', r'\bOrc\b': 'Goblin'}),
    'portugal': ('Angmar',                                'Federation of Ondonti',                   {r'\bAngmar\b': 'Ondonti', r'\bOrcs\b': 'Ondonti', r'\bOrc\b': 'Ondonti', r'\bGoblins\b': 'Ondonti', r'\bGoblin\b': 'Ondonti'}),
    'kwarezm':  ('Ork Mutates',                           'Tanarukk Realms',                         {r'\bOrks\b': 'Tanarukks', r'\bOrk\b': 'Tanarukk', r'\bMutates\b': 'Tanarukks', r'\bMutate\b': 'Tanarukk', r'\bOrcs\b': 'Tanarukks', r'\bOrc\b': 'Tanarukk'}),
    'poland':   ('Kingdom of Poland',                     'Commonwealth',                            {}),
    'cumans':   ('The Undead Locust',                     'The Undead Scourge',                      {}),
    'egypt':    ('Dominion of High Elves',                'Dominion of Eldar',                       {r'\bHigh Elven\b': 'Eldar', r'\bHigh Elves\b': 'Eldar', r'\bHigh Elf\b': 'Eldar', r'\bElves\b': 'Eldars', r'\bElf\b': 'Eldar', r'\bElven\b': 'Eldar'}),
    'mongols':  ('Woodland Realm',                        'Kingdom of Sindar',                       {r'\bWoodland\b': 'Sindar', r'\bElves\b': 'Sindars', r'\bElf\b': 'Sindar', r'\bElven\b': 'Sindar'}),
    # 2026-12-04 terminology migration: this slot is the GALADHRIM (faction id galadhrim, formerly noldor). The old target wrote
    # "Noldor", which now names a different faction (id noldor, formerly eregion). Never map anything to "Noldor" here.
    'denmark':  ('Lorien Elves',                          'Galadhrim',                               {r'\bL.rien\b': 'Galadhrim', r'\bElves\b': 'Galadhrim', r'\bElf\b': 'Galadhrim', r'\bElven\b': 'Galadhrim'}),
    'hungary':  ('Dwarves of Ered Luin',                  'Dawi of Alpen Luin',                      {r'\bEred Luin\b': 'Alpen Luin', r'\bDwarves\b': 'Dawi', r'\bDwarf\b': 'Dawi', r'\bDwarven\b': 'Dawi'}),
    'moors':    ('Dwarves of Erebor',                     'Kingdom of Norgebor',                     {r'\bErebor\b': 'Norgebor'}),
    'norway':   ('Dwarves of Khazad Dum',                 'Clans of Lacon-Um',                       {r'\bKhazad[- ]D.m\b': 'Lacon-Um', r'\bDwarves\b': 'Lacons', r'\bDwarf\b': 'Lacon', r'\bDwarven\b': 'Lacon'}),
    # --- added 2026-11-11 (keys are CURRENT slot ids, unlike the entries above which use the pre-rename vanilla slots).
    # Applied by rename_names_2.py, which holds the full rules; kept here so rename_apply knows these two factions.
    'eriador':  ('Grand Duchy of Arnor',                  'Grand Duchy of Eriador',                  {r'\ba Arnor(?:ian)? navy': 'an Eriador navy', r'\bthe Arnor\b': 'Eriador', r'\bArnorian\b': 'Eriador', r'\bArnor\b': 'Eriador'}),
    'dominion': ('Dominion of the North',                 'Angmar',                                  {r'\bTeutonic Order\b': 'Angmarim', r'\bDominion of the North\b': 'Angmar'}),
}
GOAT = {r'Ungor Herd': 'Goatmen Herd', r'Ungor Spearmen': 'Goatmen Spearmen', r'Ungor Raiders': 'Goat Raiders', r'Gor Herd': 'Goat Raider Herd',
        r'Gor Shieldbearers': 'Goat Raider Shieldbearers', r'Bestigor Herd': 'Goat Berserker Herd'}
