p = 'gen_imp.py'
s = open(p, encoding='utf-8').read()
def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)
rep("'mtw2_cr_arquebus_noreload': 'MTW2_CR_Arquebus'}", "'mtw2_cr_arquebus_noreload': 'MTW2_CR_Arquebus', 'warhammer_scale1.1_hr_mace': 'MTW2_HR_Mace', 'warhammer_hr_2h_nostab': 'warhammer_hr_2h'}")
rep("    ('Imperial Black Knights', ['knights morr'], 'mtw2_hr_mace', ('cavalry', 'heavy', 'melee')),\n",
    "    ('Imperial Black Knights', ['knights morr', 'knights encarmine'], 'mtw2_hr_mace', ('cavalry', 'heavy', 'melee')),\n    ('Imperial Wolf Knights', ['knights wolf'], 'warhammer_hr_2h', ('cavalry', 'heavy', 'melee')),\n")
rep("def tok(v): return v.split(';')[0].strip()", """ARTY = [('Imperial Cannon', 'Arnor Cannon', 'empire_crew'), ('Imperial Mortar', 'Empire Mortar', 'nuln_crew')]     # SS6.3 artillery (stats, engine, projectiles) with the BOTET Empire crew models
def tok(v): return v.split(';')[0].strip()""")
# imports of crew models (after specs section, before report)
rep("print('regiments %d | model blocks to import %d' % (len(specs), len(imports)))", """for an, base_u, crew in ARTY: imports['im_' + crew.lower()] = ('im_' + crew.lower(), crew, None)
print('regiments %d | model blocks to import %d' % (len(specs), len(imports)))""")
# EDU: artillery units
rep("if not APPLY: print('[DRY RUN]'); sys.exit(0)\nos.makedirs(SNAP", """art_cards = []
for an, base_u, crew in ARTY:
    dic = an.replace(' ', '_'); assert an not in SU and dic not in ssdic, 'exists: ' + an
    out = ['type             ' + an]
    for l in S[base_u].rstrip('\\n').split('\\n'):
        l = l.rstrip('\\r'); k = l.split()[0] if l.strip() else ''
        if k == 'type': continue
        elif k == 'dictionary': out.append('dictionary       ' + dic)
        elif k == 'soldier': out.append('soldier          im_%s, 20, 6, 1' % crew.lower())
        elif k == 'armour_ug_models': out.append('armour_ug_models im_' + crew.lower())
        elif k == 'ownership': out.append('ownership        jerusalem')
        elif k == 'attributes': out.append('attributes       ' + ', '.join(a.strip() for a in tok(l[len(k):]).split(',') if a.strip() not in ('mercenary_unit', 'legionary_name', 'general_unit')))
        else: out.append(l.rstrip())
    new_edu.append(CRLF.join(x for x in out if x.strip()) + CRLF + CRLF + CRLF)
    d2 = 'Imperial gunners bring the cannons of Nuln to the field.' if 'Cannon' in an else 'Imperial gunners lob shells over walls and ranks alike.'
    new_text += ['{%s}%s' % (dic, an), '{%s_descr}%s' % (dic, d2), '{%s_descr_short}%s' % (dic, d2)]
    art_cards.append((dic, S[base_u].split('dictionary')[1].split()[0]))
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP""")
# cards for artillery
rep("open(ADDED, 'w', encoding='utf-8').write('\\n'.join(added))\nprint('APPLIED: %d regiments", """for dic, bdic in art_cards:
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        root = SS + '\\\\ui\\\\' + sub; src = None
        for d in os.listdir(root):
            for cand in (pat % bdic, pat % bdic.lower()):
                c = os.path.join(root, d, cand)
                if os.path.exists(c): src = c; break
            if src: break
        if not src: print('  NO CARD', bdic, sub); continue
        for d in sorted(set(os.listdir(root)) | set(OWNER)):
            dd = os.path.join(root, d); os.makedirs(dd, exist_ok=True); tgt = os.path.join(dd, pat % dic)
            if not os.path.exists(tgt): shutil.copy(src, tgt); added.append(tgt); nc += 1
open(ADDED, 'w', encoding='utf-8').write('\\n'.join(added))
print('APPLIED: %d regiments""")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
