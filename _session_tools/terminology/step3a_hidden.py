"""Step 3a: the hidden resource `noldor` is a stale tag of the old Denmark slot (it never meant either elf faction).
Rename it to `slot_denmark` in descr_regions.txt (the hidden-resource line of each region only, never the faction-creator
line), in the EDB declaration and in every `hidden_resource noldor` condition, and in realm_data.nut (`hidden = "noldor"`).
Idempotent.  usage: python step3a_hidden.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
OLD, NEW = 'noldor', 'slot_denmark'
RGB = re.compile(r'^\s*\d+\s+\d+\s+\d+\s*$')
todo = []

p = os.path.join(BASE, 'descr_regions.txt')
t, enc = load(p)
L = t.split('\n')
hit = []
for i in range(1, len(L)):
    if RGB.match(L[i - 1].rstrip('\r')) and re.search(r'(?<![\w])' + OLD + r'(?![\w])', L[i]):
        L[i] = re.sub(r'(?<![\w])' + OLD + r'(?![\w])', NEW, L[i])
        j = i
        while j > 0 and (L[j][:1].isspace() or not L[j].strip()):
            j -= 1
        hit.append(L[j].strip())
print('descr_regions: hidden-resource lines changed', len(hit), hit)
creators = sum(1 for l in L if l.strip() == OLD)
print('descr_regions: faction-creator lines still saying noldor (left for step 3c):', creators)
todo.append((p, '\n'.join(L), enc, t))

p = os.path.join(DATA, 'export_descr_buildings.txt')
t, enc = load(p)
new = t
m = re.search(r'(?m)^hidden_resources .*$', new)
decl = re.sub(r'(?<![\w])' + OLD + r'(?![\w])', NEW, m.group(0))
new = new[:m.start()] + decl + new[m.end():]
new, n = re.subn(r'hidden_resource ' + OLD + r'(?![\w])', 'hidden_resource ' + NEW, new)
print('EDB: declaration', 'changed' if decl != m.group(0) else 'unchanged', '| conditions changed', n)
todo.append((p, new, enc, t))

p = os.path.join(SCRIPT, 'realm_data.nut')
t, enc = load(p)
new, n = re.subn(r'hidden = "' + OLD + '"', 'hidden = "' + NEW + '"', t)
print('realm_data.nut: hidden tags changed', n)
todo.append((p, new, enc, t))

if APPLY:
    for path, text, enc, old in todo:
        if text != old:
            save(path, text, enc)
    drop_rwm()
    print('applied')
else:
    print('dry run')
