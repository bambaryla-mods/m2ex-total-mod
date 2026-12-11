import re, sys, os, shutil, datetime

ROOT = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3'
CS = ROOT + r'\data\world\maps\campaign\imperial_campaign\campaign_script.txt'
BAK = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_script_delete\campaign_script.txt'

DELETE = [
    'BYZANTINE LEADER BATTLE MODELS', 'CHURCH TITLES', 'HANSEATIC SYSTEM',
    'Major Events', 'Player Notification', 'Interactive Events',
    'William Wallace Uprising', 'Teutonic Order Emergent', 'Golden Horde Emergent',
    'BULGARIAN UPRISING', 'TIMURIDS INVASION',
]

def read(p):
    with open(p, 'r', encoding='latin-1', newline='') as f:
        return f.read()

def ranges(lines):
    """Return list of (name, start, end) 0-based, end exclusive. A section starts at its ;=== NAME === line and
    ends at the next line that begins with ';===' (any header/rule line) that is followed by a name header, or at the G5 BAI block."""
    hdr = re.compile(r'^;=+\s*(.+?)\s*=+\s*$')
    marks = []
    for i, l in enumerate(lines):
        m = hdr.match(l.rstrip('\r\n'))
        if m:
            marks.append((i, m.group(1)))
    out = []
    for name in DELETE:
        idx = [k for k, (i, n) in enumerate(marks) if n.lower() == name.lower()]
        assert len(idx) == 1, (name, idx)
        k = idx[0]
        start = marks[k][0]
        # next mark that is not the same section; skip the pure rule lines ";=====" (name == '' handled by regex requiring text)
        end = marks[k + 1][0]
        # if the next mark is preceded by a rule line, end before that rule line
        while end - 1 > start and re.match(r'^;=+\s*$', lines[end - 1].rstrip('\r\n')):
            end -= 1
        out.append((name, start, end))
    return out

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'analyze'
    if mode == '--restore':
        shutil.copyfile(BAK, CS)
        print('restored')
        return
    text = read(CS)
    lines = text.splitlines(keepends=True)
    rs = ranges(lines)
    for n, s, e in rs:
        print('%-34s lines %6d-%6d (%d)' % (n, s + 1, e, e - s))
    deleted = set()
    for n, s, e in rs:
        deleted.update(range(s, e))
    dtext = ''.join(lines[i] for i in sorted(deleted))
    ktext = ''.join(l for i, l in enumerate(lines) if i not in deleted)

    if mode == 'analyze':
        names = set()
        for m in re.finditer(r'^\s*declare_counter\s+(\S+)', dtext, re.M):
            names.add(m.group(1))
        for m in re.finditer(r'^\s*(?:set_event_counter|historic_event|event)\s+(\S+)', dtext, re.M):
            names.add(m.group(1))
        skip = {'emergent_faction', 'historic_event'}
        names = {n for n in names if n not in skip}
        print('\nidentifiers defined/used in deleted blocks:', len(names))
        others = []
        for dp, dn, fn in os.walk(ROOT + r'\data'):
            for f in fn:
                if f.lower().endswith(('.txt', '.xml')):
                    p = os.path.join(dp, f)
                    if p.lower() == CS.lower():
                        continue
                    try:
                        if os.path.getsize(p) > 8_000_000:
                            continue
                    except OSError:
                        continue
                    others.append((p, read_any(p)))
        for n in sorted(names, key=str.lower):
            pat = re.compile(r'(?<![\w])' + re.escape(n) + r'(?![\w])')
            k = len(pat.findall(ktext))
            hits = [os.path.relpath(p, ROOT) for p, t in others if pat.search(t)]
            if k or hits:
                print('  %-40s remaining-script=%d  other-files=%s' % (n, k, hits[:4]))
    elif mode == '--apply':
        os.makedirs(os.path.dirname(BAK), exist_ok=True)
        if not os.path.exists(BAK):
            shutil.copyfile(CS, BAK)
        new = ktext
        # update CONTENTS header
        for n in DELETE:
            new = re.sub(r'^;---- ' + re.escape(n) + r'\r?\n', '', new, flags=re.M | re.I)
        with open(CS, 'w', encoding='latin-1', newline='') as f:
            f.write(new)
        print('applied; backup at', BAK)

def read_any(p):
    b = open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16', errors='ignore')
    return b.decode('latin-1')

main()
