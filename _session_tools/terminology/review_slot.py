"""Read-only review for rename_slot2.py: which KINDS of line would the faction-key rename touch, per file.
usage: python review_slot.py <old> [max shapes per file]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

OLD = sys.argv[1]
TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 8
B = r'A-Za-z0-9_/\\.'
WORD = re.compile(r'(?<![' + B + r'])' + re.escape(OLD) + r'(?![' + B + r'])')
COMBAT = re.compile(r'(?i)(Combat_V_Faction_)' + re.escape(OLD) + r'(?![A-Za-z0-9])')
files = [p for p in scope_files('data') + scope_files('strat') if not os.path.basename(p).startswith('_backup')]
for p in files:
    t, _ = load(p)
    shapes = {}
    for ln in t.split('\n'):
        if WORD.search(ln) or COMBAT.search(ln):
            s = re.sub(r'\d+', '#', ln.strip())
            s = re.sub(r'factions \{[^}]*\}', 'factions {..}', s)
            s = re.sub(r'^(ownership|factions|faction_standings|faction_relationships|outlive|era \d)\s+.*', r'\1 ...', s)
            s = re.sub(r'(target_faction|name)="\w+"', r'\1=".."', s)
            s = s[:120]
            shapes[s] = shapes.get(s, 0) + 1
    if shapes:
        print('==', os.path.relpath(p, DATA), '| kinds', len(shapes), '| lines', sum(shapes.values()))
        for s, n in sorted(shapes.items(), key=lambda x: -x[1])[:TOP]:
            print('   ', n, s.encode('ascii', 'replace').decode())
