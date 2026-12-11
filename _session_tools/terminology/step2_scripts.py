"""Step 2 (scripts): remove the papal_states / Mordor / Sauron entries from script/ss63/*.nut. Idempotent.
usage: python step2_scripts.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
n_files = 0


def patch(name, fn):
    global n_files
    p = os.path.join(SCRIPT, name)
    t, enc = load(p)
    new = fn(t)
    if new != t:
        n_files += 1
        print('  changed', name)
        if APPLY:
            save(p, new, enc)
    else:
        print('  unchanged', name)


def one(t, pat, rep, flags=re.M, need=True):
    new, n = re.subn(pat, rep, t, flags=flags)
    assert n <= 1 and (n == 1 or not need or re.search(pat, t, flags) is None), (pat, n)
    return new


def letters_data(t):
    t = one(t, r'^    papal_states = \{ grp = "mordor".*\r?\n', '', need=False)
    t = t.replace('orcs = true, mordor = true, angmar = true', 'orcs = true, angmar = true')
    t = one(t, r'^    mordor = \{ pic = "timurids_invasion_warn" \}\r?\n', '', need=False)
    return t


def court(t):
    t = one(t, r'^    papal_states = "silent".*\r?\n', '', need=False)
    t = one(t, r'// true when any of the factions is Mordor: such a letter is not sent(\r?\n)function silent\(\.\.\.\) \{\r?\n'
               r'    foreach \(n in vargv\)\r?\n        if \(n == "papal_states"\)\r?\n            return true\r?\n    return false\r?\n\}',
            r'// true when a letter about any of these factions must not be sent. No faction is silent now: the only one was the\1'
            r'// "Mordor" placeholder, which left the campaign on 2026-12-04. Kept as the one place to add a silent faction again.\1'
            r'function silent(...) {\1    return false\1}', need=False)
    return t


def court_voice_dark(t):
    t = t.replace('forest (Beastmen); papal_states (Mordor) is never shown.', 'forest (Beastmen).')
    t = one(t, r'^    papal_states = \{\r?\n.*?^    \}\r?\n', '', flags=re.M | re.S, need=False)
    return t


def honours(t):
    return t.replace('["Osgiliath", "3. Legio Polonica", false, "papal_states"]', '["Osgiliath", "3. Legio Polonica", false, "uruks"]')


def last_wishes(t):
    return t.replace('"avenge", "the Mouth of Sauron", "papal_states",', '"avenge", "Warchief Urzog", "uruks",')


def letters_voice(t):
    t = t.replace('the rebels and an unknown faction (never Mordor)', 'the rebels and an unknown faction')
    t = one(t, r'(    foreach \(n, _ in T\.FAC\)\r?\n)        if \(n != "papal_states"\)\r?\n    (        met\.append\(n\))', r'\1\2', need=False)
    return t


def revival(t):
    t = t.replace('// Never revived: the rebels, commonwealth and papal_states (the Mordor placeholder).', '// Never revived: the rebels and the commonwealth.')
    t = t.replace('let NEVER = { slave = true, commonwealth = true, papal_states = true }', 'let NEVER = { slave = true, commonwealth = true }')
    return t


def colours(t):
    return one(t, r'^    "papal_states" : 0x[0-9A-F]+\r?\n', '', need=False)


for name, fn in (('letters_data.nut', letters_data), ('court.nut', court), ('court_voice_dark.nut', court_voice_dark), ('honours.nut', honours),
                 ('last_wishes.nut', last_wishes), ('letters_voice.nut', letters_voice), ('revival.nut', revival),
                 ('region_map_colours.nut', colours)):
    patch(name, fn)
print('applied' if APPLY else 'dry run', n_files, 'files')
