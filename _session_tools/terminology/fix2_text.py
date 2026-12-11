"""Review fixes (2026-12-04), the small ones. Every edit is a literal replacement that must match exactly once (or the
stated count), so a second run changes nothing and says so.
  displayed text   realm_titles.nut "Witch-King %S" (Angmar's ruler title) -> "Sorcerer-King %S"
                   export_units.txt: 4 unused name keys that still held Sauron / Saruman / Melkor
                   names.txt: 2 unused invader labels; shared.txt: 2 vanilla attribute strings with real religion names
                   export_buildings.txt: leading blanks of values restored where the name pass dropped them
  dev scripts      script/dev: three hook files listed `eregion`; letter_matrix.nut asserted the old papal silence rule
  tool files       flag source eregion.png -> noldor.png; comments / labels that the id conversion made misleading
  docs             ME_ROSTER_PROPOSAL.md section ids (dac_preview.py selects a section by id); TECHNICAL_NOTES slot map
                   line; faction_placement.txt note
usage: python fix2_text.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import MOD, DATA, TEXT, TOOLS, BACKUP, SCRIPT, load, save, text_entries
from textedit import set_values

APPLY = '--apply' in sys.argv
changed = []


def lit(rel, pairs):
    """pairs: [(old, new, count)]; skipped when the new text is already there."""
    p = os.path.join(MOD, rel.replace('/', os.sep))
    t, enc = load(p)
    n = t
    for old, new, cnt in pairs:
        if (new and new in n) or (new == '' and n.count(old) == 0):
            continue
        assert n.count(old) == cnt, (rel, old[:50], n.count(old))
        n = n.replace(old, new)
    if n != t:
        changed.append(rel)
        if APPLY:
            save(p, n, enc)


# displayed text
lit('script/ss63/realm_titles.nut', [('"Witch-King %S"', '"Sorcerer-King %S"', 2)])
U = os.path.join(TEXT, 'export_units.txt')
c = set_values(U, {'Sauron_Elephants': 'War Mûmakil', 'Sauron_Elephants2': 'War Mûmakil', 'Orthanc_Guard_BG': 'Dunland Tower Guard',
                   'me_melkors_executioners': 'Executioners'}, apply=APPLY, keep_lead=True)
c2 = set_values(os.path.join(TEXT, 'names.txt'), {'tdp_invader_yrch': 'Yrch', 'tdp_invader_uruks': 'Uruks'}, apply=APPLY, keep_lead=True)
c3 = set_values(os.path.join(TEXT, 'shared.txt'), {'UA_RELIGIOUS_CATHOLIC': 'Poor fighters of the faith',
                                                   'UA_RELIGIOUS_ISLAMIC': 'Poor fighters of the faith'}, apply=APPLY, keep_lead=True)
# leading blanks of building text values as they were before the migration
PB = os.path.join(TEXT, 'export_buildings.txt')
bak = {k: v for k, v, _ in text_entries(os.path.join(BACKUP, 'data', 'text', 'export_buildings.txt'))}
fix = {}
for k, v, _ in text_entries(PB):
    if k in bak:
        a = bak[k]
        la, lb = a[:len(a) - len(a.lstrip())], v[:len(v) - len(v.lstrip())]
        if la != lb and v.strip():
            fix[k] = la + v.lstrip()
print('building values with a changed leading blank:', len(fix), sorted(fix)[:6])
if fix:
    set_values(PB, fix, apply=APPLY)

# dev scripts
for f in ('me_factions_hooks.nut', 'me_final_hooks.nut', 'realm_ladders_hooks.nut'):
    lit('script/dev/' + f, [('"eregion"', '"noldor"', 1)])
lit('script/dev/letter_matrix.nut', [
    ('            ["silent(gondor, papal_states)", C.silent("gondor", "papal_states") == true],',
     '            // (2026-12-04: the papal slot is off the map and court.nut no longer has a silence rule for it)', 1)])

# tool files
old_png = os.path.join(TOOLS, 'unit_models', 'flag_sources', 'factions', 'eregion.png')
new_png = os.path.join(TOOLS, 'unit_models', 'flag_sources', 'factions', 'noldor.png')
if os.path.exists(old_png) and not os.path.exists(new_png):
    changed.append('flag source eregion.png -> noldor.png')
    if APPLY:
        os.rename(old_png, new_png)
lit('_session_tools/attitudes.py', [('# ... but work together with the Noldor', '# ... but work together with the Galadhrim', 1)])
lit('_session_tools/me_roster_proposal.py', [('"galadhrim": "Noldor (to be Galadhrim)"', '"galadhrim": "Galadhrim"', 1)])
lit('_session_tools/tests/test_me_lore_texts.py', [
    ("'Galadhrim have their names as galadhrim, galadhrim as galadhrim'",
     "'Galadhrim have their names as galadhrim, noldor as noldor' (shown names)", 1)])
lit('_session_tools/tests/test_me_realm_stems.py', [
    ("'lorien should be galadhrim (the guys living in portugal), galadhrim (noldor) should be galadhrim'",
     "'lorien should be galadhrim (the guys living in portugal), noldor (eregion) should be noldor' (shown names; the ids "
     "followed on 2026-12-04)", 1)])

# docs
lit('docs/ME_ROSTER_PROPOSAL.md', [('## Noldor (to be Galadhrim) (`noldor`)', '## Galadhrim (`galadhrim`)', 1),
                                   ('## Noldor (NEW faction: the evil elves) (`eregion`)',
                                    '## Noldor (NEW faction: the evil elves) (`noldor`)', 1)])
lit('docs/TECHNICAL_NOTES.md', [
    ('## Slot map (internal -> lore)\n', '## Slot map (internal -> lore; written 2026-10, names of that time: "denmark Noldor" is '
     "today's `galadhrim`, Mordor / Isengard / Dark Lord are gone, see the terminology section at the end)\n", 1),
    ('Mordor, Eregion, Lothlorien remain as PLACES.',
     'Mordor, Eregion, Lothlorien and Isengard remain as PLACES on the map (the settlement Isengard, "Lordship of Isengard"); '
     'Isengard is banished only from unit names and unit descriptions.', 1)])
lit('_session_tools/terminology/step8_docs.py', [
    ("'(church, mosque, Islam ...). Mordor, Eregion, Lothlorien remain as PLACES. Gate for unit names: '",
     "'(church, mosque, Islam ...). Mordor, Eregion, Lothlorien and Isengard remain as PLACES on the map (the settlement '\n"
     "     'Isengard, \"Lordship of Isengard\"); Isengard is banished only from unit names and unit descriptions. Gate for unit names: '", 1)])
lit('docs/faction_placement.txt', [
    ('papal_states - Mordor (Dark Lord of Mordor) - true (only 2 units, thin roster)',
     'papal_states - Mordor (Dark Lord of Mordor) - true (only 2 units, thin roster)   [2026-12-04: removed from the map; '
     'this file predates the id rename: noldor = Galadhrim (now galadhrim), eregion = Noldor (now noldor)]', 1)])
print('files changed' if APPLY else 'files that would change', len(changed))
for r in changed:
    print('  ', r)
print('applied' if APPLY else 'dry run')
