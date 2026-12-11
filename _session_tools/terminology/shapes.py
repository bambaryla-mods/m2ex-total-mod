"""Read-only: the distinct contexts in which a token appears in the given files.
usage: python shapes.py <regex> <file> [file...]   (prints up to 12 context shapes per file; digits collapsed)"""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

rx = re.compile(sys.argv[1])
for p in sys.argv[2:]:
    t, _ = load(p)
    c = collections.Counter()
    for m in rx.finditer(t):
        a = t[max(0, m.start() - 28):m.start()].replace('\n', ' ').replace('\r', '')
        b = t[m.end():m.end() + 22].replace('\n', ' ').replace('\r', '')
        a = re.sub(r'[A-Za-z0-9_#]+', 'w', a)[-18:]
        b = re.sub(r'[A-Za-z0-9_#]+', 'w', b)[:14]
        c[a + '<' + m.group(0) + '>' + b] += 1
    print('==', p, sum(c.values()))
    for k, n in c.most_common(12):
        print('   ', n, k.encode('ascii', 'replace').decode())
