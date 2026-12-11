"""Lore-driven text pass (2026-11-16): align player-visible text with lore.md. Text values only; keys never change.

 - Thorns: Dorwinion -> Thornland (militia) / Thorns / Vintner; Thorns unit prose rewritten; Avari/Moriquendi = Elven War exiles
 - Eneidain: every visible Dunedain / Dúnedain / Dunadan -> Eneidain
 - historic_events: leader death events for every faction, ESC_* surge bodies
 - campaign_descriptions: faction-select text for every faction except papal_states (Mordor placeholder)
 - export_vnvs: Angmar's Teutonic traits
All strings live in lore_text_data.py. The .nut / lore.md edits are done by hand; this tool only backs them up / restores them.

Usage: python -I lore_text_pass.py [--apply] [--restore]
Backup: data/_backup_lore_text_2026-11-16/ (text/ + extra/); a text write deletes the matching .strings.bin.
"""
import os, re, shutil, sys

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rename_lib import SS, TXT, read_text, write_text  # noqa: E402
import lore_text_data as D  # noqa: E402

MOD = os.path.dirname(HERE)
BAK = os.path.join(SS, '_backup_lore_text_2026-11-16')
FILES = sorted(set(D.FULL) | set(D.PROSE) | set(D.ADD) | set(D.SUBS))
EXTRA = ['script/ss63/letters_data.nut', 'script/ss63/letters_world.nut', 'script/ss63/realm_titles.nut',
         'script/ss63/realm_data.nut', 'script/ss63/recruit_groups.nut',   # bodyguard_data.nut deleted 2026-11-29
         'script/ss63/schools.nut', 'lore.md', '_session_tools/rename_names_2.py', '_session_tools/gen_realm_ancillaries.py']
BANNED = re.compile(r'Dorwinion|D[uú]nedain|D[uú]nadan|DUNEDAIN|DÚNEDAIN')
KEYLINE = re.compile(r'^\{([^}]+)\}(.*)$', re.S)


def split_lines(text):
    """-> [(content, terminator)]; the files mix CRLF, LF and CR, and every terminator is kept as it was."""
    parts = re.split(r'(\r\n|\r|\n)', text)
    return [(parts[i], parts[i + 1] if i + 1 < len(parts) else '') for i in range(0, len(parts), 2)]


def parse(text):
    """-> entries: ['raw', line, sep] or ['key', key, value, sep, [(continuation line, sep)]]"""
    out = []
    for line, sep in split_lines(text):
        m = KEYLINE.match(line)
        if m:
            out.append(['key', m.group(1), m.group(2), sep, []])
        elif out and out[-1][0] == 'key' and not line.startswith('¬'):
            out[-1][4].append((line, sep))
        else:
            out.append(['raw', line, sep])
    return out


def render(entries):
    s = []
    for e in entries:
        if e[0] == 'raw':
            s.append(e[1] + e[2])
        else:
            s.append('{' + e[1] + '}' + e[2] + e[3])
            s.extend(c + t for c, t in e[4])
    return ''.join(s)


def keys_of(entries):
    return [e[1] for e in entries if e[0] == 'key']


def full_value(e):
    conts = [c for c, t in e[4]]
    while conts and not conts[-1].strip():
        conts.pop()   # trailing blank lines separate entries; they are not part of the value
    return e[2] + ''.join('\n' + c for c in conts)


def set_value(e, value, warn=None):
    """Replace the whole value; continuation lines go, trailing blank lines stay (they separate entries)."""
    tail = []
    for ln in reversed(e[4]):
        if ln[0].strip():
            break
        tail.insert(0, ln)
    dropped = [c for c, t in e[4][:len(e[4]) - len(tail)] if c.strip()]
    if dropped and warn is not None:
        warn.append((e[1], len(dropped)))
    if tail:
        # the value's own terminator moves to the end of the new single line; blank lines keep theirs
        e[2], e[4] = value, tail
    else:
        e[2], e[4] = value, []


def keep_header(old, prose):
    i = old.find(D.NN)
    if i < 0:
        raise SystemExit(f'no stat header in: {old[:80]}')
    return old[:i] + D.NN + prose


def process(name):
    text, enc = read_text(name)
    assert enc == 'utf16', f'{name}: expected UTF-16 BOM, got {enc}'
    ents = parse(text)
    assert render(ents) == text, f'{name}: parse/render round trip failed'
    before = keys_of(ents)
    idx = {}
    dup = set()
    for e in ents:
        if e[0] == 'key':
            if e[1] in idx:
                dup.add(e[1])
            idx.setdefault(e[1], e)
    targets = set(D.FULL.get(name, {})) | set(D.PROSE.get(name, {})) | {k for k, v in D.ADD.get(name, [])}
    assert not (targets & dup), f'{name}: target keys are duplicated in the file: {sorted(targets & dup)}'
    changes = []
    new_strings = []
    dropped = []

    for key, val in D.FULL.get(name, {}).items():
        e = idx.get(key)
        if e is None:
            raise SystemExit(f'{name}: key {key} not found')
        old = full_value(e)
        if old != val:
            set_value(e, val, dropped)
            changes.append((key, old, val))
        new_strings.append(val)
    for key, prose in D.PROSE.get(name, {}).items():
        e = idx.get(key)
        if e is None:
            raise SystemExit(f'{name}: key {key} not found')
        if any(c.strip() for c, t in e[4]):
            raise SystemExit(f'{name}: {key} has continuation lines')
        val = keep_header(e[2], prose)
        if val != e[2]:
            changes.append((key, e[2], val))
            e[2] = val
        new_strings.append(prose)
    added = []
    sep = '\r\n'
    for key, val in D.ADD.get(name, []):
        if key in idx:
            if full_value(idx[key]) != val:
                changes.append((key, full_value(idx[key]), val))
                set_value(idx[key], val, dropped)
        else:
            # append after the last entry; make sure the line before ends with a terminator
            last = ents[-1]
            if last[0] == 'raw' and last[1] == '' and last[2] == '':
                ents.pop()
                last = ents[-1]
            if last[0] == 'key':
                if last[4]:
                    if last[4][-1][1] == '':
                        last[4][-1] = (last[4][-1][0], sep)
                elif last[3] == '':
                    last[3] = sep
            elif last[2] == '':
                last[2] = sep
            e = ['key', key, val, sep, []]
            ents.append(e)
            idx[key] = e
            added.append(key)
            changes.append((key, None, val))
        new_strings.append(val)
    for pat, rep, keypat in D.SUBS.get(name, []):
        rx = re.compile(pat)
        krx = re.compile(keypat) if keypat else None
        for e in ents:
            if e[0] != 'key' or (krx and not krx.search(e[1])):
                continue
            old = full_value(e)
            nv = rx.sub(rep, e[2])
            nc = [(rx.sub(rep, c), t) for c, t in e[4]]
            if nv != e[2] or nc != e[4]:
                e[2], e[4] = nv, nc
                changes.append((e[1], old, full_value(e)))

    # ---- checks ----
    after = keys_of(ents)
    assert [k for k in after if k not in added] == before, f'{name}: key order/set changed'
    assert len(after) == len(before) + len(added), f'{name}: key count'
    for s in new_strings:
        assert '—' not in s and '–' not in s, f'{name}: dash in new text: {s[:60]}'
    left = [(e[1], BANNED.search(full_value(e)).group(0)) for e in ents
            if e[0] == 'key' and BANNED.search(full_value(e))]
    for k, n in dropped:
        print(f'  note {name}: {k} lost {n} non-blank continuation line(s)')
    return text, enc, render(ents), changes, left, added


def backup_all():
    if os.path.exists(BAK):
        print(f'backup exists, kept: {BAK}')
        return
    os.makedirs(os.path.join(BAK, 'text'))
    for n in FILES:
        shutil.copy2(os.path.join(TXT, n), os.path.join(BAK, 'text', n))
    for rel in EXTRA:
        dst = os.path.join(BAK, 'extra', rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(MOD, rel), dst)
    print(f'backup: {BAK}')


def restore():
    for n in FILES:
        src = os.path.join(BAK, 'text', n)
        shutil.copy2(src, os.path.join(TXT, n))
        sb = os.path.join(TXT, n + '.strings.bin')
        if os.path.exists(sb):
            os.remove(sb)
    for rel in EXTRA:
        shutil.copy2(os.path.join(BAK, 'extra', rel), os.path.join(MOD, rel))
    print('restored', len(FILES), 'text files and', len(EXTRA), 'extra files')


def main():
    if '--restore' in sys.argv:
        return restore()
    apply = '--apply' in sys.argv
    results = {n: process(n) for n in FILES}
    total = 0
    for n, (old, enc, new, changes, left, added) in results.items():
        total += len(changes)
        print(f'== {n}: {len(changes)} changes, {len(added)} new keys, {len(left)} banned words left')
        for k, o, v in changes:
            if '-v' in sys.argv:
                print(f'  {k}\n    - {(o or "(new)")[:160]}\n    + {v[:160]}')
        for k, w in left:
            print(f'  LEFT {k}: {w}')
    print(f'{total} changes in {len(FILES)} files' + ('' if apply else ' (dry run; --apply to write)'))
    if apply:
        backup_all()
        for n, (old, enc, new, changes, left, added) in results.items():
            if new != old:
                write_text(n, new, enc)
        print('written')


if __name__ == '__main__':
    main()
