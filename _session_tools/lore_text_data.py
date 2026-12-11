"""Text for lore_text_pass.py (2026-11-16): every string here follows lore.md.

FULL[file][key]   = new value (replaces the whole entry, continuation lines included)
PROSE[file][key]  = new prose for a unit _descr: the stat header before the first literal \\n\\n is kept
ADD[file]         = [(key, value)] new keys appended at the end of the file
SUBS[file]        = [(regex, replacement, key-regex or None)] applied to values only (never keys)
Values are single lines; a paragraph break is the two-character sequence \\n\\n, as in the vanilla files.
"""

NN = '\\n\\n'


def P(*paras):
    return NN.join(paras)


# ---------------------------------------------------------------------------------------------------------------------
# 1. Thorns (export_units.txt, expanded.txt, names.txt)
# ---------------------------------------------------------------------------------------------------------------------
TSAR_GUARD = ("The Vintner houses argue in Court over whether the strength of the Tsardom belongs on the passes or in "
              "new conquests. The Tsar does not wait for them to agree. From the best men of the levies he raised a guard "
              "of his own, heavily armoured, hard drilled and sworn to the throne rather than to any house: spearmen, "
              "axemen and crossbowmen who answer to him alone.")
EXILES = ("Elves who would not go home after the Elven War, drifted east across a continent of Men and found that the "
          "Tsardom pays well and asks few questions")

UNITS_FULL = {
    'Vineyard_Levies': 'Thornland Levies',
    'Vineyard_Levies_descr_short': 'Militia spearmen raised from the estates of the Vintner houses.',
    'Vineyard_Bowmen': 'Thornland Bowmen',
    'Vineyard_Bowmen_descr_short': 'Militia archers raised from the estates of the Vintner houses.',
    'Dorwinion_Infantry': 'Thornland Infantry',
    'Dorwinion_Infantry_descr_short': 'A sworn company of Men and Elven exiles with spears, shields and mail. ' + NN + 'REQUIRES THORNS HOMELANDS',
    'Dorwinion_Armsmen': 'Thornland Swordmasters',
    'Dorwinion_Armsmen_descr_short': 'Well trained medium shock troops, wielding deadly claymores. ' + NN + 'REQUIRES THORNS HOMELANDS',
    'Regent_Spearguard_descr_short': "Heavy spearmen of the Tsar's own guard.",
    'Regent_Axeguard_descr_short': "Heavy axemen of the Tsar's own guard.",
    'Regent_Bowguard_descr_short': "Heavy crossbowmen of the Tsar's own guard.",
    'Avari_Shadows_descr_short': 'Elven rangers from the exile bands of the east.',
    'Moriquendi_Sentinels_descr_short': 'Elite Elven archers from the exile bands of the east.',
    'Moriquendi_Protectors_descr_short': 'Disciplined and well armoured Elven pikemen from the exile bands of the east.',
    'High_Paladins_descr_short': 'Well armoured Vintner Court knights serving as bodyguards.',
    'Avari_Naharim_descr_short': 'Mounted archers from the exile bands of the east.',
    'Athala_Rangers_descr': (
        "The Athala are the rangers of the Northmen. When the Northmen fled west over the Urals, it was their scouts who "
        "found the paths through the mountains, and their descendants still walk the forests and marshes between Dale and "
        "the Volga, carrying messages between the Northmen realms and watching for Orcs and beasts. Dale and the Tsardom "
        "of Thorns both recruit from them. They are superb archers who can also hold their own with the sword, and nobody "
        "knows the country better. REQUIRES NORTHMEN LANDS"),
    'Athala_Rangers_descr_short': 'Highly skilled archers, deadly with sword and arrows. REQUIRES NORTHMEN LANDS',
}

UNITS_PROSE = {
    'Vineyard_Levies_descr': (
        "Every Vintner house owes the Tsar a levy of spearmen from its estates along the Volga and the Kama. They are "
        "farmers and boatmen for most of the year and soldiers when the beacons on the passes are lit. Their lamellar coats "
        "and stout shields are good enough to see off raiders and Rhudaur scouts, and in a long line they hold well enough. "
        "Against heavy infantry or a cavalry charge they need the Thorn regiments beside them."),
    'Vineyard_Bowmen_descr': (
        "On the Thornland estates every village keeps a company of bowmen, and in war the companies gather under the banner "
        "of their Vintner house. They are not marksmen, but they are many, they are decently armoured in lamellar coats and "
        "helms, and they have stood on enough walls along the Volga to know what an Ondonti raid looks like. They fight "
        "hardest close to home."),
    'Thorn_Guard_descr': (
        "The Thorn regiments are the standing army of the Tsardom, raised for the task it was founded for: holding the Ufa "
        "Gate and the Embi Gate. The Guard man the forts, towers and bridges on the roads to the passes and escort every "
        "column that goes up to them. Years of that work make them steady and well armoured, and quick to close ranks "
        "behind their glaives when the Ondonti come down from the mountains."),
    'Thorn_Bladesmen_descr': (
        "The Bladesmen are the attacking arm of the Thorn regiments. The Guard, the Riders and the Crossbowmen were raised to "
        "hold the passes; the Bladesmen were raised to go through them. The Vintner Court has never been content to wait "
        "behind its walls, and it is the Bladesmen who carry its ambitions east of the Urals and anywhere else the Tsar "
        "points. They wear the regiment's mail and fight with keen blades and heavy shields."),
    'Thorn_Crossbowmen_descr': (
        "The crossbow came to the Tsardom as a weapon against Orc hide and Orc iron, and it has stayed for the same reason. "
        "A permanent company of Crossbowmen garrisons each of the two Gates, and the forges of Kazan turn out bolts by the "
        "cartload. They are slow to reload and know it, so they fight from behind walls, stakes and the spears of the Guard. "
        "Few Ondonti charges have reached them."),
    'Dorwinion_Infantry_descr': (
        "The Vintner houses keep sworn companies of their own to guard their estates, river convoys and caravans. Many of "
        "them take in Elven exiles: " + EXILES + ". Elf and Man march side by side in these companies, in good mail with "
        "spear and shield, and the Elves set a pace the Men have learned to keep. " + NN + "REQUIRES THORNS HOMELANDS"),
    'Dorwinion_Armsmen_descr': (
        "The border between the Tsardom and the steppe is too long for the heavy Thorn regiments to patrol, and every summer "
        "raiding parties slip through it to burn the estates. The Vintner houses answered with the Swordmasters: lightly "
        "armoured men who can run raiders down over long distances and still fight when they catch them. Their teachers "
        "were Elven exiles, masters of the blade who passed their craft to the Men they serve beside. They fight with "
        "two-handed swords and are deadly against anything lightly armoured. " + NN + "REQUIRES THORNS HOMELANDS"),
    'Regent_Spearguard_descr': TSAR_GUARD + " The Spearguard are its shield: a spear wall that has held against Ondonti charges at both Gates.",
    'Regent_Axeguard_descr': TSAR_GUARD + (" The Axeguard swing heavy two-handed axes that cut through Orc mail, and they keep "
                                           "pressing forward until the line in front of them breaks."),
    'Regent_Bowguard_descr': TSAR_GUARD + " The Bowguard carry heavy crossbows and good armour, and they can stand in the line as well as shoot over it.",
    'Court_Knights_descr': (
        "The Vintner Court Knights are the household men of the great houses, sworn to the Court and fighting on foot in "
        "heavy gilded armour with sword and shield. They are drawn from the sons of the Thornland estates and raised in "
        "loyalty to the Tsar, and decades of war on the passes have taught them every trick an Orc warband knows. They are "
        "few and costly, and their presence alone often decides a battle."),
    'High_Paladins_descr': (
        "The High Paladins are the Tsar's own companions: Men of the great houses and a few Elven exiles of proven loyalty, "
        "hand-picked by the throne and counted the first sons of the Tsardom. They have fought the Ondonti at both Gates "
        "for decades, and some of the Elves for far longer than that. In gilded armour and with heavy two-handed swords "
        "they stand beside the Tsar's generals to the end."),
    'Court_Paladins_descr': (
        "The Paladins are the mounted counterpart of the Vintner Court Knights: sons of the great houses in gilded armour on "
        "heavy horses, with sword and shield. Raised in loyalty to the Tsar and hardened by decades on the passes, they are "
        "the core of the cavalry of the Tsardom and can turn a battle with a single charge."),
    'Thorn_Riders_descr': (
        "The Thorn Riders are the mounted wing of the Guard. The roads to the Ufa Gate and the Embi Gate are long, and "
        "someone has to carry orders, chase raiders and reach a burning fort before it falls. The Riders do that on swift "
        "horses, in the same mail as the Guard, with spear and glaive."),
    'Thorn_Patrolers_descr': (
        "When the Crossbowmen proved what a bolt could do to Orc armour, the Court put some of them on horses. The "
        "Patrolers carry lighter crossbows: they ride up, shoot, ride off to reload and come back, which takes most of the "
        "sting out of the weapon's slow reload. On the open steppe below the passes they are a misery for any enemy column."),
    'Privateer_Cavalry_descr': (
        "Not every armed man in the Thornland serves the Tsar. Merchants and lesser lords hire riders of their own to guard "
        "their estates and caravans, and the Court tolerates them because the Thorn regiments are always short of men. "
        "They fight for money rather than for the Gates and are nothing like a Thorn regiment, but they are well armed with "
        "long axes and good medium armour. They prefer to fight from the saddle, since a horse lets them leave when the "
        "odds turn, and their loyalty belongs to the highest bidder."),
    'Avari_Warriors_descr': (
        "The Avari are Elves who did not go home. When the Elven War ended in an uneasy truce, some of them could stomach "
        "neither the peace nor the councils that made it, and they drifted east across a continent of Men. In the lands of "
        "the Northmen they found work: guarding roads, hunting raiders and selling their swords to anyone who pays in good "
        "coin and leaves them alone. The Warriors fight with long swords and light shields, strike fast and are gone again "
        "before an enemy can answer."),
    'Avari_Spearmen_descr': (
        "Younger exiles who followed the Avari east take up the spear and the javelin. They lack the polish of the Warriors, "
        "but they are still Elves: quick and disciplined, far better than most spearmen of Men, and their javelins usually "
        "thin out a charge before it lands."),
    'Avari_Shadows_descr': (
        "The Shadows are the scouts and archers of the Avari exiles. Years of living on sufferance in strange lands have "
        "taught them to move unseen, and they can disappear into almost any country. Their bows are Elven work and their "
        "aim is exceptional; an unwary column can lose its officers before it knows where the arrows came from."),
    'Moriquendi_Sentinels_descr': (
        "Moriquendi is the name the exiles give their oldest warriors, veterans of the Elven War and, before it, of the war "
        "against the Yrch in Numerica. They have seen war and peace come and go like seasons and fear neither. In heavy "
        "armour and with stout bows they are often the last line of a battle and the turn of it. Men and beasts alike have "
        "learned to fear them. They do not falter."),
    'Moriquendi_Protectors_descr': (
        "The Protectors are the heavy pikemen of the Moriquendi veterans. On the steppes the danger is fast horsemen, and the "
        "exiles adapted to it: long pikes with curved blades in the style of the Elven realms of the west, heavy armour worn "
        "for a lifetime, and a wall that does not move. Men and beasts alike have learned to fear them. They do not falter."),
    'Avari_Naharim_descr': (
        "Some of the Avari exiles never settled anywhere. They wander the steppes and the coasts on horseback, see the far "
        "places of this strange world and come back with better bows and harder habits. In war they fight as mounted "
        "archers, swift and accurate, and hire themselves out to whoever is fighting on the open plains."),
}

THORNS_EXPANDED = {
    'EMT_THORNS_NAMED_CHARACTER': 'Vintner Family Member',
    'EMT_THORNS_PRINCESS': 'Vintner Princess',
    'THORNS_STRENGTH': ' Well-Rounded Faction\\n Elven Exile Mercenaries\\n Very Versatile Roster\\n Strong Economy',
    'THORNS_UNIT': 'Vintner Court Paladins',
    'THORNS_WEAKNESS': ' Vintner Court Paladins\\n Vintner Court Knights\\n Thorn Crossbowmen\\n Thorn Guard',
}

# ---------------------------------------------------------------------------------------------------------------------
# 2. Leader death events (historic_events.txt): (KING title, KING body, REGENT title, REGENT body) per slot
# ---------------------------------------------------------------------------------------------------------------------
EOD = 'End of a Dynasty?'
POWER = 'A Struggle for Power'
LEADER = {
    'GONDOR': ('The Ruler of Gondor Is Dead!',
               "The ruler of Gondor is dead, and the heir has taken the throne. Gondor still means to rebuild what the Empire lost, and the other Eneidain houses wonder whether the new ruler will do it with patience, as the old one did, or with the sword.",
               EOD, "The ruler of Gondor is dead with no heir fit to rule, and a regent now governs. The other Eneidain houses are already counting the old Empire's cities and asking who will claim them."),
    'ARNOR': ('The Ruler of Arnor Is Dead!',
              "The ruler of Arnor is dead, and the heir has taken the throne. Arnor has always seen the fall of the Empire as its chance, and nobody in Gondor or Dol Amroth expects the new ruler to see it any differently.",
              EOD, "The ruler of Arnor is dead and a regent now holds the throne. Arnor's ambitions will have to wait for a ruler of the blood, and its neighbours, from the Galadhrim to Gondor, breathe a little easier."),
    'AMROTH': ('The Ruler of Dol Amroth Is Dead!',
               "The ruler of Dol Amroth is dead, and the heir has taken the throne. Dol Amroth has gone its own way for centuries, and the new ruler is crowned by its own customs, whatever Gondor and Arnor think of them.",
               EOD, "The ruler of Dol Amroth is dead and a regent now governs. Cut off for so long from the rest of the old Empire, Dol Amroth has always looked after itself, and it has survived regents before."),
    'ERIADOR': ('The Ruler of Eriador Is Dead!',
                "The ruler of Eriador is dead, and the heir has been raised up in his place. The Northmen of the Caucasus want nothing more than to be left in peace, and they pray the new ruler wants the same.",
                EOD, "The ruler of Eriador is dead and a regent now governs. The Northmen of Eriador have survived worse than a regency. They survived the Ondonti."),
    'ROHAN': ('The Ruler of Rohan Is Dead!',
              "The ruler of Rohan is dead, and the heir has taken his seat. The riders of Ruthenia gather to mourn him in the old way, and to see whether the new ruler will keep the peace they crossed the Urals to find.",
              EOD, "The ruler of Rohan is dead and a regent rules in his stead. The riders will follow the regent for now, but they are already arguing over who should follow next."),
    'DALE': ('The Ruler of Dale Is Dead!',
             "The ruler of Dale is dead, and the heir has taken his place. Dale asks little of the world beyond its lakes and forests, and the new ruler is expected to ask no more.",
             EOD, "The ruler of Dale is dead and a regent now governs. Dale has always been quiet, and its neighbours hope it stays that way."),
    'THORNS': ('The Vintner Court Mourns',
               "The ruler of the Tsardom of Thorns is dead, and the Vintner Court has raised up the heir. On the Ufa and Embi Gates the watch goes on as it always has. In the Court, the Vintner houses are already asking how far the new ruler means to go, and in which direction.",
               EOD, "The ruler of the Tsardom of Thorns is dead and a regent now speaks for the throne. The Vintner houses have never agreed on much, and a regency gives them room to disagree louder."),
    'ONDONTI': ('The Master of the Ondonti Is Dead!',
                "The master of the Ondonti is dead, and another has taken his place by right of strength. The slave camps beyond the Urals keep working and the herds keep moving, while the Northmen on the passes watch the camps for a change in the wind.",
                POWER, "The master of the Ondonti is dead and no single chief has taken his place yet. Until one does, the war-bands answer to whoever shouts loudest, and the slaves are watched more closely than ever."),
    'GOBLINS': ('The Master of the Goblins Is Dead!',
                "The master of the Goblins is dead, most likely murdered, and a new one has climbed over the body. The hordes of southern India hardly notice. By the next morning they are expanding again.",
                POWER, "The master of the Goblins is dead and the would-be heirs are killing each other for the place. The peoples of India have a short breathing space, for as long as it lasts."),
    'URUKS': ('The Master of the Uruks Is Dead!',
              "The master of the Uruks is dead, and a new warlord has taken the clans by force. The Uruks of the north-eastern woods want war above all, and the new master will have to give them one. Many of them are looking at the land bridge to Ireland.",
              POWER, "The master of the Uruks is dead and the clans are fighting over who comes next. For a little while the Uruks will kill each other instead of their neighbours."),
    'YRCH': ('The Master of the Yrch Is Dead!',
             "The master of the Yrch is dead, and another has taken the mound-halls of the great river. The Yrch have not forgotten the taste of Elven flesh, and the new master will not let them.",
             POWER, "The master of the Yrch is dead and the war-chiefs are contesting the succession. There are so many Yrch that the quarrel may take a long time, and nobody across the ocean minds."),
    'TANARUKK': ('The Master of the Tanarukk Is Dead!',
                 "The master of the Tanarukk is dead, almost certainly in a fight, and the biggest of his rivals now rules. The Tanarukk want battle and nothing else, and every shore of the Baltic wonders whether the new master will finally give them one.",
                 POWER, "The master of the Tanarukk is dead and the island pens have turned on each other. The Tanarukk are fighting among themselves, which for once is good news for everyone else."),
    'ELDAR': ('The Ruler of the Eldar Is Dead!',
              "The ruler of the Eldar is dead, and a new one has been chosen to lead the core of the Elven people. In France the Elves still mourn their lost honour and the chaos that came over their kind, and they look to the new ruler to end it.",
              EOD, "The ruler of the Eldar is dead and the noble houses have named a regent while they deliberate. Elven deliberations can outlast the life of a Man."),
    'GALADHRIM': ('The Ruler of the Galadhrim Is Dead!',
               "The ruler of the Galadhrim is dead, and the heir has taken up the rule of the Elves of Portugal. The pact with Arnor still stands, though there are those in both realms who wonder for how long.",
               EOD, "The ruler of the Galadhrim is dead and a regent now governs. Arnor has sent polite condolences and is quietly counting its garrisons near the border."),
    'SILVAN': ('The Ruler of the Sindar Is Dead!',
               "The ruler of the Sindar is dead, and the heir has taken the throne of the British Isles. The Sindar never forgave the Eldar for lacking the will to finish the war, and the new ruler is unlikely to be any softer.",
               EOD, "The ruler of the Sindar is dead and a regent now governs the Isles. Beyond the land bridge to Ireland, the Orcs of Numerica are watching for any sign of weakness."),
    'NORGEBOR': ('The Ruler of Norgebor Is Dead!',
                 "The ruler of Norgebor is dead and has been laid to rest in the deep halls, and the heir has taken the throne. The oldest Dwarves of Europe remember every friendship and every grudge, and the new ruler has inherited both.",
                 EOD, "The ruler of Norgebor is dead, and the elders have named a regent to keep the holds until a worthy heir is found. The forges do not stop for mourning."),
    'LACONUM': ('The Ruler of Lacon-Um Is Dead!',
                "The ruler of Lacon-Um is dead and has been laid to rest beneath the mountains of Greece. The heir has taken the throne, and Norgebor has sent a delegation to honour its oldest friends.",
                EOD, "The ruler of Lacon-Um is dead and a regent now keeps the holds. The Dwarves of Greece are a patient people, and they have waited out worse."),
    'ALPENLUIN': ('The Ruler of Altishar-Luin Is Dead!',
                  "The ruler of Altishar-Luin is dead and has been laid to rest beneath the mountains of the Tarim Basin. The heir has taken the throne, and the caravans of Rhûn have come to pay their respects to old friends.",
                  EOD, "The ruler of Altishar-Luin is dead and a regent now keeps the holds. Rhûn has sent assurances of friendship. The Goblins to the south have sent scouts."),
    'COMMONWEALTH': ('The Ruler of the Commonwealth Is Dead!',
                     "The ruler of the Commonwealth is dead, and the Sejm has confirmed the heir. Romanus, Polonus and Britonus mourn together, and the Burgensis count what the funeral cost. The Commonwealth escaped one dying world, and it does not mean to die in this one.",
                     EOD, "The ruler of the Commonwealth is dead and the Sejm has appointed a regent until the succession is settled. The nobles of all three nations have opinions about who it should be, and they are sharing them."),
    'IMPERIUM': ('The Imperium Mourns',
                 "The leader of the Imperium's expedition is dead, and his successor has taken command in the Emperor's name. The officers still send their reports home across the sea, and still wonder why no answer comes.",
                 EOD, "The leader of the Imperium's expedition is dead and a regent holds command until the Emperor's will is known. The Emperor's will has not been known for some time."),
    'ADUNAIM': ('The Ruler of the Adunaim Is Dead!',
                "The ruler of the Adunaim is dead, and the heir has taken the throne. Among the Adunaim the tall Men rule and everyone else obeys, and the new ruler means to keep it that way across all of Afrimerica.",
                EOD, "The ruler of the Adunaim is dead and a regent now rules. The subject peoples of Afrimerica are watching for weakness, and the regent knows it."),
    'HARAD': ('The Ruler of Harad Is Dead!',
              "The ruler of Harad is dead, and the heir has taken his place among the fiefdoms of the south. Harad wants to trade and to be left alone, and the merchants of Aden hope the new ruler wants the same.",
              EOD, "The ruler of Harad is dead and a regent now speaks for the fiefdoms. The lords of Yemen, Hadramaut and Dhofar have each sent a polite letter and a larger guard."),
    'RHUN': ('The Ruler of Rhûn Is Dead!',
             "The ruler of Rhûn is dead, and the heir has taken the throne by customs no outsider understands. Rhûn's neighbours have learned one thing about it: it always wants more land, and a new ruler rarely changes that.",
             EOD, "The ruler of Rhûn is dead and a regent governs. The Ondonti across the steppe have noticed, and so have the Dwarves of Altishar-Luin, who have sent their friends their sympathy."),
    'DOMINION': ('The Iron Crown Passes',
                 "The lord of Angmar is dead, and the Iron Crown has passed to the heir. Angmar hates more or less everyone who is not Angmarim, and its new lord was raised in the same creed.",
                 'A Regent Under the Iron Crown', "The lord of Angmar is dead and a regent now holds the Iron Crown. Angmar's neighbours in the north of Numerica would like to believe this makes it weaker. Nothing so far suggests that it does."),
    'UNDEAD': ('The Dead Have a New Master',
               "Whatever led the risen dead has been destroyed, and something else now leads them. Nobody living knows what that means, and the border guards would rather not find out.",
               'The Dead Falter?', "Whatever led the risen dead has been destroyed, and for now nothing has taken its place. The dead still walk. They simply walk with less purpose."),
    'FOREST': ('A New Lord of the Herds',
               "The greatest of the beastfolk has fallen, and another minotaur now leads the herds. The goatmen do not mourn. They move as one toward the next settlement, as if they already knew where the new lord wanted them.",
               'The Herds Scatter?', "The greatest of the beastfolk has fallen and no new lord has risen yet. For now the herds wander without purpose. Nobody expects that to last."),
}
LEADER_NEW = {   # slots that had no KING/REGENT keys at all: added
    'EUROPA': ('The Leader of Europa Is Dead!',
               "The leader of Europa is dead, and the council by the North Sea has chosen a successor. The revolt against Eneidain rule goes on: Europa still means to win back a world it does not understand is gone.",
               EOD, "The leader of Europa is dead and the council has not agreed on a successor. Until it does, the revolution is run by committee, which is to say slowly."),
    'SVART': ('The Ruler of the Svartálfar Is Dead!',
              "The ruler of the Svartálfar is dead, and the heir has taken the throne in the western mountains. The Svartálfar forgive nothing, and the new ruler has inherited every one of their grudges.",
              EOD, "The ruler of the Svartálfar is dead and a regent now holds the deep gates. Nobody outside the mountains knows what that means, and nobody is going to ask."),
    'HELL': ('A New Lord of the Host',
             "The Greater Demon that led the Hell Host has been destroyed. Another has stepped out of the ranks to take its place, as if it had always been waiting.",
             'The Host Wavers?', "The Greater Demon that led the Hell Host has been destroyed and nothing has taken its place yet. The Host does not retreat."),
}

# ---------------------------------------------------------------------------------------------------------------------
# 3. Surge events (historic_events.txt, keys fired from descr_events.txt; keys never change)
# ---------------------------------------------------------------------------------------------------------------------
ESC = {
    'ESC_ANGMAR_BODY': "The Ondonti khans have stopped quarrelling over pasture. From the Irtysh to the Tobol their war-bands ride under one banner, and the camps beyond the Urals are emptying westward. The Thorns watchmen on the Ufa and Embi Gates count more fires every night. The Ondonti do not kill for sport, but they kill, and they take slaves, and they are coming for more.",
    'ESC_MORDOR_BODY': "The Uruk clans of the north-eastern woods of Numerica have stopped raiding one another. From Onondaga and Werowocomoco their war-hosts march in black iron toward the land bridge to Ireland and the Sindar beyond it, and next to them the Ondonti look like a rabble.",
    'ESC_SVARTA_BODY': "The Svartálfar of the western mountains have opened their deepest gates. Their hosts march out of Wind River and Yuta in good order. They are not the Dwarves the old world knows: they forgive nothing, not the Yrch, and least of all the Angmarim.",
    'ESC_ISENGARD_BODY': "The Yrch of the great river have counted their iron and found it enough. Their war-bands march out of Cahokia and Moundville toward the old world. They have never met Men and do not much care; it is the Elves they want.",
    'ESC_GOBLINS_BODY': "The goblin lords of the far south of India have filled their granaries and their warg-pens. Fresh hosts are marching out of Thanjavur and Hampi, and every road north is filling with them. They are not as strong as the Yrch or the Uruks, but there are so many of them that the roads are never empty.",
    'ESC_TANARUKK_BODY': "The Tanarukk of the Baltic isles have bred faster than their islands can feed. Kalmar, Visby and Curland empty their pens onto the mainland: huge, strong, numerous and hungry for battle for its own sake. The quiet on the Baltic shore is over.",
    'ESC_DOMINION_BODY': "Angmar has finished drilling its levies in the cold north of Numerica. Its black-armoured hosts march out of Athabasca under the Iron Crown, well armed, well drilled and raised to hate everyone who is not Angmarim.",
    'ESC_ADUNAIM_BODY': "The fleets of the Adunaim have left the rivers of the Amazon. Word of the Eneidain has finally reached them: tall Men of their own kind, in the old world, who build where they could rule. The Adunaim mean to teach them the difference. Their drilled legions are bound for the coast of North Africa, and Gondor, Arnor and Dol Amroth will feel the tide first.",
    'ESC_EUROPA_BODY': "Europa Individa has ended its long council by the North Sea. From Groningen, Munster and Hamburg its feudal and colourful armies march out under banners this world has never seen, to win back the world they believe the Eneidain took from them.",
    'ESC_IMPERIUM_BODY': "A second expeditionary force of the Imperium of Man has appeared in Judea, as suddenly as the first came to the Cuban peninsula, and its commanders are just as sure that home lies over the sea. They march out of Jerusalem, Acre and Gaza in perfect order, to cleanse the deserts of the dead and to make every people within reach kneel to the Emperor.",
    'ESC_HELLHOST_BODY': "The pit beneath Pernambuco has opened all the way. The Hell Host slept there for an age, and the bloodshed of this world has woken it. It marches out of Olinda and Natal with no promise but destruction. It is a long road to the old world, and it means to walk all of it.",
}

# ---------------------------------------------------------------------------------------------------------------------
# 4. Campaign select (campaign_descriptions.txt): slot -> (title, description)
# ---------------------------------------------------------------------------------------------------------------------
ENEIDAIN_GOAL = ("Add the heartland of {a} or {b} and it becomes a High Kingdom; hold all three and the Eneidain Empire is "
                 "reborn{tail}.")
ELF_GOAL = ("Join it with the lands of {a} or {b} and it becomes an Elven Confederation; unite all three and the Elves "
            "stand together again as the Elven Grand Confederation.")
DWARF_GOAL = "Unite the heartlands of three Dwarven peoples and they will form the All-Federation of the Dwarves."
ORC_GOAL = "The {p} are ranked by strength alone: five provinces make them Hordes, ten a Host and thirty the Legions of the {p}."
NORTH_GOAL = "A realm of thirty provinces would make it a Hegemony."

CAMPAIGN = {
    'GONDOR': ('Gondor', P(
        "When the Eneidain Empire broke apart, its heart stayed in Italy. Gondor holds Rome, Florence, Pisa, Bologna and "
        "Ancona, the land where the Eneidain first came ashore from their great ships, and it has spent the centuries "
        "since the Elven War trying to rebuild what was lost without starting another war to do it.",
        "That patience has limits. Arnor in Iberia sees the old Empire as a prize to be seized, Dol Amroth in the east "
        "answers to nobody, and the Elves of France are uneasy neighbours across the Alps. Europa, in the north, wants Rome "
        "itself. And the dead still rise from old battlefields, as they have since Imperial times.",
        "Hold all of Italy and Gondor will be named a Kingdom. " + ENEIDAIN_GOAL.format(a='Arnor', b='Dol Amroth', tail=''))),
    'ARNOR': ('Arnor', P(
        "Arnor is the Eneidain realm of Iberia, built on the ruins of the western provinces of the Empire. Its rulers saw the "
        "collapse of the Empire as their chance, and they have never hidden that they mean to be the ones who put it back "
        "together, on their own terms.",
        "Arnor starts from Toledo, Cordoba, Salamanca and Seville. The Galadhrim hold Portugal by an old pact with Arnor, and "
        "that pact is all that keeps either side from claiming the whole peninsula. Beyond the Pyrenees lie the Eldar; "
        "across the sea lie Gondor's Italy and, to the south, lands nobody in Europe knows much about.",
        "Hold all of Iberia and Arnor will be named a Kingdom. " + ENEIDAIN_GOAL.format(a='Gondor', b='Dol Amroth', tail=" under Arnor's banner"))),
    'AMROTH': ('Dol Amroth', P(
        "Dol Amroth is what remained of the Eneidain Empire in the east: its lands in Anatolia and Bulgaria, cut off from "
        "the heartlands for centuries when the Empire fell apart. Left to fend for itself, it grew its own traditions, its "
        "own government and its own famous knights, and it has stayed mostly untouched by the quarrels of Gondor and Arnor.",
        "From Constantinople, Adrianople, Nicaea and Canakkale, Dol Amroth watches the straits. The Dwarves of Lacon-Um are "
        "its neighbours in Greece, the Northmen of Eriador live beyond the Black Sea, and the risen dead are thick in the "
        "deserts to the south-east.",
        "Hold Anatolia and Thrace, from Constantinople to Trebizond and Cyprus, and Dol Amroth will be named a Kingdom. "
        + ENEIDAIN_GOAL.format(a='Gondor', b='Arnor', tail=' in the east'))),
    'ELDAR': ('The Eldar', P(
        "The Eldar are the core of the Elven people. A phase-shift brought the Elves to Numerica long ago, and when the Yrch "
        "drove them out they sailed east and landed on the Atlantic coast of Europe, straight into a war with the Eneidain "
        "that neither side understood. It lasted decades and ended in a slaughter, and when the dead rose from that last "
        "battlefield, Elves and Men fought them side by side.",
        "The Eldar stayed in France, in Paris, Caen, Rennes and Angers, mourning their lost honour and the chaos that has "
        "come over their kind. The Sindar in Britain think them weak, and the Galadhrim in Portugal have made their own pact "
        "with Arnor. Europa covets Paris, and across the ocean the Yrch have not forgotten the taste of Elven flesh.",
        "Hold all of France and the Eldar will form a Union. " + ELF_GOAL.format(a='the Galadhrim', b='the Sindar'))),
    'GALADHRIM': ('The Galadhrim', P(
        "After the Elven War ended in an uneasy truce, the Elves split. The Galadhrim came to terms with Arnor, the most "
        "ambitious of the Eneidain realms, and built their own realm on the Atlantic coast of Portugal: Lisbon, Oporto, "
        "Braga and Silves.",
        "The pact with Arnor has held so far, but both peoples have their eyes on the same peninsula. Inland lies Arnor, to "
        "the north-east the Eldar of France, and across the sea the Sindar, who despise the Eldar for their weakness and "
        "think no better of Elves who made peace with Men.",
        "Hold all of Iberia and the Galadhrim will form a Union. " + ELF_GOAL.format(a='the Eldar', b='the Sindar'))),
    'SILVAN': ('The Sindar', P(
        "The Sindar are the Elves who would not forgive. When the Elven War ended in a truce, they withdrew to the British "
        "Isles, holding that the Eldar leadership had lacked the will to finish off the Men. They hold York and Nottingham, "
        "and in their eyes the war is only paused.",
        "The Isles are not as safe as they look. A land bridge joins Ireland to Numerica, and on the far side of it the Uruks "
        "are gathering, with the Sindar as their first target. Behind the Uruks come the Yrch, who drove the Elves out of "
        "Numerica in the first place.",
        "Hold all of Britain and the Sindar will form a Union. " + ELF_GOAL.format(a='the Eldar', b='the Galadhrim'))),
    'NORGEBOR': ('Norgebor', P(
        "Norgebor was the first Dwarven realm in this world. A phase-shift set its people down in Norway, a colder Norway "
        "than ours, walled in by an enormous range, and it took them years to understand they were not home. For "
        "generations their scouts were massacred by the beastfolk, until at last they found other Dwarves in Greece.",
        "The Dwarves of Norgebor taught the Eneidain their crafts and learned to farm and fish from them in return. They lost "
        "their sons and their technology in the Elven War, a war they never considered theirs, and since then Men and "
        "Dwarves have been friendly neighbours and nothing more. From Bergen and Eikundarsund they now look across the sea "
        "to Gotland, where the Tanarukk have just landed.",
        "Hold all of Scandinavia, from Bergen to Kalmar and Gotland, and Norgebor will be named the Grand Halls of Norgebor. "
        + DWARF_GOAL)),
    'LACONUM': ('Lacon-Um', P(
        "The holds of Lacon-Um lie in the mountains of Greece. The Dwarves of Norgebor found them after decades of "
        "searching and the two peoples became fast friends. Only much later did they learn that they came from different "
        "worlds, each brought here by its own phase-shift.",
        "Lacon-Um holds Thessalonica, Scopia and Durazzo. Dol Amroth is its neighbour on the straits, the remnant of an "
        "Eneidain Empire that the Dwarves once called friends and now call neighbours. The cities of Greece and the islands "
        "to the south are open to whoever is quickest.",
        "Hold Greece, Crete and Rhodes and Lacon-Um will be named the Grand Halls of Lacon-Um. " + DWARF_GOAL)),
    'ALPENLUIN': ('Altishar-Luin', P(
        "Altishar-Luin is a Dwarven realm from yet another Earth, set down by a phase-shift in the mountains around the "
        "Tarim Basin, east of Persia. Its holds are Kashgar, Khotan, Yarkand, Aksu and Tumshuq. The Dwarves of Europe heard "
        "of it only long after the Empire was built, and the two have little to do with each other.",
        "Altishar-Luin's real friends are next door: the people of Rhûn, whose caravans fill its markets and whose word has "
        "proved good. The Goblins of India and the Ondonti of the steppe have no place in the plans of the holds, except "
        "under their axes.",
        "Hold the passes of Srinagar and Gilgit together with all of the Tarim Basin and Altishar-Luin will be named the "
        "Grand Halls of Altishar-Luin. " + DWARF_GOAL)),
    'SVART': ('The Svartálfar', P(
        "The Svartálfar are Dwarves, but not the Dwarves the old world knows. They came to Numerica by a phase-shift from an "
        "Earth of their own, and they are bigger and tougher than their kin in Europe and far less friendly. They hold the "
        "western mountains of Numerica, from the Great Basin to Wind River.",
        "The Elves passed through Numerica without ever meeting them. The Angmarim were not so lucky: their first meeting "
        "with the Svartálfar is where the Angmarim learned to hate other peoples, and the hatred is returned in full. To "
        "the east lie the Yrch and the restless dead.",
        "Hold the whole of the western mountains and the Svartálfar will be named the Grand Halls of Svartalfar. " + DWARF_GOAL)),
    'ERIADOR': ('Eriador', P(
        "Eriador is a realm of the Northmen, the people who came out of the east on foot and on horseback while the Elven "
        "War held the attention of the west. Beyond the Urals the Ondonti fell on them and enslaved them. Those who could "
        "fled west through the mountains, and some of them came all the way to the Caucasus.",
        "From Tbilisi, Kutaisi, Yerevan and Trebizond, Eriador wants mostly to be left alone. It may not get its wish. Dol "
        "Amroth is just across the Black Sea, the risen dead fill the deserts to the south, and beyond the Caspian lies "
        "Rhûn, which despises the Northmen as weaklings.",
        "Hold the Caucasus from Derbent to Bitlis and Eriador will be named the Dominion of Eriador. " + NORTH_GOAL)),
    'ROHAN': ('Rohan', P(
        "Rohan is a realm of the Northmen, founded by riders who came west over the Urals to escape the Ondonti. They "
        "settled in Ruthenia, around Kiev, Chernigov and Pereyaslav, and kept the horse culture they brought with them.",
        "Like Eriador and Dale, Rohan wants above all to live its own life in peace. Its neighbours make that hard: the "
        "Commonwealth to the north-west, the Forest Hordes in every wood, the Tanarukk across the Baltic, and to the east "
        "the Tsardom of Thorns, whose ambitions the other Northmen do not share.",
        "Hold Ruthenia from Halych to Oleshe and Rohan will be named the Dominion of Rohan. " + NORTH_GOAL)),
    'DALE': ('Dale', P(
        "Dale is the northernmost realm of the Northmen, founded by refugees who fled the Ondonti across the Urals and kept "
        "going until they reached Finland and the Baltic shore. It holds Turku, Reval, Novgorod and Pskov, and it asks "
        "little of the world beyond its lakes and forests.",
        "The world is starting to ask things of Dale. The Tanarukk have just arrived on Gotland and in Courland, across a "
        "narrow sea, and they want nothing but battle. The Commonwealth lies to the south-west, the Tsardom of Thorns to the "
        "east, and the forests are full of beastfolk.",
        "Hold Finland and the lands from Riga to Novgorod and the White Sea, and Dale will be named the Dominion of Dale. "
        + NORTH_GOAL)),
    'THORNS': ('The Tsardom of Thorns', P(
        "When the Ondonti fell on the Northmen beyond the Urals, some fled, some broke, and some fought. The Tsardom of "
        "Thorns grew out of the ones who fought. It was founded to hold the only two passes between the Russian and Kazakh "
        "steppes, the Ufa Gate and the Embi Gate, and to keep the Ondonti on the far side of them.",
        "The Tsardom starts on the Volga and the Kama, at Kazan, Ukek, Yelabuga and Khlynov, with the Gates still to be "
        "secured. Its ruling class, the Vintners, are not content with guard duty: unlike Eriador, Rohan and Dale, the "
        "Tsardom is expansionist, and its neighbours know it. Beyond the Embi Gate lies Rhûn, which holds all Northmen in "
        "contempt.",
        "Hold the Volga, the Kama and both Gates and the Vintner Court will crown its ruler Tsar. " + NORTH_GOAL)),
    'ONDONTI': ('The Ondonti', P(
        "The Ondonti are Orcs, dropped by a phase-shift onto the lands beyond the Urals, right on top of the Northmen who "
        "lived there. They massacred and enslaved them, and one clan of the Northmen, the Rhudaur, broke and now serves "
        "them. Among Orcs the Ondonti are on the weaker side, and among the least cruel: they kill and enslave, but rarely "
        "for cruelty's own sake.",
        "The Ondonti hold the steppe and the forest from the Tobol to the Irtysh. To the west, the Tsardom of Thorns guards "
        "the passes of the Urals. To the south lies Rhûn, which threw back the one attack the Ondonti dared and has watched "
        "them warily ever since.",
        ORC_GOAL.format(p='Ondonti'))),
    'GOBLINS': ('The Goblins', P(
        "The Goblins are Orcs from yet another world. A phase-shift set them down in the far south of India, and they have "
        "been spreading north ever since. They are much like the Ondonti, only crueller and more expansionist, and although "
        "they are one of the weaker Orc peoples, there are always more of them.",
        "From Thanjavur, Madurai, Hampi and the rest of the south, the Goblins look out over a subcontinent full of the risen "
        "dead. The Dwarves of Altishar-Luin wait in the mountains to the north and would like nothing better than to meet "
        "them.",
        ORC_GOAL.format(p='Goblins'))),
    'URUKS': ('The Uruks', P(
        "The Uruks came to Numerica by a phase-shift before either the Dwarves or the Elves arrived. They are the middle of "
        "the Orc peoples in strength, an average Uruk a match for an average Eneidain soldier, and they are very warlike. "
        "They fought the Elves in Numerica and got little out of it.",
        "The Uruks hold the north-eastern woods of Numerica, from Stadacona to Werowocomoco. The undead are strong in "
        "Numerica and have kept them from spreading far. Their eyes are on the land bridge to Ireland, which leads straight "
        "into the British Isles, and the Sindar who hold them will be the first people the Uruks go for.",
        ORC_GOAL.format(p='Uruks'))),
    'YRCH': ('The Yrch', P(
        "The Yrch live in the heart of Numerica, around the great mounds of Cahokia and Moundville. An average Yrch warrior "
        "is as strong as an average Elf, and there are far more Yrch than there ever were Elves. It was the Yrch who drove "
        "the Elves out of Numerica: they pushed them onto the defensive, then baited the undead into the Elven lines, until "
        "the Elves had to join all their forces just to escape across the sea.",
        "The Yrch tasted Elven flesh in that war, and they will not stop until they taste it again. When they come for the "
        "old world, they will most likely come over the land bridge to Ireland.",
        ORC_GOAL.format(p='Yrch'))),
    'TANARUKK': ('The Tanarukk', P(
        "The Tanarukk are the least sensible of the Orc peoples, and the most dangerous. They are huge, strong and numerous, "
        "and they want battle for its own sake, whatever it costs. A phase-shift dropped them on Gotland, Kalmar and "
        "Courland only a short time ago; together with the Imperium of Man they are the newest arrivals in this world.",
        "They have not yet fallen on any of their neighbours, but the neighbours are many: the Commonwealth on the southern "
        "Baltic shore, Dale in Finland, Rohan beyond the forests and Norgebor across the sea. None of them expects the quiet "
        "to last.",
        ORC_GOAL.format(p='Tanarukk'))),
    'RHUN': ('Rhûn', P(
        "The people of Rhûn look like Men, but they are not Men, any more than the Elves are. They came to this world at "
        "about the same time as the Eneidain, and the phase-shift took their cities with them, so for a long time they did "
        "not even notice that anything had changed. Their realm stretches across Central Asia, from the Aral Sea to "
        "Samarkand and Tashkent.",
        "Rhûn is expansionist. It is on good terms with the Dwarves of Altishar-Luin and has little respect for the "
        "Northmen, whom it considers weaklings. The Ondonti once attacked it and were thrown back hard; since then the two "
        "have lived side by side in a wary standoff, with no truce and no second attempt.",
        "Hold the old cities of Khorezm and Transoxiana, from Urgench to Samarkand and Tashkent, and Rhûn will be named the "
        "Dominion of Rhun. " + NORTH_GOAL)),
    'HARAD': ('Harad', P(
        "Harad is not one kingdom but a collection of fiefdoms along the southern coast of Arabia, from the mountain "
        "terraces of Sana'a and the port of Aden to the incense coast of Dhofar and Sur. The Haradrim were among the later "
        "arrivals in this world. They are Men, close kin to the Northmen in body, but their culture is their own, and they "
        "probably come from yet another Earth.",
        "The fiefdoms want to trade and to be left alone. The lords of Yemen, Hadramaut and Dhofar sit together only when "
        "they must, and the risen dead that fill the deserts to the north give them reason to do it more often.",
        "Bind all of southern Arabia, from Sur to Aden, under one banner and Harad will be named a Kingdom. A realm of "
        "thirty provinces would make it an Empire.")),
    'EUROPA': ('Europa', P(
        "Europa is one of the more recent arrivals: a mix of people from an Earth much like ours, who appeared in northern "
        "Germany and the Low Countries while the Eneidain Empire was falling apart. The first generation settled in and "
        "became part of Eneidain society. Their descendants call that cowardice.",
        "In Europa's eyes, its ancestors were never carried to a new world. Their own world was conquered by the Eneidain, "
        "and they submitted. From Munster, Groningen and Hamburg, Europa has risen in revolt to win that world back, and it "
        "does not understand that the world it is fighting for is gone.",
        "Hold Hannover, Groningen and Paris and the revolution becomes Europa Individa. Add Vienna and Rome and it becomes "
        "Magna Europa.")),
    'COMMONWEALTH': ('The Commonwealth', P(
        "The Commonwealth is often just called Poland, though that is only a shorthand. It was pulled into this world from "
        "an Earth that was dying, overrun by something close to the undead and the Hell Host, and it came down on the "
        "Baltic coast at Thorn and Gdansk, some time before the Tanarukk.",
        "Three nations live under its crown, the Romanus, the Polonus and the Britonus, and a fourth group, the Burgensis, "
        "is taking shape across all three as a class of its own. The Men of the Commonwealth are stronger even than the "
        "Eneidain. They are very inclusive and no strangers to conquest, and they are also the most honourable people to be "
        "found in this world. Their neighbours are the Tanarukk to the north-east, Europa to the west, Rohan to the "
        "south-east and the Forest Hordes everywhere in between.",
        "Hold the Polish heartland, from Thorn and Gniezno to Krakow and Lviv, and the Commonwealth becomes the Kingdom of "
        "Poland. Add Lithuania, Ruthenia or Hungary and it grows into a Rzeczpospolita.")),
    'ADUNAIM': ('The Adunaim', P(
        "The Adunaim are almost Eneidain: the same kind of people, from a different world. On the Earth they came from, the "
        "tall Men were conquerors and oppressors, not builders. A phase-shift brought them to Afrimerica, the southern "
        "continent that is half our Africa and half South America, and they have been expanding across it ever since, "
        "outward from the rivers of the Amazon.",
        "Europe knows nothing of the Adunaim, and they do not yet know that the Eneidain exist. When they find out, they "
        "will want to subjugate them. Somewhere in the far reaches of the same continent, something else is waking that "
        "even the Adunaim have not yet met.",
        "Conquer the heartland of any Eneidain realm and the Adunaim will be named a High Kingdom; take all three and the "
        "Eneidain Empire is theirs. A realm of thirty provinces would make them the Dominion of Adunaim.")),
    'IMPERIUM': ('The Imperium of Man', P(
        "What this world sees of the Imperium of Man is only an expeditionary force. A phase-shift carried it to the Cuban "
        "peninsula, to La Habana and the lands around it, at about the same moment the Tanarukk arrived on the Baltic. It "
        "has not noticed. Its commanders believe their home provinces lie just across the sea, and they act accordingly.",
        "The Imperium holds its Emperor to be the lord of all, and it expects every people it meets to accept that. Few "
        "will. The undead are strong across Numerica, the Uruks and the Yrch hold its eastern woods and its heart, and "
        "nobody has yet told the Imperium where it really is.",
        "The Imperium has no ranks to climb. It is the Imperium of Man from the first day, and it answers only to the "
        "Emperor.")),
    'DOMINION': ('Angmar', P(
        "The Angmarim are a people of Men, brought by a phase-shift to the far west of Numerica, around Athabasca and the "
        "Great Slave lake. They arrived after the Elves had left and have never met them. They did meet the Svartálfar, the "
        "Dwarves of Numerica, and out of that meeting they invented speciesism. It began with the Dwarves and did not stop "
        "there: in practice the Angmarim now hate more or less everyone who is not Angmarim.",
        "Angmar is as expansionist as the Tsardom of Thorns, but the Thorns at least have the Ondonti and the passes of the "
        "Urals to hold them in place. Nothing holds Angmar back.",
        "Hold the four provinces of the Angmarim homeland and Angmar will be named a Kingdom under the Iron Crown. A realm "
        "of thirty provinces would make it the Dominion of Angmar.")),
    'UNDEAD': ('The Undead', P(
        "The dead rise in this world. They have risen since the time of the Eneidain Empire, from old battlefields and older "
        "tombs, without pattern or warning. The cause is the phase-shifts themselves, though nobody in this world knows it. "
        "The Empire forbade all talk of the dead and fought them anyway, and when the Elven War ended in a slaughter, the "
        "dead rose from that field too and Elves and Men fought them side by side.",
        "The dead hold the deserts and the old tomb cities from the Maghreb to India. They answer to no crown, they do not "
        "explain themselves, and they do not tire.",
        "The Undead have no ranks to climb.")),
    'FOREST': ('The Forest Hordes', P(
        "The beastfolk are the only people native to this Earth. In the forests they are goatmen, and the berserks and "
        "minotaurs that goatmen grow into; on the open steppes they are centigors, part goat and part horse. Whatever they "
        "call themselves, if they call themselves anything, nobody knows.",
        "They live to murder and murder to live. They do not build cities and have no technology beyond simple weapons, but "
        "they are everywhere there are trees and they are never few, and separate herds have been seen to move as one "
        "without any messenger between them. Every people that came to this world has had to fight them first.",
        "The Forest Hordes have no ranks to climb.")),
    'HELL': ('The Hell Host', P(
        "The Hell Host is a power no other people in this world can match or explain. Its troops seem endless, and every one "
        "of them is either a crazed maniac or a literal demon. Where it came from is not known. No one has asked it and "
        "lived to tell the tale.",
        "For a long time the Host lay dormant in the far reaches of Afrimerica, at Olinda and Natal. The endless bloodshed of "
        "this world has woken its appetite. Even the Adunaim, who are spreading across the same continent, have not met it "
        "yet.",
        "The Hell Host has no ranks to climb.")),
}
CAMPAIGN_NEW = {'SVART', 'HELL'}   # no keys yet: added

# ---------------------------------------------------------------------------------------------------------------------
# 5. Angmar traits (export_vnvs.txt): the Teutonic leftovers
# ---------------------------------------------------------------------------------------------------------------------
VNVS = {
    'Hochmeister': 'Lord of the Iron Crown',
    'Hochmeister_desc': 'This man is the head of Angmar and wears the Iron Crown, with as much power over his people as any king.',
    'Grosskomtur': 'Iron Marshal',
    'Grosskomtur_desc': 'This man is second in command of Angmar, and thus a figure of great importance throughout the cold north of Numerica.',
    'Komturei': 'Marcher Lord',
    'Komturei_desc': 'Having conquered several regions for Angmar, this man has been granted a march of his own by the Iron Crown.',
    'Fears_Teutonic_Order_desc': 'Angmar marches without mercy. He fears to meet it again.',
    'Hates_Teutonic_Order_desc': 'The black armour of Angmar has haunted every defeat he has suffered.',
    'Loathes_Teutonic_Order_desc': 'The black armour of Angmar has haunted every defeat he has suffered. Hatred has become an obsession.',
    'Terrified_of_Teutonic_Order_desc': 'Angmar marches without mercy. He fears to meet it again, and can barely look at its banners.',
    'Species_Dunedain_desc': '\tA Man of the Eneidain.',
}

# ---------------------------------------------------------------------------------------------------------------------
# 6. Assembly
# ---------------------------------------------------------------------------------------------------------------------
FULL = {
    'export_units.txt': dict(UNITS_FULL),
    'expanded.txt': dict(THORNS_EXPANDED),
    'names.txt': {'of_Dorwinion': 'of Thorns'},
    'historic_events.txt': dict(ESC),
    'campaign_descriptions.txt': {},
    'export_vnvs.txt': dict(VNVS),
}
PROSE = {'export_units.txt': dict(UNITS_PROSE)}
ADD = {'historic_events.txt': [], 'campaign_descriptions.txt': []}

for slot, (kt, kb, rt, rb) in LEADER.items():
    FULL['historic_events.txt'].update({f'{slot}_KING_EVENT_TITLE': kt, f'{slot}_KING_EVENT_BODY': kb,
                                        f'{slot}_REGENT_EVENT_TITLE': rt, f'{slot}_REGENT_EVENT_BODY': rb})
for slot, (kt, kb, rt, rb) in LEADER_NEW.items():
    ADD['historic_events.txt'] += [(f'{slot}_KING_EVENT_BODY', kb), (f'{slot}_KING_EVENT_TITLE', kt),
                                   (f'{slot}_REGENT_EVENT_BODY', rb), (f'{slot}_REGENT_EVENT_TITLE', rt)]
for slot, (title, descr) in CAMPAIGN.items():
    pair = [(f'IMPERIAL_CAMPAIGN_{slot}_TITLE', title), (f'IMPERIAL_CAMPAIGN_{slot}_DESCR', descr)]
    if slot in CAMPAIGN_NEW:
        ADD['campaign_descriptions.txt'] += pair
    else:
        FULL['campaign_descriptions.txt'].update(dict(pair))

ENEIDAIN_SUBS = [
    (r'\bThe fallen D[uú]nedain of Adunaim\b', 'The Adunaim', None),
    (r'\btemple of eru of the D[uú]nedain\b', 'temple of the Eneidain', None),
    (r'\b([Aa]) (?=D[uú]ne?dain|D[uú]nadan)', r'\1n ', None),
    (r'D[uú]nedain|D[uú]nadan', 'Eneidain', None),
    (r'DUNEDAIN|DÚNEDAIN', 'ENEIDAIN', None),
]
PEOPLE_SUBS = [   # same wording as the letters (letters_data.nut FAC)
    (r'\bDawi of Altishar-Luin\b', 'Dwarves of Altishar-Luin', None),
    (r'\bEasterlings of Rhun\b', 'people of Rhûn', None),
]
SUBS = {
    'expanded.txt': [(r'\bDorwinion ', 'Thorns ', r'^EMT_THORNS_')] + ENEIDAIN_SUBS,
    'export_units.txt': [(r'\bDalish and Dorwinion counterparts', 'Dalish and Thorns counterparts', None)] + ENEIDAIN_SUBS,
    'export_vnvs.txt': ENEIDAIN_SUBS + PEOPLE_SUBS,
    'export_ancillaries.txt': ENEIDAIN_SUBS + PEOPLE_SUBS,
    'export_buildings.txt': ENEIDAIN_SUBS,
    'religions.txt': ENEIDAIN_SUBS,
    'historic_events.txt': [(r'\bthe Seljuk city of Iconium\b', 'the city of Iconium', None)] + ENEIDAIN_SUBS,
}
