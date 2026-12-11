"""Step 4b + 4c (scripts) after `rename_slot2.py eregion noldor`.
4b  explicit asset paths of the faction: symbol_eregion.cas, symbol128_eregion.tga, faction/royal banner textures -> *_noldor*,
    with the lines that name them. `models_strat/textures/#banner_symbol_eregion.tga(.dds)` keeps its name: the .cas refers
    to it from inside the binary.
4c  script tables keyed on the faction id eregion -> noldor. The PLACE Eregion (Eregion_Province, settlement, realm
    "Ettenmoors") is not touched: only exact, listed patterns are replaced.
Idempotent.  usage: python step4_assets_scripts.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
MOVES = [('models_strat/symbol_eregion.cas', 'models_strat/symbol_noldor.cas'),
         ('loading_screen/symbols/symbol128_eregion.tga', 'loading_screen/symbols/symbol128_noldor.tga'),
         ('banners/textures/faction_banner_eregion.texture', 'banners/textures/faction_banner_noldor.texture'),
         ('banners/textures/faction_banner_eregion_trans.texture', 'banners/textures/faction_banner_noldor_trans.texture'),
         ('banners/textures/royal_banner_eregion.texture', 'banners/textures/royal_banner_noldor.texture')]
for a, b in MOVES:
    pa, pb = os.path.join(DATA, a), os.path.join(DATA, b)
    if os.path.exists(pa):
        assert not os.path.exists(pb), b
        print('  move', a, '->', b)
        if APPLY:
            os.rename(pa, pb)
    else:
        assert os.path.exists(pb), a
changed = 0


def do(path, fn):
    global changed
    t, enc = load(path)
    new = fn(t)
    print(f"  {'changed' if new != t else 'unchanged':9s}", os.path.relpath(path, MOD))
    if new != t:
        changed += 1
        if APPLY:
            save(path, new, enc)


def paths(t):
    for a, b in (('symbol_eregion.cas', 'symbol_noldor.cas'), ('symbol128_eregion.tga', 'symbol128_noldor.tga'),
                 ('faction_banner_eregion', 'faction_banner_noldor'), ('royal_banner_eregion', 'royal_banner_noldor')):
        t = t.replace(a, b)
    return t


do(os.path.join(DATA, 'descr_sm_factions.txt'), paths)
do(os.path.join(DATA, 'descr_banners_new.xml'), paths)


def sub(t, pat, rep, count=None):
    new, n = re.subn(pat, rep, t, flags=re.M)
    assert n == 0 or count is None or n == count, (pat, n)
    return new


S = lambda n: os.path.join(SCRIPT, n)
do(S('court.nut'), lambda t: t.replace('lindon = "unfriendly", eregion = "unfriendly"', 'lindon = "unfriendly", noldor = "unfriendly"'))
do(S('letters_data.nut'), lambda t: sub(t, r'^    eregion     = \{ grp = "noldor", ', '    noldor      = { grp = "noldor", ', 1))
do(S('refugees.nut'), lambda t: t.replace('"silvan", "lindon", "eregion"]', '"silvan", "lindon", "noldor"]'))
do(S('realm_titles.nut'), lambda t: t.replace('the evil Noldor (eregion) are not', 'the evil Noldor (noldor) are not')
   .replace('// The Noldor (eregion): a supremacist state', '// The Noldor (faction id noldor, formerly eregion): a supremacist state'))
do(S('court_voice_far.nut'), lambda t: sub(t.replace('lindon, eregion = the Noldor)', 'lindon, noldor)'), r'^    eregion = \{(\r?)$', r'    noldor = {\1', 1))
do(S('region_map_colours.nut'), lambda t: sub(t, r'^    "eregion" : 0x', '    "noldor" : 0x', 1))
do(S('castle_data.nut'), lambda t: sub(t.replace('start = "eregion"', 'start = "noldor"'), r'^    eregion = \[', '    noldor = [', 1))


def realm_data(t):
    t = sub(t, r'^    eregion = \{ ruleset = "noldor", stem = "Noldor" \}', '    noldor = { ruleset = "noldor", stem = "Noldor" }', 1)
    t = sub(t, r'^    eregion = \["', '    noldor = ["', 1)                     # faction core provinces
    # the dominion earned by destroying the Noldor: id follows the faction, name becomes "Noldor" (owner, 2026-12-04)
    t = sub(t, r'^    eregion = \{ name = "Eregion", gen = "Eregionu", ', '    noldor = { name = "Noldor", gen = "Noldoru", ', 1)
    t = t.replace('["eregion"]', '["noldor"]')
    t = t.replace('ids = ["lindon", "eregion", "duergar"', 'ids = ["lindon", "noldor", "duergar"')      # dominion ids of the continent
    return t


do(S('realm_data.nut'), realm_data)
for n in ('letters_voice.nut', 'letters_world.nut'):
    do(S(n), lambda t: t.replace('"europa", "eregion", "silvan"', '"europa", "noldor", "silvan"'))
print('applied' if APPLY else 'dry run', changed, 'files')
