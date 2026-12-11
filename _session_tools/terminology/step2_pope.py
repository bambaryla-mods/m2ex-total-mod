"""Step 2 of the terminology migration: take the papal faction (id papal_states, shown as "Mordor") out of the campaign.
The faction id stays defined as a dormant slot (descr_sm_factions block, EDU ownership, model database rows).
Idempotent: every edit checks whether it is still needed.  usage: python step2_pope.py [--apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

APPLY = '--apply' in sys.argv
out = []           # (path, text, enc)
NEW_CREATOR = 'gondor'      # Sicily goes to the rebels; the settlements keep an Eneidain look like the rest of Italy


def stage(path, text, enc, old):
    if text != old:
        out.append((path, text, enc))
        print('  changed', os.path.relpath(path, MOD))
    else:
        print('  unchanged', os.path.relpath(path, MOD))


# --- descr_sm_factions.txt: the papal role and custom battles
p = os.path.join(DATA, 'descr_sm_factions.txt')
t, enc = load(p)
o = t
m = re.search(r'(?ms)^faction\s+papal_states\b.*?(?=^faction\s|\Z)', t)
blk = m.group(0)
nb = re.sub(r'(?m)^special_faction_type\s+papal_faction[ \t]*\r?\n', '', blk)
nb = re.sub(r'(?m)^(custom_battle_availability\s+)yes', r'\1no', nb)
t = t[:m.start()] + nb + t[m.end():]
stage(p, t, enc, o)

# --- descr_strat.txt
p = os.path.join(CAMP, 'descr_strat.txt')
t, enc = load(p)
o = t
NL = '\r\n' if '\r\n' in t else '\n'
t = re.sub(r'(?m)^\tpapal_states[ \t]*\r?\n', '', t, count=1)
m = re.search(r'(?ms)^faction\tpapal_states,.*?(?=^faction\t)', t)
if m:
    blk = m.group(0)
    sm = re.search(r'(?ms)^settlement\r?\n\{.*?^\}\r?\n', blk)
    assert sm and 'Syracuse_Province' in sm.group(0), 'Syracuse settlement not found in the papal block'
    sett = sm.group(0).replace('faction_creator papal_states', 'faction_creator ' + NEW_CREATOR)
    assert len(re.findall(r'(?m)^settlement\r?$', blk)) == 1, 'papal block has more than one settlement'
    t = t[:m.start()] + t[m.end():]
    sl = re.search(r'(?m)^faction\tslave,.*\r?\n(?:(?!settlement).*\r?\n)*?(?=settlement\r?\n)', t)
    assert sl, 'slave header'
    t = t[:sl.end()] + sett + t[sl.end():]
t = t.replace('faction_creator papal_states', 'faction_creator ' + NEW_CREATOR)
t = t.replace('character\tsub_faction papal_states, The_Dark_Lord, general', 'character\tsub_faction gondor, Adrahil, general')
stage(p, t, enc, o)
strat_new = t

# --- descr_regions.txt: faction creator of Syracuse and Messina (the hidden resource papal_states is a different thing and stays)
p = os.path.join(BASE, 'descr_regions.txt')
t, enc = load(p)
o = t
for prov in ('Syracuse_Province', 'Messina_Province'):
    m = re.search(r'(?m)^' + prov + r'[ \t]*\r?\n(.*\r?\n)(.*\r?\n)(\t)(\w+)([ \t]*\r?\n)', t)
    assert m, prov
    if m.group(4) == 'papal_states':
        t = t[:m.start(4)] + NEW_CREATOR + t[m.end(4):]
stage(p, t, enc, o)
regions_changed = t != o

# --- descr_win_conditions.txt
p = os.path.join(CAMP, 'descr_win_conditions.txt')
t, enc = load(p)
o = t
t = re.sub(r'(?ms)^papal_states[ \t]*\r?\n.*?\r?\n[ \t]*\r?\n', '', t, count=1)
stage(p, t, enc, o)

# --- campaign_script.txt
p = os.path.join(CAMP, 'campaign_script.txt')
t, enc = load(p)
o = t
n_mon = len(re.findall(r'(?m)^monitor_event \w+ FactionType papal_states', t))
t = re.sub(r'(?ms)^monitor_event \w+ FactionType papal_states[ \t]*\r?\n.*?^end_monitor[ \t]*\r?\n(?:[ \t]*\r?\n)?', '', t)
for pat in (r'^\s*link_faction_ai papal_states \w+[ \t]*\r?\n', r'^\s*increment_kings_purse papal_states \d+[ \t]*\r?\n',
            r'^\s*declare_counter heir_papal_states[ \t]*\r?\n', r'^\s*set_counter heir_papal_states 0[ \t]*\r?\n',
            r'^\s*set_event_counter Ceased_papal_states 0[ \t]*\r?\n', r'^\s*console_command diplomatic_stance \w+ papal_states \w+[ \t]*\r?\n'):
    t = re.sub('(?m)' + pat, '', t)
t = re.sub(r'(?m)^[ \t]*if I_LocalFaction \w+[ \t]*\r?\n[ \t]*end_if[ \t]*\r?\n(?:[ \t]*\r?\n)?', '', t)     # an if left empty
assert 'papal_states' not in t, [l for l in t.split('\n') if 'papal_states' in l][:5]
assert t.count('monitor_event') == o.count('monitor_event') - n_mon
assert len(re.findall(r'(?m)^\s*end_monitor', t)) == len(re.findall(r'(?m)^\s*end_monitor', o)) - n_mon
assert len(re.findall(r'(?m)^\s*if\b', t)) == len(re.findall(r'(?m)^\s*end_if\b', t)) + (len(re.findall(r'(?m)^\s*if\b', o)) - len(re.findall(r'(?m)^\s*end_if\b', o)))
print('  campaign_script: monitors removed', n_mon)
stage(p, t, enc, o)

# --- attitudes.py and gen_ai_db_ex.py
p = os.path.join(TOOLS, 'attitudes.py')
t, enc = load(p)
o = t
t = t.replace('FACTIONS = ("rhun gondor rohan papal_states noldor', 'FACTIONS = ("rhun gondor rohan noldor')
t = t.replace('ORCS = ["papal_states", "yrch",', 'ORCS = ["yrch",')
stage(p, t, enc, o)
p = os.path.join(TOOLS, 'gen_ai_db_ex.py')
t, enc = load(p)
o = t
t = re.sub(r'(?m)^    extra\.append\(\("papal_faction_surge".*\r?\n', '', t)
t = t.replace('Also kept: "surge" and "papal_faction_surge" (generic, unused unless a script links them).',
              'Also kept: "surge" (generic, unused unless a script links it).')
stage(p, t, enc, o)

if APPLY:
    for path, text, enc in out:
        save(path, text, enc)
    if regions_changed:
        print('map.rwm removed:', drop_rwm())
    print('written', len(out), 'files')
else:
    print('dry run;', len(out), 'files would change')
