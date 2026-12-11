p = 'gen_bodyguards.py'
s = open(p, encoding='utf-8').read()
i = s.index("for slot, name, src in CLONES:")
j = s.index("mm = re.search(r'(?m)^(type[ \\t]+Angmar Bodyguards")
new = '''OFFICERS = ['northern_captain_early_flag', 'northern_captain_early_flag']                       # same officer models as Poland's 'Heavy Hussars bg' (they have jerusalem / lithuania texture groups)
for slot, name, src in CLONES:
    assert name not in edu, name
    b = block(src).replace('\\r', '').rstrip('\\n'); dic = name.replace(' ', '_'); sdic = re.search(r'(?m)^dictionary\\s+(\\S+)', b).group(1)
    sol = re.search(r'(?ms)^soldiers\\s+(\\d+),([^\\n]*)\\n\\{(.*?)^\\}', b)
    n_men = max(8, int(int(sol.group(1)) * 0.6)); rest = sol.group(2).strip()                    # ' 0, 2.2' or ' 0, 1.5, extra'
    pools = re.findall(r'(?ms)^\\s{4}(?:default|armour \\d)\\s*\\n\\s*\\{(.*?)\\}', sol.group(3))
    models = [pl.split()[0] for pl in pools]                                                     # first model of every armour pool = the single-model bodyguard's tiers
    out = ['type             ' + name]
    for l in b.split('\\n')[1:]:
        k = l.split()[0] if l.strip() else ''
        if k == 'dictionary': out.append('dictionary       ' + dic)
        elif k == 'soldiers' or l.startswith('{') or l.startswith('}') or l.startswith('    ') : continue
        elif k == 'voice_type':
            out += [l.rstrip(), 'banner faction   ' + ('main_cavalry' if 'main_cavalry' in b else 'main_infantry'), 'banner holy      ' + ('crusade_cavalry' if 'crusade_cavalry' in b else 'crusade')]
        elif k == 'banner': continue
        elif k == 'attributes': out.append(l.rstrip() + ', general_unit')
        elif k == 'stat_mental': t = [x.strip() for x in l[len(k):].split(',')]; t[0] = str(int(t[0]) + 3); out.append('stat_mental      ' + ', '.join(t))
        elif k == 'ownership': out.append('ownership        ' + slot)
        elif k == 'recruit_priority_offset': continue
        else: out.append(l.rstrip())
    k0 = next(i for i, l in enumerate(out) if l.startswith('voice_type'))
    ins = ['soldier          %s, %d,%s' % (models[0], n_men, rest)] + ['officer          ' + o for o in OFFICERS]
    k1 = next((i for i, l in enumerate(out) if l.startswith('banner holy')), k0)
    out = out[:k1 + 1] + ins + out[k1 + 1:]
    j2 = next((i for i, l in enumerate(out) if l.startswith('stat_cost')), len(out) - 1)
    out = out[:j2 + 1] + ['armour_ug_levels 0', 'armour_ug_models ' + models[0]] + out[j2 + 1:]
    new_units.append(CRLF.join(x for x in out if x.strip()) + CRLF + CRLF + CRLF)
    desc = "The general's own household guard."
    new_text += ['{%s}%s' % (dic, name), '{%s_descr}%s' % (dic, desc), '{%s_descr_short}%s' % (dic, desc)]; cards.append((dic, sdic))
'''
s = s[:i] + new + s[j:]
open(p, 'w', encoding='utf-8').write(s)
print('patched')
