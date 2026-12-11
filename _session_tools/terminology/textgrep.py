"""Read-only: search UTF-16 text files by key and / or value.
usage: python textgrep.py <file> [-k key_regex] [-v value_regex] [-i] [-w width] [-c]   (file relative to data/text)
  -c  only counts per distinct value (name surveys)"""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

a = sys.argv[1:]
name = a[0]


def opt(f, d=None):
    return a[a.index(f) + 1] if f in a else d


fl = re.I if '-i' in a else 0
kr = re.compile(opt('-k', ''), fl)
vr = re.compile(opt('-v', ''), fl)
w = int(opt('-w', '150'))
c = collections.Counter()
n = 0
for k, v, i in text_entries(os.path.join(TEXT, name)):
    if kr.search(k) and vr.search(v):
        n += 1
        if '-c' in a:
            c[v[:w]] += 1
        else:
            print(f'{k}\t{v[:w]}'.encode('ascii', 'backslashreplace').decode())
for v, m in c.most_common():
    print(f'{m:4d}  {v}'.encode('ascii', 'backslashreplace').decode())
print('--', n, 'entries')
