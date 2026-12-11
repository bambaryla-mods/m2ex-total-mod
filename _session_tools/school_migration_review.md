# School migration review (gen_school_migration.py)

## Recruit lines moved

| Target level | Settlement | Tier | Lines |
|---|---|---|---|
| barracks / town_watch | city town | polonus 1, britonus 1, romanus 1, burgher 1, native 1 | 109 |
| barracks / town_guard | city large_town | polonus 2, britonus 2, romanus 2, burgher 2, native 2 | 79 |
| barracks / city_watch | city city | polonus 3, britonus 3, romanus 3, burgher 3, native 3 | 104 |
| barracks / militia_drill_square | city large_city | polonus 4, britonus 4, romanus 4, burgher 4, native 4 | 119 |
| barracks / militia_barracks | city large_city | polonus 4, britonus 4, romanus 4, burgher 4, native 4 | 119 |
| barracks / army_barracks | city huge_city | polonus 4, britonus 4, romanus 4, burgher 4, native 4 | 119 |
| barracks / royal_armoury | city huge_city | polonus 4, britonus 4, romanus 4, burgher 4, native 4 | 119 |
| siege / ballista_range | city town | polonus 1, britonus 1, romanus 1, burgher 1, native 1 | 5 |
| siege / catapult_range | city large_town | polonus 2, britonus 2, romanus 2, burgher 2, native 2 | 5 |
| siege / siege_works | city city | polonus 3, britonus 3, romanus 3, burgher 3, native 3 | 5 |
| castle_barracks / mustering_hall | castle village | polonus 1, britonus 1, romanus 1, burgher 1, native 1 | 91 |
| castle_barracks / garrison_quarters | castle town | polonus 1, britonus 1, romanus 1, burgher 1, native 1 | 30 |
| castle_barracks / drill_square | castle large_town | polonus 2, britonus 2, romanus 2, burgher 2, native 2 | 54 |
| castle_barracks / barracks | castle city | polonus 3, britonus 3, romanus 3, burgher 3, native 3 | 68 |
| castle_barracks / armoury | castle large_city | polonus 4, britonus 4, romanus 4, burgher 4, native 4 | 72 |
| castle_siege / c_ballista_range | castle large_town | polonus 2, britonus 2, romanus 2, burgher 2, native 2 | 5 |
| castle_siege / c_catapult_range | castle large_town | polonus 2, britonus 2, romanus 2, burgher 2, native 2 | 5 |
| castle_siege / c_siege_works | castle city | polonus 3, britonus 3, romanus 3, burgher 3, native 3 | 5 |
| equestrian / stables | castle town | polonus 1, britonus 1, romanus 1, burgher 1, native 1 | 8 |
| equestrian / knights_stables | castle large_town | polonus 2, britonus 2, romanus 2, burgher 2, native 2 | 11 |
| equestrian / barons_stables | castle city | polonus 3, britonus 3, romanus 3, burgher 3, native 3 | 20 |
| equestrian / earls_stables | castle large_city | polonus 4, britonus 4, romanus 4, burgher 4, native 4 | 30 |
| equestrian / kings_stables | castle large_city | polonus 4, britonus 4, romanus 4, burgher 4, native 4 | 30 |
| missiles / bowyer | castle town | polonus 1, britonus 1, romanus 1, burgher 1, native 1 | 10 |
| missiles / practice_range | castle large_town | polonus 2, britonus 2, romanus 2, burgher 2, native 2 | 14 |
| missiles / archery_range | castle city | polonus 3, britonus 3, romanus 3, burgher 3, native 3 | 16 |

## Core building effects (Commonwealth only)

- core_building / wooden_pallisade (tier 1): slots 4, 12 gated effect lines
- core_building / wooden_wall (tier 1): slots 4, 12 gated effect lines
- core_building / stone_wall (tier 2): slots 5, 12 gated effect lines
- core_building / large_stone_wall (tier 3): slots 6, 12 gated effect lines
- core_building / huge_stone_wall (tier 4): slots 9, 12 gated effect lines
- core_castle_building / motte_and_bailey (tier 1): slots 4, 12 gated effect lines
- core_castle_building / wooden_castle (tier 1): slots 4, 12 gated effect lines
- core_castle_building / castle (tier 2): slots 5, 12 gated effect lines
- core_castle_building / fortress (tier 3): slots 6, 12 gated effect lines
- core_castle_building / citadel (tier 4): slots 9, 12 gated effect lines

## Deleted

- 10 chains (40 levels) from export_descr_buildings.txt
- 16 EDCT triggers: Polonus_school_1, Polonus_school_2, Polonus_school_3, Polonus_school_4, Roman_school_1, Roman_school_2, Roman_school_3, Roman_school_4, Burger_school_1, Burger_school_2, Burger_school_3, Burger_school_4, British_school_1, British_school_2, British_school_3, British_school_4
- 130 text lines from text/export_buildings.txt
- hidden resources now 61 (added: school_polonus, school_romanus, school_britonus, school_burgher, school_native)

## Unit categories (phase 3 boons)

Britonus: gun (guns + artillery). Polonus: cavalry. Romanus: sword (sword & shield infantry). Burgher: basic.
excl = only the Commonwealth owns the unit (cost discount by editing the unit type; otherwise refunded).

| Unit | Kind | Categories | excl | Cost |
|---|---|---|---|---|
| Armored Clergy | cavalry | cavalry | yes | 2250 |
| Arnor Cannon | artillery | gun | yes | 560 |
| Arnor Ribault | artillery | gun | yes | 560 |
| Arnor Rockets | artillery | gun | yes | 560 |
| Arnor Serpentine | artillery | gun | yes | 560 |
| British Empire archers | archer | basic | yes | 300 |
| British Halberdmen | infantry | basic | yes | 300 |
| British Handgunners | infantry | gun, basic | yes | 300 |
| British Swordsmen of Empire | infantry | sword, basic | yes | 300 |
| British Swordsmen of Empire mounted | cavalry | cavalry, basic | yes | 300 |
| Byzantine Guard Archers | archer | - | yes | 3000 |
| Cuirassiers | cavalry | cavalry | yes | 3000 |
| Cuirassiers bg | cavalry | cavalry | yes | 3000 |
| Dismounted Armored Clergy | infantry | - | yes | 2250 |
| Dismounted Armored Clergy bg | infantry | - | yes | 6000 |
| Dismounted Polish Knights | infantry | sword | yes | 6000 |
| Dismounted Polish Nobles | infantry | - | yes | 3600 |
| Dunedain Arquebusier Company | infantry | gun, basic | yes | 690 |
| Dunedain Foot Archers | archer | basic | yes | 225 |
| Dunedain Foot Soldiers A | infantry | sword, basic | yes | 200 |
| Dunedain Foot Soldiers B | infantry | basic | yes | 350 |
| Dunedain Heavy Archers | archer | - | yes | 700 |
| Dunedain Heavy Cavalry A | cavalry | cavalry | yes | 600 |
| Dunedain Heavy Cavalry B | cavalry | cavalry | yes | 950 |
| Dunedain Heavy Infantry A | infantry | - | yes | 500 |
| Dunedain Heavy Infantry B | infantry | sword | yes | 650 |
| Dwarven Archers Mix | infantry | - | yes | 450 |
| Dwarven Crossbowmen Mix | archer | - | yes | 450 |
| Dwarven Guardians Mix | infantry | - | yes | 900 |
| Dwarven Hammerguard Mix | infantry | - | yes | 1100 |
| Dwarven Line Infantry Mix | infantry | - | yes | 550 |
| Dwarven Militia Mix | infantry | basic | yes | 225 |
| Dwarven Shieldwall Mix | infantry | - | yes | 650 |
| Dwarven Spear Militia Mix | infantry | basic | yes | 225 |
| Dwarven Swordguard Mix | infantry | sword | yes | 1000 |
| Dwarven Throwing Guard Mix | infantry | - | yes | 700 |
| Elven Archers | archer | basic | yes | 250 |
| Elven Heavy Archers | archer | - | yes | 800 |
| Elven Heavy Infantry A | infantry | - | yes | 900 |
| Elven Heavy Infantry B | infantry | - | yes | 600 |
| Elven Heavy Infantry C | infantry | sword | yes | 1000 |
| Elven Light Infantry | infantry | basic | yes | 300 |
| Elven Rifle Company | infantry | gun, basic | yes | 1415 |
| Empire Mortar | artillery | gun | yes | 2000 |
| Empire archers | archer | basic | yes | 300 |
| European Archers | archer | - | no | 450 |
| European Arquebusiers | infantry | gun | no | 490 |
| European Axemen | infantry | - | no | 1800 |
| European Cavalry Retainers | cavalry | cavalry | no | 1200 |
| European Crossbowmen | archer | basic | no | 450 |
| European Dismounted Knights | infantry | sword | no | 1800 |
| European Feudal Knights | cavalry | cavalry | no | 1800 |
| European Foot Knights | infantry | sword | no | 1200 |
| European Halberdiers | infantry | - | no | 500 |
| European Horse Archers | cavalry | cavalry | no | 1200 |
| European Landsknecht Pikemen | infantry | - | no | 1800 |
| European Late Arquebusiers | infantry | gun | no | 490 |
| European Levy Archers | archer | basic | no | 200 |
| European Longbowmen | archer | - | no | 1200 |
| European Mailed Knights | cavalry | cavalry | no | 1800 |
| European Men-at-Arms | infantry | sword | no | 300 |
| European Mounted Arquebusiers | cavalry | gun, cavalry | no | 1800 |
| European Mounted Crossbowmen | cavalry | cavalry | no | 1800 |
| European Mounted Sergeants | cavalry | cavalry | no | 500 |
| European Pavise Crossbowmen | archer | basic | no | 750 |
| European Pikemen | infantry | - | no | 500 |
| European Pistoliers | cavalry | gun, cavalry | no | 1800 |
| European Skirmishers | infantry | sword, basic | no | 450 |
| European Spear Militia | infantry | basic | no | 200 |
| European Spearmen | infantry | - | no | 300 |
| European Sword Militia | infantry | sword | no | 200 |
| European Two-Handed Swordsmen | infantry | - | no | 300 |
| Greystokes Cuirassers | infantry | - | yes | 3000 |
| Greystokes Rifles | infantry | gun | yes | 1800 |
| Halberdmen | infantry | basic | yes | 300 |
| Halberdmen Hv | infantry | - | yes | 3000 |
| Handgunners | infantry | gun, basic | yes | 300 |
| Handgunners Hv | infantry | gun | yes | 3000 |
| Heavy Hussars | cavalry | cavalry | yes | 6000 |
| Heavy Hussars bg | cavalry | cavalry | yes | 10000 |
| Kislev Grifon legio | cavalry | cavalry | yes | 2000 |
| Kislev Grifon legio bg | cavalry | cavalry | yes | 2000 |
| Knights of origo | infantry | sword | yes | 2000 |
| Luchniki | archer | - | yes | 1800 |
| Noble Pikemen | infantry | - | yes | 450 |
| Noble Spearmen | infantry | - | yes | 1350 |
| Northmen Bandolets | infantry | gun, basic | yes | 275 |
| Northmen Foot Archers | archer | basic | yes | 300 |
| Northmen Foot Soldiers | infantry | basic | yes | 200 |
| Northmen Heavy Cavalry | cavalry | cavalry | yes | 700 |
| Northmen Heavy Infantry A | infantry | sword | yes | 800 |
| Northmen Heavy Infantry B | infantry | - | yes | 550 |
| Northmen Light Cavalry | cavalry | cavalry | yes | 450 |
| Ostland spearman | infantry | - | yes | 3000 |
| Piechota | infantry | gun, basic | yes | 200 |
| Polish Empire archers | archer | basic | yes | 300 |
| Polish Halberdmen | infantry | basic | yes | 300 |
| Polish Handgunners | infantry | gun, basic | yes | 300 |
| Polish Knights | cavalry | cavalry | yes | 6000 |
| Polish Nobles | cavalry | cavalry | yes | 1350 |
| Polish Swordsmen of Empire | infantry | sword, basic | yes | 300 |
| Polish Swordsmen of Empire mounted | cavalry | cavalry, basic | yes | 300 |
| Pretorian Guard | infantry | sword | yes | 3000 |
| Pretorian Guard bg | infantry | sword | yes | 3000 |
| Privateer Hussars | cavalry | cavalry | yes | 1800 |
| Reiksguard | cavalry | cavalry | yes | 3000 |
| Reiksguard bg | cavalry | cavalry | yes | 3000 |
| Roman Arquebusiers | infantry | gun | yes | 1800 |
| Roman Empire archers | archer | basic | yes | 300 |
| Roman Halberdmen | infantry | basic | yes | 300 |
| Roman Handgunners | infantry | gun, basic | yes | 300 |
| Roman Medieval Praetorian Cavalry | cavalry | cavalry | yes | 3000 |
| Roman Swordsmen of Empire | infantry | sword, basic | yes | 300 |
| Roman Swordsmen of Empire mounted | cavalry | cavalry, basic | yes | 300 |
| Roman legion | infantry | sword | yes | 675 |
| Swordsmen of Empire | infantry | sword, basic | yes | 750 |
| Swordsmen of Empire Hv | infantry | sword | yes | 3000 |
| Swordsmen of Empire mounted | cavalry | cavalry, basic | yes | 1500 |
| Swordsmen of Empire mounted Hv | cavalry | cavalry | yes | 3000 |
| Thunderers | infantry | gun | yes | 650 |
| Triarii | infantry | - | yes | 3000 |
| Veteran Legions | infantry | sword | yes | 3000 |
| dismounted Reiksguard | infantry | sword | yes | 2000 |
| dismounted Reiksguard bg | infantry | sword | yes | 2000 |

## Lines per target level

- **barracks / town_watch** (109): British Empire archers, British Halberdmen, British Handgunners, British Swordsmen of Empire, British Swordsmen of Empire mounted, Cuirassiers bg, Dismounted Armored Clergy bg, Dunedain Arquebusier Company, Dunedain Foot Archers, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Archers, Dunedain Heavy Cavalry A, Dunedain Heavy Cavalry B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Crossbowmen Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Archers, Elven Heavy Archers, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, Empire archers, European Archers, European Arquebusiers, European Axemen, European Cavalry Retainers, European Crossbowmen, European Dismounted Knights, European Feudal Knights, European Foot Knights, European Halberdiers, European Horse Archers, European Landsknecht Pikemen, European Late Arquebusiers, European Levy Archers, European Longbowmen, European Mailed Knights, European Men-at-Arms, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pavise Crossbowmen, European Pikemen, European Pistoliers, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Rifles, Halberdmen, Handgunners, Heavy Hussars bg, Kislev Grifon legio bg, Noble Spearmen, Northmen Bandolets, Northmen Foot Archers, Northmen Foot Soldiers, Northmen Heavy Cavalry, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Northmen Light Cavalry, Piechota, Polish Empire archers, Polish Halberdmen, Polish Handgunners, Polish Swordsmen of Empire, Polish Swordsmen of Empire mounted, Pretorian Guard bg, Reiksguard bg, Roman Empire archers, Roman Halberdmen, Roman Handgunners, Roman Swordsmen of Empire, Roman Swordsmen of Empire mounted, Roman legion, Swordsmen of Empire, Swordsmen of Empire mounted, Thunderers, dismounted Reiksguard bg
- **barracks / town_guard** (79): British Empire archers, British Halberdmen, British Handgunners, British Swordsmen of Empire, British Swordsmen of Empire mounted, Cuirassiers bg, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Archers, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Archers, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Crossbowmen Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Throwing Guard Mix, Elven Archers, Elven Heavy Infantry B, Elven Light Infantry, Elven Rifle Company, Empire archers, European Archers, European Arquebusiers, European Axemen, European Crossbowmen, European Halberdiers, European Late Arquebusiers, European Levy Archers, European Men-at-Arms, European Pavise Crossbowmen, European Pikemen, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Rifles, Halberdmen, Handgunners, Heavy Hussars bg, Kislev Grifon legio bg, Luchniki, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Archers, Northmen Foot Soldiers, Northmen Heavy Infantry B, Ostland spearman, Piechota, Polish Empire archers, Polish Halberdmen, Polish Handgunners, Polish Knights, Polish Nobles, Polish Swordsmen of Empire, Polish Swordsmen of Empire mounted, Pretorian Guard bg, Privateer Hussars, Reiksguard bg, Roman Empire archers, Roman Halberdmen, Roman Handgunners, Roman Swordsmen of Empire, Roman Swordsmen of Empire mounted, Roman legion, Swordsmen of Empire, Swordsmen of Empire mounted, Thunderers, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **barracks / city_watch** (104): Armored Clergy, British Empire archers, British Halberdmen, British Handgunners, British Swordsmen of Empire, British Swordsmen of Empire mounted, Cuirassiers bg, Dismounted Armored Clergy, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Archers, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Archers, Dunedain Heavy Cavalry A, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Crossbowmen Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Archers, Elven Heavy Archers, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, Empire archers, European Archers, European Arquebusiers, European Axemen, European Crossbowmen, European Dismounted Knights, European Foot Knights, European Halberdiers, European Horse Archers, European Late Arquebusiers, European Levy Archers, European Longbowmen, European Men-at-Arms, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pavise Crossbowmen, European Pikemen, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Cuirassers, Greystokes Rifles, Halberdmen, Handgunners, Handgunners Hv, Heavy Hussars bg, Kislev Grifon legio bg, Luchniki, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Archers, Northmen Foot Soldiers, Northmen Heavy Cavalry, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Northmen Light Cavalry, Ostland spearman, Piechota, Polish Empire archers, Polish Halberdmen, Polish Handgunners, Polish Knights, Polish Nobles, Polish Swordsmen of Empire, Polish Swordsmen of Empire mounted, Pretorian Guard bg, Privateer Hussars, Reiksguard, Reiksguard bg, Roman Arquebusiers, Roman Empire archers, Roman Halberdmen, Roman Handgunners, Roman Swordsmen of Empire, Roman Swordsmen of Empire mounted, Roman legion, Swordsmen of Empire, Swordsmen of Empire Hv, Swordsmen of Empire mounted, Thunderers, Triarii, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **barracks / militia_drill_square** (119): Armored Clergy, British Empire archers, British Halberdmen, British Handgunners, British Swordsmen of Empire, British Swordsmen of Empire mounted, Byzantine Guard Archers, Cuirassiers, Cuirassiers bg, Dismounted Armored Clergy, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Archers, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Archers, Dunedain Heavy Cavalry A, Dunedain Heavy Cavalry B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Crossbowmen Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Archers, Elven Heavy Archers, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, Empire archers, European Archers, European Arquebusiers, European Axemen, European Cavalry Retainers, European Crossbowmen, European Dismounted Knights, European Feudal Knights, European Foot Knights, European Halberdiers, European Horse Archers, European Landsknecht Pikemen, European Late Arquebusiers, European Levy Archers, European Longbowmen, European Mailed Knights, European Men-at-Arms, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pavise Crossbowmen, European Pikemen, European Pistoliers, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Cuirassers, Greystokes Rifles, Halberdmen, Halberdmen Hv, Handgunners, Handgunners Hv, Heavy Hussars, Heavy Hussars bg, Kislev Grifon legio, Kislev Grifon legio bg, Knights of origo, Luchniki, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Archers, Northmen Foot Soldiers, Northmen Heavy Cavalry, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Northmen Light Cavalry, Ostland spearman, Piechota, Polish Empire archers, Polish Halberdmen, Polish Handgunners, Polish Knights, Polish Nobles, Polish Swordsmen of Empire, Polish Swordsmen of Empire mounted, Pretorian Guard, Pretorian Guard bg, Privateer Hussars, Reiksguard, Reiksguard bg, Roman Arquebusiers, Roman Empire archers, Roman Halberdmen, Roman Handgunners, Roman Medieval Praetorian Cavalry, Roman Swordsmen of Empire, Roman Swordsmen of Empire mounted, Roman legion, Swordsmen of Empire, Swordsmen of Empire Hv, Swordsmen of Empire mounted, Swordsmen of Empire mounted Hv, Thunderers, Triarii, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **barracks / militia_barracks** (119): Armored Clergy, British Empire archers, British Halberdmen, British Handgunners, British Swordsmen of Empire, British Swordsmen of Empire mounted, Byzantine Guard Archers, Cuirassiers, Cuirassiers bg, Dismounted Armored Clergy, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Archers, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Archers, Dunedain Heavy Cavalry A, Dunedain Heavy Cavalry B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Crossbowmen Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Archers, Elven Heavy Archers, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, Empire archers, European Archers, European Arquebusiers, European Axemen, European Cavalry Retainers, European Crossbowmen, European Dismounted Knights, European Feudal Knights, European Foot Knights, European Halberdiers, European Horse Archers, European Landsknecht Pikemen, European Late Arquebusiers, European Levy Archers, European Longbowmen, European Mailed Knights, European Men-at-Arms, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pavise Crossbowmen, European Pikemen, European Pistoliers, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Cuirassers, Greystokes Rifles, Halberdmen, Halberdmen Hv, Handgunners, Handgunners Hv, Heavy Hussars, Heavy Hussars bg, Kislev Grifon legio, Kislev Grifon legio bg, Knights of origo, Luchniki, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Archers, Northmen Foot Soldiers, Northmen Heavy Cavalry, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Northmen Light Cavalry, Ostland spearman, Piechota, Polish Empire archers, Polish Halberdmen, Polish Handgunners, Polish Knights, Polish Nobles, Polish Swordsmen of Empire, Polish Swordsmen of Empire mounted, Pretorian Guard, Pretorian Guard bg, Privateer Hussars, Reiksguard, Reiksguard bg, Roman Arquebusiers, Roman Empire archers, Roman Halberdmen, Roman Handgunners, Roman Medieval Praetorian Cavalry, Roman Swordsmen of Empire, Roman Swordsmen of Empire mounted, Roman legion, Swordsmen of Empire, Swordsmen of Empire Hv, Swordsmen of Empire mounted, Swordsmen of Empire mounted Hv, Thunderers, Triarii, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **barracks / army_barracks** (119): Armored Clergy, British Empire archers, British Halberdmen, British Handgunners, British Swordsmen of Empire, British Swordsmen of Empire mounted, Byzantine Guard Archers, Cuirassiers, Cuirassiers bg, Dismounted Armored Clergy, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Archers, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Archers, Dunedain Heavy Cavalry A, Dunedain Heavy Cavalry B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Crossbowmen Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Archers, Elven Heavy Archers, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, Empire archers, European Archers, European Arquebusiers, European Axemen, European Cavalry Retainers, European Crossbowmen, European Dismounted Knights, European Feudal Knights, European Foot Knights, European Halberdiers, European Horse Archers, European Landsknecht Pikemen, European Late Arquebusiers, European Levy Archers, European Longbowmen, European Mailed Knights, European Men-at-Arms, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pavise Crossbowmen, European Pikemen, European Pistoliers, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Cuirassers, Greystokes Rifles, Halberdmen, Halberdmen Hv, Handgunners, Handgunners Hv, Heavy Hussars, Heavy Hussars bg, Kislev Grifon legio, Kislev Grifon legio bg, Knights of origo, Luchniki, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Archers, Northmen Foot Soldiers, Northmen Heavy Cavalry, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Northmen Light Cavalry, Ostland spearman, Piechota, Polish Empire archers, Polish Halberdmen, Polish Handgunners, Polish Knights, Polish Nobles, Polish Swordsmen of Empire, Polish Swordsmen of Empire mounted, Pretorian Guard, Pretorian Guard bg, Privateer Hussars, Reiksguard, Reiksguard bg, Roman Arquebusiers, Roman Empire archers, Roman Halberdmen, Roman Handgunners, Roman Medieval Praetorian Cavalry, Roman Swordsmen of Empire, Roman Swordsmen of Empire mounted, Roman legion, Swordsmen of Empire, Swordsmen of Empire Hv, Swordsmen of Empire mounted, Swordsmen of Empire mounted Hv, Thunderers, Triarii, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **barracks / royal_armoury** (119): Armored Clergy, British Empire archers, British Halberdmen, British Handgunners, British Swordsmen of Empire, British Swordsmen of Empire mounted, Byzantine Guard Archers, Cuirassiers, Cuirassiers bg, Dismounted Armored Clergy, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Archers, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Archers, Dunedain Heavy Cavalry A, Dunedain Heavy Cavalry B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Crossbowmen Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Archers, Elven Heavy Archers, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, Empire archers, European Archers, European Arquebusiers, European Axemen, European Cavalry Retainers, European Crossbowmen, European Dismounted Knights, European Feudal Knights, European Foot Knights, European Halberdiers, European Horse Archers, European Landsknecht Pikemen, European Late Arquebusiers, European Levy Archers, European Longbowmen, European Mailed Knights, European Men-at-Arms, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pavise Crossbowmen, European Pikemen, European Pistoliers, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Cuirassers, Greystokes Rifles, Halberdmen, Halberdmen Hv, Handgunners, Handgunners Hv, Heavy Hussars, Heavy Hussars bg, Kislev Grifon legio, Kislev Grifon legio bg, Knights of origo, Luchniki, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Archers, Northmen Foot Soldiers, Northmen Heavy Cavalry, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Northmen Light Cavalry, Ostland spearman, Piechota, Polish Empire archers, Polish Halberdmen, Polish Handgunners, Polish Knights, Polish Nobles, Polish Swordsmen of Empire, Polish Swordsmen of Empire mounted, Pretorian Guard, Pretorian Guard bg, Privateer Hussars, Reiksguard, Reiksguard bg, Roman Arquebusiers, Roman Empire archers, Roman Halberdmen, Roman Handgunners, Roman Medieval Praetorian Cavalry, Roman Swordsmen of Empire, Roman Swordsmen of Empire mounted, Roman legion, Swordsmen of Empire, Swordsmen of Empire Hv, Swordsmen of Empire mounted, Swordsmen of Empire mounted Hv, Thunderers, Triarii, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **siege / ballista_range** (5): Arnor Cannon, Arnor Ribault, Arnor Rockets, Arnor Serpentine, Empire Mortar
- **siege / catapult_range** (5): Arnor Cannon, Arnor Ribault, Arnor Rockets, Arnor Serpentine, Empire Mortar
- **siege / siege_works** (5): Arnor Cannon, Arnor Ribault, Arnor Rockets, Arnor Serpentine, Empire Mortar
- **castle_barracks / mustering_hall** (91): British Halberdmen, British Handgunners, British Swordsmen of Empire, Dismounted Armored Clergy bg, Dunedain Arquebusier Company, Dunedain Foot Archers, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Archers, Dunedain Heavy Cavalry A, Dunedain Heavy Cavalry B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Crossbowmen Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Archers, Elven Heavy Archers, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, European Archers, European Arquebusiers, European Axemen, European Cavalry Retainers, European Crossbowmen, European Dismounted Knights, European Feudal Knights, European Foot Knights, European Halberdiers, European Horse Archers, European Landsknecht Pikemen, European Late Arquebusiers, European Levy Archers, European Longbowmen, European Mailed Knights, European Men-at-Arms, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pavise Crossbowmen, European Pikemen, European Pistoliers, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Rifles, Halberdmen, Handgunners, Noble Spearmen, Northmen Bandolets, Northmen Foot Archers, Northmen Foot Soldiers, Northmen Heavy Cavalry, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Northmen Light Cavalry, Piechota, Polish Halberdmen, Polish Handgunners, Polish Swordsmen of Empire, Pretorian Guard bg, Roman Halberdmen, Roman Handgunners, Roman Swordsmen of Empire, Roman legion, Swordsmen of Empire, Thunderers, dismounted Reiksguard bg
- **castle_barracks / garrison_quarters** (30): British Halberdmen, British Handgunners, British Swordsmen of Empire, Dismounted Armored Clergy bg, Dunedain Arquebusier Company, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dwarven Militia Mix, Dwarven Spear Militia Mix, Elven Light Infantry, Elven Rifle Company, European Skirmishers, European Spear Militia, Greystokes Rifles, Halberdmen, Handgunners, Noble Spearmen, Northmen Bandolets, Northmen Foot Soldiers, Piechota, Polish Halberdmen, Polish Handgunners, Polish Swordsmen of Empire, Pretorian Guard bg, Roman Halberdmen, Roman Handgunners, Roman Swordsmen of Empire, Roman legion, Swordsmen of Empire, dismounted Reiksguard bg
- **castle_barracks / drill_square** (54): British Halberdmen, British Handgunners, British Swordsmen of Empire, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Throwing Guard Mix, Elven Heavy Infantry B, Elven Light Infantry, Elven Rifle Company, European Arquebusiers, European Axemen, European Halberdiers, European Late Arquebusiers, European Men-at-Arms, European Pikemen, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Rifles, Halberdmen, Handgunners, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Soldiers, Northmen Heavy Infantry B, Ostland spearman, Piechota, Polish Halberdmen, Polish Handgunners, Polish Swordsmen of Empire, Pretorian Guard bg, Roman Halberdmen, Roman Handgunners, Roman Swordsmen of Empire, Roman legion, Swordsmen of Empire, Thunderers, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **castle_barracks / barracks** (68): British Halberdmen, British Handgunners, British Swordsmen of Empire, Dismounted Armored Clergy, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, European Arquebusiers, European Axemen, European Dismounted Knights, European Foot Knights, European Halberdiers, European Late Arquebusiers, European Men-at-Arms, European Pikemen, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Cuirassers, Greystokes Rifles, Halberdmen, Handgunners, Handgunners Hv, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Soldiers, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Ostland spearman, Piechota, Polish Halberdmen, Polish Handgunners, Polish Swordsmen of Empire, Pretorian Guard bg, Roman Arquebusiers, Roman Halberdmen, Roman Handgunners, Roman Swordsmen of Empire, Roman legion, Swordsmen of Empire, Swordsmen of Empire Hv, Thunderers, Triarii, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **castle_barracks / armoury** (72): British Halberdmen, British Handgunners, British Swordsmen of Empire, Dismounted Armored Clergy, Dismounted Armored Clergy bg, Dismounted Polish Knights, Dismounted Polish Nobles, Dunedain Arquebusier Company, Dunedain Foot Soldiers A, Dunedain Foot Soldiers B, Dunedain Heavy Infantry A, Dunedain Heavy Infantry B, Dwarven Archers Mix, Dwarven Guardians Mix, Dwarven Hammerguard Mix, Dwarven Line Infantry Mix, Dwarven Militia Mix, Dwarven Shieldwall Mix, Dwarven Spear Militia Mix, Dwarven Swordguard Mix, Dwarven Throwing Guard Mix, Elven Heavy Infantry A, Elven Heavy Infantry B, Elven Heavy Infantry C, Elven Light Infantry, Elven Rifle Company, European Arquebusiers, European Axemen, European Dismounted Knights, European Foot Knights, European Halberdiers, European Landsknecht Pikemen, European Late Arquebusiers, European Men-at-Arms, European Pikemen, European Skirmishers, European Spear Militia, European Spearmen, European Sword Militia, European Two-Handed Swordsmen, Greystokes Cuirassers, Greystokes Rifles, Halberdmen, Halberdmen Hv, Handgunners, Handgunners Hv, Knights of origo, Noble Pikemen, Noble Spearmen, Northmen Bandolets, Northmen Foot Soldiers, Northmen Heavy Infantry A, Northmen Heavy Infantry B, Ostland spearman, Piechota, Polish Halberdmen, Polish Handgunners, Polish Swordsmen of Empire, Pretorian Guard, Pretorian Guard bg, Roman Arquebusiers, Roman Halberdmen, Roman Handgunners, Roman Swordsmen of Empire, Roman legion, Swordsmen of Empire, Swordsmen of Empire Hv, Thunderers, Triarii, Veteran Legions, dismounted Reiksguard, dismounted Reiksguard bg
- **castle_siege / c_ballista_range** (5): Arnor Cannon, Arnor Ribault, Arnor Rockets, Arnor Serpentine, Empire Mortar
- **castle_siege / c_catapult_range** (5): Arnor Cannon, Arnor Ribault, Arnor Rockets, Arnor Serpentine, Empire Mortar
- **castle_siege / c_siege_works** (5): Arnor Cannon, Arnor Ribault, Arnor Rockets, Arnor Serpentine, Empire Mortar
- **equestrian / stables** (8): British Swordsmen of Empire mounted, Cuirassiers bg, Heavy Hussars bg, Kislev Grifon legio bg, Polish Swordsmen of Empire mounted, Reiksguard bg, Roman Swordsmen of Empire mounted, Swordsmen of Empire mounted
- **equestrian / knights_stables** (11): British Swordsmen of Empire mounted, Cuirassiers bg, Heavy Hussars bg, Kislev Grifon legio bg, Polish Knights, Polish Nobles, Polish Swordsmen of Empire mounted, Privateer Hussars, Reiksguard bg, Roman Swordsmen of Empire mounted, Swordsmen of Empire mounted
- **equestrian / barons_stables** (20): Armored Clergy, British Swordsmen of Empire mounted, Cuirassiers bg, Dunedain Heavy Cavalry A, European Horse Archers, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, Heavy Hussars bg, Kislev Grifon legio bg, Northmen Heavy Cavalry, Northmen Light Cavalry, Polish Knights, Polish Nobles, Polish Swordsmen of Empire mounted, Privateer Hussars, Reiksguard, Reiksguard bg, Roman Swordsmen of Empire mounted, Swordsmen of Empire mounted
- **equestrian / earls_stables** (30): Armored Clergy, British Swordsmen of Empire mounted, Cuirassiers, Cuirassiers bg, Dunedain Heavy Cavalry A, Dunedain Heavy Cavalry B, European Cavalry Retainers, European Feudal Knights, European Horse Archers, European Mailed Knights, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pistoliers, Heavy Hussars, Heavy Hussars bg, Kislev Grifon legio, Kislev Grifon legio bg, Northmen Heavy Cavalry, Northmen Light Cavalry, Polish Knights, Polish Nobles, Polish Swordsmen of Empire mounted, Privateer Hussars, Reiksguard, Reiksguard bg, Roman Medieval Praetorian Cavalry, Roman Swordsmen of Empire mounted, Swordsmen of Empire mounted, Swordsmen of Empire mounted Hv
- **equestrian / kings_stables** (30): Armored Clergy, British Swordsmen of Empire mounted, Cuirassiers, Cuirassiers bg, Dunedain Heavy Cavalry A, Dunedain Heavy Cavalry B, European Cavalry Retainers, European Feudal Knights, European Horse Archers, European Mailed Knights, European Mounted Arquebusiers, European Mounted Crossbowmen, European Mounted Sergeants, European Pistoliers, Heavy Hussars, Heavy Hussars bg, Kislev Grifon legio, Kislev Grifon legio bg, Northmen Heavy Cavalry, Northmen Light Cavalry, Polish Knights, Polish Nobles, Polish Swordsmen of Empire mounted, Privateer Hussars, Reiksguard, Reiksguard bg, Roman Medieval Praetorian Cavalry, Roman Swordsmen of Empire mounted, Swordsmen of Empire mounted, Swordsmen of Empire mounted Hv
- **missiles / bowyer** (10): British Empire archers, Dunedain Foot Archers, Elven Archers, Empire archers, European Crossbowmen, European Levy Archers, European Pavise Crossbowmen, Northmen Foot Archers, Polish Empire archers, Roman Empire archers
- **missiles / practice_range** (14): British Empire archers, Dunedain Foot Archers, Dunedain Heavy Archers, Dwarven Crossbowmen Mix, Elven Archers, Empire archers, European Archers, European Crossbowmen, European Levy Archers, European Pavise Crossbowmen, Luchniki, Northmen Foot Archers, Polish Empire archers, Roman Empire archers
- **missiles / archery_range** (16): British Empire archers, Dunedain Foot Archers, Dunedain Heavy Archers, Dwarven Crossbowmen Mix, Elven Archers, Elven Heavy Archers, Empire archers, European Archers, European Crossbowmen, European Levy Archers, European Longbowmen, European Pavise Crossbowmen, Luchniki, Northmen Foot Archers, Polish Empire archers, Roman Empire archers
