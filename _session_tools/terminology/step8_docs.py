"""Step 8: documentation after the terminology migration (docs/TERMINOLOGY_MIGRATION_PLAN.md).
  1. history note on every dated .md that names an old id (noldor / eregion / papal_states / old religion ids)
  2. docs/faction_recruitment: the two files named after the old Noldor / Mordor are renamed, README rows follow
  3. status line on the plan
  4. docs/TECHNICAL_NOTES.md: live reference lines get the new religion ids; glossary section appended
     (built from the LIVE descr_sm_factions.txt + expanded.txt, lore origin from the plan's table)
  5. docs/SESSION_TOOLS_INDEX.md: section for _session_tools/terminology
  6. lore.md: one line about the dwarf houses (plan question Q11, recommended answer)
Every step is idempotent (marker text). Each file keeps its own line ending and is copied once into the backup folder.
usage: python step8_docs.py [--apply]"""
import os, re, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import MOD, DATA, TEXT, BACKUP, load
from textedit import read_map

APPLY = '--apply' in sys.argv
DOCS = os.path.join(MOD, 'docs')
MARK = 'History note (2026-12-04)'
NOTE = ('> ' + MARK + ': this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim '
        '(now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot '
        'is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / '
        '`southron`. Glossary: `docs/TECHNICAL_NOTES.md`.')
OLD = re.compile(r'\b(noldor|eregion|papal_states|catholic|orthodox|islam|pagan)\b')
SKIP = {'TERMINOLOGY_MIGRATION_PLAN.md', 'TECHNICAL_NOTES.md', 'UNIT_RENAMES_2026-12-04.md', 'SESSION_TOOLS_INDEX.md',
        'ME_ROSTER_PROPOSAL.md'}          # the last one is parsed by dac_preview.py
SKIP_DIRS = ('m2ex_api_', 'previews', 'castle_sites_preview')
LF, CRLF = chr(10), chr(13) + chr(10)
done = []


def rd(path):
    b = open(path, 'rb').read()
    bom = b[:3] == b'\xef\xbb\xbf'
    try:
        t = b[3 if bom else 0:].decode('utf-8')
        enc = 'utf-8'
    except UnicodeDecodeError:
        t = b[3 if bom else 0:].decode('cp1250')
        enc = 'cp1250'
    nl = CRLF if CRLF in t else LF
    return t, enc, bom, nl


def wr(path, t, enc, bom):
    rel = os.path.relpath(path, MOD)
    done.append(rel)
    if not APPLY:
        return
    bak = os.path.join(BACKUP, rel)
    if not os.path.exists(bak) and os.path.exists(path):
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(path, bak)
    with open(path, 'wb') as f:
        f.write((b'\xef\xbb\xbf' if bom else b'') + t.encode(enc))


def md_files():
    out = [os.path.join(MOD, 'README.md')]
    for root, dirs, names in os.walk(DOCS):
        dirs[:] = [d for d in dirs if not d.startswith(SKIP_DIRS)]
        out += [os.path.join(root, n) for n in sorted(names) if n.lower().endswith('.md') and n not in SKIP]
    return out


# 1. history notes
for p in md_files():
    t, enc, bom, nl = rd(p)
    if MARK in t or not OLD.search(t):
        continue
    lines = t.split(nl)
    if lines and lines[0].startswith('#'):
        lines[1:1] = ['', NOTE]
    else:
        lines[0:0] = [NOTE, '']
    wr(p, nl.join(lines), enc, bom)
print('1. history note:', len(done), 'files')

# 2. faction_recruitment renames
FR = os.path.join(DOCS, 'faction_recruitment')
REN = [('Confederacy_of_City_States_of_the_Noldor.md', 'Galadhrim.md',
        '[Confederacy of City-States of the Noldor](Confederacy_of_City_States_of_the_Noldor.md)',
        '[Galadhrim (was "Confederacy of City-States of the Noldor")](Galadhrim.md)'),
       ('Dark_Lord_of_Mordor.md', 'Removed_Mordor_slot.md',
        '[Dark Lord of Mordor](Dark_Lord_of_Mordor.md)',
        '[Mordor (faction removed from the map 2026-12-04)](Removed_Mordor_slot.md)')]
n = 0
for old, new, a, b in REN:
    po, pn = os.path.join(FR, old), os.path.join(FR, new)
    if os.path.exists(po) and not os.path.exists(pn):
        n += 1
        if APPLY:
            bak = os.path.join(BACKUP, 'docs', 'faction_recruitment', old)
            if not os.path.exists(bak):
                os.makedirs(os.path.dirname(bak), exist_ok=True)
                shutil.copy2(po, bak)
            os.rename(po, pn)
    pr = os.path.join(FR, 'README.md')
    t, enc, bom, nl = rd(pr)
    if a in t:
        wr(pr, t.replace(a, b), enc, bom)
print('2. recruitment docs renamed:', n)

# 3. plan status
pp = os.path.join(DOCS, 'TERMINOLOGY_MIGRATION_PLAN.md')
t, enc, bom, nl = rd(pp)
if 'Status (2026-12-04)' not in t:
    st = ('> Status (2026-12-04): EXECUTED, all five items. Owner\'s answers: Q1 the Mordor faction leaves the map; Q2 yes '
          '(Nazgul, Witch-king, Khamul, Saruman, Isengard too); Q3 Papal protectorate and knightly orders stay; Q4 no Tolkien '
          'deity in displayed names; Q5 religion ids renamed; Q6 the Eregion dominion is shown as Noldor; Q7 unit names in '
          'full (5a + 5b + 5c). Record of every step and ruling: `_session_tools/terminology/LEDGER.md`. Renamed units: '
          '`docs/UNIT_RENAMES_2026-12-04.md`. The ids in sections 2 to 6 below are the ones BEFORE the rename; the current '
          'glossary is in `docs/TECHNICAL_NOTES.md`.')
    lines = t.split(nl)
    lines[1:1] = ['', st]
    wr(pp, nl.join(lines), enc, bom)
    print('3. plan status line added')

# 4. technical notes
sm, _ = load(os.path.join(DATA, 'descr_sm_factions.txt'))
facs, cur = [], None
for line in sm.split('\n'):
    s = line.split(';')[0]
    m = re.match(r'^faction\s+(\w+)', s)
    if m:
        cur = {'id': m.group(1), 'religion': '', 'culture': ''}
        facs.append(cur)
        continue
    m = re.match(r'^(religion|culture)\s+(\w+)', s)
    if m and cur is not None and not cur[m.group(1)]:
        cur[m.group(1)] = m.group(2)
shown = read_map(os.path.join(TEXT, 'expanded.txt'))
plan = open(pp, encoding='utf-8').read()
sec = plan[plan.index('## 2. Glossary'):plan.index('## 3. Item 1')]
origin = {}
for m in re.finditer(r'(?m)^\| \**(\w+)\** \| [^|]+ \| \w+ \| ([^|]+) \|\s*$', sec):
    origin[m.group(1)] = m.group(2).strip()
NEWID = {'noldor': 'galadhrim', 'eregion': 'noldor'}
origin = {NEWID.get(k, k): v for k, v in origin.items()}
origin['papal_states'] = 'dormant engine slot: owns nothing, never appears (was Mordor until 2026-12-04)'
WAS = {'galadhrim': 'noldor', 'noldor': 'eregion'}
rows = ['| Id | Shown as | Religion id | Culture | Id before 2026-12 | Lore origin (`lore.md`) |', '|---|---|---|---|---|---|']
for f in facs:
    rows.append('| %s | %s | %s | %s | %s | %s |' % (f['id'], shown.get(f['id'].upper(), '?'), f['religion'], f['culture'],
                                                  WAS.get(f['id'], ''), origin.get(f['id'], '')))
G = ['', '## Terminology: ids and shown names (2026-12-04)',
     'Result of `docs/TERMINOLOGY_MIGRATION_PLAN.md` (record: `_session_tools/terminology/LEDGER.md`). Table built from the '
     'live `descr_sm_factions.txt` and `text/expanded.txt` by `terminology/step8_docs.py`.',
     '',
     '**The two words that were confused.** `galadhrim` is the good elven realm shown as "Galadhrim" (engine slot denmark; '
     'its id was `noldor` until 2026-12-04). `noldor` is the supremacist elven state shown as "Noldor" (its id was `eregion`). '
     'In any file, tool or doc dated before 2026-12-04 the id `noldor` means the Galadhrim and `eregion` means the Noldor. '
     'Eregion is now only a PLACE (Eregion_Province, the settlement, "Lordship of Eregion").',
     '',
     '**Religion ids** (`descr_religions.txt`): `orcish` (was catholic; shown "Orcs"), `elvish` (was orthodox; "Elves"), '
     '`eneidain` (was islam; "Eneidain"), `southron` (was pagan; "Southmen"), `heretic` (kept: the engine binds the name; '
     '"Others"), then dwarves, polish, evil, northmen, rhun, european, beastmen, imperial, angmari (unchanged). The engine '
     'derives trait attribute names from the id (`Combat_V_Religion_<id>`), so a religion rename must rename those too. '
     'The SavageAI label for the orc factions is `orcish` as well. Ids that only CONTAIN an old word (building chains '
     '`temple_catholic`, `temple_orthodox`, `temple_muslim`, traits, triggers, XML attributes such as '
     '`is_protectorate_of_catholic`) were NOT renamed.',
     '',
     '**The papal slot.** `papal_states` still exists in `descr_sm_factions.txt` (the engine needs the slot) but owns nothing, '
     'is not in `descr_strat.txt`, and is shown as "Unused Realm". The hidden resource `papal_states` in `descr_regions.txt` '
     'is unrelated to the faction and stays.',
     '',
     '**Banished from displayed names and unit descriptions:** Sauron, the Dark Lord, Nazgul, Witch-king, Khamul, Saruman, '
     'Isengard, the White Hand, Tolkien deities (Melkor, Valar, Elbereth, Eru, Mahal, Orome), and real religion names '
     '(church, mosque, Islam ...). Mordor, Eregion, Lothlorien and Isengard remain as PLACES on the map (the settlement '
     'Isengard, "Lordship of Isengard"); Isengard is banished only from unit names and unit descriptions. Gate for unit names: '
     '`python _session_tools/terminology/unit_names.py` must report `flagged 0`.',
     '',
     '**Unit name rule.** A unit name carries its people (or one of the roster\'s own sub-people words) and never another '
     'faction\'s people; Middle-earth place names only on rosters that live in Middle-earth (adunaim, lindon, noldor, dunland, '
     'variags, anduin, duergar, scros). List of the 389 renames: `docs/UNIT_RENAMES_2026-12-04.md`.',
     '',
     '**Cultures** are vanilla engine ids and were not renamed: orcs / elves / harad / rhun / variags / forest = '
     '`middle_eastern`; Eneidain, dwarves, slave = `southern_european`; Northmen, undead, hell, angmar, rhudaur = '
     '`eastern_european`; commonwealth, europa, imperium = `northern_european`. Building level text keys are '
     '`<level>_<culture>`.',
     ''] + rows + ['']
pt = os.path.join(DOCS, 'TECHNICAL_NOTES.md')
t, enc, bom, nl = rd(pt)
t2 = t.replace('orc mercs for `catholic`)', 'orc mercs for `orcish`, the id that was `catholic` until 2026-12-04)')
t2 = t2.replace('- Internal religion token `catholic` = the ORCS. Trait/ancillary logic groups: catholic-logic = polish, '
                'imperial, european; islam-logic = islam, catholic(orcs), rhun; orthodox-logic = orthodox, northmen, dwarves; '
                'pagan-logic = pagan, beastmen, evil.',
                '- Religion ids were renamed 2026-12-04 (see the terminology section at the end): `orcish` = the ORCS (was '
                '`catholic`), `elvish` (was orthodox), `eneidain` (was islam), `southron` (was pagan). Trait/ancillary logic '
                'groups, named after the ORIGINAL Stainless Steel tokens: catholic-logic = polish, imperial, european; '
                'islam-logic = eneidain, orcish, rhun; orthodox-logic = elvish, northmen, dwarves; pagan-logic = southron, '
                'beastmen, evil.')
if '## Terminology: ids and shown names' not in t2:
    t2 = t2.rstrip(nl) + nl + nl.join(G)
if t2 != t:
    wr(pt, t2, enc, bom)
    print('4. TECHNICAL_NOTES: glossary with', len(facs), 'factions; unknown names:',
          [f['id'] for f in facs if f['id'].upper() not in shown], 'no origin:', [f['id'] for f in facs if f['id'] not in origin])

# 5. tools index
TOOLS = [
    ('common.py', 'Shared helpers: paths, `load` / `save` (encoding aware, never translates newlines, one-time backup into `data/_backup_terminology_2026-12-04/`, deletes the `.strings.bin` cache), `text_entries`, `scope_files`.'),
    ('gate.py', 'READ-ONLY gate: counts a regex per scope (text data modeldb strat script tools docs) with an allow-list; exit code 1 when hits remain. `python gate.py "papal_states" -s strat,script -l 3`.'),
    ('unit_names.py', 'READ-ONLY unit display-name loader + classifier (A other people, B banished power, C Middle-earth place on a roster outside Middle-earth, E broken / duplicate, P no people). Must report `flagged 0`. `python unit_names.py [faction] [--roster f] [--people]`.'),
    ('textgrep.py', 'READ-ONLY search of a UTF-16 text file by key and / or value regex (run with PYTHONIOENCODING=utf-8).'),
    ('textedit.py', 'Library: `set_values` / `sub_values` change only the VALUE of `{key}` lines in a UTF-16 text file; each line keeps its ending; duplicate keys are all set.'),
    ('logdiff.py', 'Compares the game log with `baseline_log.txt` (new error kinds) and keeps `log_<name>.txt`.'),
    ('shapes.py', 'Inventory helper used while planning: the forms in which an id occurs per file.'),
    ('step0_prep.py', 'Step 0: backups and baseline.'),
    ('step2_pope.py / step2_scripts.py / step2_triggers.py', 'Item 2: the papal (Mordor) faction leaves descr_strat / win conditions / campaign_script / scripts; trait and ancillary triggers with a positive papal condition removed.'),
    ('step3a_hidden.py / step3_ids.py', 'Item 3: hidden resource `noldor` -> `slot_denmark`, then the ids that `rename_slot2.py noldor galadhrim` does not cover (Blood_Galadhrim, crown_galadhrim, script files).'),
    ('step4_assets_scripts.py / step4c_tools.py / step4c_data.py', 'Item 4: after `rename_slot2.py eregion noldor`: symbol / banner files, scripts, 44 tool .py files and 12 tool input files (`converted_data_files.txt`) converted with ONE simultaneous mapping. Converted tools carry a marker line: never convert twice.'),
    ('step5_religions.py / step5_tools.py', 'Item 1 ids: catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron in 13 data files, religions.txt keys, `Combat_V_Religion_<id>` attributes; 20 tool files. `--only <id>`, `--reverse`.'),
    ('step6a_buildings.py', 'Display text: temple chains (one name per level for all five culture variants), guilds, wonders, prose fixes in export_buildings.txt. The name tables are at the top: edit and rerun to rename.'),
    ('step6b_expanded.py / step6c_menu.py', 'Display text: expanded.txt (battle / victory strings, priest titles, agent prefixes, named-general titles) and the faction names / descriptions of the menu.'),
    ('step6d_traits_anc.py', 'Display text of traits, ancillaries (renamed IN PLACE: ancillaries are saved by position) and the character names that were Nazgul / Sauron / Saruman.'),
    ('step6f_units.py', 'Item 5: unit names per roster (tables `roster(...)`), people prefix for single-owner units; rebuilds `docs/UNIT_RENAMES_2026-12-04.md` from backup-vs-current. Idempotent.'),
    ('step6g_descriptions.py', 'Item 5c: unit descriptions: roster word fixes, sentences naming a banished power removed, "Middle-earth" -> "the known world" outside Middle-earth. Idempotent.'),
    ('step8_docs.py', 'This documentation pass (history notes, glossary, this section).'),
    ('step7_standing.py', 'Soak fix: removes the pope triggers of descr_faction_standing.txt whose condition names the papal faction (they logged `TargetFactionType: faction not found`).'),
    ('fix1_tool_data.py', 'Review fix: tool data that stores modeldb text (head_swap.json, me_protectorates_manifest.json, me_build/guns_stage) converted LENGTH-AWARE (`6 noldor` -> `9 galadhrim`).'),
    ('fix2_text.py', 'Review fix: small literal repairs (ruler title, unused text keys, dev hooks, tool comments, doc ids). Each must match exactly; a second run changes nothing.'),
    ('check_text_integrity.py', 'READ-ONLY: every edited file in data/text against its backup: BOM, line ends, lost / duplicated keys, control characters, leading blanks, emptied values.'),
    ('LEDGER.md', 'Record of every step, gate result and ruling of the migration.'),
]
pi = os.path.join(DOCS, 'SESSION_TOOLS_INDEX.md')
t, enc, bom, nl = rd(pi)
if '## Terminology migration 2026-12-04' not in t:
    sec = ['', '## Terminology migration 2026-12-04 (`_session_tools/terminology/`)', '',
           'Plan `docs/TERMINOLOGY_MIGRATION_PLAN.md`; glossary in `docs/TECHNICAL_NOTES.md`. The step scripts are one-shot '
           '(dry run by default, `--apply` writes); the gates and `unit_names.py` are for reuse.', '',
           '| file | purpose |', '|---|---|'] + ['| %s | %s |' % r for r in TOOLS] + ['']
    wr(pi, t.rstrip(nl) + nl + nl.join(sec), enc, bom)
    print('5. SESSION_TOOLS_INDEX: section with', len(TOOLS), 'rows')

# 6. lore.md
pl = os.path.join(MOD, 'lore.md')
t, enc, bom, nl = rd(pl)
ANCHOR = 'The Duergar of Middle-earth are a fifth kind again, and the Dwarves of Europe have barely heard of them.'
HOUSES = ('Dwarves of every Earth count their kin in houses, and the same old house names turn up among several of these '
          'peoples: Longbeards, Firebeards, Broadbeams, Blacklocks, Stiffbeards and Stonefoots. A regiment raised from one '
          'house carries its name beside the name of its people.')
if 'count their kin in houses' not in t:
    assert t.count(ANCHOR) == 1, 'lore.md anchor'
    wr(pl, t.replace(ANCHOR, ANCHOR + nl + nl + HOUSES), enc, bom)
    print('6. lore.md: dwarf houses line added')
print('files written' if APPLY else 'files that would change', len(done))
for r in done:
    print('  ', r)
