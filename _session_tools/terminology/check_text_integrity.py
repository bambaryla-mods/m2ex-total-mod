"""READ-ONLY: every file under data/text that has a copy in the backup folder is compared with it:
BOM, number of CRLF / bare LF line ends, keys lost, keys added, keys duplicated more often than before, control characters,
leading blanks of values that changed. Prints one line per file and the problems. Exit code 1 on a problem.
usage: python check_text_integrity.py"""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TEXT, BACKUP, text_entries

BK = os.path.join(BACKUP, 'data', 'text')
bad = 0
for name in sorted(os.listdir(BK)):
    a, b = os.path.join(BK, name), os.path.join(TEXT, name)
    if not os.path.isfile(a) or not os.path.exists(b):
        continue
    ra, rb = open(a, 'rb').read(), open(b, 'rb').read()
    probs = []
    if ra[:2] != rb[:2]:
        probs.append('BOM differs')
    ta, tb = ra.decode('utf-16') if ra[:2] in (b'\xff\xfe', b'\xfe\xff') else ra.decode('latin-1'), \
        rb.decode('utf-16') if rb[:2] in (b'\xff\xfe', b'\xfe\xff') else rb.decode('latin-1')
    ea = (ta.count('\r\n'), ta.count('\n') - ta.count('\r\n'))
    eb = (tb.count('\r\n'), tb.count('\n') - tb.count('\r\n'))
    ka = collections.Counter(k for k, v, _ in text_entries(a))
    kb = collections.Counter(k for k, v, _ in text_entries(b))
    lost = [k for k in ka if k not in kb]
    added = [k for k in kb if k not in ka]
    more = [k for k in kb if k in ka and kb[k] > ka[k]]
    ctrl = len(re.findall('[\x00-\x08\x0b\x0c\x0e-\x1f]', tb))
    va = {k: v for k, v, _ in text_entries(a)}
    lead = [k for k, v, _ in text_entries(b) if k in va and v.strip() and
            va[k][:len(va[k]) - len(va[k].lstrip())] != v[:len(v) - len(v.lstrip())]]
    empty = [k for k, v, _ in text_entries(b) if k in va and va[k].strip() and not v.strip()]
    if eb[1] != ea[1] or (eb[0] - ea[0]) != len(added):
        probs.append(f'line ends {ea} -> {eb} with {len(added)} keys added')
    if lost:
        probs.append(f'keys lost {lost[:5]}')
    if more:
        probs.append(f'keys duplicated {more[:5]}')
    if ctrl:
        probs.append(f'{ctrl} control characters')
    if lead:
        probs.append(f'leading blank changed in {len(lead)}: {lead[:5]}')
    if empty:
        probs.append(f'value emptied in {len(empty)}: {empty[:5]}')
    print(f'{name:34s} keys {sum(ka.values()):6d} -> {sum(kb.values()):6d} (+{len(added)})  ' + ('OK' if not probs else 'PROBLEM: ' + ' | '.join(probs)))
    bad += bool(probs)
sys.exit(1 if bad else 0)
