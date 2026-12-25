"""Static lint for the court-voice letter files (plan 2026-11-25-court-voice-letters).
Flags em/en dashes inside string literals and the non-canon word Dunedain. Exit 1 on any hit.
usage: python letters_lint.py [file ...]   (no args = every file the plan's writers own)"""
import os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'script', 'ss63')
OWNED = ['court', 'court_pools', 'court_voice_near', 'court_voice_far', 'court_voice_dark',
         'letters_world', 'letters_voice', 'letters_data', 'revival',
         'volunteers', 'honours', 'last_wishes', 'reigns', 'free_world', 'kings_oath', 'kings_oath_rules', 'sejm', 'sejm_data', 'research', 'missions',
         'taint', 'taint_data', 'lairs', 'hunters', 'evil_marches', 'arrivals', 'dark_attrition', 'scars', 'scars_data']
STR = re.compile(r'"(?:[^"\\]|\\.)*"')
DASHES = {'—': 'em dash', '–': 'en dash'}
WORDS = re.compile(r'D[uú]nedain')


def lint(path):
    hits = []
    with open(path, encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            if 'units = [' in line:  # EDU unit type names, not prose
                continue
            code = line.split('//', 1)[0] if '"' not in line.split('//', 1)[0] else line
            for m in STR.finditer(code):
                s = m.group(0)
                for d, name in DASHES.items():
                    if d in s:
                        hits.append(f'{path}:{n}: {name} in string')
                if WORDS.search(s):
                    hits.append(f'{path}:{n}: Dunedain in string')
    return hits


def main(args):
    files = args or [os.path.join(ROOT, f + '.nut') for f in OWNED]
    hits = []
    for p in files:
        if os.path.exists(p):
            hits += lint(p)
    for h in hits:
        print(h)
    print(f'{len(hits)} hit(s) in {len(files)} file(s)')
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
