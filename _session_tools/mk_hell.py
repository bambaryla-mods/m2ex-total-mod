s = open('gen_svarta.py', encoding='utf-8').read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) >= 1, a[:60]
    s = s.replace(a, b) if cnt == 0 else s.replace(a, b, cnt)
# --- header / config
i = s.index('"""'); j = s.index('"""', 3) + 3
s = '''"""Hell Host roster (slot `daemon`): mortals (marauders, chaos warriors, chosen, knights, horsemen, hounds) + lesser daemons from BOTET's Chaos Undivided; no monsters (no spawn / lord of change / bloodthirster / giants / juggernauts).
Ported 1:1 (single-model units with their armour_ug models, officers, cards, mounts), stats tuned to Commonwealth quality with slightly larger regiments.
usage: python gen_hell.py [--apply] [--restore]   (backup: snap_hell; added files in snap_hell\\added.txt)"""''' + s[j:]
rep("snap_svarta", "snap_hell")
rep(r"'mdb': SS + r'\unit_models\battle_models.modeldb'}", r"'mdb': SS + r'\unit_models\battle_models.modeldb', 'mount': SS + r'\descr_mount.txt'}")
rep("SLOT = 'svarta'; OWNER = [SLOT]; MODEL_FACS = ['merc', 'slave', SLOT]", "SLOT = 'daemon'; OWNER = [SLOT]; MODEL_FACS = ['merc', 'slave', SLOT]; SRC = 'denmark'\nPFX = 'hl_'")
rep("K_ATK, K_ARM, K_MEN_, K_COST, K_MEN = 2.2,2.5,1.3,1.2,0.85", "K_ATK, K_ARM, K_MEN_, K_COST, K_MEN = 1.0, 1.5, 1.2, 0.9, 1.15") if "2.2,2.5" in s else rep("K_ATK, K_ARM, K_MEN_, K_COST, K_MEN = 2.2, 2.5, 1.3, 1.2, 0.85", "K_ATK, K_ARM, K_MEN_, K_COST, K_MEN = 1.0, 1.5, 1.2, 0.9, 1.15")
a = s.index('UNITS = ['); b = s.index('PJMAP =')
s = s[:a] + '''UNITS = [  # botet name, new type
    ('marauders', 'Hell Marauders'), ('marauders axe', 'Hell Axe Marauders'), ('chaos warriors', 'Hellforged Warriors'), ('chaos warriors halberds', 'Hellforged Halberdiers'), ('chosen', 'Hellforged Chosen'),
    ('chosen khorne', 'Hell Khornate Champions'), ('chosen tzeentch', 'Hell Tzeentchi Champions'), ('chosen slaanesh', 'Hell Slaaneshi Champions'), ('chosen nurgle', 'Hell Nurgle Champions'),
    ('chosen bg', 'Hell Guard'), ('chosen khorne bg', 'Hell Blood Guard'),
    ('bloodletters', 'Hell Bloodletters'), ('daemonettes', 'Hell Daemonettes'), ('pink horrors', 'Hell Horrors'), ('plaguebearers', 'Hell Plaguebearers'), ('nurglings', 'Hell Nurglings'), ('chaos furies', 'Hell Furies'),
    ('chaos knights', 'Hellforged Knights'), ('champion knights khorne', 'Hell Khornate Knights'), ('champion knights tzeentch', 'Hell Tzeentchi Knights'), ('champion knights slaanesh', 'Hell Slaaneshi Knights'),
    ('champion knights nurgle', 'Hell Nurgle Knights'), ('marauder horsemen', 'Hell Marauder Horsemen'), ('chaos warhounds', 'Hell Warhounds'), ('flesh hounds khorne', 'Hell Flesh Hounds')]
''' + s[b:]
# PJMAP: chaos projectiles
rep("PJMAP = {", "PJMAP = {'horror_fire': 'greek_fire', 'throwing_axe_ch': 'quality_thrown_axe', 'javelin_chaos': 'quality_javelin', ")
# god-colour group source
rep("entries.get('poland') if f == SLOT and entries.get('poland') else", "entries.get(SRC) if f == SLOT and entries.get(SRC) else")
# mounts: gather
rep("    UNITS[UNITS.index((bn, tn))] = u", r'''    mn = tok(get(bi, 'mount') or ''); u['mount'] = mn
    if mn:
        mb = re.search(r'(?ms)^type\s+' + re.escape(mn) + r'\s*(;[^\r\n]*)?\r?\n.*?(?=^type\s|\Z)', bmt); assert mb, mn
        mdl = re.search(r'(?m)^model\s+(\S+)', mb.group(0)).group(1); want(mdl); u['mdl'] = mdl; u['mblock'] = mb.group(0)
    UNITS[UNITS.index((bn, tn))] = u''')
rep("need_models = []", r"need_models = []\nbmt = open(BO + r'\descr_mount.txt', 'rb').read().decode('cp1252'); smt = open(FILES['mount'], 'rb').read().decode('cp1252')")
rep("nm = m if not ss.has(m) else 'sv_' + m", "nm = m if not ss.has(m) else PFX + m")
rep("NAME = {m.lower(): ('sv_' + m if ss.has(m) else m) for m in need_models}", "NAME = {m.lower(): (PFX + m if ss.has(m) else m) for m in need_models}")
# soldier line and mount lines
rep("    for o in getall(bi, 'officer'): out.append(('officer', NAME[o.lower()]))", r'''    for o in getall(bi, 'officer'): out.append(('officer', NAME[o.lower()]))
    if u['mount']: out.append(('mount', 'hell ' + u['mount'])); out.append(('mount_effect', get(bi, 'mount_effect') or 'elephant +4, horse -4, camel -4' if cat == 'cavalry' else None))''')
rep("    out.append(('ownership', ', '.join(OWNER))); out.append(('recruit_priority_offset', '0'))", "    out.append(('ownership', ', '.join(OWNER))); out.append(('recruit_priority_offset', get(bi, 'recruit_priority_offset') or '0'))")
# the first-blocks: use hell-name sanity (unit not in S)
# apply: write mounts
rep("added = []\nfor s_, d_ in copy_jobs:", r'''new_mounts = {}
for u, o in new_edu:
    if u['mount'] and u['mount'] not in new_mounts:
        mbk = u['mblock']; mbk = re.sub(r'(?m)^type\s+' + re.escape(u['mount']) + r'[^\r\n]*', 'type\t\t\t\thell ' + u['mount'], mbk, 1)
        new_mounts[u['mount']] = re.sub(r'(?m)^model\s+\S+', 'model\t\t\t\t' + NAME[u['mdl'].lower()], mbk, 1).rstrip() + CRLF + CRLF
open(FILES['mount'], 'wb').write((smt.rstrip('\r\n') + CRLF + CRLF + ''.join(new_mounts.values())).encode('cp1252'))
added = []
for s_, d_ in copy_jobs:''')
open('gen_hell.py', 'w', encoding='utf-8').write(s)
print('ok')
