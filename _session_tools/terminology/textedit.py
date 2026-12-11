"""Helper for the display-text passes (step 6): set values of {key} entries in a UTF-16 text file.
Only the value part of a matching line changes; each line keeps its own line ending (export_units.txt has LF-only blocks).
A key that occurs several times is set on every occurrence. A missing key is appended at the end when add=True, else it
is an error. common.save() makes the one-time backup and deletes the file's .strings.bin."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

KEYLINE = re.compile(r'^(\s*)\{([^}]+)\}(.*)$')


def read_map(path):
    """key -> value of the LAST occurrence (what the game shows is not known for duplicates; all are edited together)."""
    return {k: v for k, v, _ in text_entries(path)}


def set_values(path, values, add=False, apply=False, ci=False, quiet=False, keep_lead=False):
    """values: {key: new value}. Returns (changed, added, same). ci=True matches keys case-insensitively."""
    t, enc = load(path)
    lines = t.split('\n')
    want = {(k.lower() if ci else k): v for k, v in values.items()}
    seen = set()
    changed = same = 0
    for i, ln in enumerate(lines):
        cr = ln.endswith('\r')
        body = ln[:-1] if cr else ln
        m = KEYLINE.match(body)
        if not m:
            continue
        k = m.group(2).lower() if ci else m.group(2)
        if k in want:
            seen.add(k)
            lead = m.group(3)[:len(m.group(3)) - len(m.group(3).lstrip())] if keep_lead else ''      # tabs before the old value
            new = m.group(1) + '{' + m.group(2) + '}' + lead + want[k]
            if new != body:
                changed += 1
                lines[i] = new + ('\r' if cr else '')
            else:
                same += 1
    missing = [k for k in want if k not in seen]
    added = 0
    if missing:
        assert add, ('keys not found in ' + os.path.basename(path), missing[:8])
        nl = '\r\n' if '\r\n' in t else '\n'
        tail = '\n'.join(lines)
        if not tail.endswith('\n'):
            tail += nl
        tail += ''.join('{' + k + '}' + want[k] + nl for k in missing)
        lines = tail.split('\n')
        added = len(missing)
    if not quiet:
        print(f'  {os.path.basename(path)}: {changed} changed, {added} added, {same} already set')
    if apply and (changed or added):
        save(path, '\n'.join(lines), enc)
    return changed, added, same


def sub_values(path, pairs, key_rx=None, apply=False, flags=0):
    """Regex replacements inside VALUES only. pairs: [(pattern, replacement)]. key_rx limits the keys. Returns hits."""
    t, enc = load(path)
    lines = t.split('\n')
    kr = re.compile(key_rx) if key_rx else None
    comp = [(re.compile(p, flags), r) for p, r in pairs]
    hits = 0
    for i, ln in enumerate(lines):
        cr = ln.endswith('\r')
        body = ln[:-1] if cr else ln
        m = KEYLINE.match(body)
        if not m or (kr and not kr.search(m.group(2))):
            continue
        v = m.group(3)
        for rx, rep in comp:
            v, n = rx.subn(rep, v)
            hits += n
        if v != m.group(3):
            lines[i] = m.group(1) + '{' + m.group(2) + '}' + v + ('\r' if cr else '')
    print(f'  {os.path.basename(path)}: {hits} replacements')
    if apply and hits:
        save(path, '\n'.join(lines), enc)
    return hits
