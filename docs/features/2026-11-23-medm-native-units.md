# Native protectorates: MEDM units by real faction (planning)

## Native protectorates: rules (user 2026-11-23)

- **Where:** the native school can be chosen only in the native regions listed in section 3 (2 neighbouring regions for
  originally big nations, 1 for small ones). Everywhere else it is not on offer.
- **How it is chosen:** like any other school. You set foot in the region, choose the school there, and full-region
  rules (elite pool, mercenaries etc.) apply once the whole region is held. In a native region the FIRST option of the
  school choice is "Establish <Nation> Protectorate" (e.g. "Establish Serbian Protectorate").
- **What it gives:** once established, the ONLY units recruitable in that region are that nation's units, from the
  roster still to be built. They can be recruited only in that region.
- **Stats:** paired to the matching CW units (same role and tier), so the protectorate units are mostly flavour.
  The interest is the units unique to a country (section 1).
- **CW school boons and penalties:** native regions do NOT count. They neither join nor break a CW school cluster,
  and never cause a neighbour penalty.
- **Banners:** each protectorate unit carries 3 officer banners:
  1. big banner: its country's historical flag (e.g. Serbia);
  2. big banner: the Europa flag. This flag moves from the Europa Individa units to these CW native units;
  3. small banner: the Polish white/red rectangle.
  The rebuilt Europa Individa units instead carry their source country's big historical flag (a Milan-model unit
  carries Milan's flag).
- **Replaces** the current Native nation units (the 140 Renaissance units, SS63_REN_<NATION>). Those units are
  removed, except the ones the rosters below select. An existing SS6.3 unit on the same model as a selected roster
  unit is kept and folded into that roster.
- **Stats:** each unit takes the AVERAGE of the four CW schools' units of the same role and tier, so no nation is a
  reskinned school and no near-identical copies are needed.
- **Generals:** protectorates do NOT school generals and do NOT rename them. It is a recruitment-only school.
- **Mercenaries in a fully held protectorate region:** the European mixed mercenary units (see the Europa rebuild plan),
  not the nation's own units.
- **Upgrades:** the chevron chain (militia -> professional -> elite at 4 / 7 chevrons) runs inside the nation's own roster,
  e.g. Serbian Light Spears -> Serbian Medium Spears -> Serbian Heavy Spears.
- **Noble Court:** where MEDM's generic General's Bodyguard fills a slot, it stays and is named "<country> Noble Court".


Source: MEDM_1185 export_descr_unit.txt, grouped by display name. Ships, siege and handlers left out. Role is derived from category, class, weapon, missile and name, so check it. † = no recruit line in MEDM (custom battle or script only).

## 1. Units unique to one faction (246)

Names say nation + weight + weapon (user 2026-11-23), so there is no role column. Duplicates within a nation are numbered I, II, III. MEDM source = MEDM's in-game name, kept so the model can be found.

| Real Faction | Unit | MEDM source |
|---|---|---|
| Almohads | Almohadi Light Axes | Muttawi’a Footmen |
| Almohads | Almohadi Medium Swords | Maghrebi Infantry |
| Almohads | Almohadi Heavy Swords I | Abid al-Makhzen |
| Almohads | Almohadi Heavy Swords II | Makhzen Executioners |
| Almohads | Almohadi Light Spears I | Andalusian Spearmen |
| Almohads | Almohadi Light Spears II | Moorish Tribal Spearmen |
| Almohads | Almohadi Medium Spears | Abaid al-Calipha Spearmen |
| Almohads | Almohadi Archers | Moorish Light Archers |
| Almohads | Almohadi Light Horse I | Arab Cavalry |
| Almohads | Almohadi Light Horse II | Bedouin Cavalry |
| Almohads | Almohadi Heavy Camels | Veiled Tuareg Camel Riders |
| Almohads | Almohadi Heavy Lancers I | Andalusian Noble Lancers |
| Almohads | Almohadi Heavy Lancers II | Christian Guard Cavalry |
| Almohads | Almohadi Heavy Lancers Guard | Moorish Nobles † |
| Almohads | Almohadi Javelin Horse | Desert Cavalry |
| Angevin England | English Heavy Swords | Armored Swordsmen |
| Angevin England | English Heavy Axes I | Dismounted King's Men |
| Angevin England | English Heavy Axes II | English Auxiliary Infantry |
| Angevin England | English Heavy Axes III | Men at Arms † |
| Angevin England | English Heavy Polearms | Billmen |
| Angevin England | English Archers | Longbowmen |
| Angevin England | English Light Horse | Hobilars |
| Angevin England | English Heavy Lancers | English Knights |
| Bulgaria | Bulgarian Light Swords | Auxiliary |
| Bulgaria | Bulgarian Heavy Axes | Bulgarian Assault Infantry |
| Bulgaria | Bulgarian Heavy Swords I | Bulgarian Heavy Infantry |
| Bulgaria | Bulgarian Heavy Swords II | Royal Foot Knights |
| Bulgaria | Bulgarian Medium Spears | Heavy Spearmen |
| Bulgaria | Bulgarian Archers | Bulgarian Brigands |
| Bulgaria | Bulgarian Javelins | Bulgaria Regular Infantry |
| Bulgaria | Bulgarian Heavy Horse Guard | Royal Guard † |
| Bulgaria | Bulgarian Heavy Lancers | Bulgarian Heavy Cavalry |
| Bulgaria | Bulgarian Horse Archers | Horsearchers |
| Byzantium | Byzantine Light Swords | Armenian Conscripts |
| Byzantium | Byzantine Heavy Swords I | Scoutatoi Swordsmen |
| Byzantium | Byzantine Heavy Swords II | Spartharii tou Vasileos |
| Byzantium | Byzantine Heavy Axes | Varangian Guard |
| Byzantium | Byzantine Heavy Swords III | Vestiaritai Swordsmen |
| Byzantium | Byzantine Light Spears I | Byzantine Longspearmen |
| Byzantium | Byzantine Light Spears II | Kontarioi |
| Byzantium | Byzantine Medium Spears I | Contaratoi |
| Byzantium | Byzantine Medium Spears II | Guard Spearmen † |
| Byzantium | Byzantine Medium Spears III | Scoutatoi |
| Byzantium | Byzantine Archers I | Tagmatic Archers |
| Byzantium | Byzantine Archers II | Toxotai |
| Byzantium | Byzantine Crossbows | Gasmuli |
| Byzantium | Byzantine Javelins I | Menaulatoi Infantry |
| Byzantium | Byzantine Javelins II | Peltastoi |
| Byzantium | Byzantine Light Horse | Stratiotae |
| Byzantium | Byzantine Heavy Horse Guard | Athanatoi † |
| Byzantium | Byzantine Heavy Horse | Pronoiaoi |
| Byzantium | Byzantine Heavy Lancers I | Latinikon † |
| Byzantium | Byzantine Heavy Lancers II | Megaloallagitoi |
| Byzantium | Byzantine Horse Archers | Skythikon |
| Cilicia | Cilician Light Axes | Armenian Infantry |
| Cilicia | Cilician Heavy Axes | Armenian Bardux |
| Cilicia | Cilician Heavy Maces | Dismounted Nakharars |
| Cilicia | Cilician Heavy Swords | Heavy Cilician Swordsmen |
| Cilicia | Cilician Light Spears | Armenian Spearmen |
| Cilicia | Cilician Archers I | Archer Militia |
| Cilicia | Cilician Archers II | Armenian Archers |
| Cilicia | Cilician Light Horse | Ayrudzi Cavalry |
| Cilicia | Cilician Heavy Lancers I | Dziavori |
| Cilicia | Cilician Heavy Lancers II | Nakharar Lancers |
| Cilicia | Cilician Heavy Lancers Guard | Royal Asbeds † |
| Cilicia | Cilician Javelin Horse | Aspatak Skirmishers |
| Cilicia | Cilician Horse Archers | Aspet Archers |
| Denmark | Danish Heavy Axes I | Húskarlar |
| Denmark | Danish Heavy Axes II | Jómsvíkingar |
| Denmark | Danish Light Spears | Liðsmenn |
| Denmark | Danish Archers | Norse Archers |
| Denmark | Danish Light Horse | Scouts |
| Denmark | Danish Heavy Lancers | Viking Karls |
| France | French Heavy Axes I | Noble Foot Knights |
| France | French Heavy Axes II | Voulgier |
| France | French Heavy Polearms | Voulge Militia |
| France | French Heavy Lancers | Noble Knights |
| Georgia | Georgian Light Axes | Svan Infantry |
| Georgia | Georgian Heavy Maces | Aznauri |
| Georgia | Georgian Heavy Swords I | Dismounted Tadzreuli |
| Georgia | Georgian Heavy Swords II | Khevsur Heavy Swordsmen |
| Georgia | Georgian Light Spears | Kartlian Spearmen |
| Georgia | Georgian Medium Spears | Metiskhovne Spearmen |
| Georgia | Georgian Archers I | Metsikhovne Archers |
| Georgia | Georgian Archers II | Monaspa Infantry |
| Georgia | Georgian Archers III | Svanian Hunters |
| Georgia | Georgian Javelins | Caucasus Hillmen |
| Georgia | Georgian Light Horse | Msakhureuli Cavalry |
| Georgia | Georgian Heavy Horse Guard | Royal Monaspa Guard † |
| Georgia | Georgian Heavy Lancers I | Aznauri Nobles |
| Georgia | Georgian Heavy Lancers II | Monaspa Lancers |
| Georgia | Georgian Heavy Lancers III | Tadzreuli |
| HRE | Imperial Heavy Maces | Imperial Foot Knights |
| HRE | Imperial Heavy Greatswords | Verlorene Haufe |
| HRE | Imperial Heavy Lancers | Imperial Knights |
| Hungary | Hungarian Light Axes | Croat Axemen |
| Hungary | Hungarian Light Swords | Hungarian Infantry |
| Hungary | Hungarian Light Spears | Magyar Light Spearmen |
| Hungary | Hungarian Medium Spears | Hungarian Heavy Sergeants † |
| Hungary | Hungarian Archers | Székely Foot Archers |
| Hungary | Hungarian Heavy Lancers | Magyar Cavalry |
| Hungary | Hungarian Horse Archers | Magyar Noble Horsemen |
| Jerusalem | Outremer Light Swords | Outremer Swordsmen |
| Jerusalem | Outremer Heavy Swords I | Foot Knights of Antioch |
| Jerusalem | Outremer Heavy Swords II | Foot Knights of Jerusalem |
| Jerusalem | Outremer Heavy Swords III | Secular Foot Knights |
| Jerusalem | Outremer Medium Spears | Jerusalem Guard |
| Jerusalem | Outremer Heavy Lancers I | Knights of Jerusalem |
| Jerusalem | Outremer Heavy Lancers II | Secular Knights |
| Khwarazm | Khwarazmian Light Swords | Khwarazmian Infantry |
| Khwarazm | Khwarazmian Heavy Swords | Askar-i Khass |
| Khwarazm | Khwarazmian Heavy Axes | Baltaci |
| Khwarazm | Khwarazmian Light Spears I | Khwarazmian Neyzehdaran |
| Khwarazm | Khwarazmian Light Spears II | Turkish Spearmen |
| Khwarazm | Khwarazmian Archers I | Khwarazmian Guard Archers |
| Khwarazm | Khwarazmian Archers II | Khwarazmian Tribal Archers |
| Khwarazm | Khwarazmian Light Horse | Tribal Turkoman Cavalry |
| Khwarazm | Khwarazmian Heavy Horse I | Khwarazmian Elite Savaran |
| Khwarazm | Khwarazmian Heavy Horse II | Khwarazmian Sipahi Lancers |
| Khwarazm | Khwarazmian Heavy Horse Guard | Royal Ghulam Guard † |
| Khwarazm | Khwarazmian Heavy Lancers | Khwarazmian Ghulams |
| Khwarazm | Khwarazmian Horse Archers | Sipahi Horse Archers |
| Kievan Rus | Kievan Heavy Axes | Scandinavian Guard |
| Kievan Rus | Kievan Light Spears | Rus Spear Militia |
| Kievan Rus | Kievan Medium Spears | Kievan Palace Guard |
| Kievan Rus | Kievan Heavy Horse Guard | Knyaz Guard † |
| Kievan Rus | Kievan Horse Archers | Mercenary Bashkir cavalry † |
| Kipchaks | Kipchak Light Swords | Slavic Border Raiders |
| Kipchaks | Kipchak Heavy Axes | Cuman Heavy Infantry |
| Kipchaks | Kipchak Heavy Swords | Druzhina Mercenaries |
| Kipchaks | Kipchak Light Spears I | Kosog Spearmen |
| Kipchaks | Kipchak Light Spears II | Slavic Spearmen |
| Kipchaks | Kipchak Medium Spears | Heavy Foot Lancers |
| Kipchaks | Kipchak Archers I | Cuman Light Archers |
| Kipchaks | Kipchak Archers II | Cuman Noble Infantry |
| Kipchaks | Kipchak Light Horse | Cuman Lancers |
| Kipchaks | Kipchak Heavy Horse Guard | Khagan Bodyguards † |
| Kipchaks | Kipchak Heavy Lancers | Bekh Druzhina |
| Kipchaks | Kipchak Horse Archers | Bek’s Riders |
| León-Castile | Castilian Heavy Swords | Foot Knights of Santiago |
| León-Castile | Castilian Medium Spears | Sergeants of the Order of Santiago |
| León-Castile | Castilian Heavy Lancers | Knights of Santiago |
| Lithuania | Lithuanian Light Axes | Lithuanian Axemen |
| Lithuania | Lithuanian Heavy Axes | Giltine's Chosen |
| Lithuania | Lithuanian Heavy Swords I | Lithuanian Noble infantry |
| Lithuania | Lithuanian Heavy Swords II | Lithuanian Regular Swordsmen |
| Lithuania | Lithuanian Light Spears | Baltic Spearmen |
| Lithuania | Lithuanian Medium Spears I | Followers of Perkunas |
| Lithuania | Lithuanian Medium Spears II | Lithuanian Regular Spearmen |
| Lithuania | Lithuanian Archers | Ruthenian Archers |
| Lithuania | Lithuanian Javelins I | Lithuanian Noble Sons |
| Lithuania | Lithuanian Javelins II | Lithuanian Skirmishers |
| Lithuania | Lithuanian Light Horse | Ducal Cavalry |
| Lithuania | Lithuanian Heavy Horse I | Dievas' Guard |
| Lithuania | Lithuanian Heavy Horse II | Lithuanian Noble Cavalry |
| Lithuania | Lithuanian Heavy Lancers | Lithuanian Regular Cavalry |
| Lithuania | Lithuanian Javelin Horse | Noble Sons Cavalry |
| Lithuania | Lithuanian Horse Archers | Lithuanian Mounted Archers |
| Milan | Milanese Crossbows | Lombard Pavise Crossbowmen |
| Norway | Norse Heavy Axes I | Atgeirmenn |
| Norway | Norse Heavy Axes II | Drengjar Berserkers |
| Norway | Norse Heavy Axes III | Huskarlar |
| Norway | Norse Heavy Swords | King's Hirdsmen |
| Norway | Norse Heavy Maces Guard | Stormenn |
| Norway | Norse Heavy Axes IV | Sword Staff Militia |
| Norway | Norse Light Spears | Landevearnmenn |
| Norway | Norse Medium Spears | Skjöldborgsmenn |
| Norway | Norse Crossbows I | Landvarnarmenn Crossbows |
| Norway | Norse Crossbows II | Skjoldborgs Crossbowmen † |
| Norway | Norse Heavy Lancers | Huscarls |
| Norway | Norse Javelin Horse | Svenner |
| Pskov | Pskovian Medium Axes | Militia Axemen |
| Pskov | Pskovian Heavy Maces | Foot Boyars |
| Pskov | Pskovian Heavy Swords | Foot Druzhina |
| Pskov | Pskovian Heavy Axes | Guard Axemen |
| Pskov | Pskovian Light Spears | Slavic Spear Militia |
| Pskov | Pskovian Medium Spears | Novgorod Home Guard |
| Scotland | Scottish Light Axes | Clansmen |
| Scotland | Scottish Light Spears | Scots Spearmen |
| Scotland | Scottish Pikes | Scots Pikemen |
| Scotland | Scottish Archers | Noble Highland Archers |
| Scotland | Scottish Javelins | Scots Skirmisher |
| Scotland | Scottish Light Horse | Border Horse |
| Serbia | Serbian Light Axes | Northern Axemen Militia |
| Serbia | Serbian Heavy Swords | Dismounted Serbian Knights |
| Serbia | Serbian Heavy Axes | Vlastela Guard |
| Serbia | Serbian Heavy Maces | Vlastelcici Voynic |
| Serbia | Serbian Light Spears | Serbian Spearmen |
| Serbia | Serbian Medium Spears | Bashtinik Voynic |
| Serbia | Serbian Archers | Bashtinik Archers |
| Serbia | Serbian Light Horse I | Albanian Cavalry † |
| Serbia | Serbian Light Horse II | Vlastelcici |
| Serbia | Serbian Heavy Lancers I | Serbian Knights |
| Serbia | Serbian Heavy Lancers II | Vlastela |
| Serbia | Serbian Javelin Horse | Mounted Acritae |
| Sicily | Sicilian Heavy Swords | Sicilio-Norman Foot Knights |
| Sicily | Sicilian Archers | Muslim Archers |
| Sicily | Sicilian Crossbows | Mercenary Pavise Crossbowmen † |
| Sicily | Sicilian Heavy Lancers | Sicilio-Norman Knights |
| Toulouse | Toulousian Light Axes | Toulousain Footmen |
| Toulouse | Toulousian Heavy Swords I | Chevaliers à Pied de Toulouse |
| Toulouse | Toulousian Heavy Swords II | Dismounted Comital Knights |
| Toulouse | Toulousian Heavy Axes | Routiers |
| Toulouse | Toulousian Light Spears I | Garrison Sergeants † |
| Toulouse | Toulousian Light Spears II | Milice de Toulouse |
| Toulouse | Toulousian Light Spears III | Toulousain Spear Sergeants |
| Toulouse | Toulousian Medium Spears | Brabançons |
| Toulouse | Toulousian Archers | Basque Archers |
| Toulouse | Toulousian Crossbows | Toulousain Crossbowmen |
| Toulouse | Toulousian Light Horse | Toulousain Horsemen |
| Toulouse | Toulousian Heavy Horse Guard | Comital Knights of Toulouse † |
| Toulouse | Toulousian Heavy Lancers I | Chevaliers de Toulouse |
| Toulouse | Toulousian Heavy Lancers II | Toulousain Retainers |
| Venice | Venetian Heavy Swords | Communal Infantry |
| Venice | Venetian Heavy Maces | Venetian Heavy Infantry |
| Venice | Venetian Medium Spears | Lanceri |
| Venice | Venetian Crossbows | Balestrieri |
| Vladimir-Suzdal | Vladimir Light Axes | Militia Footmen |
| Vladimir-Suzdal | Vladimir Heavy Swords | Dismounted Druzhina |
| Vladimir-Suzdal | Vladimir Heavy Maces | Gridny |
| Vladimir-Suzdal | Vladimir Heavy Axes | Suzdal Heavy Axemen |
| Vladimir-Suzdal | Vladimir Light Spears | Garrison Militia † |
| Vladimir-Suzdal | Vladimir Medium Spears | Vladimir Ratniki |
| Vladimir-Suzdal | Vladimir Heavy Spears | Vladimir Posad Guard |
| Vladimir-Suzdal | Vladimir Archers I | Junior Druzhina Archers |
| Vladimir-Suzdal | Vladimir Archers II | Posad Archers |
| Vladimir-Suzdal | Vladimir Archers III | Suzdal Levy Archers |
| Vladimir-Suzdal | Vladimir Heavy Horse Guard | Knyaz's Bodyguard † |
| Vladimir-Suzdal | Vladimir Heavy Lancers I | Boyars |
| Vladimir-Suzdal | Vladimir Heavy Lancers II | Grand Prince's Guard |
| Vladimir-Suzdal | Vladimir Javelin Horse | Boyar Sons |
| Vladimir-Suzdal | Vladimir Horse Archers | Junior Mounted Druzhina |
| Volga Bulgharia | Volga Bulgar Heavy Swords | Kuvvat Heavy Infantry |
| Volga Bulgharia | Volga Bulgar Heavy Axes | Ugrian Heavy Axemen |
| Volga Bulgharia | Volga Bulgar Light Spears I | Mari Spearmen |
| Volga Bulgharia | Volga Bulgar Light Spears II | Urma Spearmen |
| Volga Bulgharia | Volga Bulgar Medium Spears | Bulgar Armored Spearmen |
| Volga Bulgharia | Volga Bulgar Archers I | Burta Infantry |
| Volga Bulgharia | Volga Bulgar Archers II | Mari Light Archers |
| Volga Bulgharia | Volga Bulgar Heavy Archers | Kaves Infantry |
| Volga Bulgharia | Volga Bulgar Javelins | Mari Tribesmen |
| Volga Bulgharia | Volga Bulgar Light Horse I | Mari Cavalry |
| Volga Bulgharia | Volga Bulgar Light Horse II | Urma Regular Cavalry |
| Volga Bulgharia | Volga Bulgar Heavy Horse Guard | Volga Bodyguard † |
| Volga Bulgharia | Volga Bulgar Heavy Lancers | Jori Heavy Cavalry |
| Volga Bulgharia | Volga Bulgar Horse Archers | Hashum |

## 2. Units shared between factions (59)

Mercenaries, crusade and holy-war levies are dropped; knightly orders are parked at the end of the file.

| Unit | Role | Factions holding it |
|---|---|---|
| Levy Archers | Archers | Angevin England, Aragon, Bulgaria, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Lithuania, Milan, Norway, Portugal, Scotland, Serbia, Sicily, Toulouse, Venice (18) |
| General's Bodyguard † | Heavy Cavalry (bodyguard) | Angevin England, Aragon, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Lithuania, Milan, Portugal, Pskov, Scotland, Serbia, Sicily, Venice (16) |
| Latin Crossbowmen | Crossbowmen | Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (15) |
| Crossbow Militia | Crossbowmen | Almohads, Aragon, Denmark, France, Georgia, HRE, Hungary, Jerusalem, Kievan Rus, León-Castile, Lithuania, Portugal, Pskov, Vladimir-Suzdal (14) |
| Crossbowmen | Crossbowmen | Almohads, Aragon, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Sicily, Toulouse (12) |
| Sergeant Archers | Archers | Angevin England, Aragon, Denmark, France, HRE, Jerusalem, León-Castile, Milan, Portugal, Scotland, Sicily, Venice (12) |
| Spear Militia | Light Spearmen | Angevin England, Aragon, Denmark, France, HRE, Hungary, León-Castile, Lithuania, Portugal, Scotland, Serbia, Vladimir-Suzdal (12) |
| Dismounted Mailed Knights | Heavy Infantry (sword) | Angevin England, Aragon, Denmark, France, HRE, Hungary, León-Castile, Milan, Portugal, Scotland, Sicily (11) |
| Feudal Foot Knights | Heavy Infantry (sword) | Angevin England, Aragon, Denmark, France, HRE, Hungary, León-Castile, Milan, Portugal, Scotland, Venice (11) |
| Feudal Knights | Heavy Cavalry (lance) | Angevin England, Aragon, Denmark, France, HRE, Hungary, León-Castile, Milan, Portugal, Scotland, Venice (11) |
| Long Spear Militia | Light Spearmen | Angevin England, Aragon, Denmark, France, HRE, León-Castile, Milan, Portugal, Scotland, Sicily, Venice (11) |
| Mailed Knights | Heavy Cavalry (lance) / Heavy Infantry (sword) | Aragon, Denmark, France, HRE, Hungary, León-Castile, Milan, Portugal, Scotland, Serbia, Venice (11) |
| Peasant Infantry | Light Spearmen | Angevin England, Aragon, Denmark, France, HRE, Jerusalem, León-Castile, Milan, Portugal, Sicily, Venice (11) |
| Sergeant Spearmen | Light Spearmen | Angevin England, Aragon, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Portugal, Scotland, Sicily (11) |
| Mailed Foot Knights | Heavy Infantry (axe) | Angevin England, Aragon, Denmark, France, HRE, León-Castile, Milan, Scotland, Sicily, Venice (10) |
| Merchant Cavalry Militia | Heavy Cavalry | Angevin England, Aragon, Denmark, France, HRE, Hungary, León-Castile, Milan, Portugal, Scotland (10) |
| Mounted Crossbowmen | Mounted Crossbowmen | Almohads, Aragon, Denmark, HRE, León-Castile, Milan, Portugal, Sicily, Toulouse, Venice (10) |
| City Infantry | Heavy Infantry (axe) | Denmark, France, HRE, Hungary, Jerusalem, Milan, Scotland, Sicily, Venice (9) |
| Infantry Militia | Light Infantry (axe) / Light Infantry (mace) | Angevin England, Aragon, France, HRE, León-Castile, Portugal, Sicily, Venice, Volga Bulgharia (9) |
| Medieval Foot Knights | Heavy Infantry (sword) | Aragon, Denmark, France, Hungary, León-Castile, Milan, Scotland, Sicily, Venice (9) |
| Men At Arms | Heavy Cavalry (lance) | Aragon, Denmark, France, Hungary, León-Castile, Milan, Scotland, Sicily, Venice (9) |
| Sergeant Swordsmen | Light Infantry (sword) | Angevin England, Aragon, France, HRE, León-Castile, Milan, Portugal, Scotland, Sicily (9) |
| Armored Sergeants | Heavy Spearmen | Angevin England, Aragon, Denmark, France, HRE, Milan, Sicily, Venice (8) |
| Mounted Sergeants | Light Cavalry | Angevin England, Aragon, France, HRE, Jerusalem, Milan, Sicily, Venice (8) |
| Saxon Conscripts † | Light Infantry (sword) | Angevin England, Aragon, France, HRE, León-Castile, Milan, Sicily, Venice (8) |
| Halberd Militia | Heavy Polearms | Angevin England, Aragon, HRE, León-Castile, Scotland, Sicily, Venice (7) |
| Kholop Infantry | Light Spearmen | Cilicia, Denmark, Khwarazm, Lithuania, Norway, Pskov (6) |
| Chivalric Foot Knights | Heavy Infantry (sword) | Denmark, France, León-Castile, Scotland (4) |
| Chivalric Knights | Heavy Cavalry (lance) | Denmark, France, León-Castile, Scotland (4) |
| Caballeros Infantes | Heavy Infantry (sword) | Aragon, León-Castile, Portugal (3) |
| Caballeros Reconquista | Heavy Cavalry (lance) | Aragon, León-Castile, Portugal (3) |
| Caballeros Villanos | Javelinmen | Aragon, León-Castile, Portugal (3) |
| Cavalry Militia | Heavy Cavalry / Light Cavalry | Sicily, Venice, Vladimir-Suzdal (3) |
| Druzhina | Heavy Cavalry (lance) / Heavy Infantry (sword) | Kievan Rus, Pskov, Vladimir-Suzdal (3) |
| Jinetes | Javelin Cavalry | Aragon, León-Castile, Portugal (3) |
| Kipchak Horse Archers | Horse Archers | Georgia, Kipchaks, Volga Bulgharia (3) |
| Latin Foot Knights | Heavy Infantry (sword) | Byzantium, Cilicia, Jerusalem (3) |
| Latin Knights | Heavy Cavalry (lance) | Byzantium, Cilicia, Jerusalem (3) |
| Light Cavalry | Light Cavalry | Bulgaria, Kievan Rus, Pskov (3) |
| Pavise Crossbow Militia | Crossbowmen | Hungary, Sicily, Venice (3) |
| Prussian Spearmen † | Medium Spearmen | Cilicia, HRE, Hungary (3) |
| Urban Crossbow Militia | Crossbowmen | Milan, Sicily, Venice (3) |
| Urban Spear Militia | Light Spearmen | Milan, Sicily, Venice (3) |
| Acritae | Javelinmen | Cilicia, Serbia (2) |
| Akinjis † | Horse Archers | Almohads, Volga Bulgharia (2) |
| Aldari † | Light Cavalry | Khwarazm, Kipchaks (2) |
| Chude Militia | Javelinmen | Kievan Rus, Vladimir-Suzdal (2) |
| Dismounted Boyars | Heavy Infantry (mace) / Heavy Infantry (sword) | Kievan Rus, Vladimir-Suzdal (2) |
| Gestir | Javelinmen | Denmark, Norway (2) |
| Heavy Boyars | Heavy Cavalry | Kievan Rus, Pskov (2) |
| Junior Militia | Light Infantry (axe) | Kievan Rus, Pskov (2) |
| Kypchak Light Infantry † | Light Infantry (sword) | Kipchaks, Volga Bulgharia (2) |
| Luchniki | Horse Archers | Kievan Rus, Pskov (2) |
| Luchniki Foot Soldiers | Archers | Kievan Rus, Pskov (2) |
| Militia Spearmen | Light Spearmen | Bulgaria, Cilicia (2) |
| Posad Warriors | Medium Infantry (axe) | Kievan Rus, Pskov (2) |
| Senior mounted militia | Heavy Cavalry | Kievan Rus, Pskov (2) |
| Slav Archers | Archers | Kievan Rus, Pskov (2) |
| Swabian Knight Footmen | Heavy Infantry (sword) | HRE, Sicily (2) |

## 3. Native-school regions (34 regions, 28 nations)

Rule (user): originally big nations get 2 neighbouring regions, small ones 1. Which nations count as big (the 2-region rows) is Claude's proposal. Regions are SS6.3 realm-region clusters (realm_data.nut).

| Real Faction | Region(s) | Provinces | Note |
|---|---|---|---|
| Almohads | Morocco + Maghreb | Marrakesh, Fes, Melilla; Oran, Algiers, Beleb_el_Anab |  |
| Byzantium | Thrace + Macedonia | Constantinople, Rodosto, Adrianople; Thessalonica, Athens |  |
| France | Champagne + Burgundy | Rheims, Paris, Orleans, Metz; Dijon, Clermont, Lyon, Troyes |  |
| HRE | Franconia + Swabia | Frankfurt, Nuremburg, Mainz, Konstanz; Munich, Augsburg, Staufen, Regensburg |  |
| Khwarazm | Khorezm + Transoxiana | Urgench, Aral, Sygnak; Khiva, Dehistan, Konjikala |  |
| Kipchaks | Wild Fields + Crimea | Oleshe, Bratslav, Akkerman; Caffa, Azaq, Tmutarakan, Poltava | MEDM's Kipchaks are the western Cumans of the Pontic steppe, not the Kazakh 'Kipchak Steppe' region |
| Angevin England | Wessex | London, Nottingham, Winchester, Norwich |  |
| Aragon | Aragon | Zaragoza, Barcelona, Pamplona |  |
| Bulgaria | Bulgaria | Vidin, Sofia |  |
| Cilicia | Cappadocia | Malatya, Caesarea, Adana, Nicosia | Cilicia proper is Adana, inside Cappadocia |
| Denmark | Denmark | Arhus, Roskilde |  |
| Georgia | Georgia | Kutaisi, Derbent, Tbilisi, Baku |  |
| Hungary | Hungary | Esztergom, Munkacs, Sopron, Kassa |  |
| Jerusalem | Judea | Jerusalem, Acre, Gaza |  |
| Kievan Rus | Ukraine | Kiev, Pereyaslav, Chernigov, Kursk |  |
| León-Castile | Leon | Leon, Salamanca, Toledo, Badajoz | New Castile (Madrid, Burgos) is the alternative |
| Lithuania | Lithuania | Vilnius2, Hrodna, Vilnius |  |
| Milan | Lombardy | Milan, Venice, Aquileia |  |
| Norway | Norway | Eikundarsund, Oslo, Bergen |  |
| Portugal | Portugal | Lisbon, Silves, Braga, Oporto |  |
| Pskov | Novgorod | Novgorod, Polotsk, Smolensk, Pskov | MEDM's Novgorod slot (russia), renamed Pskov by the user; Pskov is one of the region's provinces |
| Scotland | Scotland | Edinburgh, Aberdeen, Inverness |  |
| Serbia | Serbia | Belgrade, Nis, Scopia |  |
| Sicily | Sicily | Syracuse, Messina, Palermo |  |
| Toulouse | Occitania | Marseille, Bordeaux, Toulouse |  |
| Venice | Dalmatia | Zagreb, Zara, Ragusa | Lombardy holds Venice but its capital is Milan, so Venice takes Dalmatia (Zara, Ragusa: its Adriatic holdings) |
| Vladimir-Suzdal | Muscovy | Moscow, Ryazan, Bryansk, Yelets | no Vladimir province on the map; Muscovy (Moscow, Ryazan) was Vladimir-Suzdal land |
| Volga Bulgharia | Tatarstan | Kazan, Bulgar, Yelabuga |  |

## 4. Proposed protectorate rosters

Slots from the user's list (opt = optional). Filled from the nation's unique units first, then its shared units (those will use the nation's own textures). Halberd/pike slots reuse a spare spear unit when the nation has no real one. The Note says when a slot takes a near match instead of the exact role.

### Almohads (Almohadi) - Morocco + Maghreb

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Almohadi Light Spears I | Andalusian Spearmen |  |
| Militia | Light Halberdiers (opt) | Almohadi Light Spears I | Andalusian Spearmen | same model as Almohadi Light Spears I, given a halberd |
| Militia | Light Swords | Almohadi Light Axes | Muttawi’a Footmen | axes/maces |
| Militia | Light Archers | Almohadi Crossbows | Crossbow Militia | shared unit |
| Militia | Light Cavalry | Almohadi Light Horse I | Arab Cavalry |  |
| Professional | Medium Swords | Almohadi Medium Swords | Maghrebi Infantry |  |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Almohadi Light Spears II | Moorish Tribal Spearmen | spare spear model given a halberd |
| Professional | Medium Pikes | Almohadi Light Spears I | Andalusian Spearmen | same model as Almohadi Light Spears I, given a pike |
| Professional | Medium Cavalry | Almohadi Light Horse II | Bedouin Cavalry | light horse |
| Professional | Medium Archers or Crossbows | Almohadi Archers | Moorish Light Archers |  |
| Professional | Medium Mounted Ranged (opt) | Almohadi Javelin Horse | Desert Cavalry |  |
| Elite | Elite Archers or Crossbows | Almohadi Crossbows (Crossbowmen) | Crossbowmen | unarmoured missile; shared unit |
| Elite | Heavy Swords | Almohadi Heavy Swords I | Abid al-Makhzen |  |
| Elite | Heavy Spearmen | Almohadi Medium Spears | Abaid al-Calipha Spearmen | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Almohadi Heavy Camels | Veiled Tuareg Camel Riders |  |
| Elite | Heavy Cavalry (lances + swords) | Almohadi Heavy Lancers I | Andalusian Noble Lancers |  |

### Angevin England (English) - Wessex

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | English Light Spears | Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | English Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a halberd; shared unit |
| Militia | Light Swords | English Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | English Archers (Levy Archers) | Levy Archers | shared unit |
| Militia | Light Cavalry | English Light Horse | Hobilars |  |
| Professional | Medium Swords | English Heavy Swords (Dismounted Mailed Knights) | Dismounted Mailed Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | English Heavy Polearms | Billmen |  |
| Professional | Medium Pikes | English Light Spears (Long Spear Militia) | Long Spear Militia | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | English Light Horse (Mounted Sergeants) | Mounted Sergeants | light horse; shared unit |
| Professional | Medium Archers or Crossbows | English Archers | Longbowmen |  |
| Professional | Medium Mounted Ranged (opt) | — |  | none (optional) |
| Elite | Elite Archers or Crossbows | English Crossbows | Latin Crossbowmen | unarmoured missile; shared unit |
| Elite | Heavy Swords | English Heavy Swords | Armored Swordsmen |  |
| Elite | Heavy Spearmen | English Heavy Spears | Armored Sergeants | shared unit |
| Elite | Heavy Halberds (opt) | English Heavy Polearms (Halberd Militia) | Halberd Militia | shared unit |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | English Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | English Heavy Lancers | English Knights |  |

### Aragon (Aragonese) - Aragon

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Aragonese Light Spears | Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | Aragonese Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Aragonese Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | Aragonese Crossbows | Latin Crossbowmen | shared unit |
| Militia | Light Cavalry | Aragonese Light Horse | Mounted Sergeants | shared unit |
| Professional | Medium Swords | Aragonese Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Aragonese Heavy Polearms | Halberd Militia | shared unit |
| Professional | Medium Pikes | Aragonese Light Spears (Long Spear Militia) | Long Spear Militia | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Aragonese Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Aragonese Archers | Levy Archers | shared unit |
| Professional | Medium Mounted Ranged (opt) | Aragonese Mounted Crossbows | Mounted Crossbowmen | shared unit |
| Elite | Elite Archers or Crossbows | Aragonese Crossbows (Crossbow Militia) | Crossbow Militia | unarmoured missile; shared unit |
| Elite | Heavy Swords | Aragonese Heavy Swords | Dismounted Mailed Knights | shared unit |
| Elite | Heavy Spearmen | Aragonese Heavy Spears | Armored Sergeants | shared unit |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Aragonese Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Aragonese Heavy Lancers | Feudal Knights | shared unit |

### Bulgaria (Bulgarian) - Bulgaria

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Bulgarian Light Spears | Militia Spearmen | shared unit |
| Militia | Light Halberdiers (opt) | Bulgarian Light Spears | Militia Spearmen | same model as Bulgarian Light Spears, given a halberd; shared unit |
| Militia | Light Swords | Bulgarian Light Swords | Auxiliary |  |
| Militia | Light Archers | Bulgarian Archers (Levy Archers) | Levy Archers | shared unit |
| Militia | Light Cavalry | Bulgarian Light Horse | Light Cavalry | shared unit |
| Professional | Medium Swords | Bulgarian Heavy Swords II | Royal Foot Knights | heavy swords |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Bulgarian Light Spears | Militia Spearmen | same model as Bulgarian Light Spears, given a halberd; shared unit |
| Professional | Medium Pikes | Bulgarian Light Spears | Militia Spearmen | same model as Bulgarian Light Spears, given a pike; shared unit |
| Professional | Medium Cavalry | Bulgarian Heavy Horse Guard | Royal Guard | reuses the Bulgarian Heavy Horse Guard model at another tier; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Bulgarian Archers | Bulgarian Brigands |  |
| Professional | Medium Mounted Ranged (opt) | Bulgarian Horse Archers | Horsearchers |  |
| Elite | Elite Archers or Crossbows | Bulgarian Archers | Bulgarian Brigands | reuses the Bulgarian Archers model at another tier |
| Elite | Heavy Swords | Bulgarian Heavy Swords I | Bulgarian Heavy Infantry |  |
| Elite | Heavy Spearmen | Bulgarian Medium Spears | Heavy Spearmen | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Bulgarian Heavy Horse Guard | Royal Guard | † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Bulgarian Heavy Lancers | Bulgarian Heavy Cavalry |  |

### Byzantium (Byzantine) - Thrace + Macedonia

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Byzantine Light Spears I | Byzantine Longspearmen |  |
| Militia | Light Halberdiers (opt) | Byzantine Light Spears I | Byzantine Longspearmen | same model as Byzantine Light Spears I, given a halberd |
| Militia | Light Swords | Byzantine Light Swords | Armenian Conscripts |  |
| Militia | Light Archers | Byzantine Archers II | Toxotai |  |
| Militia | Light Cavalry | Byzantine Light Horse | Stratiotae |  |
| Professional | Medium Swords | Byzantine Heavy Swords II | Spartharii tou Vasileos | heavy swords |
| Professional | Medium Spearmen (opt) | Byzantine Medium Spears II | Guard Spearmen | † not recruitable in MEDM |
| Professional | Medium Halberds | Byzantine Light Spears II | Kontarioi | spare spear model given a halberd |
| Professional | Medium Pikes | Byzantine Medium Spears III | Scoutatoi | spare spear model given a pike |
| Professional | Medium Cavalry | Byzantine Heavy Horse Guard | Athanatoi | heavy horse; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Byzantine Archers I | Tagmatic Archers |  |
| Professional | Medium Mounted Ranged (opt) | Byzantine Horse Archers | Skythikon |  |
| Elite | Elite Archers or Crossbows | Byzantine Crossbows | Gasmuli | unarmoured missile |
| Elite | Heavy Swords | Byzantine Heavy Swords I | Scoutatoi Swordsmen |  |
| Elite | Heavy Spearmen | Byzantine Medium Spears I | Contaratoi | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Byzantine Heavy Horse | Pronoiaoi |  |
| Elite | Heavy Cavalry (lances + swords) | Byzantine Heavy Lancers II | Megaloallagitoi |  |

### Cilicia (Cilician) - Cappadocia

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Cilician Light Spears | Armenian Spearmen |  |
| Militia | Light Halberdiers (opt) | Cilician Light Spears | Armenian Spearmen | same model as Cilician Light Spears, given a halberd |
| Militia | Light Swords | Cilician Light Axes | Armenian Infantry | axes/maces |
| Militia | Light Archers | Cilician Archers II | Armenian Archers |  |
| Militia | Light Cavalry | Cilician Light Horse | Ayrudzi Cavalry |  |
| Professional | Medium Swords | Cilician Heavy Swords (Latin Foot Knights) | Latin Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Cilician Light Spears (Kholop Infantry) | Kholop Infantry | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Cilician Light Spears (Militia Spearmen) | Militia Spearmen | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Cilician Light Horse | Ayrudzi Cavalry | reuses the Cilician Light Horse model at another tier |
| Professional | Medium Archers or Crossbows | Cilician Archers I | Archer Militia |  |
| Professional | Medium Mounted Ranged (opt) | Cilician Javelin Horse | Aspatak Skirmishers |  |
| Elite | Elite Archers or Crossbows | Cilician Crossbows | Latin Crossbowmen | unarmoured missile; shared unit |
| Elite | Heavy Swords | Cilician Heavy Swords | Heavy Cilician Swordsmen |  |
| Elite | Heavy Spearmen | Cilician Medium Spears | Prussian Spearmen | medium spears; shared unit; † not recruitable in MEDM |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Cilician Heavy Lancers II | Nakharar Lancers | lancers without lances |
| Elite | Heavy Cavalry (lances + swords) | Cilician Heavy Lancers I | Dziavori |  |

### Denmark (Danish) - Denmark

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Danish Light Spears | Liðsmenn |  |
| Militia | Light Halberdiers (opt) | Danish Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Danish Heavy Swords | Dismounted Mailed Knights | reuses the Danish Heavy Swords model at another tier; shared unit |
| Militia | Light Archers | Danish Archers (Levy Archers) | Levy Archers | shared unit |
| Militia | Light Cavalry | Danish Light Horse | Scouts |  |
| Professional | Medium Swords | Danish Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Danish Light Spears (Spear Militia) | Spear Militia | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Danish Light Spears (Long Spear Militia) | Long Spear Militia | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Danish Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Danish Archers | Norse Archers |  |
| Professional | Medium Mounted Ranged (opt) | Danish Mounted Crossbows | Mounted Crossbowmen | shared unit |
| Elite | Elite Archers or Crossbows | Danish Crossbows | Latin Crossbowmen | unarmoured missile; shared unit |
| Elite | Heavy Swords | Danish Heavy Swords | Dismounted Mailed Knights | shared unit |
| Elite | Heavy Spearmen | Danish Heavy Spears | Armored Sergeants | shared unit |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Danish Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Danish Heavy Lancers | Viking Karls |  |

### France (French) - Champagne + Burgundy

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | French Light Spears | Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | French Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a halberd; shared unit |
| Militia | Light Swords | French Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | French Crossbows | Latin Crossbowmen | shared unit |
| Militia | Light Cavalry | French Light Horse | Mounted Sergeants | shared unit |
| Professional | Medium Swords | French Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | French Heavy Polearms | Voulge Militia |  |
| Professional | Medium Pikes | French Light Spears (Long Spear Militia) | Long Spear Militia | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | French Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | French Archers | Levy Archers | shared unit |
| Professional | Medium Mounted Ranged (opt) | — |  | none (optional) |
| Elite | Elite Archers or Crossbows | French Crossbows (Crossbow Militia) | Crossbow Militia | unarmoured missile; shared unit |
| Elite | Heavy Swords | French Heavy Swords | Dismounted Mailed Knights | shared unit |
| Elite | Heavy Spearmen | French Heavy Spears | Armored Sergeants | shared unit |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | French Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | French Heavy Lancers | Noble Knights |  |

### Georgia (Georgian) - Georgia

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Georgian Light Spears | Kartlian Spearmen |  |
| Militia | Light Halberdiers (opt) | Georgian Light Spears | Kartlian Spearmen | same model as Georgian Light Spears, given a halberd |
| Militia | Light Swords | Georgian Light Axes | Svan Infantry | axes/maces |
| Militia | Light Archers | Georgian Archers II | Monaspa Infantry |  |
| Militia | Light Cavalry | Georgian Light Horse | Msakhureuli Cavalry |  |
| Professional | Medium Swords | Georgian Heavy Swords II | Khevsur Heavy Swordsmen | heavy swords |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Georgian Light Spears | Kartlian Spearmen | same model as Georgian Light Spears, given a halberd |
| Professional | Medium Pikes | Georgian Light Spears | Kartlian Spearmen | same model as Georgian Light Spears, given a pike |
| Professional | Medium Cavalry | Georgian Heavy Horse Guard | Royal Monaspa Guard | reuses the Georgian Heavy Horse Guard model at another tier; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Georgian Archers I | Metsikhovne Archers |  |
| Professional | Medium Mounted Ranged (opt) | Georgian Horse Archers | Kipchak Horse Archers | shared unit |
| Elite | Elite Archers or Crossbows | Georgian Archers III | Svanian Hunters | unarmoured missile |
| Elite | Heavy Swords | Georgian Heavy Swords I | Dismounted Tadzreuli |  |
| Elite | Heavy Spearmen | Georgian Medium Spears | Metiskhovne Spearmen | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Georgian Heavy Horse Guard | Royal Monaspa Guard | † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Georgian Heavy Lancers I | Aznauri Nobles |  |

### HRE (Imperial) - Franconia + Swabia

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Imperial Light Spears | Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | Imperial Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Imperial Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | Imperial Crossbows | Latin Crossbowmen | shared unit |
| Militia | Light Cavalry | Imperial Light Horse | Mounted Sergeants | shared unit |
| Professional | Medium Swords | Imperial Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | Imperial Medium Spears | Prussian Spearmen | shared unit; † not recruitable in MEDM |
| Professional | Medium Halberds | Imperial Heavy Polearms | Halberd Militia | shared unit |
| Professional | Medium Pikes | Imperial Light Spears (Long Spear Militia) | Long Spear Militia | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Imperial Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Imperial Archers | Levy Archers | shared unit |
| Professional | Medium Mounted Ranged (opt) | Imperial Mounted Crossbows | Mounted Crossbowmen | shared unit |
| Elite | Elite Archers or Crossbows | Imperial Crossbows (Crossbow Militia) | Crossbow Militia | unarmoured missile; shared unit |
| Elite | Heavy Swords | Imperial Heavy Swords | Dismounted Mailed Knights | shared unit |
| Elite | Heavy Spearmen | Imperial Heavy Spears | Armored Sergeants | shared unit |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Imperial Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Imperial Heavy Lancers | Imperial Knights |  |

### Hungary (Hungarian) - Hungary

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Hungarian Light Spears | Magyar Light Spearmen |  |
| Militia | Light Halberdiers (opt) | Hungarian Light Spears | Magyar Light Spearmen | same model as Hungarian Light Spears, given a halberd |
| Militia | Light Swords | Hungarian Light Swords | Hungarian Infantry |  |
| Militia | Light Archers | Hungarian Archers (Levy Archers) | Levy Archers | shared unit |
| Militia | Light Cavalry | Hungarian Horse Archers | Magyar Noble Horsemen | mounted skirmishers |
| Professional | Medium Swords | Hungarian Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | Hungarian Medium Spears (Prussian Spearmen) | Prussian Spearmen | shared unit; † not recruitable in MEDM |
| Professional | Medium Halberds | Hungarian Light Spears (Spear Militia) | Spear Militia | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Hungarian Light Spears (Sergeant Spearmen) | Sergeant Spearmen | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Hungarian Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Hungarian Archers | Székely Foot Archers |  |
| Professional | Medium Mounted Ranged (opt) | — |  | none (optional) |
| Elite | Elite Archers or Crossbows | Hungarian Crossbows | Latin Crossbowmen | unarmoured missile; shared unit |
| Elite | Heavy Swords | Hungarian Heavy Swords | Dismounted Mailed Knights | shared unit |
| Elite | Heavy Spearmen | Hungarian Medium Spears | Hungarian Heavy Sergeants | medium spears; † not recruitable in MEDM |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Hungarian Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Hungarian Heavy Lancers | Magyar Cavalry |  |

### Jerusalem (Outremer) - Judea

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Outremer Light Spears | Peasant Infantry | shared unit |
| Militia | Light Halberdiers (opt) | Outremer Light Spears | Peasant Infantry | same model as Outremer Light Spears, given a halberd; shared unit |
| Militia | Light Swords | Outremer Light Swords | Outremer Swordsmen |  |
| Militia | Light Archers | Outremer Crossbows | Latin Crossbowmen | shared unit |
| Militia | Light Cavalry | Outremer Light Horse | Mounted Sergeants | shared unit |
| Professional | Medium Swords | Outremer Heavy Swords II | Foot Knights of Jerusalem | heavy swords |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Outremer Light Spears (Sergeant Spearmen) | Sergeant Spearmen | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Outremer Light Spears | Peasant Infantry | same model as Outremer Light Spears, given a pike; shared unit |
| Professional | Medium Cavalry | Outremer Noble Court | General's Bodyguard | reuses the Outremer Noble Court model at another tier; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Outremer Archers | Levy Archers | shared unit |
| Professional | Medium Mounted Ranged (opt) | — |  | none (optional) |
| Elite | Elite Archers or Crossbows | Outremer Crossbows (Crossbow Militia) | Crossbow Militia | unarmoured missile; shared unit |
| Elite | Heavy Swords | Outremer Heavy Swords I | Foot Knights of Antioch |  |
| Elite | Heavy Spearmen | Outremer Medium Spears | Jerusalem Guard | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Outremer Noble Court | General's Bodyguard | shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Outremer Heavy Lancers I | Knights of Jerusalem |  |

### Khwarazm (Khwarazmian) - Khorezm + Transoxiana

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Khwarazmian Light Spears I | Khwarazmian Neyzehdaran |  |
| Militia | Light Halberdiers (opt) | Khwarazmian Light Spears I | Khwarazmian Neyzehdaran | same model as Khwarazmian Light Spears I, given a halberd |
| Militia | Light Swords | Khwarazmian Light Swords | Khwarazmian Infantry |  |
| Militia | Light Archers | Khwarazmian Archers II | Khwarazmian Tribal Archers |  |
| Militia | Light Cavalry | Khwarazmian Light Horse | Tribal Turkoman Cavalry |  |
| Professional | Medium Swords | Khwarazmian Heavy Axes | Baltaci | heavy axes/maces |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Khwarazmian Light Spears II | Turkish Spearmen | spare spear model given a halberd |
| Professional | Medium Pikes | Khwarazmian Light Spears | Kholop Infantry | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Khwarazmian Light Horse (Aldari) | Aldari | light horse; shared unit; † not recruitable in MEDM |
| Professional | Medium Archers or Crossbows | Khwarazmian Archers I | Khwarazmian Guard Archers |  |
| Professional | Medium Mounted Ranged (opt) | Khwarazmian Horse Archers | Sipahi Horse Archers |  |
| Elite | Elite Archers or Crossbows | Khwarazmian Archers I | Khwarazmian Guard Archers | reuses the Khwarazmian Archers I model at another tier |
| Elite | Heavy Swords | Khwarazmian Heavy Swords | Askar-i Khass |  |
| Elite | Heavy Spearmen | Khwarazmian Light Spears I | Khwarazmian Neyzehdaran | reuses the Khwarazmian Light Spears I model at another tier |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Khwarazmian Heavy Horse I | Khwarazmian Elite Savaran |  |
| Elite | Heavy Cavalry (lances + swords) | Khwarazmian Heavy Lancers | Khwarazmian Ghulams |  |

### Kievan Rus (Kievan) - Ukraine

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Kievan Light Spears | Rus Spear Militia |  |
| Militia | Light Halberdiers (opt) | Kievan Light Spears | Rus Spear Militia | same model as Kievan Light Spears, given a halberd |
| Militia | Light Swords | Kievan Light Axes | Junior Militia | axes/maces; shared unit |
| Militia | Light Archers | Kievan Archers | Luchniki Foot Soldiers | shared unit |
| Militia | Light Cavalry | Kievan Light Horse | Light Cavalry | shared unit |
| Professional | Medium Swords | Kievan Medium Axes | Posad Warriors | axes/maces; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Kievan Light Spears | Rus Spear Militia | same model as Kievan Light Spears, given a halberd |
| Professional | Medium Pikes | Kievan Light Spears | Rus Spear Militia | same model as Kievan Light Spears, given a pike |
| Professional | Medium Cavalry | Kievan Heavy Horse | Heavy Boyars | heavy horse; shared unit |
| Professional | Medium Archers or Crossbows | Kievan Crossbows | Crossbow Militia | shared unit |
| Professional | Medium Mounted Ranged (opt) | Kievan Horse Archers | Mercenary Bashkir cavalry | † not recruitable in MEDM |
| Elite | Elite Archers or Crossbows | Kievan Archers (Slav Archers) | Slav Archers | unarmoured missile; shared unit |
| Elite | Heavy Swords | Kievan Heavy Axes | Scandinavian Guard | axes/maces/greatswords |
| Elite | Heavy Spearmen | Kievan Medium Spears | Kievan Palace Guard | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Kievan Heavy Horse Guard | Knyaz Guard | † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Kievan Heavy Lancers | Druzhina | shared unit |

### Kipchaks (Kipchak) - Wild Fields + Crimea

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Kipchak Light Spears I | Kosog Spearmen |  |
| Militia | Light Halberdiers (opt) | Kipchak Light Spears I | Kosog Spearmen | same model as Kipchak Light Spears I, given a halberd |
| Militia | Light Swords | Kipchak Light Swords | Slavic Border Raiders |  |
| Militia | Light Archers | Kipchak Archers II | Cuman Noble Infantry |  |
| Militia | Light Cavalry | Kipchak Light Horse | Cuman Lancers |  |
| Professional | Medium Swords | Kipchak Heavy Axes | Cuman Heavy Infantry | heavy axes/maces |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Kipchak Light Spears II | Slavic Spearmen | spare spear model given a halberd |
| Professional | Medium Pikes | Kipchak Light Spears I | Kosog Spearmen | same model as Kipchak Light Spears I, given a pike |
| Professional | Medium Cavalry | Kipchak Light Horse (Aldari) | Aldari | light horse; shared unit; † not recruitable in MEDM |
| Professional | Medium Archers or Crossbows | Kipchak Archers I | Cuman Light Archers |  |
| Professional | Medium Mounted Ranged (opt) | Kipchak Horse Archers | Bek’s Riders |  |
| Elite | Elite Archers or Crossbows | Kipchak Archers I | Cuman Light Archers | reuses the Kipchak Archers I model at another tier |
| Elite | Heavy Swords | Kipchak Heavy Swords | Druzhina Mercenaries |  |
| Elite | Heavy Spearmen | Kipchak Medium Spears | Heavy Foot Lancers | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Kipchak Heavy Horse Guard | Khagan Bodyguards | † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Kipchak Heavy Lancers | Bekh Druzhina |  |

### León-Castile (Castilian) - Leon

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Castilian Light Spears | Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | Castilian Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Castilian Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | Castilian Crossbows | Latin Crossbowmen | shared unit |
| Militia | Light Cavalry | Castilian Mounted Crossbows | Mounted Crossbowmen | mounted skirmishers; shared unit |
| Professional | Medium Swords | Castilian Heavy Swords (Dismounted Mailed Knights) | Dismounted Mailed Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Castilian Heavy Polearms | Halberd Militia | shared unit |
| Professional | Medium Pikes | Castilian Light Spears (Long Spear Militia) | Long Spear Militia | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Castilian Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Castilian Archers | Levy Archers | shared unit |
| Professional | Medium Mounted Ranged (opt) | Castilian Javelin Horse | Jinetes | shared unit |
| Elite | Elite Archers or Crossbows | Castilian Crossbows (Crossbow Militia) | Crossbow Militia | unarmoured missile; shared unit |
| Elite | Heavy Swords | Castilian Heavy Swords | Foot Knights of Santiago |  |
| Elite | Heavy Spearmen | Castilian Medium Spears | Sergeants of the Order of Santiago | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Castilian Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Castilian Heavy Lancers | Knights of Santiago |  |

### Lithuania (Lithuanian) - Lithuania

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Lithuanian Light Spears | Baltic Spearmen |  |
| Militia | Light Halberdiers (opt) | Lithuanian Light Spears (Kholop Infantry) | Kholop Infantry | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Lithuanian Light Axes | Lithuanian Axemen | axes/maces |
| Militia | Light Archers | Lithuanian Archers (Levy Archers) | Levy Archers | shared unit |
| Militia | Light Cavalry | Lithuanian Light Horse | Ducal Cavalry |  |
| Professional | Medium Swords | Lithuanian Heavy Swords II | Lithuanian Regular Swordsmen | heavy swords |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Lithuanian Medium Spears II | Lithuanian Regular Spearmen | spare spear model given a halberd |
| Professional | Medium Pikes | Lithuanian Light Spears (Spear Militia) | Spear Militia | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Lithuanian Heavy Horse II | Lithuanian Noble Cavalry | heavy horse |
| Professional | Medium Archers or Crossbows | Lithuanian Archers | Ruthenian Archers |  |
| Professional | Medium Mounted Ranged (opt) | Lithuanian Javelin Horse | Noble Sons Cavalry |  |
| Elite | Elite Archers or Crossbows | Lithuanian Crossbows | Crossbow Militia | unarmoured missile; shared unit |
| Elite | Heavy Swords | Lithuanian Heavy Swords I | Lithuanian Noble infantry |  |
| Elite | Heavy Spearmen | Lithuanian Medium Spears I | Followers of Perkunas | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Lithuanian Heavy Horse I | Dievas' Guard |  |
| Elite | Heavy Cavalry (lances + swords) | Lithuanian Heavy Lancers | Lithuanian Regular Cavalry |  |

### Milan (Milanese) - Lombardy

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Milanese Light Spears | Long Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | Milanese Light Spears (Urban Spear Militia) | Urban Spear Militia | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Milanese Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | Milanese Archers | Levy Archers | shared unit |
| Militia | Light Cavalry | Milanese Light Horse | Mounted Sergeants | shared unit |
| Professional | Medium Swords | Milanese Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Milanese Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Milanese Light Spears (Sergeant Spearmen) | Sergeant Spearmen | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Milanese Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Milanese Crossbows | Lombard Pavise Crossbowmen |  |
| Professional | Medium Mounted Ranged (opt) | Milanese Mounted Crossbows | Mounted Crossbowmen | shared unit |
| Elite | Elite Archers or Crossbows | Milanese Crossbows (Latin Crossbowmen) | Latin Crossbowmen | unarmoured missile; shared unit |
| Elite | Heavy Swords | Milanese Heavy Swords | Dismounted Mailed Knights | shared unit |
| Elite | Heavy Spearmen | Milanese Heavy Spears | Armored Sergeants | shared unit |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Milanese Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Milanese Heavy Lancers | Feudal Knights | shared unit |

### Norway (Norse) - Norway

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Norse Light Spears | Landevearnmenn |  |
| Militia | Light Halberdiers (opt) | Norse Light Spears | Landevearnmenn | same model as Norse Light Spears, given a halberd |
| Militia | Light Swords | Norse Heavy Swords | King's Hirdsmen | reuses the Norse Heavy Swords model at another tier |
| Militia | Light Archers | Norse Crossbows II | Skjoldborgs Crossbowmen | † not recruitable in MEDM |
| Militia | Light Cavalry | Norse Javelin Horse | Svenner | mounted skirmishers |
| Professional | Medium Swords | Norse Heavy Axes I | Atgeirmenn | heavy axes/maces |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Norse Light Spears (Kholop Infantry) | Kholop Infantry | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Norse Light Spears | Landevearnmenn | same model as Norse Light Spears, given a pike |
| Professional | Medium Cavalry | — |  | nothing suitable |
| Professional | Medium Archers or Crossbows | Norse Crossbows I | Landvarnarmenn Crossbows |  |
| Professional | Medium Mounted Ranged (opt) | — |  | none (optional) |
| Elite | Elite Archers or Crossbows | Norse Archers | Levy Archers | unarmoured missile; shared unit |
| Elite | Heavy Swords | Norse Heavy Swords | King's Hirdsmen |  |
| Elite | Heavy Spearmen | Norse Medium Spears | Skjöldborgsmenn | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Norse Heavy Lancers | Huscarls | reuses the Norse Heavy Lancers model at another tier |
| Elite | Heavy Cavalry (lances + swords) | Norse Heavy Lancers | Huscarls |  |

### Portugal (Portuguese) - Portugal

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Portuguese Light Spears | Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | Portuguese Light Spears (Sergeant Spearmen) | Sergeant Spearmen | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Portuguese Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | Portuguese Crossbows | Latin Crossbowmen | shared unit |
| Militia | Light Cavalry | Portuguese Mounted Crossbows | Mounted Crossbowmen | mounted skirmishers; shared unit |
| Professional | Medium Swords | Portuguese Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Portuguese Light Spears (Long Spear Militia) | Long Spear Militia | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Portuguese Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Portuguese Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Portuguese Archers | Levy Archers | shared unit |
| Professional | Medium Mounted Ranged (opt) | Portuguese Javelin Horse | Jinetes | shared unit |
| Elite | Elite Archers or Crossbows | Portuguese Crossbows (Crossbow Militia) | Crossbow Militia | unarmoured missile; shared unit |
| Elite | Heavy Swords | Portuguese Heavy Swords | Dismounted Mailed Knights | shared unit |
| Elite | Heavy Spearmen | Portuguese Light Spears | Spear Militia | reuses the Portuguese Light Spears model at another tier; shared unit |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Portuguese Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Portuguese Heavy Lancers | Feudal Knights | shared unit |

### Pskov (Pskovian) - Novgorod

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Pskovian Light Spears | Slavic Spear Militia |  |
| Militia | Light Halberdiers (opt) | Pskovian Light Spears | Slavic Spear Militia | same model as Pskovian Light Spears, given a halberd |
| Militia | Light Swords | Pskovian Light Axes | Junior Militia | axes/maces; shared unit |
| Militia | Light Archers | Pskovian Archers | Luchniki Foot Soldiers | shared unit |
| Militia | Light Cavalry | Pskovian Light Horse | Light Cavalry | shared unit |
| Professional | Medium Swords | Pskovian Medium Axes | Militia Axemen | axes/maces |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Pskovian Light Spears (Kholop Infantry) | Kholop Infantry | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Pskovian Light Spears | Slavic Spear Militia | same model as Pskovian Light Spears, given a pike |
| Professional | Medium Cavalry | Pskovian Heavy Horse (Senior mounted militia) | Senior mounted militia | heavy horse; shared unit |
| Professional | Medium Archers or Crossbows | Pskovian Crossbows | Crossbow Militia | shared unit |
| Professional | Medium Mounted Ranged (opt) | Pskovian Horse Archers | Luchniki | shared unit |
| Elite | Elite Archers or Crossbows | Pskovian Archers (Slav Archers) | Slav Archers | unarmoured missile; shared unit |
| Elite | Heavy Swords | Pskovian Heavy Swords | Foot Druzhina |  |
| Elite | Heavy Spearmen | Pskovian Medium Spears | Novgorod Home Guard | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Pskovian Heavy Horse | Heavy Boyars | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Pskovian Heavy Lancers | Druzhina | shared unit |

### Scotland (Scottish) - Scotland

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Scottish Light Spears | Scots Spearmen |  |
| Militia | Light Halberdiers (opt) | Scottish Light Spears (Spear Militia) | Spear Militia | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Scottish Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | Scottish Archers (Levy Archers) | Levy Archers | shared unit |
| Militia | Light Cavalry | Scottish Light Horse | Border Horse |  |
| Professional | Medium Swords | Scottish Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Scottish Heavy Polearms | Halberd Militia | shared unit |
| Professional | Medium Pikes | Scottish Pikes | Scots Pikemen |  |
| Professional | Medium Cavalry | Scottish Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Scottish Archers | Noble Highland Archers |  |
| Professional | Medium Mounted Ranged (opt) | — |  | none (optional) |
| Elite | Elite Archers or Crossbows | Scottish Crossbows | Latin Crossbowmen | unarmoured missile; shared unit |
| Elite | Heavy Swords | Scottish Heavy Swords | Dismounted Mailed Knights | shared unit |
| Elite | Heavy Spearmen | Scottish Light Spears | Scots Spearmen | reuses the Scottish Light Spears model at another tier |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Scottish Heavy Horse | Merchant Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Scottish Heavy Lancers | Feudal Knights | shared unit |

### Serbia (Serbian) - Serbia

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Serbian Light Spears | Serbian Spearmen |  |
| Militia | Light Halberdiers (opt) | Serbian Light Spears | Serbian Spearmen | same model as Serbian Light Spears, given a halberd |
| Militia | Light Swords | Serbian Light Axes | Northern Axemen Militia | axes/maces |
| Militia | Light Archers | Serbian Archers (Levy Archers) | Levy Archers | shared unit |
| Militia | Light Cavalry | Serbian Light Horse II | Vlastelcici |  |
| Professional | Medium Swords | Serbian Heavy Axes | Vlastela Guard | heavy axes/maces |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Serbian Light Spears (Spear Militia) | Spear Militia | spare spear model given a halberd; shared unit |
| Professional | Medium Pikes | Serbian Light Spears | Serbian Spearmen | same model as Serbian Light Spears, given a pike |
| Professional | Medium Cavalry | Serbian Light Horse I | Albanian Cavalry | light horse; † not recruitable in MEDM |
| Professional | Medium Archers or Crossbows | Serbian Archers | Bashtinik Archers |  |
| Professional | Medium Mounted Ranged (opt) | Serbian Javelin Horse | Mounted Acritae |  |
| Elite | Elite Archers or Crossbows | Serbian Archers | Bashtinik Archers | reuses the Serbian Archers model at another tier |
| Elite | Heavy Swords | Serbian Heavy Swords | Dismounted Serbian Knights |  |
| Elite | Heavy Spearmen | Serbian Medium Spears | Bashtinik Voynic | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Serbian Noble Court | General's Bodyguard | shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Serbian Heavy Lancers I | Serbian Knights |  |

### Sicily (Sicilian) - Sicily

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Sicilian Light Spears | Long Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | Sicilian Light Spears (Sergeant Spearmen) | Sergeant Spearmen | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Sicilian Light Swords | Sergeant Swordsmen | shared unit |
| Militia | Light Archers | Sicilian Crossbows | Mercenary Pavise Crossbowmen | † not recruitable in MEDM |
| Militia | Light Cavalry | Sicilian Light Horse | Mounted Sergeants | shared unit |
| Professional | Medium Swords | Sicilian Heavy Swords (Dismounted Mailed Knights) | Dismounted Mailed Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Sicilian Heavy Polearms | Halberd Militia | shared unit |
| Professional | Medium Pikes | Sicilian Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Sicilian Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Sicilian Archers | Muslim Archers |  |
| Professional | Medium Mounted Ranged (opt) | Sicilian Mounted Crossbows | Mounted Crossbowmen | shared unit |
| Elite | Elite Archers or Crossbows | Sicilian Archers (Levy Archers) | Levy Archers | unarmoured missile; shared unit |
| Elite | Heavy Swords | Sicilian Heavy Swords | Sicilio-Norman Foot Knights |  |
| Elite | Heavy Spearmen | Sicilian Heavy Spears | Armored Sergeants | shared unit |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Sicilian Heavy Horse | Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Sicilian Heavy Lancers | Sicilio-Norman Knights |  |

### Toulouse (Toulousian) - Occitania

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Toulousian Light Spears II | Milice de Toulouse |  |
| Militia | Light Halberdiers (opt) | Toulousian Light Spears II | Milice de Toulouse | same model as Toulousian Light Spears II, given a halberd |
| Militia | Light Swords | Toulousian Light Axes | Toulousain Footmen | axes/maces |
| Militia | Light Archers | Toulousian Crossbows | Toulousain Crossbowmen |  |
| Militia | Light Cavalry | Toulousian Light Horse | Toulousain Horsemen |  |
| Professional | Medium Swords | Toulousian Heavy Swords II | Dismounted Comital Knights | heavy swords |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Toulousian Light Spears III | Toulousain Spear Sergeants | spare spear model given a halberd |
| Professional | Medium Pikes | Toulousian Light Spears I | Garrison Sergeants | spare spear model given a pike; † not recruitable in MEDM |
| Professional | Medium Cavalry | Toulousian Heavy Horse Guard | Comital Knights of Toulouse | reuses the Toulousian Heavy Horse Guard model at another tier; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Toulousian Archers | Basque Archers |  |
| Professional | Medium Mounted Ranged (opt) | Toulousian Mounted Crossbows | Mounted Crossbowmen | shared unit |
| Elite | Elite Archers or Crossbows | Toulousian Archers (Levy Archers) | Levy Archers | unarmoured missile; shared unit |
| Elite | Heavy Swords | Toulousian Heavy Swords I | Chevaliers à Pied de Toulouse |  |
| Elite | Heavy Spearmen | Toulousian Medium Spears | Brabançons | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Toulousian Heavy Horse Guard | Comital Knights of Toulouse | † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Toulousian Heavy Lancers I | Chevaliers de Toulouse |  |

### Venice (Venetian) - Dalmatia

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Venetian Light Spears | Long Spear Militia | shared unit |
| Militia | Light Halberdiers (opt) | Venetian Light Spears (Peasant Infantry) | Peasant Infantry | spare spear model given a halberd; shared unit |
| Militia | Light Swords | Venetian Light Swords | Saxon Conscripts | shared unit; † not recruitable in MEDM |
| Militia | Light Archers | Venetian Archers | Levy Archers | shared unit |
| Militia | Light Cavalry | Venetian Light Horse | Mounted Sergeants | shared unit |
| Professional | Medium Swords | Venetian Heavy Swords (Feudal Foot Knights) | Feudal Foot Knights | heavy swords; shared unit |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Venetian Heavy Polearms | Halberd Militia | shared unit |
| Professional | Medium Pikes | Venetian Medium Spears | Lanceri | spare spear model given a pike |
| Professional | Medium Cavalry | Venetian Noble Court | General's Bodyguard | heavy horse; shared unit; † not recruitable in MEDM; MEDM bodyguard |
| Professional | Medium Archers or Crossbows | Venetian Crossbows | Balestrieri |  |
| Professional | Medium Mounted Ranged (opt) | Venetian Mounted Crossbows | Mounted Crossbowmen | shared unit |
| Elite | Elite Archers or Crossbows | Venetian Crossbows (Latin Crossbowmen) | Latin Crossbowmen | unarmoured missile; shared unit |
| Elite | Heavy Swords | Venetian Heavy Swords | Communal Infantry |  |
| Elite | Heavy Spearmen | Venetian Heavy Spears | Armored Sergeants | shared unit |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Venetian Heavy Horse | Cavalry Militia | shared unit |
| Elite | Heavy Cavalry (lances + swords) | Venetian Heavy Lancers | Feudal Knights | shared unit |

### Vladimir-Suzdal (Vladimir) - Muscovy

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Vladimir Light Spears | Garrison Militia | † not recruitable in MEDM |
| Militia | Light Halberdiers (opt) | Vladimir Heavy Spears | Vladimir Posad Guard | same model as Vladimir Heavy Spears, given a halberd |
| Militia | Light Swords | Vladimir Light Axes | Militia Footmen | axes/maces |
| Militia | Light Archers | Vladimir Archers II | Posad Archers |  |
| Militia | Light Cavalry | Vladimir Javelin Horse | Boyar Sons | mounted skirmishers |
| Professional | Medium Swords | Vladimir Heavy Maces | Gridny | heavy axes/maces |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Vladimir Medium Spears | Vladimir Ratniki | spare spear model given a halberd |
| Professional | Medium Pikes | Vladimir Light Spears (Spear Militia) | Spear Militia | spare spear model given a pike; shared unit |
| Professional | Medium Cavalry | Vladimir Heavy Horse | Cavalry Militia | heavy horse; shared unit |
| Professional | Medium Archers or Crossbows | Vladimir Archers I | Junior Druzhina Archers |  |
| Professional | Medium Mounted Ranged (opt) | Vladimir Horse Archers | Junior Mounted Druzhina |  |
| Elite | Elite Archers or Crossbows | Vladimir Archers III | Suzdal Levy Archers | unarmoured missile |
| Elite | Heavy Swords | Vladimir Heavy Swords | Dismounted Druzhina |  |
| Elite | Heavy Spearmen | Vladimir Heavy Spears | Vladimir Posad Guard |  |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Vladimir Heavy Horse Guard | Knyaz's Bodyguard | † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Vladimir Heavy Lancers I | Boyars |  |

### Volga Bulgharia (Volga Bulgar) - Tatarstan

| Tier | Slot | Unit | MEDM source | Note |
|---|---|---|---|---|
| Militia | Light Spearmen | Volga Bulgar Light Spears I | Mari Spearmen |  |
| Militia | Light Halberdiers (opt) | Volga Bulgar Light Spears I | Mari Spearmen | same model as Volga Bulgar Light Spears I, given a halberd |
| Militia | Light Swords | Volga Bulgar Light Swords | Kypchak Light Infantry | shared unit; † not recruitable in MEDM |
| Militia | Light Archers | Volga Bulgar Archers II | Mari Light Archers |  |
| Militia | Light Cavalry | Volga Bulgar Light Horse I | Mari Cavalry |  |
| Professional | Medium Swords | Volga Bulgar Heavy Axes | Ugrian Heavy Axemen | heavy axes/maces |
| Professional | Medium Spearmen (opt) | — |  | none (optional) |
| Professional | Medium Halberds | Volga Bulgar Light Spears II | Urma Spearmen | spare spear model given a halberd |
| Professional | Medium Pikes | Volga Bulgar Light Spears I | Mari Spearmen | same model as Volga Bulgar Light Spears I, given a pike |
| Professional | Medium Cavalry | Volga Bulgar Light Horse II | Urma Regular Cavalry | light horse |
| Professional | Medium Archers or Crossbows | Volga Bulgar Archers I | Burta Infantry |  |
| Professional | Medium Mounted Ranged (opt) | Volga Bulgar Horse Archers | Hashum |  |
| Elite | Elite Archers or Crossbows | Volga Bulgar Heavy Archers | Kaves Infantry |  |
| Elite | Heavy Swords | Volga Bulgar Heavy Swords | Kuvvat Heavy Infantry |  |
| Elite | Heavy Spearmen | Volga Bulgar Medium Spears | Bulgar Armored Spearmen | medium spears |
| Elite | Heavy Halberds (opt) | — |  | none (optional) |
| Elite | Heavy Pikemen (opt) | — |  | none (optional) |
| Elite | Heavy Cavalry (maces or swords) | Volga Bulgar Heavy Horse Guard | Volga Bodyguard | † not recruitable in MEDM; MEDM bodyguard |
| Elite | Heavy Cavalry (lances + swords) | Volga Bulgar Heavy Lancers | Jori Heavy Cavalry |  |

### Roster summary

| Nation | Slots filled (of 19) | Required slots missing | Near-match substitutions |
|---|---|---|---|
| Almohads | 16 | - | 7 |
| Angevin England | 16 | - | 5 |
| Aragon | 16 | - | 5 |
| Bulgaria | 16 | - | 7 |
| Byzantium | 17 | - | 7 |
| Cilicia | 16 | - | 9 |
| Denmark | 16 | - | 7 |
| France | 15 | - | 5 |
| Georgia | 16 | - | 8 |
| HRE | 17 | - | 5 |
| Hungary | 16 | - | 8 |
| Jerusalem | 15 | - | 7 |
| Khwarazm | 16 | - | 7 |
| Kievan Rus | 16 | - | 9 |
| Kipchaks | 16 | - | 7 |
| León-Castile | 16 | - | 7 |
| Lithuania | 16 | - | 8 |
| Milan | 16 | - | 6 |
| Norway | 14 | Medium Cavalry | 9 |
| Portugal | 16 | - | 8 |
| Pskov | 16 | - | 8 |
| Scotland | 15 | - | 5 |
| Serbia | 16 | - | 8 |
| Sicily | 16 | - | 5 |
| Toulouse | 16 | - | 8 |
| Venice | 16 | - | 5 |
| Vladimir-Suzdal | 16 | - | 8 |
| Volga Bulgharia | 16 | - | 6 |

## Parked: Poland (not removed, user has ideas; 10 units only they hold)

| Real Faction | Unit | MEDM source |
|---|---|---|
| Poland | Polish Heavy Swords | Polish Foot Knights |
| Poland | Polish Heavy Axes | Samogitia Heavy Infantry |
| Poland | Polish Medium Spears | Polish Heavy Spearmen |
| Poland | Polish Archers | Baltic Hunters |
| Poland | Polish Javelins | Light Infantry |
| Poland | Polish Heavy Horse | Polish Retainers |
| Poland | Polish Heavy Lancers I | Polish Guard |
| Poland | Polish Heavy Lancers II | Polish Knights |
| Poland | Polish Javelin Horse | Piast Nobles |
| Poland | Polish Mounted Crossbows | Strzelcy |

Parked factions were also taken out of the shared table's holder lists.

## Dropped (user 2026-11-23)

Factions: Abbasids, Ayyubids, Papal States, Rum (Turkey / Middle East / Arabia were eaten by the undead; Papal States: 'need to go').

Units dropped by name (sound random; Nubia / Sudan don't exist in this world):

- Hashashim Mercenaries (Almohads, Volga Bulgharia)
- Kwarizmian Mercenaries (Khwarazm, Volga Bulgharia)
- Makurian Spearmen (Almohads)
- Mutatawwi'a Warriors (Almohads, Volga Bulgharia)
- Nubian Archers (Almohads)
- Nubian Spearmen (Almohads)
- Sudanese Javelinmen (Almohads)
- Sudanese Mercenaries (Almohads)

Shared units dropped as mercenaries / crusade or holy-war levies (user):

- Turkopole Cavalry (Angevin England, Aragon, Byzantium, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, Kievan Rus, León-Castile, Milan, Norway, Pskov, Scotland, Serbia, Sicily, Venice)
- Christian Volunteers (Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Toulouse, Venice)
- Crusader Foot Knights (Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice)
- Crusader Knights (Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice)
- Crusader Militia (Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice)
- Crusader Spearmen (Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice)
- Religious Fanatics (Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice)
- Mercenary Spearmen (Angevin England, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Portugal, Scotland, Sicily, Toulouse, Venice)
- Ghazis (Almohads, Khwarazm, Volga Bulgharia)
- Almogàver Mercenaries (Aragon, Toulouse)

## Parked: knightly orders (11, user 2026-11-23)

| Unit | Role | Factions holding it |
|---|---|---|
| Hospitaller Foot Knights | Heavy Infantry (sword) | Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (15) |
| Hospitaller Mounted Brother-Sergeant | Heavy Cavalry | Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (15) |
| Hospitaller Spearmen | Medium Spearmen | Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (15) |
| Templar Brother-Sergeant Spearmen | Medium Spearmen | Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (15) |
| Templar Men at Arms | Light Infantry (mace) | Angevin England, Aragon, Cilicia, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (15) |
| Dismounted Knights Templar | Heavy Infantry (sword) | Angevin England, Aragon, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (14) |
| Knights Hospitaller | Heavy Cavalry (lance) | Angevin England, Aragon, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (14) |
| Knights Templar | Heavy Cavalry (lance) | Angevin England, Aragon, Denmark, France, HRE, Hungary, Jerusalem, León-Castile, Milan, Norway, Portugal, Scotland, Sicily, Venice (14) |
| Order Sergeants | Medium Spearmen | Angevin England, Aragon, Denmark, France, HRE, Hungary, Jerusalem, Milan, Scotland, Sicily, Venice (11) |
| Teutonic Foot Knights | Heavy Infantry (sword) | Angevin England, Aragon, Denmark, France, HRE, Hungary, Jerusalem, Milan, Scotland, Sicily, Venice (11) |
| Teutonic Knights | Heavy Cavalry (lance) | Angevin England, Aragon, Denmark, France, HRE, Hungary, Jerusalem, Milan, Scotland, Sicily, Venice (11) |
