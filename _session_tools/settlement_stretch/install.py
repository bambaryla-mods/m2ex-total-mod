"""Stretches every castle, town, city and fort the campaign uses and installs the result in data/settlements.

python install.py --apply [name part ...]    build and install (all, or only layouts whose path contains a part)
python install.py --remove                   take the stretched layouts out again and put the mod's own ones back

The base game's layouts come from its packs, so removing a stretched one is enough to get the original back. The few
layouts the mod ships as loose files (NE town and village, the forts) are copied to originals/ first; a rebuild always
starts from those copies, never from a stretched file. The record of what is installed lives in originals/ too: neither
is any use without the other, and --remove needs both.

A battle map is 1728 m wide and cannot grow, and the besiegers deploy up to 250 m outside the walls: a layout whose
walls would end up more than REACH from the middle, or whose ground would be wider than the map, gets a smaller scale.

Three game settings go with it (SETTINGS), because a CPU attacker measures its gathering points from the gate. When a
unit's place there is blocked or off the map, the engine tests every spot on the map for that unit, and the game stalls
for 0.1-0.3 s every few seconds. Outside, the reserve waits at 1.1 x the tower range: with 290 m cannon towers that is
beyond the map edge of a stretched castle. Inside, it lines up `offset` m behind the gate: 100 m x 1.6. That line is
250 m wide and fits in few streets, and the search is repeated for as long as it waits there: `advance-timer`, in
minutes, is 0 so that it goes on at once.
"""
import argparse, json, os, re, shutil, sys
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import packs, stretch, swing, worldfile
MOD = os.path.normpath(os.path.join(HERE, '../..')); KEEP = os.path.join(HERE, 'originals')
DONE, GATES = os.path.join(KEEP, 'installed.json'), os.path.join(KEEP, 'installed_gates.json')
SCALE, REACH, MAP = 1.6, 575.0, 1728
CULTURES = r'data/settlements/(north_european|south_european|middle_eastern)/'
MAIN = re.compile(CULTURES + r'(castles|settlements)/.*/(north_european|south_european|middle_eastern)_\w+_a$')
FORTS = ['north_european/ambient_settlements/fort/ne_fort_a', 'south_european/ambient_settlements/fort/se_fort_a',
         'middle_eastern/ambient_settlements/fort/me_fort_a', 'middle_eastern/ambient_settlements/me_fort_a/me_fort_a',
         'middle_eastern/ambient_settlements/me_fort_b/me_fort_b', 'north_european/ambient_settlements/stone_fort_a/stone_fort_a',
         'north_european/ambient_settlements/knightly_order_fort_b/knightly_order_fort_b']

SETTINGS = [('data/descr_walls.txt', b'bombard_shot, 290,', b'bombard_shot, 210,', 2),
            ('data/config_ai_battle.xml', b'<offset>100</offset>', b'<offset>160</offset>', 1),
            ('data/config_ai_battle.xml', b'<advance-timer>2.0</advance-timer>', b'<advance-timer>0.0</advance-timer>', 1)]


def layouts():
    forts = ['data/settlements/' + f for f in FORTS]                     # some are only in SS6.3
    return (sorted(n[:-6] for n in packs.index() if n.endswith('.world') and MAIN.match(n[:-6])) +
            [f for f in forts if f + '.world' in packs.index() or os.path.isfile(f'{MOD}/{f}.world')])


def files(name): return [(x, f'{MOD}/{name}.{x}', f'{KEEP}/{name}.{x}') for x in stretch.EXTS]


def done(path=DONE):
    if not os.path.isfile(path): return {}
    with open(path) as f: return json.load(f)


def write(path, data):
    """all of the file or none of it"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.new', 'wb') as f: f.write(data)
    os.replace(path + '.new', path)


def save(ours, path=DONE): write(path, json.dumps(ours, indent=1).encode())


def check():
    """stop before touching anything when the record and the files do not belong together"""
    if os.path.isdir(KEEP) and os.listdir(KEEP) and not os.path.isfile(DONE):
        raise SystemExit(f'{KEEP} has copies of the mod\'s own layouts, but the record installed.json is gone. Nothing was '
                         'changed. Copy its data folder over the mod\'s data folder by hand, then delete originals.')
    ours = done(GATES); loose = [a for a in packs.index() if 'gate_anims/' in a and a.endswith('.anim') and a not in ours and os.path.isfile(f'{MOD}/{a}')]
    if loose:
        raise SystemExit(f'{len(loose)} gate animations such as {loose[0]} are in the mod already: its own, or left from a '
                         'stretch whose originals folder was deleted. Nothing was changed.')


def keep(name, ours):
    """the mod's own loose files of a layout go to originals/, once. Not marked in the record = the live files are untouched"""
    if name in ours: return
    for _, live, copy in files(name):
        if os.path.isfile(live): os.makedirs(os.path.dirname(copy), exist_ok=True); shutil.copy2(live, copy)


def original(name):
    """the unstretched files, each one the mod's own from originals/, else the base game's. Never the live ones"""
    out = {}
    for x, _, copy in files(name):
        if os.path.isfile(copy):
            with open(copy, 'rb') as f: out[x] = f.read()
        elif f'{name}.{x}'.lower() in packs.index(): out[x] = packs.read(f'{name}.{x}')
    return out


def scale(src):
    r = worldfile.Reader(src['world']); r.obj(worldfile.ROOT['world'])
    reach = max((max(abs(p[0]), abs(p[1])) for m in r.marks if m[0] == 'ranks' for rank in m[3] for p in rank), default=0.0)
    s = round(min(SCALE, REACH / reach), 3) if reach else SCALE
    if 'worldpathfinding' in src:
        m = stretch.walk_map(src['worldpathfinding']); s = min(s, int(1000 * MAP / (2 * max(m.w, m.h))) / 1000)
    return s


def build(name):
    src = original(name)
    s = scale(src); new, note = stretch.stretch(src, s)
    for x, d in new.items(): stretch.Edit(x, d)                          # parses to the last byte or raises
    for x, d in new.items():
        os.makedirs(os.path.dirname(f'{MOD}/{name}'), exist_ok=True)
        with open(f'{MOD}/{name}.{x}.new', 'wb') as f: f.write(d)
    for x in new: os.replace(f'{MOD}/{name}.{x}.new', f'{MOD}/{name}.{x}')
    return s, note


def attempt(name):
    try: return name, *build(name), None
    except Exception as e: return name, None, None, f'{type(e).__name__}: {e}'


def apply(parts, jobs):
    want = [n for n in layouts() if not parts or any(p in n for p in parts)]; bad = 0
    if not want: raise SystemExit(f'no layout has {parts} in its path')
    check(); ours = done(); save(ours)                                   # the record comes first, the copies after
    for n in want: keep(n, ours)
    for n in want: ours.setdefault(n, None)                              # marked first: after a crash no stretched file passes for an original
    save(ours)
    with ProcessPoolExecutor(jobs) as pool:
        for n, s, note, err in pool.map(attempt, want):
            if err: bad += 1; print('FAILED', n, err, flush=True); continue
            ours[n] = s; save(ours); print(f'{s:5.3f} {n[17:]} {note}', flush=True)
    gates(ours); settings(True); print(f'{len(want) - bad} installed, {bad} failed'); return bad


def gates(ours):
    """the gate animations the stretched layouts play, with the hinges moved out by the same factor"""
    want = {}
    for n, s in ours.items():
        if not s: continue                                               # its build failed, its gates stay as they are
        for a in set(re.findall(rb'[\w/ -]+gate_anims/[\w -]+\.anim', original(n)['world'].lower().replace(b'\\', b'/'))):
            a = 'data/' + a.decode().strip(); want[a] = max(s, want.get(a, 0))
    save({**done(GATES), **want}, GATES); n = 0
    for a, s in want.items():
        if a not in packs.index(): print('no such animation in the packs:', a); continue
        new, leaves = swing.stretch(packs.read(a), s); n += 1
        write(f'{MOD}/{a}', new)
    print(f'{n} gate animations')


def settings(on):
    """the settings in or out: only those values change, the rest of the files stays as it is"""
    for path, old, new, count in SETTINGS:
        if not on: old, new = new, old
        if not os.path.isfile(f'{MOD}/{path}'): print(f'NOT CHANGED {path}: the mod has no such file'); continue
        with open(f'{MOD}/{path}', 'rb') as f: t = f.read()
        if t.count(new) == count and old not in t: continue
        if t.count(old) != count or new in t: print(f'NOT CHANGED {path}: expected {count} x {old.decode()}'); continue
        write(f'{MOD}/{path}', t.replace(old, new))
        print(path, old.decode(), '->', new.decode())


def remove():
    check(); ours = done()
    if not os.path.isfile(DONE): print('nothing is installed'); return
    settings(False)
    for a in done(GATES):
        for f in (f'{MOD}/{a}', f'{MOD}/{a}.new'):
            if os.path.isfile(f): os.remove(f)
    for n in ours:
        for x, live, copy in files(n):
            if os.path.isfile(live + '.new'): os.remove(live + '.new')
            if os.path.isfile(copy): shutil.copy2(copy, live)
            elif os.path.isfile(live):
                if f'{n}.{x}'.lower() in packs.index(): os.remove(live)
                else: print(f'LEFT ALONE, no original to put back: {live}')
    shutil.rmtree(KEEP + '.done', ignore_errors=True); os.rename(KEEP, KEEP + '.done'); shutil.rmtree(KEEP + '.done')
    print(f'{len(ours)} layouts back to the originals')


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = a.add_mutually_exclusive_group(required=True); g.add_argument('--apply', nargs='*'); g.add_argument('--remove', action='store_true')
    a.add_argument('--jobs', type=int, default=6); a = a.parse_args()
    remove() if a.remove else sys.exit(1 if apply(a.apply, a.jobs) else 0)
