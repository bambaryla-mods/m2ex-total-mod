p = 'gen_imp.py'
s = open(p, encoding='utf-8').read()
def rep(old, new, cnt=1):
    global s
    assert old in s, old[:60]
    s = s.replace(old, new, cnt)
rep("'warhammer_musket_rest': 'MTW2_Musket'}", "'warhammer_musket_rest': 'MTW2_Musket', 'mtw2_cr_arquebus_noreload': 'MTW2_CR_Arquebus'}")
rep("    ('Imperial Crossbowmen', ['crossbowmen', 'nordland crossbowmen'], 'mtw2_crossbow', ('infantry', 'missile', 'bow')),\n]",
    "    ('Imperial Crossbowmen', ['crossbowmen', 'nordland crossbowmen'], 'mtw2_crossbow', ('infantry', 'missile', 'bow')),\n"
    "    ('Imperial Knights', ['knights bull', 'knights panther', 'knights blazing sun', 'knights gold lion'], 'mtw2_hr_lance', ('cavalry', 'heavy', 'melee')),\n"
    "    ('Imperial Reiksguard', ['knights reiksguard'], 'mtw2_hr_lance', ('cavalry', 'heavy', 'melee')),\n"
    "    ('Imperial Black Knights', ['knights morr'], 'mtw2_hr_mace', ('cavalry', 'heavy', 'melee')),\n"
    "    ('Imperial Spear Knights', ['knights manann'], 'mtw2_hr_spear', ('cavalry', 'heavy', 'melee')),\n"
    "    ('Imperial Pistoliers', ['pistoliers'], 'mtw2_hr_pistol', ('cavalry', 'missile', 'gun')),\n"
    "    ('Imperial Outriders', ['outriders'], 'mtw2_cr_arquebus', ('cavalry', 'missile', 'gun')),\n]")
rep("SM_ATK, SM_ARM, SM_MEN_I = 1.0, 1.5, 1.25", "SM_ATK, SM_ARM, SM_MEN_I, SM_MEN_C = 1.0, 1.5, 1.25, 1.1")
rep("sp['men'] = max(8, int(round(avg([int(ci(field(b, 'soldier'))[1]) for b in allb]) * SM_MEN_I)))",
    "sp['men'] = max(8, int(round(avg([int(ci(field(b, 'soldier'))[1]) for b in allb]) * (SM_MEN_C if sp['role'][0] == 'cavalry' else SM_MEN_I))))")
# mounts: after specs / tiers
rep("for n, b in S.items(): pass\n", """bmt = open(BO + r'\\descr_mount.txt', 'rb').read().decode('cp1252'); smt = open(FILES['mount'], 'rb').read().decode('cp1252')
MOUNT_RENAME = {'mount_horse_marka': 'Mount_Medium_Horse_Marka'}        # BOTET marka horse -> the SS6.3 model already in use for the European pistoliers
def mount_block(txt, name):
    m = re.search(r'(?ms)^type\\s+' + re.escape(name) + r'\\s*(;[^\\r\\n]*)?\\r?\\n.*?(?=^type\\s|\\Z)', txt); return m.group(0) if m else None
for sp in specs:
    sp['mounts_n'] = []
    if sp['role'][0] != 'cavalry': continue
    names = list(dict.fromkeys(tok(field(BU[p['unit']], 'mount')) for p in sp['parts']))
    for mn in names:
        mb = mount_block(bmt, mn); assert mb, mn
        mdl = re.search(r'(?m)^model\\s+(\\S+)', mb).group(1)
        if mdl.lower() in MOUNT_RENAME: sp['mounts_n'].append(MOUNT_RENAME[mdl.lower()]); continue
        nm = 'im_' + mdl.lower()
        if not ss.has(mdl) or True: imports[nm.lower()] = (nm, mdl, None)
        sp['mounts_n'].append(nm)
    sp['mount_first'] = mount_block(bmt, names[0])
""")
# imports of mount blocks: skip existing SS6.3 ones
rep("for nm, src, g in imports.values():\n    blk = refactor(", "for nm, src, g in imports.values():\n    if ss.has(nm): continue\n    blk = refactor(")
# EDU: cavalry
rep("""        elif k in ('officer', 'armour_ug_models', 'armour_ug_levels', 'era', 'accent', 'mount', 'mount_effect'): continue""",
    """        elif k in ('officer', 'armour_ug_models', 'armour_ug_levels', 'era', 'accent'): continue
        elif k == 'mount':
            if cav: out.append('mount            ' + mount_name)
        elif k == 'mount_effect':
            if cav: out.append(l.rstrip())""")
rep("    soldiers += ['}']\n    out = []\n", "    soldiers += ['}']\n    cav = sp['role'][0] == 'cavalry'; mount_name = None\n    if cav:\n        mount_name = 'mixed imperial ' + sp['dic'].lower().replace('_', ' ')\n        assert not re.search(r'(?m)^type\\s+' + re.escape(mount_name) + r'\\s*$', smt), mount_name\n        mo = []\n        for l in sp['mount_first'].rstrip().split('\\n'):\n            l = l.rstrip('\\r')\n            if re.match(r'type\\s', l): mo.append('type\\t\\t\\t\\t' + mount_name + '\\t\\t;;;;; mixed mount pool')\n            elif re.match(r'model\\s', l): mo += ['models', '{', '    skeleton    ' + sp['mounts_n'][0], '    ' + ' '.join(sp['mounts_n']), '}']\n            else: mo.append(l)\n        new_mounts.append(CRLF.join(mo) + CRLF + CRLF)\n    out = []\n")
rep("new_edu, new_text = [], []", "new_edu, new_text, new_mounts = [], [], []")
rep("elif k == 'voice_type': out += [l, 'banner faction   main_infantry', 'banner holy      crusade']", "elif k == 'voice_type': out += [l, 'banner faction   ' + ('main_cavalry' if cav else 'main_infantry'), 'banner holy      ' + ('crusade_cavalry' if cav else 'crusade')]")
rep("open(FILES['edu'], 'wb').write((edu_text", "open(FILES['mount'], 'wb').write((smt.rstrip('\\r\\n') + CRLF + CRLF + ''.join(new_mounts)).encode('cp1252'))\nopen(FILES['edu'], 'wb').write((edu_text")
rep("print('regiments %d | model variants to import %d' % (len(specs), len(imports)))", "print('regiments %d | model blocks to import %d' % (len(specs), len(imports)))")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
