"""Step 3d + 3e: what rename_slot2.py does not touch after `noldor -> galadhrim`.
3d  trait Blood_Noldor -> Blood_Galadhrim, ancillary crown_noldor -> crown_galadhrim, noldor_blade / noldor_armour ->
    eldar_blade / eldar_armour (the last two are Eldar items). Renamed in place: no entry moves.
3e  script tables keyed on the faction id. Only the faction-id meaning: the realm ruleset "noldor", `function noldor`, the
    letter group grp = "noldor" and DARK.noldor already mean the new Noldor and are NOT touched.
Idempotent.  usage: python step3_ids.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
IDS = [('Blood_Noldor', 'Blood_Galadhrim'), ('crown_noldor', 'crown_galadhrim'), ('noldor_blade', 'eldar_blade'), ('noldor_armour', 'eldar_armour')]
changed = 0


def do(path, fn):
    global changed
    t, enc = load(path)
    new = fn(t)
    n = 'changed' if new != t else 'unchanged'
    print(f'  {n:9s}', os.path.relpath(path, MOD))
    if new != t:
        changed += 1
        if APPLY:
            save(path, new, enc)


def ids(t):
    for a, b in IDS:
        t = t.replace(a, b)
    return t


for p in (os.path.join(DATA, 'export_descr_character_traits.txt'), os.path.join(DATA, 'export_descr_ancillaries.txt'),
          os.path.join(TEXT, 'export_vnvs.txt'), os.path.join(TEXT, 'export_ancillaries.txt'), os.path.join(CAMP, 'campaign_script.txt')):
    do(p, ids)
for lang in ('english', 'german', 'spanish'):
    for n in ('export_vnvs.txt', 'export_ancillaries.txt'):
        p = os.path.join(DATA, 'campaign', 'translation', lang, n)
        if os.path.exists(p):
            do(p, ids)


def sub1(t, pat, rep, count=1):
    new, n = re.subn(pat, rep, t, flags=re.M)
    assert n in (0, count), (pat, n)
    return new


S = lambda n: os.path.join(SCRIPT, n)
do(S('court.nut'), lambda t: sub1(t, r'^    noldor = "unfriendly", eldar', '    galadhrim = "unfriendly", eldar'))
do(S('letters_data.nut'), lambda t: sub1(t, r'^    noldor      = \{ grp = "elves", ', '    galadhrim   = { grp = "elves", '))
do(S('realm_titles.nut'), lambda t: t.replace('let ELVES = ["eldar", "silvan", "noldor", "lindon"]', 'let ELVES = ["eldar", "silvan", "galadhrim", "lindon"]'))
do(S('refugees.nut'), lambda t: t.replace('REFUGEE_ELF = ["eldar", "noldor", "silvan", "lindon", "eregion"]', 'REFUGEE_ELF = ["eldar", "galadhrim", "silvan", "lindon", "eregion"]'))
do(S('court_voice_far.nut'), lambda t: sub1(t, r'^    noldor = \{(\r?)$', r'    galadhrim = {\1'))


def realm_data(t):
    t = sub1(t, r'^    noldor = \["Leon_Province"', '    galadhrim = ["Leon_Province"')
    t = sub1(t, r'^    noldor = \{ ruleset = "elves", stem = "Galadhrim" \}', '    galadhrim = { ruleset = "elves", stem = "Galadhrim" }')
    t = t.replace('["arnor", "noldor"]', '["arnor", "galadhrim"]')
    return t


do(S('realm_data.nut'), realm_data)
do(S('region_map_colours.nut'), lambda t: sub1(t, r'^    "noldor" : 0x', '    "galadhrim" : 0x'))
do(S('castle_data.nut'), lambda t: sub1(t.replace('start = "noldor"', 'start = "galadhrim"'), r'^    noldor = \["Lorien', '    galadhrim = ["Lorien'))
print('applied' if APPLY else 'dry run', changed, 'files')
