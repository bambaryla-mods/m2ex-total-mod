# ME protectorates: per-fief unit lists (DRAFT for the user to check)

Computed 2026-11-24 from the live EDU/EDB (read-only) by `_session_tools/me_build/prot_draft/fief_draft.py`, with the draft rules plan 4b's `me_protectorates.py` will own. A unit is listed when its faction owns it and has a recruit line for it. Tier = the unit's stat tier inside its whole faction (`me_stats.tier_of`); the CW gate follows it (militia `cw_mil`; professional `region_full` + `region_noncap`; elite `region_full` + `region_cap`).
Gun units from plan 2 (Part C) are not built yet; they join their fief when plan 4b's tool is re-run after plan 2.

## Gondor (`prot_gondor`, faction `gondor`, realm(s): Anorien, Ithilien)

24 units: militia 10, professional 8, elite 6 (every unit of the faction no sibling fief claims)

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Boromir's Company | `me_boromir_s_company` | melee | elite |
| Fountain Guard | `Fountain Guard` | spear | elite |
| Guards of Osgiliath | `Osgiliath Pikemen` | pike | elite |
| Knights of Gondor | `Knights Minas Tirith` | cav heavy | elite |
| Minas Ithil Guardians | `Minas Ithil Guardians` | spear | elite |
| Steward's Guard | `me_stewards_guards` | melee | elite |
| Gondor Arquebusiers | `Gondor Arquebusiers` | gun | militia |
| Gondor Cavalry | `Gondor Cavalry` | cav heavy | militia |
| Gondor Infantry | `Gondor Infantry` | melee | militia |
| Gondor Levy Swordsmen | `gondor light swordsmen` | melee | militia |
| Gondor Mortar | `Gondor Mortar` | gun | militia |
| Gondor Pikemen | `Gondor Pikemen` | pike | militia |
| Gondor Spearmen | `Gondor Spearmen` | spear | militia |
| Gondor Yeomen Archers | `gondor yeomen archers` | bow | militia |
| Ithilien Rangers | `Ithilien Rangers` | bow | militia |
| Territorial Cavalry | `me_territorial_cavalry` | cav light | militia |
| Axethrowers | `Axethrowers` | melee | prof |
| Citadel Guard | `Kingsguard` | spear | prof |
| Citadel Guard Archers | `Citadel Guard Archers` | bow | prof |
| Gondor Archers | `Gondor Archers` | bow | prof |
| Master Rangers of Ithilien | `Master Rangers` | bow | prof |
| Osgiliath Veterans | `me_osgiliath_veterans` | bow | prof |
| Riders of the Green Hills | `me_riders_of_the_green_hills` | cav heavy | prof |
| Winged Swordsmen | `Winged Swordsmen` | melee | prof |

## Lebennin (`prot_lebennin`, faction `gondor`, realm(s): Lebennin)

10 units: militia 1, professional 4, elite 5 (keyword rule: `lebennin|pelargir|lossarnach|^pel(spears|swords)$`)

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Axeguards of Lossarnach | `Lossarnach Axeguards` | melee | elite |
| Axemen of Lossarnach | `Axemen of Lossarnach` | melee | elite |
| Lossarnach Household Guard | `me_lossarnach_household_guard` | melee | elite |
| Lossarnach Nobles | `Lossarnach Nobles` | melee | elite |
| Pelargir Marines | `Marines` | melee | elite |
| Lebennin Marines | `me_lebennin_marines` | spear | militia |
| Lebennin Archers | `Pelargir Archers` | bow | prof |
| Lebennin Spearmen | `Pelspears` | spear | prof |
| Lebennin Swordsmen | `Pelswords` | melee | prof |
| Riders of Lossarnach | `Riders of Lossarnach` | cav heavy | prof |

## Lamedon & Anfalas (`prot_lamedon`, faction `gondor`, realm(s): Lamedon & Anfalas)

7 units: militia 5, professional 0, elite 2 (keyword rule: `lamedon|anfalas|pinnath|blackroot|ringl|ethring`)

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Lamedon Champions | `me_lamedon_champions` | melee | elite |
| Pinnath Gelin Cavalry | `me_pinnath_gelin_cavalry` | cav heavy | elite |
| Blackroot Vale Archers | `Blackroot Archers` | bow | militia |
| Lamedon Clansmen | `me_lamedon_clansmen` | melee | militia |
| Pinnath Gelin Footmen | `me_pinnath_gelin_footmen` | melee | militia |
| Ringlo House Guards | `me_ringlo_house_guards` | pike | militia |
| Ringlo Pikemen | `me_ringlo_pikemen` | pike | militia |

## Dol Amroth (`prot_amroth`, faction `amroth`, realm(s): Dol Amroth)

19 units: militia 8, professional 7, elite 4

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Haven Guard | `Haven Guard` | melee | elite |
| Knights of the Silver Swan | `Knights of the Silver Swan` | cav heavy | elite |
| Talon Knights | `Talon Knights` | melee | elite |
| Tirith Aear Wardens | `Tirith Aear Wardens` | melee | elite |
| Amrothian Archers | `Amrothian Archers` | bow | militia |
| Coastal Wardens | `Coastal Wardens` | skirmisher | militia |
| Dol Amroth Arquebusiers | `Dol Amroth Arquebusiers` | gun | militia |
| Dol Amroth Guardsmen | `Amrothian Guardsmen` | spear | militia |
| Dol Amroth Mortar | `Dol Amroth Mortar` | gun | militia |
| Gondor Cavalry Militia | `Gondor Cavalry Militia` | cav light | militia |
| Gondor Militia | `Gondor Militia` | melee | militia |
| Nimrodel Mariners | `Nimrodel Mariners` | bow | militia |
| Dol Amroth Men at Arms | `Sea-ward Footmen` | spear | prof |
| Dol Amroth Pikemen | `Amrothian Pikemen` | pike | prof |
| Dol Amroth Squires | `Amrothian Squires` | cav heavy | prof |
| Knights of Edhellond | `White Knights` | cav heavy | prof |
| Knights of the Tirith Aear | `Tirith Aear Knights` | cav heavy | prof |
| Sea-ward Lancers | `Sea-ward Lancers` | cav heavy | prof |
| Sea-ward Spearmen | `Sea-ward Spearmen` | spear | prof |

## Rohan (`prot_rohan`, faction `rohan`, realm(s): Kingsland, Westfold)

28 units: militia 11, professional 9, elite 8

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Dismounted Royal Guard | `Dismounted Royal Guard` | spear | elite |
| Eorling Spearmen | `Dismounted Eored Lancers` | spear | elite |
| Guard of the Caves | `me_guard_of_the_caves` | melee | elite |
| Helm's Hammers | `me_helm_s_hammers` | melee | elite |
| Mearas Horse Guards | `me_royal_guard` | cav heavy | elite |
| Royal Guard | `Royal Guard` | cav heavy | elite |
| The Red Shields of Erkenbrand | `me_the_red_shields_of_erkenbrand` | cav missile | elite |
| Éored Horsearchers | `Rohan Horsearchers` | cav missile | elite |
| Dismounted Éored Lancers | `warriors` | spear | militia |
| Eorling Archers | `archers` | bow | militia |
| Eorling Axemen | `Rohan Axemen` | melee | militia |
| Eorling Militia | `militia` | spear | militia |
| Peasant Militia | `me_peasant_militia` | melee | militia |
| Riddermark Cavalry | `me_riddermark_cavalry` | cav heavy | militia |
| Rohan Bandolet Infantry | `Rohan Bandolet Infantry` | gun | militia |
| Rohirrim Archers | `me_rohirrim_archers` | cav missile | militia |
| Rohirrim Ribault | `Rohirrim Ribault` | gun | militia |
| Scouts | `rohan scouts` | cav light | militia |
| Éored Swordsmen | `me_eored_swordsmen` | melee | militia |
| Dismounted Royal Kinsmen | `aum Rohan Dismounted Royal Horsearcher` | bow | prof |
| Guard of the Golden Hall | `me_guard_of_the_golden_hall` | skirmisher | prof |
| Helmingas | `rohirrim archers` | bow | prof |
| Riddermark Axemen | `Special Axemen` | melee | prof |
| Riddermark Skirmishers | `rohirrim` | cav missile | prof |
| Riders of the Westfold | `aum Rohan Mounted Axemen` | cav heavy | prof |
| Rohan Riders | `rohan rider` | cav heavy | prof |
| Royal Kinsmen | `aum Rohan Royal Horsearcher` | cav missile | prof |
| Éored Heavy Lancers | `eorlingas` | cav heavy | prof |

## Arthedain (`prot_arthedain`, faction `arnor`, realm(s): Arthedain)

28 units: militia 13, professional 10, elite 5

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Arnor Knights | `Arnor Knights` | cav heavy | elite |
| Arthedain Royal Guard | `me_arthedain_royal_guard` | cav heavy | elite |
| Dismounted Arnor Knights | `aum Arnor Dismounted Knights` | melee | elite |
| Dismounted Arnor Knights (DaC) | `aum Arnor Dismounted Knights me` | melee | elite |
| Knights of Annúminas | `Dunedain Knights2` | cav heavy | elite |
| Arnor Arquebusiers | `Arnor Arquebusiers` | gun | militia |
| Arnor Men at Arms | `Dismounted Arnor MAA` | melee | militia |
| Arnor Militia | `Arnor Militia` | spear | militia |
| Arnor Pikemen | `Arnor Pikemen` | pike | militia |
| Arnorian Archers | `Arnorian Archers` | bow | militia |
| Arnorian Heavy Archers | `Arnorian Heavy Archers` | bow | militia |
| Arnorian Mortar | `Arnorian Mortar` | gun | militia |
| Eneidain Armsmen | `me_dunedain_armsmen` | melee | militia |
| Eneidain Elite Rangers | `Troll Slayers` | monster | militia |
| Eneidain Steelbowmen | `me_dunedain_steelbowmen` | bow | militia |
| Eneidain Volunteers | `me_dunedain_volunteers` | melee | militia |
| Sworn Defenders | `me_sworn_defenders` | melee | militia |
| Sworn Spearmen | `me_sworn_spearmen` | pike | militia |
| Annúminas Gateguards | `me_annuminas_gateguards` | pike | prof |
| Arnor Infantry | `aum Arnor Heavy MAA` | melee | prof |
| Arnor Sergeants | `Arnor Sergeants` | cav heavy | prof |
| Arnor Spearmen | `aum Arnor MAA Spear` | spear | prof |
| Dismounted Eneidain Knights | `Dismounted Dunedain Knights` | melee | prof |
| Eneidain Axemen | `me_dunedain_axemen` | melee | prof |
| Eneidain Blademasters | `me_dunedain_blademasters` | melee | prof |
| Eneidain Scouts | `me_dunedain_scouts` | cav missile | prof |
| Hollow Steel Marksmen | `aum Arnor Heavy Archers` | bow | prof |
| Sons of Númenor | `me_sons_of_numenor` | melee | prof |

## Cardolan (`prot_cardolan`, faction `eriador`, realm(s): Cardolan)

4 units: militia 1, professional 1, elite 2 (keyword rule: `cardolan|tharbad`)

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Cardolan Spearmen | `me_tharbad_tollkeepers` | pike | elite |
| Tharbad Warhammers | `me_tharbad_warhammer` | melee | elite |
| Cardolan Men-at-Arms | `me_cardolan_men_at_arms` | melee | prof |
| Cardolan Sharpshooters | `me_cardolan_sharpshooters` | crossbow | militia (floor) |

## Eriador (`prot_eriador`, faction `eriador`, realm(s): The Shire)

22 units: militia 9, professional 6, elite 7 (every unit of the faction no sibling fief claims)

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Eneidain Swords | `BR Dunedain` | melee | elite |
| Eriador Ribault | `Eriador Ribault` | gun | elite |
| Greenway Guards | `Greenway Sentries` | spear | elite |
| Greenway Sentries | `Greenway Guards` | cav light | elite |
| Merchant Infantry | `me_merchant_infantry` | melee | elite |
| Merchants | `Merchants` | cav heavy | elite |
| Mounted Battle Ready Eneidain | `Mounted Dunedain` | cav heavy | elite |
| Archer Militia | `Bree Archer Militia` | bow | militia |
| Breeland Militia | `Breeland Militia` | spear | militia |
| Eneidain Wardens | `Arnor Militia me` | spear | militia |
| Eriador Bandolet Infantry | `Eriador Bandolet Infantry` | gun | militia |
| Eriador Militia | `me_breeland_militia` | melee | militia |
| Farmhand Pikemen | `me_farmhand_pikemen` | pike | militia |
| Lumbermen | `Lumbermen` | melee | militia |
| Ruffians | `me_ruffians` | skirmisher | militia |
| Watchmen Bowguard | `me_watchmen_bowguard` | bow | militia |
| Eneidain Rangers | `Dunedain Rangers` | bow | prof |
| Gate Keepers | `me_gate_keepers` | crossbow | prof |
| Merchant Militia | `Merchant Militia` | melee | prof |
| Sindar Hunters | `Woodland Hunters` | bow | prof |
| Watchmen Axeguard | `me_watchmen_axeguard` | melee | prof |
| Watchmen Swordguard | `me_watchmen_swordguard` | melee | prof |

## Dale (`prot_dale`, faction `dale`, realm(s): Dale & Erebor)

22 units: militia 7, professional 9, elite 6

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Bardian Marksmen | `Bardian Archers2` | bow | elite |
| Barding Hird | `Barding Hird` | melee | elite |
| Dismounted Earls | `Dismounted Earls` | melee | elite |
| Earls | `Earls` | cav heavy | elite |
| Hearthguard | `me_hearthguard` | bow | elite |
| Rhovanion Gadrauhts | `Rhovanion` | spear | elite |
| Dale Cavalry | `Dale Cavalry` | cav light | militia |
| Hearth Watchmen | `Watchmen` | spear | militia |
| Longbowmen | `Dale Longbowmen` | bow | militia |
| Northman Militia | `me_northmen_militia` | melee | militia |
| Rivermen | `Rivermen` | melee | militia |
| Woodsmen | `Dale Woodsmen` | bow | militia |
| Yeomen | `Dale Yeomen` | cav light | militia |
| Aihwothiuda Horseguards | `Horseguards` | cav missile | prof |
| Athala Rangers | `Athala Rangers` | bow | prof |
| Dale Bandolet Infantry | `Dale Bandolet Infantry` | gun | prof |
| Dale Ribault | `Dale Ribault` | gun | prof |
| Dale Swordmasters | `Dale Swordmasters` | melee | prof |
| Dale Swordsmen | `Swordsmen` | melee | prof |
| Dalesmen | `Dalesmen` | melee | prof |
| Dalian Billmen | `me_dalian_billmen` | polearm | prof |
| Lake-town Pikemen | `me_lake_town_pikemen` | pike | prof |

## Erebor (`prot_erebor`, faction `norgebor`, realm(s): Iron Hills)

19 units: militia 11, professional 4, elite 4

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Iron Fist Hammers | `Iron Fist Hammers` | melee | elite |
| Iron Guard | `Iron Guard` | melee | elite |
| Legionaries of Erebor | `me_legionaries_of_erebor` | melee | elite |
| Sons of the Fallen | `Sons of the Fallen` | spear | elite |
| Erebor Mortar | `Erebor Mortar` | gun | militia |
| Iron Hills Mattocks | `Iron Hills Mattocks` | melee | militia |
| Iron Pikemen | `me_iron_pikemen` | pike | militia |
| King's Axes | `Kings Axes` | spear | militia |
| King's Shields | `Kings Shields` | spear | militia |
| King's War-goat Hammerguard | `me_king_s_mounted_hammerguard` | cav special | militia |
| King's War-goat Spearguard | `me_king_s_war_goat_spearguard` | cav special | militia |
| Norgebor Axethrowers | `Erebor Axethrowers` | skirmisher | militia |
| Norgebor Infantry | `Erebor Infantry` | melee | militia |
| Stiffbeard Archers | `Stiffbeard Archers` | skirmisher | militia |
| Stonefoot Spearmen | `Stonefoot Spearmen` | spear | militia |
| Axeguard of Norgebor | `Axeguard of Erebor` | melee | prof |
| Blacklock Engineers | `me_blacklock_engineers` | crossbow | prof |
| Iron Crossbowmen | `me_iron_crossbowmen` | crossbow | prof |
| King's Warriors | `Kings Warriors` | skirmisher | prof |

## Khazad-dum (`prot_khazad_dum`, faction `laconum`, realm(s): Khazad-dum)

15 units: militia 6, professional 6, elite 3

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Balin's Guard | `Balins Guard` | melee | elite |
| Dragonslayers | `me_dragonslayers` | melee | elite |
| Hammers of Gundabad | `Hammers of Gundabad` | melee | elite |
| Hithaeglir Beast Hunters | `Hithaeglir Beast Hunters` | skirmisher | militia |
| Khazad Sentries | `Khazad Sentries` | spear | militia |
| Khazad Volunteers | `Khazad Volunteers` | melee | militia |
| Khazad War-Goat Spearguard | `me_khazad_war_goat_spearguard` | cav special | militia |
| Khazad-dum Mortar | `Khazad-dum Mortar` | gun | militia |
| Legion Crossbows | `me_legion_crossbows` | crossbow | militia |
| First Legion | `First Legion` | pike | prof |
| Khazad-dûm Guardians | `Khazad-dum Guardians` | melee | prof |
| Khazad-dûm Reclaimers | `Khazad-dum Reclaimers` | melee | prof |
| Legion Deeping Guard | `Legion Deeping Guard` | spear | prof |
| Legion Hammerguard | `Legion Hammerguard` | spear | prof |
| Legion Shieldguard | `Legion Shieldguard` | spear | prof |

## Dorwinion (`prot_dorwinion`, faction `thorns`, realm(s): Dorwinion)

30 units: militia 11, professional 11, elite 8

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Moriquendi Gladelords | `me_moriquendi_gladelords` | cav heavy | elite |
| Moriquendi Glademasters | `me_moriquendi_glademasters` | melee | elite |
| Moriquendi Gladeriders | `me_nandor_glade_riders` | cav light | elite |
| Moriquendi Hammerguard | `me_elvellyn_hammerguard` | melee | elite |
| Moriquendi Stalkers | `me_moriquendi_stalkers` | cav missile | elite |
| Vintner Court Axeguard | `Regent Axeguard` | spear | elite |
| Vintner Court Knights | `Vintner-Court Knights` | melee | elite |
| Vintner Court Paladins | `Vintner-Court Paladins` | cav heavy | elite |
| Athala Rangers | `Athala Rangers` | bow | militia |
| Lumbermen | `me_lumbermen` | melee | militia |
| Moriquendi Gladeguard | `me_nandor_gladeguard` | melee | militia |
| Moriquendi Infantry | `me_elvellyn_infantry` | melee | militia |
| Thorn Bladesmen | `Thorn Bladesmen` | melee | militia |
| Thorn Crossbowmen | `Thorn Crossbowmen` | crossbow | militia |
| Thorn Guard | `Thorn Guard` | melee | militia |
| Thorn Patrolers | `Thorn Patrolers` | cav missile | militia |
| Thorn Riders | `Thorn Riders` | cav light | militia |
| Thornland Bowmen | `Vineyard Bowmen` | bow | militia |
| Thornland Levies | `Vineyard Levies` | spear | militia |
| Moriquendi Marksmen | `me_elvellyn_marksmen` | bow | prof |
| Moriquendi Protectors | `me_moriquendi_protectors` | pike | prof |
| Moriquendi Sentinels | `me_moriquendi_sentinels` | bow | prof |
| Thorn Privateers | `Privateer Cavalry` | cav heavy | prof |
| Thorn Riflemen | `Thorn Riflemen` | gun | prof |
| Thorn Rocket Launcher | `Thorn Rocket Launcher` | gun | prof |
| Thorn Serpentine | `Thorn Serpentine` | gun | prof |
| Thornland Infantry | `Dorwinion Infantry` | spear | prof |
| Thornland Spearmasters | `Dorwinion Armsmen` | spear | prof |
| Vintner Court Bowguard | `Regent Bowguard` | crossbow | prof |
| Vintner Court Spearguard | `Regent Spearguard` | spear | prof |

## Enedwaith (`prot_enedwaith`, faction `dunland`, realm(s): Enedwaith)

17 units: militia 6, professional 6, elite 5 (DaC source slot `teutonic_order` = DaC's Enedwaith roster)

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Dubhsìthe Elders | `me_dubhshith_elders` | melee | elite |
| Enedwaith Cavalry | `me_enedwaith_cavalry` | cav heavy | elite |
| Enedwaith Guardsmen | `me_enedwaith_guardsmen` | melee | elite |
| Enedwaith Marksmen | `me_enedwaith_marksmen` | bow | elite |
| Tír Croícoille Cosantóirí | `me_tir_croicoill_cosantoiri` | melee | elite |
| Faolan Borderguards | `me_faolan_borderguard` | spear | militia |
| Keefei Huntsmen | `me_keefei_huntsmen` | bow | militia |
| Liadan Billmen | `me_liadan_billmen` | polearm | militia |
| Mocháini Touta | `me_mochaini_touta` | melee | militia |
| Mordag Fishermen | `me_mordag_fishermen` | skirmisher | militia |
| Mordag Skirmishers | `me_mordag_skirmishers` | skirmisher | militia |
| Dubhsìthe Foresters | `me_dubhshith_foresters` | bow | prof |
| Faolan Warriors | `me_faolan_warriors` | melee | prof |
| Fylani Herders | `me_fylani_herders` | cav missile | prof |
| Fylani War Wagons | `me_fylani_war_wagons` | cav special | prof |
| Liadan Spearmen | `me_liadan_spearmen` | spear | prof |
| Mocháini Ambaxtoi | `me_mochaini_ambaxtoi` | melee | prof |

## Imladris (`prot_imladris`, faction `eldar`, realm(s): Imladris)

22 units: militia 8, professional 8, elite 6

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Eldar Lancers | `Eldar Cavalry` | cav heavy | elite |
| Eldar Shieldbearers | `aum Eldar Shieldsword` | melee | elite |
| Eldar Swordsmen | `Elf Sword` | melee | elite |
| Nórëtirno Cavalry | `Homeguard Cavalry` | cav missile | elite |
| Nórëtirno Warriors | `Homeguard Warriors` | bow | elite |
| Ñoldor Veterans | `me_noldorin_veterans` | melee | elite |
| Amanyar Pikes | `me_amanyar_pikes` | pike | militia |
| Amanyar Riders | `me_amanyar_riders` | cav heavy | militia |
| Eldar Serpentine | `Eldar Serpentine` | gun | militia |
| Imladris Riders | `Imladris Riders` | cav missile | militia |
| Light Archers | `Elf Archer2` | bow | militia |
| Light Swordsmen | `High Sword` | melee | militia |
| Lindon Longspears | `Lindon Longspears` | spear | militia |
| Mounted Quendi | `me_mounted_quendi` | cav light | militia |
| Eldar Archers | `Elf Archer3` | bow | prof |
| Eldar Riflemen | `Eldar Riflemen` | gun | prof |
| Eldar Spearmen | `Elf Spear` | spear | prof |
| Eldarinwë Tirno | `me_elderinwe_tirno` | pike | prof |
| Nobles of Mithlond | `Elf Nobel` | melee | prof |
| Noldor Guardians | `rivendell spearmen` | spear | prof |
| Smiths of Eregion | `Elven Smiths` | melee | prof |
| Ñoldor Archers | `me_noldorin_archers` | bow | prof |

## Lothlorien (`prot_lorien`, faction `noldor`, realm(s): Lothlorien)

23 units: militia 8, professional 10, elite 5

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Galadhrim Axemen | `Silvan Heavy Swordsmen` | melee | elite |
| Galadhrim Guards | `me_galadhrim_guards` | melee | elite |
| Galadhrim Mounted Company | `me_galadhrim_cavalry` | cav heavy | elite |
| Galadhrim Swordsmen | `me_galadhrim_swordsmen` | melee | elite |
| Guardians of Caras Galadhon | `me_galadhrim_pikes` | pike | elite |
| Gûrdhínen | `me_gurdhinen` | melee | militia |
| Lórien Sentries | `me_lorien_sentries` | melee | militia |
| Lórien Warders | `me_lorien_warders` | spear | militia |
| Noldor Archers | `Lorien Archer` | bow | militia |
| Noldor Sentinels | `Lorien Infantry` | melee | militia |
| Noldor Spearmen | `Lorien Spear` | spear | militia |
| Sentinels of Cerin Amroth | `me_sentinels_of_cerin_amroth` | melee | militia |
| Yavanna's Chosen | `me_yavannas_chosen` | spear | militia |
| Beornings | `Beorning` | melee | prof |
| Berio I Ngelaidh | `me_berio_i_ngelaidh` | bow | prof |
| Galadhrim Mounted Archers | `me_galadhrim_horsearcher` | cav missile | prof |
| Gûrveleg | `me_gurveleg` | bow | prof |
| Hîtherbin | `me_hitherbin` | cav heavy | prof |
| Lorien Bandolet Infantry | `Lorien Bandolet Infantry` | gun | prof |
| Lorien Rocket Launcher | `Lorien Rocket Launcher` | gun | prof |
| Lorien Serpentine | `Lorien Serpentine` | gun | prof |
| Lórien Scouts | `me_lorien_scouts` | cav light | prof |
| Rangers of Lothlórien | `Lothlorien Ranger` | bow | prof |

## Woodland Realm (`prot_woodland`, faction `silvan`, realm(s): Northern Mirkwood)

20 units: militia 6, professional 9, elite 5

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Erynnor Guard Swordsmen | `Galadhrim Heavy Swordsmen` | melee | elite |
| Knights of Erynnor | `Silvan Axemen` | melee | elite |
| Nandor Axeguard | `me_elvenkings_axeguard` | melee | elite |
| Nandor Stagriders | `me_heavy_spear_stagriders` | cav special | elite |
| Nandor Zweiguard | `me_elvenking_s_zweiguard` | melee | elite |
| Erynnor Horsearchers | `Silvan Horsearchers` | cav missile | militia |
| Sindar Archers | `Silvan Archer` | bow | militia |
| Sindar Axemen | `Mirkwood Stalkers` | melee | militia |
| Sindar Rangers | `Mirkwood Rangers` | bow | militia |
| Sindar Spearmen | `Silvan Spear` | spear | militia |
| Wardens of Erynnor | `Silvan Sword` | melee | militia |
| Elder Council | `me_elder_council` | spear | prof |
| Erynnor Guard Archers | `Galadhrim Heavy Archers` | bow | prof |
| Erynnor Guard Spearmen | `Galadhrim Heavy Spearmen` | spear | prof |
| Erynnor Riflemen | `Erynnor Riflemen` | gun | prof |
| Hin e-Daur | `me_hin_e_daur` | bow | prof |
| Hunters of Oromë | `me_elven_bow_stagriders` | cav special | prof |
| Sentries of Erynnor | `Mirkwood Forest Wardens` | skirmisher | prof |
| Sindar Nobles | `Mirkwood Nobles` | bow | prof |
| Woodland Serpentine | `Woodland Serpentine` | gun | prof |

## Anduin Vale (`prot_anduin`, faction `anduin`, realm(s): Anduin Vale)

19 units: militia 9, professional 5, elite 5

| Unit (shown as) | EDU type | Role | Tier |
|---|---|---|---|
| Beorning Shieldbearers | `me_beorning_spearmen` | spear | elite |
| Framsguard | `me_framsguard` | cav heavy | elite |
| Framsguard Axemen | `me_framsguard_dismounted_axemen` | melee | elite |
| Framsguard Spearmen | `me_framsguard_dismounted_spearmen` | spear | elite |
| Éothéod Cavalry | `me_eotheod_cavalry` | cav heavy | elite |
| Beorning Beekeepers | `me_beekeepers` | skirmisher | militia |
| Beorning Defenders | `me_beorning_defenders` | melee | militia |
| Beorning Woodcutters | `me_beorning_axemen` | melee | militia |
| Vale Archers | `me_vale_archers` | bow | militia |
| Woodman Defenders | `me_woodman_defenders` | melee | militia |
| Woodman Hunters | `me_woodman_hunters` | bow | militia |
| Woodman Trackers | `me_woodman_trackers` | bow | militia |
| Woodman Wardens | `me_woodman_wardens` | skirmisher | militia |
| Woodman Warriors | `me_woodman_warriors` | melee | militia |
| Greenwood Foresters | `me_greenwood_foresters` | bow | prof |
| Greenwood Watchers | `me_greenwood_watchers` | melee | prof |
| Silvan Marchwardens | `me_silvan_marchwardens` | bow | prof |
| Éothéod Archers | `me_eotheod_archers` | cav missile | prof |
| Éothéod Horsemen | `me_eotheod_horsemen` | cav missile | prof |

## Left out (not given to any protectorate)

| Faction | Unit (shown as) | EDU type | Why |
|---|---|---|---|
| gondor | Alcarondas | `caravel` | ship |
| gondor | Ballista | `Gondor Ballista` | non-gunpowder siege engine |
| gondor | Catapult | `Gondor Catapult` | non-gunpowder siege engine |
| gondor | Númerrámar | `cog` | ship |
| gondor | Palarran | `holk` | ship |
| gondor | Trebuchet | `Gondor Trebuchet` | non-gunpowder siege engine |
| gondor | Boromir's regiment | `Kingsguard BG` | general's bodyguard unit |
| amroth | Alcarondas | `caravel` | ship |
| amroth | Ballista | `dol amroth Ballista` | non-gunpowder siege engine |
| amroth | Catapult | `dol amroth Catapult` | non-gunpowder siege engine |
| amroth | Númerrámar | `cog` | ship |
| amroth | Palarran | `holk` | ship |
| amroth | Trebuchet | `dol amroth Trebuchet` | non-gunpowder siege engine |
| rohan | Ballista | `Rohan Ballista` | non-gunpowder siege engine |
| rohan | Catapult | `Rohan Catapult` | non-gunpowder siege engine |
| rohan | Dragon Boat | `dragon boat` | ship |
| rohan | Longboat | `longboat` | ship |
| arnor | Ballista | `Arnor Ballista` | non-gunpowder siege engine |
| arnor | Catapult | `Arnor Catapult` | non-gunpowder siege engine |
| arnor | Trebuchet | `Arnor Trebuchet` | non-gunpowder siege engine |
| eriador | Ballista | `Eriador Ballista` | non-gunpowder siege engine |
| eriador | Catapult | `Eriador Catapult` | non-gunpowder siege engine |
| dale | Ballista | `Dale Ballista` | non-gunpowder siege engine |
| dale | Catapult | `Dale Catapult` | non-gunpowder siege engine |
| norgebor | Durin's Guard | `Durins Guard` | general's bodyguard unit |
| norgebor | Ballista | `Dwarf Ballista` | non-gunpowder siege engine |
| norgebor | Catapult | `Dwarf Catapult` | non-gunpowder siege engine |
| laconum | Zenith Guard | `Zenith Guard` | general's bodyguard unit |
| laconum | Ferry | `tdp_ferry` | ship |
| thorns | Vintner Court High Paladins | `High Paladins` | general's bodyguard unit |
| thorns | Ballista | `Rohan Ballista` | non-gunpowder siege engine |
| thorns | Catapult | `Rohan Catapult` | non-gunpowder siege engine |
| thorns | Ferry | `tdp_ferry` | ship |
| dunland | Frekkalingir Stalwarts | `me_frekkalingir_stalwarts` | general's bodyguard unit |
| dunland | Heralds of the Twofold King | `me_heralds_of_the_twofold_king` | not this people's unit (the protectorate takes only its own units) |
| dunland | Isen Enforcers | `me_isen_enforcers` | not this people's unit (the protectorate takes only its own units) |
| dunland | Isen Sentries | `me_isen_sentries` | not this people's unit (the protectorate takes only its own units) |
| dunland | Warband Sentries | `me_warband_sentries` | not this people's unit (the protectorate takes only its own units) |
| dunland | Wulfguard Axemen | `me_wulfguard_axemen` | not this people's unit (the protectorate takes only its own units) |
| dunland | Wulfguard Pikes | `me_wulfguard_pikes` | not this people's unit (the protectorate takes only its own units) |
| dunland | Clan Axemen | `me_clan_axemen` | not this people's unit (the protectorate takes only its own units) |
| dunland | Clan Hunters | `me_clan_hunters` | not this people's unit (the protectorate takes only its own units) |
| dunland | Clan Spearmen | `me_clan_spearmen` | not this people's unit (the protectorate takes only its own units) |
| dunland | Drúedain Hunters | `me_druedain_hunters` | not this people's unit (the protectorate takes only its own units) |
| dunland | Dunhird Berserkers | `me_dunhird_berserkers` | not this people's unit (the protectorate takes only its own units) |
| dunland | Dunlending Longspears | `me_dunlending_longspears` | not this people's unit (the protectorate takes only its own units) |
| dunland | Dunlending Raiders | `me_dunlending_raiders` | not this people's unit (the protectorate takes only its own units) |
| dunland | Dunhird Slayers | `me_dunhird_slayers` | not this people's unit (the protectorate takes only its own units) |
| dunland | Dunhird Warriors | `me_dunhird_warriors` | not this people's unit (the protectorate takes only its own units) |
| dunland | Frekkalingir Harriers | `me_frekkalingir_harriers` | not this people's unit (the protectorate takes only its own units) |
| dunland | Frekkalingir Hill-Riders | `me_frekkalingir_hill_riders` | not this people's unit (the protectorate takes only its own units) |
| dunland | Saralainn Mercenaries | `me_saralainn_mercenaries` | not this people's unit (the protectorate takes only its own units) |
| dunland | Warband Blades | `me_warband_blades` | not this people's unit (the protectorate takes only its own units) |
| dunland | Warband Host | `me_warband_host` | not this people's unit (the protectorate takes only its own units) |
| eldar | Ballista | `High Elves Ballista` | non-gunpowder siege engine |
| eldar | Catapult | `High Elves Catapult` | non-gunpowder siege engine |
| eldar | Númerrámar | `dromon` | ship |
| noldor | Haldir's regiment | `Elf Archer1` | general's bodyguard unit |
| silvan | Ballista | `Elves Ballista` | non-gunpowder siege engine |
| silvan | Catapult | `Elves Catapult` | non-gunpowder siege engine |
| anduin | Woodland Realm Axemen | `me_woodland_realm_axemen` | general's bodyguard unit |

Total: 329 units across 17 peoples.
