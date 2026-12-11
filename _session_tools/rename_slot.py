"""Rename the faction slot `sicily` -> `gondor` (same length, slot position 2 unchanged -> events.dat accent table untouched).
Renames the faction KEY and everything the engine derives from it; explicit path strings (sprites, unit textures, banners, strat textures,
logo/sd names, advice/intro keys, trait names) are left alone. Region/mercenary pool names `Sicily*` are never touched.
usage: python rename_slot.py [--apply] [--restore]   (backups + rename log: snap_gondor next to this script)"""
import os, re, shutil, sys, json

MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3'
D = MOD + '\\data\\'
SNAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snap_gondor')
OLD, NEW = 'sicily', 'gondor'
WORD = re.compile(r'(?<![A-Za-z0-9_])' + OLD + r'(?![A-Za-z0-9_])')

PLAIN = """descr_character.txt descr_faction_standing.txt descr_offmap_models.txt descr_names.txt descr_movies_tracks.xml
descr_model_strat.txt descr_lbc_db.txt descr_sounds_accents.txt descr_sm_factions.txt export_descr_sounds_prebattle.txt
export_descr_character_traits.txt export_descr_ancillaries.txt export_descr_unit.txt export_descr_buildings.txt
world/maps/campaign/imperial_campaign/descr_win_conditions.txt world/maps/campaign/imperial_campaign/descr_strat.txt
world/maps/campaign/imperial_campaign/descr_faction_movies.xml world/maps/campaign/imperial_campaign/campaign_script.txt
world/maps/base/descr_sounds_music_types.txt world/maps/base/descr_regions.txt
unit_models/_units/banzai/battle_models_edu.txt""".split()
BANNERS = 'descr_banners_new.xml'  # Faction="Sicily"
TEXTS = 'expanded.txt menu_english.txt campaign_descriptions.txt historic_events.txt names.txt export_ancillaries.txt'.split()
TEXT_SKIP = re.compile(r'(?i)intro|outro|initial_advice|vendetta|ruler_?of|terrified|nervous|loathes|hates|fears|despises')
BINARY = ['unit_models/battle_models.modeldb'] + ['unit_models/attachmentsets/' + n for n in (
    'final european archer.attsetdb', 'final teutonic halbbruder.attsetdb', 'final teutonic heads.attsetdb', 'final teutonic misc.attsetdb')]
# `6 sicily ` length-prefixed key, followed by a line break (modeldb) or `<len> <path>` (attsetdb)
KEY = re.compile(rb'(?<![A-Za-z0-9_])6 ' + OLD.encode() + rb' (?=\r?\n|\d+ )')

RENAMES = []  # (old, new) relative to data
for sub, tmpl in (('menu/symbols/fe_buttons_24', 'symbol24_%s'), ('menu/symbols/fe_buttons_48', 'symbol48_%s')):
    for suf in ('', '_grey', '_roll', '_select'):
        RENAMES.append((f'{sub}/{tmpl % OLD}{suf}.tga', f'{sub}/{tmpl % NEW}{suf}.tga'))
for p in ('menu/symbols/fe_faction_units/%s.tga', 'menu/symbols/fe_symbols_80/%s.tga', 'ui/faction_symbols/%s.tga',
          'ui/captain banners/captain_card_%s.tga', 'ui/captain banners/captain_card_%s_rebel.tga',
          'ui/captain banners/captain_portrait_%s.tga', 'ui/captain banners/captain_portrait_%s_rebel.tga',
          'ui/captain banners/dead/captain_card_%s.tga', 'ui/units/%s', 'ui/unit_info/%s',
          'world/maps/campaign/imperial_campaign/vc_%s.tga', 'world/maps/campaign/imperial_campaign/vcs_%s.tga'):
    RENAMES.append((p % OLD, p % NEW))
for cult in ('eastern_european', 'middle_eastern', 'northern_european', 'southern_european'):
    for p in ('princess_%s', '%s_king_event', '%s_regent_event'):
        RENAMES.append((f'ui/{cult}/eventpics/{p % OLD}.tga', f'ui/{cult}/eventpics/{p % NEW}.tga'))


def read_text(path):
    raw = open(path, 'rb').read()
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return raw[:2], raw[2:].decode('utf-16-le' if raw[:2] == b'\xff\xfe' else 'utf-16-be')
    return None, raw.decode('latin-1')


def write_text(path, bom, text):
    if bom:
        data = bom + text.encode('utf-16-le' if bom == b'\xff\xfe' else 'utf-16-be')
    else:
        data = text.encode('latin-1')
    open(path, 'wb').write(data)


def key_sub(m):
    k = m.group(0)
    return re.sub('(?i)' + OLD, lambda x: NEW.upper() if x.group(0).isupper() else (NEW.capitalize() if x.group(0)[0].isupper() else NEW), k)


def text_keys(text):
    """rename faction-derived keys `{...sicily...}` at line starts, except trait / intro / advice identifiers"""
    def f(m):
        k = m.group(1)
        if not re.search('(?i)' + OLD, k) or TEXT_SKIP.search(k):
            return m.group(0)
        return '{' + key_sub(re.match(r'.*', k)) + '}'
    return re.sub(r'(?m)^\{([^}\r\n]+)\}', f, text)


def targets():
    out = []  # (kind, relpath)
    for f in PLAIN:
        out.append(('plain', f))
    out.append(('banners', BANNERS))
    for root in ('text', 'campaign/translation/english', 'campaign/translation/german', 'campaign/translation/spanish'):
        for t in TEXTS:
            if os.path.isfile(D + root + '/' + t):
                out.append(('text', root + '/' + t))
    for dp, _, fs in os.walk(D + 'campaign/sub'):  # optional campaign variants (copies of the files above)
        for n in fs:
            if n.lower().endswith(('.txt', '.xml')):
                out.append(('plain', os.path.relpath(os.path.join(dp, n), D).replace('\\', '/')))
    for b in BINARY:
        out.append(('binary', b))
    return out


def edit(kind, rel):
    path = D + rel
    if kind == 'binary':
        raw = open(path, 'rb').read()
        new, n = KEY.subn(b'6 ' + NEW.encode() + b' ', raw)
        assert len(new) == len(raw)
        return n, (lambda: open(path, 'wb').write(new)), None
    bom, text = read_text(path)
    if kind == 'plain':
        new, n = WORD.subn(NEW, text)
    elif kind == 'banners':
        new, n = re.subn(r'Faction="Sicily"', 'Faction="Gondor"', text)
    else:
        n = 0
        new = text_keys(text)
        n = sum(1 for a, b in zip(text.split('\n'), new.split('\n')) if a != b)
    return n, (lambda: write_text(path, bom, new)), (rel if kind == 'text' else None)


def restore():
    log = json.load(open(SNAP + '/log.json'))
    for new, old in log['renamed']:
        if os.path.exists(D + new) and not os.path.exists(D + old):
            os.rename(D + new, D + old)
    for rel in log['edited'] + log['deleted']:
        shutil.copy2(os.path.join(SNAP, 'files', rel.replace('/', os.sep)), D + rel)
    print('restored', len(log['edited']), 'files,', len(log['renamed']), 'renames')


def main():
    if '--restore' in sys.argv:
        return restore()
    apply = '--apply' in sys.argv
    plan, strings_bin = [], []
    for kind, rel in targets():
        if not os.path.isfile(D + rel):
            print('MISSING', rel)
            continue
        n, do, txt = edit(kind, rel)
        if n:
            plan.append((rel, n, do))
            if txt:
                strings_bin.append(rel)
        print(f'{n:5d}  {kind:7s} {rel}')
    ren = [(a, b) for a, b in RENAMES if os.path.exists(D + a)]
    for a, b in RENAMES:
        if not os.path.exists(D + a):
            print('no such file', a)
        elif os.path.exists(D + b):
            sys.exit('target exists: ' + b)
    print(len(plan), 'files to edit,', len(ren), 'renames')
    if not apply:
        return print('dry run (use --apply)')
    if os.path.exists(SNAP + '/log.json'):
        sys.exit('snapshot already exists - restore or remove it first')
    os.makedirs(SNAP + '/files', exist_ok=True)
    deleted = []
    # stale caches: .strings.bin of edited text files, and map.rwm (descr_regions changed)
    for rel in strings_bin:
        d, n = os.path.split(rel)
        for cand in (n + '.strings.bin', n.lower() + '.strings.bin'):
            if os.path.exists(D + d + '/' + cand):
                deleted.append(d + '/' + cand)
    if os.path.exists(D + 'world/maps/base/map.rwm'):
        deleted.append('world/maps/base/map.rwm')
    deleted = list(dict.fromkeys(deleted))  # case-insensitive FS: both name candidates hit the same file
    for rel in [p[0] for p in plan] + deleted:
        dst = os.path.join(SNAP, 'files', rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(D + rel, dst)
    for _, _, do in plan:
        do()
    for rel in deleted:
        os.remove(D + rel)
    for a, b in ren:
        os.rename(D + a, D + b)
    json.dump({'edited': [p[0] for p in plan], 'deleted': deleted, 'renamed': ren}, open(SNAP + '/log.json', 'w'), indent=1)
    print('applied; deleted caches:', deleted)


main()
