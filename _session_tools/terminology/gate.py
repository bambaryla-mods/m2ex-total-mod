"""Read-only gate for the terminology migration: counts a regex per scope, encoding aware.
usage: python gate.py <regex> [-i] [-s scope,scope] [-x allow_regex] [-l N] [-f file_regex]
scopes: text data modeldb strat script dev tools docs   (default: text,data,strat,script)
-x  a hit whose LINE matches allow_regex is not counted (the allow-list)
-l  print up to N hit lines per file
-f  only files whose path matches
Exit code 1 when any counted hit remains (so it works as a failing/passing test)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import MOD, load, scope_files


def main():
    a = sys.argv[1:]
    pat, flags, scopes, allow, show, fre = a[0], re.M, ['text', 'data', 'strat', 'script'], None, 0, None
    i = 1
    while i < len(a):
        if a[i] == '-i':
            flags |= re.I
        elif a[i] == '-s':
            i += 1
            scopes = a[i].split(',')
        elif a[i] == '-x':
            i += 1
            allow = re.compile(a[i])
        elif a[i] == '-l':
            i += 1
            show = int(a[i])
        elif a[i] == '-f':
            i += 1
            fre = re.compile(a[i], re.I)
        i += 1
    rx = re.compile(pat, flags)
    total = 0
    for sc in scopes:
        sub = 0
        for p in scope_files(sc):
            if fre and not fre.search(p):
                continue
            t, _ = load(p)
            if not rx.search(t):
                continue
            hits = []
            for n, ln in enumerate(t.split('\n'), 1):
                k = len(rx.findall(ln))
                if k and not (allow and allow.search(ln)):
                    hits.append((n, k, ln.strip()))
            c = sum(h[1] for h in hits)
            if c:
                sub += c
                print(f'{c:6d}  {os.path.relpath(p, MOD)}')
                for n, k, ln in hits[:show]:
                    print(f'          {n}: {ln[:170]}'.encode('ascii', 'replace').decode())
        print(f'== {sc}: {sub}')
        total += sub
    print('TOTAL', total)
    sys.exit(1 if total else 0)


main()
