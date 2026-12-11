p = 'gen_imp.py'
s = open(p, encoding='utf-8').read()
def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)
rep("""    T = max(len(p['models']) for p in sp['parts']); sp['T'] = T; sp['tiers_n'] = [[] for _ in range(T)]""",
    """    T = 3; sp['T'] = T; sp['tiers_n'] = [[] for _ in range(T)]""")
rep("""            for k in range(T): sp['tiers_n'][k].append(variant(p['models'][min(k, len(p['models']) - 1)], g))""",
    """            for k in range(T):                                                          # tier k = the best model of this part whose armour level is <= k (never an already-armoured model in a lower tier)
                lv = [(lvl(m), m) for m in p['models'] if lvl(m) <= k]
                if lv: sp['tiers_n'][k].append(variant(max(lv, key=lambda x: x[0])[1], g))""")
rep("""    sp['skel_n'] = sp['tiers_n'][0][0]""",
    """    for k in range(T):
        if not sp['tiers_n'][k]: sp['tiers_n'][k] = list(sp['tiers_n'][k - 1]) if k else [variant(min(p['models'], key=lvl), (p['groups'] or ['hre'])[0]) for p in sp['parts']]
    sp['skel_n'] = sp['tiers_n'][0][0]""")
rep("""imports = collections.OrderedDict()""", """imports = collections.OrderedDict()
def lvl(m):
    mm = re.search(r'_ug(\\d)$', m.lower()); return min(2, int(mm.group(1))) if mm else 0""")
rep("    ('Imperial Reiksguard', ['knights reiksguard'], 'mtw2_hr_lance', ('cavalry', 'heavy', 'melee')),\n", "")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
