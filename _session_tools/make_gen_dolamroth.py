"""Build gen_dolamroth.py from the d916 gen_dwarves.py (adapted: Dol Amroth roster from D&C, owner aragon, TA Dol Amroth templates, mounts)."""
OLD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\s1_gen_dwarves.py'
NEW = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\gen_dolamroth.py'
t = open(OLD, 'rb').read().decode('utf-8').replace('\r\n', '\n')
def rep(a, b, count=1):
    global t
    assert t.count(a) >= 1, 'NOT FOUND: ' + a[:80]
    if count == 1:
        assert t.count(a) == 1, 'AMBIGUOUS (%d): %s' % (t.count(a), a[:80])
    t = t.replace(a, b)

rep('"""Port Divide_and_Conquer dwarf units (Erebor/moors, Khazad-dum/norway, Ered Luin/hungary) into SS6.3.',
    '"""Port the Divide_and_Conquer Dol Amroth roster into SS6.3 (owner: aragon). Derived from gen_dwarves.py.')
rep("F = r'C:\\Program Files (x86)\\Steam\\steamapps\\common\\Medieval II Total War\\mods\\SS6.3\\_session_tools'\n",
    "F = r'C:\\Program Files (x86)\\Steam\\steamapps\\common\\Medieval II Total War\\mods\\SS6.3\\_session_tools'\nF2 = r'C:\\Program Files (x86)\\Steam\\steamapps\\common\\Medieval II Total War\\mods\\SS6.3\\_session_tools'\n")
rep("'tbin': SS + r'\\text\\export_units.txt.strings.bin', 'mdb': SS + r'\\unit_models\\battle_models.modeldb'}",
    "'tbin': SS + r'\\text\\export_units.txt.strings.bin', 'mdb': SS + r'\\unit_models\\battle_models.modeldb', 'mount': SS + r'\\descr_mount.txt'}")
rep("SNAP = F + r'\\snap_dw'", "SNAP = F2 + r'\\snap_dolamroth'")
rep("FACS = ('moors', 'norway', 'hungary')\nNEEDF = ['merc', 'slave', 'moors', 'norway', 'hungary']",
    """FACS = ('aragon',)
NEEDF = ['merc', 'slave', 'aragon']
DA_UNITS = {
    'Amrothian Guardsmen': 'gondor light swordsmen', 'Amrothian Archers': 'dol amroth archer', 'Sea-ward Footmen': 'dol amroth guardsmen',
    'Amrothian Pikemen': 'dol amroth pikemen', 'Sea-ward Spearmen': 'dol amroth guardsmen', 'Tirith Aear Wardens': 'dol amroth men at arms',
    'Haven Guard': 'dol amroth men at arms', 'Talon Knights': 'Dismounted Swan Knights', 'Amrothian Squires': 'Dol Amroth Squires',
    'Sea-ward Lancers': 'Dol Amroth Knights', 'Tirith Aear Knights': 'Dol Amroth Knights', 'Knights of the Silver Swan': 'Swan Knights',
    'Royal Swan-Guard': 'Swan Knights2', 'White Knights': 'Dol Amroth Squires', 'Coastal Wardens': 'dol amroth marines',
    'Nimrodel Mariners': 'dol amroth marines', 'Gondor Militia': 'gondor light swordsmen', 'Gondor Cavalry Militia': 'Gondor Cavalry'}
DA_MOUNTS = ['swan horse', 'swan guard horse', 'barded horse6', 'barded horse5']
DA_MOUNT_MODELS = ['mount_swan_horse', 'swan_guard_horse', 'dol_barded_horse', 'tirith_aear_horse']""")
# unit selection
rep("""units = []
for fac in FACS:
    for n, b in D.items():
        if fac in own(b) and n not in units and n not in EXCLUDE and field(b, 'category').split()[0] in ('infantry', 'cavalry'):
            units.append(n)
port = [u for u in units if u not in REUSE and u not in S]""",
    """REUSE = set()
units = list(DA_UNITS)
for n in units:
    assert n in D, 'D&C unit missing: ' + n
port = [u for u in units if u not in S]""")
rep("print('D&C dwarf units:', len(units)", "print('D&C Dol Amroth units:', len(units)")
# template
rep("def template_for(u, items):\n", "def template_for(u, items):\n    return DA_UNITS[u]\n\ndef template_for_old(u, items):\n")
# mount models into the import list
rep("""for u in REUSE:
    for m in models_of(parse(S[u])):
        all_models.setdefault('::reuse::' + m.lower(), [])""",
    """for mn in DA_MOUNT_MODELS:
    all_models.setdefault(mn.lower(), ['mount'])""")
# owners
rep("owners = [f for f in own(D[u]) if f in FACS]", "owners = ['aragon']")
rep("json.dump({'imports': imports, 'rename': rename, 'alias': alias}, open(F + r'\\dw_plan.json', 'w'))",
    "json.dump({'imports': imports, 'rename': rename, 'alias': alias}, open(F2 + r'\\da_plan.json', 'w'))")
rep("json.dump({u: [tn, [f for f in own(D[u]) if f in FACS]] for u, tn, out in new_edu}, open(F + r'\\dw_templates.json', 'w'))",
    "json.dump({u: [tn, ['aragon']] for u, tn, out in new_edu}, open(F2 + r'\\da_templates.json', 'w'))")
# refactor: denmark group -> aragon
rep("            body = entries.get(f) or entries.get('merc') or first\n            new += ['%d %s ' % (len(f), f)] + body",
    "            body = entries.get(f) or (entries.get('denmark') if f == 'aragon' else None) or entries.get('merc') or first\n            new += ['%d %s ' % (len(f), f)] + body")
# REUSE ownership block in apply
rep("for u, bdy in (('Iron Guard', ['norway']), ('Dragonslayers', ['norway', 'hungary'])):", "for u, bdy in ():")
rep("    for l in b.split('\\r\\n'):\n        l = l.split(';')[0].rstrip()", "    for l in b.splitlines():\n        l = l.split(';')[0].rstrip()")
# mounts: append D&C blocks to descr_mount at apply time, right before EDU emit
rep("# EDU\ndef emit(u, tn, out):",
    """# mounts
dmt = open(DC + r'\\descr_mount.txt', 'rb').read().decode('cp1252')
smt = open(FILES['mount'], 'rb').read().decode('cp1252')
add_m = ''
for mname in DA_MOUNTS:
    mm_ = re.search(r'(?ms)^type\\s+' + re.escape(mname) + r'\\s*(;[^\\r\\n]*)?\\r?\\n.*?(?=^type\\s|\\Z)', dmt)
    assert mm_, 'D&C mount block missing: ' + mname
    blk_ = mm_.group(0).rstrip('\\r\\n')
    for old_m, new_m in zip(DA_MOUNT_MODELS, [rename.get(x.lower(), x) for x in DA_MOUNT_MODELS]):
        blk_ = re.sub(r'(?m)^(model\\s+)' + re.escape(old_m) + r'(\\s*)$', lambda q: q.group(1) + new_m + q.group(2).rstrip(), blk_)
    add_m += CRLF + blk_.replace('\\r\\n', '\\n').replace('\\n', CRLF) + CRLF
open(FILES['mount'], 'wb').write((smt.rstrip('\\r\\n') + CRLF + add_m).encode('cp1252'))
# EDU
def emit(u, tn, out):""")
# cards
rep("for d in ('moors', 'norway', 'hungary', 'mercs', 'merc', 'slave'):", "for d in ('aragon', 'mercs', 'merc', 'slave'):")
open(NEW, 'wb').write(t.encode('utf-8'))
print('written', NEW)
