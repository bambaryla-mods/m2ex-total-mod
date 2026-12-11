# Faction recruitment by escalation tier

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Generated 2026-10-22 from the live SS6.3 data. One file per faction: part 1 = building recruitment by escalation tier, part 2 = mercenaries from descr_mercenaries.txt.

## Escalation tiers

Every `recruit_pool` line above level 1 of its building is gated by an `ESC_*` event counter (`gen_unit_gates.py`); the counter is set when the matching historic event fires. Tier 0 = no gate (building level 1, available from turn 1).

| Tier | Counter | Fires on turn | Event title |
|---|---|---|---|
| 1 | ESC_RUMOURS | 25 | Rumours on the Wind |
| 2 | ESC_WATCHFIRES | 40 | Watchfires on the Border |
| 3 | ESC_ANGMAR | 55 | Shadows in the East |
| 4 | ESC_SCOUTS | 70 | Scouts Return With Grim News |
| 5 | ESC_MORDOR | 85 | Fires in the North-West |
| 6 | ESC_GARRISONS | 100 | Garrisons Doubled |
| 7 | ESC_SVARTA | 115 | Old Grudges, New Wars |
| 8 | ESC_LEVIES | 130 | Levies Called Up |
| 9 | ESC_ISENGARD | 145 | Slaughter of Iberia |
| 10 | ESC_STOCKPILES | 160 | Stockpiles of War |
| 11 | ESC_GOBLINS | 175 | Goblin March Westward |
| 12 | ESC_MACHINES | 190 | Machines of Destruction |
| 13 | ESC_TANARUKK | 205 | Monsters From Icy Waters |
| 14 | ESC_FORGES | 215 | Every Forge Burns |
| 15 | ESC_DOMINION | 240 | Black Armors in the Night |
| 16 | ESC_MOBILISE | 255 | The Realms Mobilise |
| 17 | ESC_ADUNAIM | 280 | Black Tide |
| 18 | ESC_STANDING | 315 | Standing Armies |

Typical ladder (from the gate script): barracks L2-L7 at tiers 3,5,8,11,15,18; castle barracks L2-L5 at 3,5,8,11; equestrian L2-L5 at 3,7,10,14; missiles L2-L4 at 2,7,12; cannon L2-L4 at 6,9,13; siege L2-L3 at 6,10; port L2-L4 at 4,12,17; any other building spreads its levels over 3,5,8,11,15,18.

## Factions

| Faction | Slot | Religion | Recruitable units | Mercenary units |
|---|---|---|---|---|
| [Clans of Lacon-Um](Clans_of_Lacon_Um.md) | norway | dwarves | 16 | 2 |
| [Clans of Uruks](Clans_of_Uruks.md) | england | catholic | 16 | 14 |
| [Commonwealth](Commonwealth.md) | poland | polish | 70 | 79 |
| [Galadhrim (was "Confederacy of City-States of the Noldor")](Galadhrim.md) | denmark | orthodox | 5 | 2 |
| [Mordor (faction removed from the map 2026-12-04)](Removed_Mordor_slot.md) | papal_states | catholic | 3 | 14 |
| [Dawi of Alpen Luin](Dawi_of_Alpen_Luin.md) | hungary | dwarves | 18 | 2 |
| [Dominion of Eldar](Dominion_of_Eldar.md) | egypt | orthodox | 17 | 2 |
| [Dominion of the North](Dominion_of_the_North.md) | teutonic_order | northmen | 19 | 5 |
| [Empire of Adunaim](Empire_of_Adunaim.md) | timurids | islam | 22 | 9 |
| [Europa Individa](Europa_Individa.md) | lithuania | european | 27 | 2 |
| [Federation of Ondonti](Federation_of_Ondonti.md) | portugal | catholic | 8 | 14 |
| [Forest Hordes](Forest_Hordes.md) | kievan_rus | beastmen | 8 | 1 |
| [Goblins](Goblins.md) | hre | catholic | 12 | 14 |
| [Grand Duchy of Arnor](Grand_Duchy_of_Arnor.md) | turks | northmen | 13 | 5 |
| [Hell Host](Hell_Host.md) | daemon | evil | 20 | 52 |
| [Imperium of Man](Imperium_of_Man.md) | jerusalem | imperial | 16 | 1 |
| [Kingdom of Arnor](Kingdom_of_Arnor.md) | byzantium | islam | 17 | 9 |
| [Kingdom of Norgebor](Kingdom_of_Norgebor.md) | moors | dwarves | 15 | 2 |
| [Kingdom of Rohan](Kingdom_of_Rohan.md) | milan | northmen | 21 | 5 |
| [Kingdom of Sindar](Kingdom_of_Sindar.md) | mongols | orthodox | 14 | 2 |
| [Legions of Yrch](Legions_of_Yrch.md) | france | catholic | 14 | 14 |
| [Principality of Dol Amroth](Principality_of_Dol_Amroth.md) | aragon | islam | 23 | 9 |
| [Rebels](Rebels.md) | slave | heretic | 18 | 1 |
| [Republic of Dale](Republic_of_Dale.md) | scotland | northmen | 18 | 5 |
| [Rhûn Khanate](Rh_n_Khanate.md) | venice | rhun | 21 | 4 |
| [Stewardship of Gondor](Stewardship_of_Gondor.md) | sicily | islam | 31 | 9 |
| [Svartalfar](Svartalfar.md) | svarta | dwarves | 24 | 2 |
| [Tanarukk Realms](Tanarukk_Realms.md) | kwarezm | catholic | 12 | 14 |
| [The Undead Scourge](The_Undead_Scourge.md) | cumans | evil | 28 | 52 |
| [Tribes of Harad](Tribes_of_Harad.md) | spain | pagan | 20 | 2 |
| [Tsardom of Thorns](Tsardom_of_Thorns.md) | russia | northmen | 26 | 5 |

## Mercenary pools (regions)

| Pool | Regions |
|---|---|
| Scotland | Inverness, Aberdeen |
| Scotland_Elven | Edinburgh, Argyll, Skye |
| Ireland | Dublin, Galway, Mayo, Wicklow |
| England_Wales_Other | York, Nottingham |
| England_Wales | Caernarvon, London, Exeter, Winchester, Carlisle, Chester |
| Scandinavia | Arhus, Roskilde, Lund |
| Scandinavia_EastEU | Turku |
| Scandinavia_Dwarven | Kalmar |
| Scandinavia_Dwarven_EastEU | Visby |
| Norway | Oslo, Nykoeping, Skara, Uppsala |
| Norway_Other | Bergen, Eikundarsund |
| Russia_EastEU | Novgorod, Moscow, Kiev, Bryansk, Yaroslavl, Pereyaslav, Murom, Kholmogory, Korela, Ustyug |
| Russia_Northmen_EastEU | Smolensk, Oleshe, Polotsk, Chernigov |
| Netherlands | Antwerp, Bruges |
| Netherlands_Other | Groningen |
| Northern_Germany | Stettin, Magdeburg, Frankfurt, Cologne |
| Northern_Germany_Numenor | Hamburg, Wroclaw, Hannover, Mainz, Munster |
| Southern_Germany | Prague, Vienna, Salzburg, Munich, Augsburg, Linz |
| Southern_Germany_Other | Nuremburg, Staufen, Innsbruck |
| Poland_EastEU | Riga, Vilnius, Thorn, Halych, Krakow, Plock, Gniezno, Lodz, Lviv, Vilnius2 |
| Prussia_Northmen_EastEU | Mensk, Zhytomyr |
| Prussia_EastEU | Palanga, Pskov, Hrodna, Reval, Curland |
| Steppes_EastEU | Bulgar, Ryazan, Sarkel, Astrakhan |
| Steppes_Northmen_EastEU | Caffa, Tmutarakan |
| Steppes2_East | Kazan, Jaiksk, Embi, Yelabuga, Perm, Ufa, Saraychik |
| Steppes2_EastEU | Khlynov, Serdobinskaya |
| Steppes2_Northmen_EastEU | Azaq |
| Steppes3_East | Urgench, Khiva, Aral, Dehistan, Sygnak |
| France | Caen, Rennes, Paris, Angers |
| France_Elven | Bordeaux, Toulouse, Marseille, Orleans |
| Burgundy | Metz, Rheims, Dijon, Lyon, Clermont |
| Switzerland | Bern |
| West Balkans | Zara |
| West Balkans_East | Ragusa, Nis |
| West Balkans_EastEU | Esztergom, Zagreb, Belgrade, Bratislava, Sopron, Szeged, Vidin |
| West Balkans_Dwarven_EastEU | Varad |
| East Balkans_Dwarven_EastEU | Baia, Kassa, Munkacs |
| East Balkans_East | Sofia, Scopia |
| East Balkans_EastEU | Brasov, Targoviste |
| Spain_Elven | Leon, Granada, Murcia, Madrid, Braga |
| Spain | Lisbon, Cordoba, Oporto, Salamanca, Silves, Seville |
| Pyrenaes_Other | Toledo |
| Pyrenaes | Pamplona, Zaragoza, Valencia, Barcelona, Palma, Burgos |
| Northern_Italy | Milan, Venice, Genoa, Aquileia, Rimini |
| Northern_Italy_Other | Bologna, Pisa, Rome |
| Sicily | Naples, Palermo, Foggia |
| Sicily_East | Bari, Messina |
| Sicily_Other | Ancona, Syracuse |
| Sardinia | Ajaccio, Cagliari, Bastia, Sassari |
| East_Greece_East | Constantinople, Canakkale, Rhodes, Adrianople, Rodosto |
| East_Greece_Dwarven_East | Iraklion |
| West_Greece_Other_East | Thessalonica, Durazzo |
| West_Greece_East | Arta, Corinth, Athens |
| Anatolia_East | Trebizond, Nicaea, Iconium, Smyrna, Nicosia, Ankara, Isparta |
| Anatolia_Northmen_East | Caesarea, Sinop |
| Armenia_East | Tbilisi, Yerevan, Adana, Diyarbakir, Baku, Tabriz, Kutaisi, Bitlis, Malatya, Derbent, Ardabil |
| Arabia_East | Baghdad, Mosul, Medina, Qarisiya, Basra, Mecca, Al-Mu'miniya, Ahvaz |
| Persia_East | Mashhad, Ray, Isfahan, Shiraz, Sharjah, Gorgan, Konjikala, Yazd, Damghan, Alamut, Kermanshah |
| Persia2_East | Kerman |
| North_Africa | Marrakesh, Algiers, Melilla, Oran |
| North_Africa_Dwarven | Fes |
| North_East_Africa_Numenor | Tunis, Tripoli |
| North_East_Africa | Beleb_el_Anab, Al-Mahdiya |
| North_East_Africa_East | Benghazi |
| Crusaders_Path_East | Damascus, Acre, Jerusalem, Kerak |
| Levant_East | Edessa, Antioch, Aleppo, Tortosa |
| Egypt_East | Gaza, Alexandria, Damietta, Cairo, Al_Aqaba, Tayma |
| Nubia_East | Luxor |
| Poland_Baltic_EastEU | Gdansk |
