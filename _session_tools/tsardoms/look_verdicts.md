# Tsardoms look-battle verdicts (user, 2026-11-28)

In-game display names; EDU type in brackets where it differs.

## Standing rules
- NO hookgunners of any kind (Pavise Hookgunners, Hungarian Hook Gunners, ...).
- Polish units (Polish Knights, Polish Lancers): barely Polish, ignore.
- Foreign OFFICER models/textures from Tsardoms look good: they can be reused (e.g. as officers on our units).

## Look 01-02: Bohemia vs Austria
- Very German (not for Bohemia): Dismounted Bavarian Knights, Landsknecht Halberdiers/Pikemen/Arquebusiers,
  Reislaufer Halberdiers/Pikemen [Swiss Mercenary *]. The 2 blanks were NOT exclusions: Doppelsoldner Swordsmen and
  Bidenhander Men-at-Arms are GOOD (user: "nah these were actually good").
- Other countries, obviously: Burgundian Archers, French Spearmen, Chevaliers Heavy Lancers [French Knights], Flemish Pikemen,
  Croatian Cuirassiers, Lithuanian Bajorai Cavalry [Lithuanian Boyars], Lithuanian Heavy Spearmen.
- Generic: Soldener Polearm Infantry [German Polearm Militia], Fussknecht Long Spearmen [Fussknechte Pikemen],
  German Armoured Halberdiers [Austrian Armoured Halberdiers], Ritter Noble Cavalry [Ritters, Ritters Bodyguards],
  Mounted Crossbowmen.
- Hussite units (Hussite Halberdiers, Hussite Pavise Crossbowmen, Hussite Pavise Gunners): look Hussite, neither German nor Czech.
- Textures change between the two factions: the rest (Bohemian Swordsmen, Royal Bodyguard, Bohemian Archers, Bohemian Flailmen,
  Dienstleute, Pavise Spearmen/Crossbowmen, Mounted Sergeants, Wagon Fort; Austria: Kosezi Axemen, Dismounted Ritter,
  German Bodyguard, Banner of Saint George).

## Look 03: Bavaria vs Hungary
- German Handgunners: generic.
- Macemen [Bohemian Macemen]: strictly Czech.
- Familiares Swordsmen [Croatian Familiares]: kinda generic.
- Croatian Men-at-Arms: generic.
- Armati Heavy Halberdiers [Armati Halberdiers]: Hungarian colours.
- Spadacini Militia, Ronconieri Militia, Hungarian Town Guard, Berrovieri Raider Infantry: kinda lame.
- English Longbowmen: obviously English.
- Doppelsoldner + Bidenhander: good (see Look 01-02).

## Look 04-05: Hungary vs Croatia
- Szekely Archers: works for MILITIA archers.
- Lanzelonghe Militia, Sestieri Pavise Spearmen [Italian Pavise Spearmen]: bleh.
- Transilvanian Vlach Spearmen [hungary Vlach Spearmen]: good FOR TRANSYLVANIA.
- Lanze Spezzate Cavalry, Italian Lesser Knights: good for ITALY, not for Hungary.
- Croatian Banderium in Croatia's texture: looks good.
- Plaiesi Border Riders: Moldovan (user: "plaieti are moldovan i think").
- Serbian Gusars: shockingly Serbian.
- Hungary vs Croatia texture check (modeldb, file hash): of the 64 shared land units, 60 use the SAME texture file for both;
  only 4 differ: Croatian Banderium (x2: unit + bodyguard), Royal Banderium, Mounted Sergeants.
  So a Croatian roster from Tsardoms would look Hungarian except those 4.

## Look 06: Bosnia vs Serbia
- Vlastella Noble Cavalry: a mix of everything.
- Vlach Warriors / Vlach Horsemen: not Bosnian.
- Catalan Knights ("castellan"): not Serbian. Albanian Nobles: not Serbian. German Guard: not Serbian.
- Arvanite Heavy Lancers: Albanian.
- Alforrats ("alforates"): could go to ARAGON (we have the aragon nation, region Zaragoza).
- Serbian roster overall: pretty solid.
- Bosnian units (minus the Vlachs and Vlastella): look fine -> candidates.

## Look 07: Serbia vs Albania
- Albanian roster looks good, apart from the "obviously not Albanian" units. Claude's reading of those (by name/origin, NOT
  confirmed unit by unit): Bastinik Heavy Swordsmen, Puskari Arquebusiers, Vojnici Heavy Spearmen (Serbian); Provencal
  Voulgier Serjeants, Italian Spear Militia (western); Peltastai Javelinmen, Toxotai, Kontaratoi Spearmen (Byzantine);
  Hajduks (Hungarian/Croatian). Kept as Albanian: Albanian Veteran Halberdiers, Tosk Heavy Macemen, Albanian Swordsmen,
  Albanian Heavy Archers, Albanian Archers, Durres Crossbowmen, Mountain Javelinmen, Albanian Spearmen, Albanian Bodyguard,
  Albanian Nobles, + Arvanite Heavy Lancers (from Look 06). (Stradiots dropped in Look 08.)

## Look 08: Albania vs Ragusa
- Petardiers: NO. Stradiots: NO (anywhere).
- Rest of Ragusa: good.

## Look 09-10: Bulgaria vs Wallachia
- Bulgaria: good apart from the non-Bulgarians. Claude's reading (not confirmed unit by unit): Vlach Warriors, Fustasi Long
  Spearmen (Romanian name -> Wallachia), Russian Vityaz Cavalry, Tatar Guard, Tatar Horse Archers, Calarasi Horse Archers
  (Wallachian). Kept: Dvortsova Strazha Halberdiers, Mechenostsi Swordsmen, Zhelezoodezhdnitsi Heavy Macemen, Bulgarian
  Macemen, Selyani Axemen, Streltsi Elite Archers, Bulgarian Infantry, Samostreltsi Heavy Crossbowmen, Vojnuci Javelinmen,
  Bulgarian Hooked Pikemen, Kopienostsi Spearmen, Strazha Spearmen, Bolyars Noble Cavalry (x2), Bulgarian Bodyguards,
  Pridvorni Retainers, Bulgarian Pronoiars, Razuznavachi Light Horsemen.
- Wallachia: good apart from the non-Wallachians: Serbian Gusars, Tatar Horse Archers. Everything else kept.

## Look 11-12: Moldova vs Byzantium, Byzantium vs Venice
- Moldova: surprisingly good, apart from Cossack Marauders (out). (Polish Lancers ignored per standing rule.)
- Byzantium: "looks pretty shit" -> do NOT use Tsardoms Byzantium.
- Venice: looks good, but needs a texture comparison so its units are not repeats of other factions' looks.
  `tex_compare.py venice` (2026-11-28): 14 of its 91 units have a Venice-only look.
  - Venice is the only owner: Arsenalotti Arbalestiers, Arsenalotti Arquebusiers, Excusati Guard, Fanti da Mar, Oltramarini,
    Venetian Colonial Archers, Zaffones Cavalry.
  - Shared unit, Venetian texture: Archibugieri Arquebusiers, Provisionati Pikemen, Rotulari Swordsmen, Sestieri Pavise Spearmen,
    Sforzeschi Knights, Signori Noble Cavalry (x2).
  - The other 77 wear another faction's texture (mostly the Italian or Balkan regional pools).

## Look 13-15: Genoa, Milan, Florence, Naples
- User: Genoa looks cool; Naples and Florence look nice and distinct.
- Units with their own texture (`tex_compare.py`, 2026-11-28). Names marked * have this faction as the only owner.
  - Genoa (12 of 90): Genoese Arbalestiers*, Genoese Condotta Guard*, Genoese Marines*, Genoese Pavise Arbalestiers*,
    Archibugieri Arquebusiers, Berrovieri Raider Cavalry, Berrovieri Raider Infantry, Merchant Cavalry Militia,
    Rotulari Swordsmen, Sestieri Pavise Spearmen, Signori Noble Cavalry x2.
  - Milan (12 of 89): Famiglia Bodyguard x2*, Milanese Provisionati Arquebusiers*, Provisionati Swordsmen*,
    Provisionati Targeteers*, Ronconieri Milanesi*, Merchant Cavalry Militia, Rotulari Swordsmen, Sestieri Pavise Spearmen,
    Sforzeschi Knights, Signori Noble Cavalry x2.
  - Florence (8 of 99): Bargello Guard*, Florentine Citizen Pikemen*, Archibugieri Arquebusiers, Italian Bodyguard,
    Rotulari Swordsmen, Sestieri Pavise Spearmen, Signori Noble Cavalry x2.
  - Naples (6 of 95): Huissiers d'Armes Voulgiers*, Scutiferi Cavalry*, Archibugieri Arquebusiers, Italian Bodyguard,
    Rotulari Swordsmen, Sforzeschi Knights.
- Every Italian nation repaints the same core (Rotulari, Sestieri, Signori, Archibugieri, Sforzeschi), so each nation gets
  its own coloured copy. All the other Italian-pool units look the same everywhere: give each one to a single nation.
- Earlier verdicts still apply: Berrovieri and Sestieri were called "lame"/"bleh" in the Hungary looks.

## Look 16-17: Aragon-Sicily (trinacria) vs Tatars ("Golden Horde")
- Tsardoms "trinacria" is Aragonese Sicily, but it LOOKS Aragonese: give it to our ARAGON nation (Zaragoza), together with the
  Alforrats from Look 06. Own-look units (18 of 90): Alabarderos Guardsmen, Almogavar Archers, Almogavar Long Spearmen,
  Aragonese Bodyguard x2, Aragonese Peones, Catalan Crossbowmen, Catalan Knights, Domanial Men-at-arms, Jinete Skirmishers,
  Mesnaderos Horsemen, Mesnaderos Swordsmen, Rodeleros Swordsmen, Spanish Arquebusiers (all trinacria-only), plus the
  repainted Italian core: Merchant Cavalry Militia, Sestieri Pavise Spearmen, Signori Noble Cavalry x2.
- Tatars: take the Lithuanian and Tatar units "if not repeated".
  - Tatars-only: Bey Heavy Horse Archers, Dismounted Rus Boyars, Kapi Kula Guard Spearmen, Khan's Guard, Kishtim Slaves,
    Mirza Lancers, Nuker Horse Archers, Ruthenian Spearmen, Tatar Light Lancers, Tatar Light Spearmen, Tribal Skirmishers.
  - Shared only with Timurids (dropped by the user), so not repeated in practice: Tatar Foot Archers, Tatar Horse Archers,
    Mongol Heavy Archers, Mongol Assault Infantry, Mongol Arquebusiers.
  - Shared only with Karaman/Aydin (dropped homelands): Tatar Lancers.
  - Lithuanian Bajorai Cavalry and Lithuanian Heavy Spearmen share one texture with Moldova and Bohemia. Bohemia rejected
    them and Moldova doesn't need them, so they are usable ONCE.
  - Repeated, so out: Kipchak Archers and Ruthenian Peasants (regional pool), Cossack Marauders (same as Moldova; Cossacks are out).

## Scope decisions (user, 2026-11-28)
- Do ALL the nations at once.
- Existing nations: prefer SWAPPING the models of their existing units over creating new units.
- Italian/Adriatic realm restructure (user, 2026-11-28, "let's do something fun"):
  - Liguria = Genoa, Pisa, Bastia -> GENOA nation.
  - "Milano" = Milan, Ajaccio -> MILAN nation (existing; model swap).
  - Emilia-Romagna = Venice, Aquileia -> VENICE nation (moves off Dalmatia; existing, model swap).
  - Tuscany = Bologna, Florence -> FLORENCE nation.
  - Lazio = Ancona, Rome, L'Aquila (Rimini_Province) -> PAPAL STATES nation.
  - Southern Italy unchanged -> NAPLES nation.
  - Sicily unchanged, takes RAGUSA = the Ragusan Tsardoms units go to the Sicily NATION (confirmed). The "Ragusa: dropped"
    call above now only means Ragusa is not its own nation.
  - Kosezi Axemen -> HUNGARY.
  - Sardinia: user answered "Sardinia"; Claude reads that as "leave it as is". To confirm.
  - Bavaria: the user wants it as a nation too. Vs Austria, 19 of Bavaria's 89 units wear a different texture (the German set:
    Bidenhander, Dienstleute, German Armoured Halberdiers, German Bodyguard x2, German Handgunners, German Heavy Arbalestiers,
    German Knights, Burg Crossbowmen/Spearmen, Mounted Crossbowmen/Sergeants, Pavise Spearmen/Crossbowmen, Ritter x2,
    + Chevaliers/French Spearmen, which are foreign).
  - DECIDED: Swabia realm becomes BAVARIA (the HRE nation keeps Franconia only). A VLACH nation goes on Transylvania (Brasov, Szeged, Varad).
  - Vlach sources (none used in SS6.3 yet): Tsardoms Vlach Warriors, Transilvanian Vlach Spearmen, Vlach Horsemen; MEDM Vlach
    Javelinmen/Archers/Axemen/Spearmen; CRPFR Transylvanian Peasants; 1648 Wallachian Calarisi.
  - 1648 Croat Cavalry (Kroaten): "pretty based" -> CROATIA. The user could not find the 1648 Croatian Marauders or the
    Wallachian Calarisi in custom battle.
  - User: also yoink the 1648 regiments (Bavarian, Austrian, Bohemian and other regiment foot) that match our regional nations.
    CORRECTION: the user meant LITERALLY the units called "Regiment of Foot", not the named regiments.
    These are 4 types: Pikeniere ("Regiment of Foot pikemen"), Pikeniere r ("Regiment of Foot"), Musketiere
    ("Regiment of Foot musketeers") and Musketiere r ("... musketeers"). The two _r types share one texture set.
    Every 1648 faction has its OWN texture for them (28 colourings). Candidate matches: Austria=hre, Bavaria=portugal,
    Bohemia=mongols (Bohemian Estates), Vlach/Transylvania=siebenbuergen, Aragon=papal_states (Spain), Poland=poland,
    Denmark=denmark, France=france, HRE/Franconia=bayreuth.
    User: "one is pikemen and one is musket" = TWO units per nation, a pike regiment + a musket regiment.
    Claude's pick: Pikeniere + Musketiere, the plainly named types. The _r pair is an alternate look.
    Nations that get the pair: Austria, Bavaria, Bohemia, Vlachs, Aragon, HRE, Denmark, France. NOT Poland.
  - Croatian fallbacks outside Tsardoms: MEDM/CRPFR Croat Axemen; 1648 Croatian Marauders + Croat Cavalry (17th c.).
  - Dalmatia = Zagreb, Zara -> CROATIA nation.
  - Bosnia = Bobovac + Ragusa_Province, with Ragusa RENAMED Dubrovnik -> BOSNIA nation.
  - Lycaonia -> the Turkey (KARAMAN) nation. No rename.
  - Crimea -> TATARS. Today it belongs to the Kipchaks nation, which keeps Wild Fields.
  - Corsica dissolves (Bastia -> Liguria, Ajaccio -> Milano). Lombardy dissolves. Sardinia is left without a nation.
- Romania: ONE Romanian nation on the Moldova realm (Baia, Targoviste, Iasi), drawing on both Wallachian and Moldovan units.
- Ragusa: DROPPED ("the same as other Italians anyway"). Venice stays in Dalmatia.
- Austria: YES, a new Austrian nation on the Austria realm (Vienna, Linz, Innsbruck, Salzburg).
  - Use the German-like units; Banner of Saint George is excluded.
  - Kosezi Axemen are NOT Austrian: they go to Bohemia or Hungary.

## Added without a look battle (user, 2026-11-28)
- Papal States units -> the ROME region. This reverses the 2026-11-23 "Papal States need to go".
  - Lazio realm = Rome, Rimini, Ancona. Rome is Gondor-held at the start and a Europa magna capital; nation = false now.
  - Own look (8 of 87): Cohorta Pontifica Guard and Pontifical Swiss Guard are papal-only. The rest is the repainted Italian
    core: Archibugieri, Italian Bodyguard, Rotulari, Sestieri, Signori x2.
- Karaman units -> the TURKEY region. This bends the 2026-11-23 homeland rule ("Turkey was eaten by the undead"), but after the
  rehome Anatolia is beastmen/rebel/Amroth land, not undead.
  - Karaman = Konya, so the obvious realm is Lycaonia (Iconium + Isparta). Cappadocia (Malatya) is already Cilicia's.
  - Own look (12 of 83, 11 karaman-only): Fityan Braves, Fityan Swordsmen, Igdish Spearmen, Junior Kul Archers,
    Junior Kul Horse Archers x2, Karamanid Candar, Mamluk Cavalry, Senior Kul Guards, Senior Kul Lancers, Thaqlah Axemen,
    + Gonullu Assault Infantry (shared with Aydin only).

## Parked for later texture work (user 2026-11-28: 'park those bavarian generics and other reusers')
Units whose look is shared with another real faction in the source mod (rebel/merc sharing ignored). Kept in the rosters for now.
- Bohemian: Bohemian Archers (also austria, bavaria, hungary); Hussite Halberdiers (also austria, bavaria, hungary, moldova); Hussite Pavise Crossbowmen (also austria, bavaria, hungary, moldova)
- Austrian: Soldener Polearm Infantry (also bavaria, bohemia, switzerland); Doppelsoldner Swordsmen (also bavaria); Landsknecht Halberdiers (also bavaria, bohemia, hungary); Landsknecht Pikemen (also bavaria, bohemia, hungary); Dismounted Bavarian Knights (also bavaria, bohemia, switzerland)
- Romanian: Mosneni Warband (also moldova); Fustasi Long Spearmen (also bulgaria, moldova); Boieri Noble Cavalry (also tatars); Plaiesi Border Riders (also bohemia, hungary, wallachia); Armas Guard (also achaia, albania, austria, aydin...); Voinici Spearmen (also bulgaria, moldova, tatars); Lancieri Pikemen (also moldova)
- Vlach: Szekely Archers (also moldova); Vlach Axemen (no hungary texture, wears merc); Szekely Horse Archers (also moldova); Vlach Archers (no hungary texture, wears merc); Vlach Warriors (also achaia, bulgaria, byzantium, ragusa...); Vlach Horsemen (also achaia, bosnia, bulgaria, byzantium...)
- Albanian: Albanian Archers (also achaia, austria, aydin, bavaria...); Albanian Veteran Halberdiers (also athens); Albanian Nobles (also byzantium, kantakouzenos, naples, ottoman...); Tosk Heavy Macemen (also byzantium, kantakouzenos); Albanian Spearmen (also achaia, austria, aydin, bavaria...); Arvanite Heavy Lancers (also achaia, albania, byzantium, kantakouzenos...)
- Bosnian: Bosnian Bowmen (also achaia, albania, austria, aydin...)
- Croatian: Croatian Spear Militia (also achaia, albania, austria, aydin...); Croatian Bow Militia (also achaia, albania, austria, aydin...); Oklopnici Halberdiers (also bosnia, ragusa); Pike Militia (also ragusa); Laka Konijca Lancers (also bosnia); Croatian Crossbow Militia (also achaia, albania, austria, aydin...); Croat Cavalry (no hre texture, wears merc); Hajduks (also albania, bosnia, bulgaria, moldova...)
- Genoese: Pavesari Crossbowmen (also florence, hungary, milan, naples...); Condotta Pikemen (also achaia, albania, byzantium, florence...); Genoese Pavise Arbalestiers (also achaia); Condottieri Heavy Cavalry (also achaia, albania, florence, milan...)
- Florentine: Doppisoldi Longswordsmen (also milan); Pisan Archers (also genoa); Sienese Pavise Crossbowmen (also genoa, milan, papal_states, venice); Bracceschi Pikemen (also papal_states); Italian Bodyguard (also achaia, hungary, milan, naples...)
- Neapolitan: Guastatori Marauders (also florence, genoa, milan, papal_states...); Italian Lesser Knights (also achaia, austria, bavaria, florence...); Schiopettieri Handgunners (also florence, genoa, hungary, milan...); Italian Mounted Crossbowmen (also florence, genoa, milan, papal_states...); Condotta Handgunners (also achaia, florence, genoa, milan...); Lanze Spezzate Cavalry (also florence, genoa, hungary, milan...); Sforzeschi Knights (also hungary)
- Papal: Serragente Officers (also florence, genoa, milan, naples...); Ronconieri Militia (also florence, genoa, hungary, milan...); Bracceschi Targonieri Spearmen (also florence); Bracceschi Knights (also florence, genoa, hungary, milan...)
- Tatar: Mongol Assault Infantry (also timurids); Tatar Lancers (also aydin, karaman); Tatar Foot Archers (also timurids); Mongol Heavy Archers (also timurids)
- Hungarian: Magyar Foot Archers (also bohemia); Hungarian Pavise Crossbowmen (also bohemia); Royal Banderium (also bohemia); Varjobbagy Castle Spearmen (also bohemia); Hungarian Swordsmen (also bohemia); Armati Heavy Halberdiers (also bohemia); Hungarian Spear Militia (also achaia, albania, austria, aydin...); Clipeati Pavisers (also bohemia)
- Serbian: Serbian Bowmen (also shadow_serbia); Serbian Knights (also achaia, albania, austria, aydin...); Vojnici Heavy Spearmen (also albania, shadow_serbia); Dismounted Serbian Knights (also shadow_serbia); Serbian Halberdiers (also shadow_serbia); Serbian Gusars (also bohemia, hungary, moldova, shadow_serbia...); Serbian Spearmen (also bosnia, shadow_serbia); Krajisnici Axemen (also shadow_serbia); Pronijar Cavalry (also shadow_serbia); Bastinik Heavy Swordsmen (also albania, shadow_serbia); Pronijar Horse Archers (also shadow_serbia)
- Bulgarian: Bolyars Noble Cavalry (also moldova, serbia, shadow_serbia, wallachia); Strazha Spearmen (also achaia, albania, austria, aydin...)
- Aragonese: Almogavar Archers (also achaia, byzantium); Catalan Crossbowmen (also achaia, byzantium); Catalan Knights (also achaia, albania, bulgaria, byzantium...); Rodeleros Swordsmen (also achaia); Mesnaderos Horsemen (also achaia, byzantium); Aragonese Peones (also achaia, byzantium); Mesnaderos Swordsmen (also achaia, byzantium); Jinete Skirmishers (also achaia, byzantium); Alforrats (also achaia, albania, byzantium, kantakouzenos...); Almogavar Long Spearmen (also achaia, byzantium)
- Sicilian: Communal Levy Halberdiers (also croatia)
- Lithuanian: Lithuanian Bajorai Cavalry (also bohemia, moldova); Lithuanian Heavy Spearmen (also bohemia, moldova)
