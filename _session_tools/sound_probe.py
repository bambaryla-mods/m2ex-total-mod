import re, os, collections
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
def rd(n):
    return open(os.path.join(D, n), 'r', encoding='latin-1').read().splitlines()

for n in ['export_descr_sounds_units_voice.txt', 'export_descr_sounds_soldier_voice.txt']:
    print('===', n)
    acc = None
    seen = collections.OrderedDict()
    for l in rd(n):
        t = l.strip()
        m = re.match(r'(accent|unit|class)\s+(.*)', t)
        if m and (len(l) - len(l.lstrip())) <= 20:
            if m.group(1) == 'accent':
                acc = m.group(2).strip()
                seen[acc] = []
            elif acc:
                seen[acc].append(m.group(1) + ':' + m.group(2).strip())
    for a, v in seen.items():
        print(a, len(v), v[:8])

print('=== descr_sounds_accents')
print('\n'.join(l for l in rd('descr_sounds_accents.txt') if l.strip().startswith(('accent', 'factions'))))

print('=== weapons file top-level kinds')
c = collections.Counter()
for l in rd('descr_sounds_weapons.txt'):
    m = re.match(r'\s*(weapon|unit|weapon_type|event|BANK:|bank)\s*(.*)', l)
    if m and m.group(1) != 'event':
        c[m.group(1)] += 1
print(c)
ex = [l.strip() for l in rd('descr_sounds_weapons.txt') if re.match(r'\s*(weapon|unit|weapon_type)\s', l)]
print(ex[:40])

print('=== EDU sound_types')
fields = collections.Counter(); v = collections.Counter(); a = collections.Counter(); missile = collections.Counter()
for l in rd('export_descr_unit.txt'):
    t = l.split(';')[0].strip()
    m = re.match(r'stat_(pri|sec)\s+(.*)', t)
    if m:
        f = [x.strip() for x in m.group(2).split(',')]
        if len(f) > 9:
            fields[(f[5], f[8])] += 1
    m = re.match(r'voice_type\s+(\S+)', t)
    if m: v[m.group(1)] += 1
    m = re.match(r'accent\s+(\S+)', t)
    if m: a[m.group(1)] += 1
print(sorted(fields.items()))
print(v)
print(len(a), sorted(a.items(), key=lambda x: -x[1])[:60])
