s = open('gen_imp.py', encoding='utf-8').read()
old = "for an, base_u, crew in ARTY: imports['im_' + crew.lower()] = ('im_' + crew.lower(), crew, None)"
assert old in s
s = s.replace(old, old + "\nOFFICER_MODELS = ['empire_counts_champion', 'empire_standard_bearer_heavy', 'empire_musician']       # BOTET Empire bodyguard officers (the Imperial / European infantry guards)\nfor om in OFFICER_MODELS: imports['im_' + om] = ('im_' + om, om, None)", 1)
open('gen_imp.py', 'w', encoding='utf-8').write(s)
g = open('gen_bodyguards.py', encoding='utf-8').read()
old2 = "ins = ['soldier          %s, %d, %s' % (models[0], n_men, rest)] + ['officer          ' + o for o in OFFICERS]"
assert old2 in g
g = g.replace(old2, "cav_ = 'main_cavalry' in b\n    ins = ['soldier          %s, %d, %s' % (models[0], n_men, rest)] + ([] if cav_ else ['officer          ' + o for o in OFFICERS])        # BOTET cavalry bodyguards have no officers; the infantry ones use the Empire officers", 1)
g = g.replace("OFFICERS = ['northern_captain_early_flag', 'northern_captain_early_flag']", "OFFICERS = ['im_empire_counts_champion', 'im_empire_standard_bearer_heavy', 'im_empire_musician']", 1)
open('gen_bodyguards.py', 'w', encoding='utf-8').write(g)
print('patched')
