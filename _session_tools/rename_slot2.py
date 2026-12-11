"""Generalised rename_slot.py: rename ANY faction slot key (different lengths allowed).
usage: python rename_slot2.py <old> <new> [--apply] [--restore]     (snapshot: snap_rename_<old>)
Renames the faction key and what the engine derives from it; explicit path strings, sprite/logo names, advice/intro keys and trait names keep
their old names. Word match = not preceded/followed by [A-Za-z0-9_/\\.], so `_old.texture`, `/old/`, `old.tga`, `Ceased_old` are never touched."""
import os, re, shutil, sys, json

MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3'
D = MOD + '\\data\\'
HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
OLD, NEW = args[0], args[1]
SNAP = os.path.join(HERE, 'snap_rename_' + OLD)
B = r'A-Za-z0-9_/\\.'
WORD = re.compile(r'(?<![' + B + r'])' + re.escape(OLD) + r'(?![' + B + r'])')
TOK = re.compile(r'(?i)(?<![A-Za-z0-9])' + re.escape(OLD) + r'(?![A-Za-z0-9])')
COMBAT = re.compile(r'(?i)(Combat_V_Faction_)' + re.escape(OLD) + r'(?![A-Za-z0-9])')

SKIP_DIRS = ('campaign/backup', 'unit_models', 'animations', 'text', 'campaign/translation', 'sounds', 'ui', 'menu', 'models_strat', 'unit_sprites',
             'banners', 'loading_screen', 'fmv', 'terrain', 'settlements', 'siege_engines', 'weather', 'world/maps/base/map', 'custom')
EXTRA_PLAIN = ['unit_models/_units/banzai/battle_models_edu.txt', 'ui/strategy.sd.xml', 'ui/shared.sd.xml']
SKIP_NAMES = re.compile(r'(?i)\.(bak|old)$|\.pre_|\.pre$|pre_|snap|^_backup|regions_and_settlement_names|mdb\.txt|pack_contents')
TEXT_FILES_DIRS = ['text'] + ['campaign/translation/' + l for l in ('english', 'german', 'spanish')]
KEYOK = re.compile(r'(?i)^(EMT_.*|UI_FACTION_.*|IMPERIAL_CAMPAIGN_.*|tdp_invader_.*|' + re.escape(OLD) + r'(_(STRENGTH|WEAKNESS|UNIT))?|'
                   + re.escape(OLD) + r'_(KING|REGENT)_EVENT_(TITLE|BODY))$')

BINDIRS = ['unit_models']  # *.modeldb, *.attsetdb (length-prefixed keys)
KEYB = re.compile(rb'(?<![A-Za-z0-9_])' + str(len(OLD)).encode() + b' ' + re.escape(OLD.encode()) + rb' (?=\r?\n|\d+ )')


def cap(s, ref):
    return s.upper() if ref.isupper() else (s.capitalize() if ref[:1].isupper() else s)


def read_text(path):
    raw = open(path, 'rb').read()
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return raw[:2], raw[2:].decode('utf-16-le' if raw[:2] == b'\xff\xfe' else 'utf-16-be')
    return None, raw.decode('latin-1')


def write_text(path, bom, text):
    data = bom + text.encode('utf-16-le' if bom == b'\xff\xfe' else 'utf-16-be') if bom else text.encode('latin-1')
    open(path, 'wb').write(data)


def plain_edit(text):
    t, n = WORD.subn(NEW, text)
    t, m = COMBAT.subn(lambda x: x.group(1) + cap(NEW, 'X'), t)
    t, k = re.subn(r'(Faction=")' + re.escape(OLD) + '"', lambda x: x.group(1) + cap(NEW, 'X') + '"', t, flags=re.I)
    return t, n + m + k


def text_edit(text):
    n = [0]

    def f(m):
        k = m.group(1)
        if TOK.search(k) and KEYOK.match(k):
            n[0] += 1
            return '{' + TOK.sub(lambda x: cap(NEW, x.group(0)) if not x.group(0).isupper() else NEW.upper(), k) + '}'
        return m.group(0)
    return re.sub(r'(?m)^\{([^}\r\n]+)\}', f, text), n[0]


def walk_plain():
    for dp, dn, fs in os.walk(D):
        rel_dir = os.path.relpath(dp, D).replace('\\', '/')
        if rel_dir == '.':
            rel_dir = ''
        if any(rel_dir == s or rel_dir.startswith(s + '/') for s in SKIP_DIRS if s != 'campaign/backup') and not rel_dir.startswith('campaign/sub'):
            dn[:] = []
            continue
        if rel_dir.startswith('campaign/backup'):
            dn[:] = []
            continue
        if any(part.startswith('_backup') for part in rel_dir.split('/')):   # never rewrite backups (2026-12-04)
            dn[:] = []
            continue
        for n in fs:
            if n.lower().endswith(('.txt', '.xml')) and not SKIP_NAMES.search(n):
                yield (rel_dir + '/' + n).lstrip('/')


def targets():
    seen = set()
    for rel in list(walk_plain()) + EXTRA_PLAIN:
        if rel not in seen and os.path.isfile(D + rel):
            seen.add(rel)
            yield 'plain', rel
    for root in TEXT_FILES_DIRS:
        if os.path.isdir(D + root):
            for n in os.listdir(D + root):
                if n.lower().endswith('.txt') and not SKIP_NAMES.search(n):
                    yield 'text', root + '/' + n
    for dp, _, fs in os.walk(D + 'unit_models'):
        for n in fs:
            if n.lower().endswith(('.modeldb', '.attsetdb')):
                yield 'binary', os.path.relpath(os.path.join(dp, n), D).replace('\\', '/')


def edit(kind, rel):
    path = D + rel
    if kind == 'binary':
        raw = open(path, 'rb').read()
        new, n = KEYB.subn(str(len(NEW)).encode() + b' ' + NEW.encode() + b' ', raw)
        return n, (lambda: open(path, 'wb').write(new))
    bom, text = read_text(path)
    new, n = (text_edit if kind == 'text' else plain_edit)(text)
    return n, (lambda: write_text(path, bom, new))


def renames():
    pats = ['menu/symbols/fe_buttons_24/symbol24_%s%s.tga', 'menu/symbols/fe_buttons_48/symbol48_%s%s.tga']
    out = []
    for p in pats:
        for suf in ('', '_grey', '_roll', '_select'):
            out.append((p % (OLD, suf), p % (NEW, suf)))
    for p in ('menu/symbols/fe_faction_units/%s.tga', 'menu/symbols/fe_symbols_80/%s.tga', 'ui/faction_symbols/%s.tga',
              'ui/captain banners/captain_card_%s.tga', 'ui/captain banners/captain_card_%s_rebel.tga',
              'ui/captain banners/captain_portrait_%s.tga', 'ui/captain banners/captain_portrait_%s_rebel.tga',
              'ui/captain banners/dead/captain_card_%s.tga', 'ui/units/%s', 'ui/unit_info/%s',
              'world/maps/campaign/imperial_campaign/vc_%s.tga', 'world/maps/campaign/imperial_campaign/vcs_%s.tga',
              'ui/unit_models/%s', 'blockset/textures/faction_variations/%s', 'models_strat/residences/faction_variants/%s'):
        out.append((p % OLD, p % NEW))
    for cult in ('eastern_european', 'middle_eastern', 'northern_european', 'southern_european'):
        for p in ('princess_%s', '%s_king_event', '%s_regent_event'):
            out.append((f'ui/{cult}/eventpics/{p % OLD}.tga', f'ui/{cult}/eventpics/{p % NEW}.tga'))
    return out


def unhandled(ren):
    """files/dirs whose name contains the old key but that no rename pattern covers (informational)"""
    known = {a.lower() for a, _ in ren}
    out = []
    for dp, dn, fs in os.walk(D):
        rel_dir = os.path.relpath(dp, D).replace('\\', '/')
        if rel_dir.startswith(('unit_sprites', 'unit_models', 'campaign/backup', 'animations')) or '_backup' in rel_dir:
            dn[:] = []
            continue
        for n in dn + fs:
            if OLD in n.lower():
                r = (rel_dir + '/' + n).lstrip('./') if rel_dir != '.' else n
                if r.lower() not in known and not re.search(r'(?i)_' + OLD + r'|' + OLD + r'_|' + OLD + r'\.(tga|dds|cas)', n) and not n.lower().endswith(('.texture',)):
                    out.append(r)
    return out


def restore():
    log = json.load(open(SNAP + '/log.json'))
    for new, old in log['renamed']:
        if os.path.exists(D + new) and not os.path.exists(D + old):
            os.rename(D + new, D + old)
    for rel in log['edited'] + log['deleted']:
        shutil.copy2(os.path.join(SNAP, 'files', rel.replace('/', os.sep)), D + rel)
    shutil.rmtree(SNAP)
    print('restored', len(log['edited']), 'files,', len(log['renamed']), 'renames')


def main():
    if '--restore' in sys.argv:
        return restore()
    apply = '--apply' in sys.argv
    plan, txt = [], []
    for kind, rel in targets():
        n, do = edit(kind, rel)
        if n:
            plan.append((rel, n, do))
            if kind == 'text' or rel.startswith('world/maps/base/descr_regions'):
                txt.append(rel)
            print(f'{n:5d}  {kind:7s} {rel}')
    ren_all = renames()
    ren = [(a, b) for a, b in ren_all if os.path.exists(D + a)]
    for a, b in ren:
        if os.path.exists(D + b):
            sys.exit('target exists: ' + b)
    if len(set(b.lower() for _, b in ren)) != len(ren):
        sys.exit('rename targets collide')
    print(len(plan), 'files to edit,', len(ren), 'renames')
    for u in unhandled(ren_all):
        print('  note: name contains key, not handled:', u)
    if not apply:
        return print('dry run (use --apply)')
    if os.path.exists(SNAP):
        sys.exit('snapshot exists - restore or remove ' + SNAP)
    deleted = []
    for rel in txt:
        d, n = os.path.split(rel)
        for c in os.listdir(D + d):
            if c.lower() == n.lower() + '.strings.bin':
                deleted.append(d + '/' + c)
    if any(p[0].endswith('descr_regions.txt') for p in plan) and os.path.exists(D + 'world/maps/base/map.rwm'):
        deleted.append('world/maps/base/map.rwm')
    deleted = list(dict.fromkeys(deleted))
    for rel in [p[0] for p in plan] + deleted:
        dst = os.path.join(SNAP, 'files', rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(D + rel, dst)
    for _, _, do in plan:
        do()
    for rel in deleted:
        if os.path.exists(D + rel):
            os.remove(D + rel)
    for a, b in ren:
        os.rename(D + a, D + b)
    json.dump({'edited': [p[0] for p in plan], 'deleted': deleted, 'renamed': ren}, open(SNAP + '/log.json', 'w'), indent=1)
    print('applied; deleted caches:', deleted)


main()
