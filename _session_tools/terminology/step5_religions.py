"""Step 5 of the terminology migration: religion ids.
    catholic -> orcish   orthodox -> elvish   islam -> eneidain   pagan -> southron        (heretic stays)
Whole-word swap (never inside temple_catholic, crusade_called_catholic, pip_elvish ...) in the live data files that
name religion ids; text/religions.txt keys; the one script table keyed on them. Building chain / level ids, trait ids and
AI label names other than the ones equal to a religion id are not touched.
usage: python step5_religions.py [--apply] [--only catholic,islam] [--reverse]
  --only     swap just these old ids (bisecting a failed probe)
  --reverse  swap back (undo for the listed / all ids); this is the per-id fallback, never a whole-file restore"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
MAP = {'catholic': 'orcish', 'orthodox': 'elvish', 'islam': 'eneidain', 'pagan': 'southron'}
if '--only' in sys.argv:
    want = sys.argv[sys.argv.index('--only') + 1].split(',')
    MAP = {k: v for k, v in MAP.items() if k in want}
if '--reverse' in sys.argv:
    MAP = {v: k for k, v in MAP.items()}
TOK = re.compile(r'(?<![A-Za-z0-9_])(' + '|'.join(MAP) + r')(?![A-Za-z0-9_])')
PLAIN = [os.path.join(DATA, n) for n in (
    'descr_religions.txt', 'descr_religions_lookup.txt', 'descr_sm_factions.txt', 'export_descr_buildings.txt',
    'export_descr_character_traits.txt', 'export_descr_ancillaries.txt', 'descr_faction_standing.txt', 'descr_missions.txt',
    'descr_campaign_ai_db.xml', 'descr_campaign_ai_db_ex.xml')] + [
    os.path.join(BASE, 'descr_regions.txt'), os.path.join(CAMP, 'descr_mercenaries.txt'), os.path.join(CAMP, 'campaign_script.txt')]
total = 0
regions_changed = False
for p in PLAIN:
    t, enc = load(p)
    new, n = TOK.subn(lambda m: MAP[m.group(1)], t)
    total += n
    print(f'  {n:5d}  {os.path.relpath(p, MOD)}')
    if APPLY and n:
        save(p, new, enc)
        regions_changed |= p.endswith('descr_regions.txt')
# attribute names the engine derives from religion ids: Combat_V_Religion_<id> (found by the first probe: the game
# refused to start with "Couldn't find religion [islam] when processing attribute [Combat_V_Religion_]")
ATTR = re.compile(r'(Combat_V_Religion_)(' + '|'.join(MAP) + r')(?![A-Za-z0-9_])')
for p in (os.path.join(DATA, 'export_descr_character_traits.txt'), os.path.join(DATA, 'export_descr_ancillaries.txt')):
    t, enc = load(p)
    new, n = ATTR.subn(lambda m: m.group(1) + MAP[m.group(2)], t)
    total += n
    print(f'  {n:5d}  {os.path.relpath(p, MOD)} (Combat_V_Religion_ attributes)')
    if APPLY and n:
        save(p, new, enc)
# text keys: {catholic}Orcs  (the value is display text and is not touched here)
KEY = re.compile(r'(?m)^\{(' + '|'.join(MAP) + r')\}')
for p in [os.path.join(TEXT, 'religions.txt')] + [os.path.join(DATA, 'campaign', 'translation', l, 'religions.txt') for l in ('english', 'german', 'spanish')]:
    if os.path.exists(p):
        t, enc = load(p)
        new, n = KEY.subn(lambda m: '{' + MAP[m.group(1)] + '}', t)
        total += n
        print(f'  {n:5d}  {os.path.relpath(p, MOD)} (keys)')
        if APPLY and n:
            save(p, new, enc)
# script: letters_data.nut table keyed on religion ids
p = os.path.join(SCRIPT, 'letters_data.nut')
t, enc = load(p)
KEYNUT = re.compile(r'(?<![A-Za-z0-9_"])(' + '|'.join(MAP) + r')(?= = ")')
new, n = KEYNUT.subn(lambda m: MAP[m.group(1)], t)
total += n
print(f'  {n:5d}  script/ss63/letters_data.nut (table keys)')
if APPLY and n:
    save(p, new, enc)
if APPLY and regions_changed:
    print('map.rwm removed:', drop_rwm())
print('applied' if APPLY else 'dry run', total, 'tokens', MAP)
