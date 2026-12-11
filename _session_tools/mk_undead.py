s = open('gen_hell.py', encoding='utf-8').read()
def rep(a, b):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b)
i = s.index('"""'); j = s.index('"""', 3) + 3
s = '"""Undead roster (slot `cumans`): 30 units + 4 engines from BOTET Vampire Counts / Tomb Kings / Vampire Coast, no monsters, no flyers (see PROPOSAL_undead_2026-10-21.md). Template: gen_hell.py.\nusage: python gen_undead_units.py [--apply] [--restore]   (backup: snap_undeadu)"""' + s[j:]
rep("snap_hell", "snap_undeadu")
rep("SLOT = 'daemon'; OWNER = [SLOT]; MODEL_FACS = ['merc', 'slave', SLOT]; SRC = 'denmark'", "SLOT = 'cumans'; OWNER = [SLOT]; MODEL_FACS = ['merc', 'slave', SLOT]; SRC_LIST = ['hungary', 'timurids', 'sicily', 'portugal']")
rep("PFX = 'hl_'", "PFX = 'ud_'")
a = s.index('UNITS = ['); b = s.index('PJMAP =')
names = [('vampire skeleton warriors', 'Undead Skeleton Warriors'), ('vampire skeleton spears', 'Undead Skeleton Spearmen'), ('tomb skeleton warriors', 'Tomb Skeleton Warriors'), ('tomb skeleton spears', 'Tomb Skeleton Spearmen'), ('tomb skeleton archers', 'Tomb Skeleton Archers'),
         ('zombies', 'Undead Zombies'), ('crypt ghouls', 'Undead Crypt Ghouls'), ('grave guard greatswords', 'Undead Grave Guard Greatswords'), ('grave guard halberdiers', 'Undead Grave Guard Halberdiers'), ('tomb guard', 'Tomb Guard'),
         ('tomb guard halberdiers', 'Tomb Guard Halberdiers'), ('cairn wraiths', 'Undead Cairn Wraiths'), ('mummies', 'Tomb Mummies'), ('ushabti', 'Tomb Ushabti'), ('scorpion legion', 'Tomb Scorpion Legion'), ('ushabti great bows', 'Tomb Ushabti Great Bows'),
         ('necrarchs', 'Undead Necrarchs'), ('liche priests', 'Tomb Liche Priests'), ('banshees', 'Undead Banshees'), ('zombie gunnery mob', 'Wreck Zombie Gunners'), ('zombie pistoleer mob', 'Wreck Zombie Pistoleers'), ('zombie firewater mob', 'Wreck Zombie Firewater Mob'),
         ('deck gunners', 'Wreck Deck Gunners'), ('men o bones', 'Wreck Men o Bones'), ('skeleton horsemen', 'Tomb Skeleton Horsemen'), ('skeleton horse archers', 'Tomb Skeleton Horse Archers'), ('black knights', 'Undead Black Knights'),
         ('black knights barding', 'Undead Barded Black Knights'), ('blood knights', 'Undead Blood Knights'), ('wight king bg', 'Undead Wight Guard'), ('royal tomb guard', 'Tomb Royal Guard'),
         ('screaming skull catapult', 'Tomb Skull Catapult'), ('casket of souls', 'Tomb Casket of Souls'), ('carronade', 'Wreck Carronade'), ('queen bess', 'Wreck Queen Bess')]
s = s[:a] + 'UNITS = ' + repr(names) + '\n' + s[b:]
rep("PJMAP = {", "PJMAP = {'gaze_of_nagash': 'greek_fire', 'sekhubis_incantation': 'greek_fire', 'ghostly_howl': 'greek_fire', 'firewater_bomb': 'greek_fire', 'ushabti_bolt': 'ballista', 'javelin_tk': 'quality_javelin', 'bullet_musket_low_waterlogged': 'musket_bullet', 'bullet_pistol_low_waterlogged': 'quality_pistol_bullet', 'bullet_sniper_low_waterlogged': 'musket_bullet', 'arrow_vanilla_cav': 'quality_cav_arrow', 'arrow_vanilla': 'quality_arrow', ")
rep("ENGMAP = {", "ENGMAP = {'tomb_catapult': 'gondor_catapult', 'casket': 'gondor_catapult', 'vampire_carronade': 'basilisk', 'queenbess': 'great_bombard', ")
rep("entries.get(SRC) if f == SLOT and entries.get(SRC) else", "next((entries[x] for x in SRC_LIST if entries.get(x)), None) if f == SLOT and any(entries.get(x) for x in SRC_LIST) else")
rep("'hell ' + u['mount']", "'undead ' + u['mount']")
open('gen_undead_units.py', 'w', encoding='utf-8').write(s); print('ok')
