# Traits (406)

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Generated from `export_descr_character_traits.txt` / `export_vnvs.txt`. "Top-level effects" = effects of the strongest level; "How gained" summarises the original triggers.

| Name | Applies to | Levels (display names) | # | Top-level effects | How gained |
|---|---|---|---|---|---|
| Military_Career_Dunedain | family | Comes > Hiliarches > Taxiarches > Droungarios > Merarches > Tourmarches ... | 9 | Loyalty +3, Command +2, PersonalSecurity +3, SiegeEngineering +30, TroopMorale +3, LocalPopularity +2 | 14 triggers: religion islam; faction leader / religion islam; towns Rome; faction leader |
| NaturalAiBoost | family | GeneralAI > HeirAI > LeaderAI | 3 | TroopMorale +3, HitPoints +4, Fertility +2 | 3 triggers: faction leader |
| ScotlandHero | family | Hero of Scotland | 1 | Command +1, TroopMorale +3, Level +3, Combat_V_Faction_England +3 | - |
| FactionleaderTO | family | Hochmeister | 1 | Command +1, Authority +2, TroopMorale +2, PersonalSecurity +3, Level +2 | 1 triggers: faction teutonic_order |
| FactionheirTO | family | Grosskomtur | 1 | Loyalty +2, TroopMorale +1, PersonalSecurity +2, Level +1 | 2 triggers: faction teutonic_order |
| MinorRanksTO | family | Komturei > Landmeister | 2 | Loyalty +1, TroopMorale +1, PersonalSecurity +1 | 2 triggers: faction teutonic_order; faction leader / faction teutonic_order |
| Royal_Founder | family | Founder of a Royal Dynasty | 1 | Fertility +1, Authority +1 | 1 triggers: faction leader |
| HouseFounder | family | Founder of a Royal House | 1 | PersonalSecurity +2 | 1 triggers |
| HouseMember | family | Member of a Royal House | 1 | Loyalty +1 | 5 triggers: faction slave |
| MarriageCertificate | family | Marital Ties | 1 |  | 1 triggers |
| BiologicalSon | family | Biological Son | 1 |  | 2 triggers |
| BastardSon | family | Illegitimate Son | 1 | LocalPopularity -1 | 1 triggers |
| SonofKingPrince | family | Descendant of a King/Prince | 1 |  | 4 triggers |
| Hates_Father | family | Scorns his Father > Hates his Father | 2 | Loyalty -2 | 2 triggers: faction leader |
| Loves_Father | family | Honours his Father > Loves his Father | 2 | Loyalty +2 | 2 triggers: faction leader |
| Badblood | family | Family was Traitorous | 1 | Command -1, TroopMorale -1, Unrest +3 | 1 triggers |
| Poulains | family | Considered a 'Poulain' | 1 | Loyalty -1, Chivalry +1 | 18 triggers |
| HaleAndHearty | family | Ghastly and Gaunt > Deteriorating Health > Unhealthy > Relatively Healthy > Healthy > Fairly Healthy ... | 7 | HitPoints +3, Fertility +1, TroopMorale +1 | 52 triggers: faction scotland / faction denmark |
| Diseased | family | Hidden | 1 |  | 3 triggers |
| Pneumonia | family | Afflicted with Pneumonia | 1 | Command -1, TroopMorale -2, MovementPoints -4, HitPoints -2, Piety -1 | 14 triggers |
| PneumoniaEncounter | family | Hidden | 1 |  | 3 triggers |
| Leprosy | family | Afflicted with Leprosy | 1 | Command -3, TroopMorale -2, MovementPoints -10, HitPoints -3, LocalPopularity -2, Piety -2 | 8 triggers |
| Scurvy | family | Afflicted with Scurvy | 1 | MovementPoints -2, HitPoints -1, Piety -1 | 30 triggers |
| ScurvyEncounter | family | Hidden | 1 |  | 3 triggers |
| Healed | family | Miraculously Cured | 1 | Piety +1 | 16 triggers |
| Robust | family | Naturally Robust | 1 | HitPoints +1 | 9 triggers: faction scotland / faction denmark |
| Sickly | family | Naturally Frail | 1 | HitPoints -1 | 3 triggers |
| KingsAuthority | family | Kings Authority > Kings Authority > Kings Authority > Kings Authority > Kings Authority > Kings Authority ... | 9 | Authority +9 | 47 triggers: faction leader / agent diplomat; faction leader |
| AuthHeirBoost | family | AuthHeirBoost | 1 | Authority +5 | 30 triggers: faction leader |
| Near_Loyalty | family | Has the King's eye > King's Right Hand | 2 | Loyalty +2, TroopMorale +1 | 2 triggers: faction leader |
| Far_Loyalty | family | Unwatched by King > Unleashed ambition > Unleashed ambition | 3 | Loyalty -4, TroopMorale +2, PersonalSecurity +1 | 2 triggers: faction leader |
| Obedient | family | Obedient to his Liege > Royalist! | 2 | Loyalty +4 | 5 triggers: faction leader / faction slave |
| Disobedient | family | Disobeys his Liege > Rebel! | 2 | Loyalty -10, Command +2, TroopMorale +3, Law -10, Unrest +80, Squalor +80, LocalPopularity -5 | 4 triggers: faction leader |
| Locked | family | You're NOT my King! | 1 | MovementPoints -200 | 3 triggers: faction leader |
| ExRebel | family | Rebelled > Rebellious > Turncoat | 3 | Loyalty -3 | 1 triggers |
| Titled | family | Hidden | 1 |  | 2 triggers: faction leader |
| Titled_Count | family | Hidden | 1 |  | 3 triggers |
| Untitled | family | Hidden | 1 |  | 2 triggers: faction leader |
| Stripped | family | Stripped of titles! > Seethes for revenge! | 2 | Loyalty -7, Command +1, TroopMorale +3 | 4 triggers: faction leader |
| Offensive_To_Nobles | family | Offends the Nobility > Inspires Civil War | 2 | LocalPopularity -2 | 11 triggers: faction leader |
| DiplomatCareer | diplomat | Orchestrated an Alliance > Established Alliances | 2 | Influence +2 | 2 triggers: agent diplomat |
| WideTraitSet | family | Hidden | 1 |  | 9 triggers: faction leader |
| RulerOfSicily | family | Rex Siciliae | 1 | Command +1 | 90 triggers: faction venice; towns Naples, Palermo; faction leader / faction venice; towns Palermo; faction leader |
| RulerOfSicilyBonus | admiral | Under Island Tutelage | 1 | MovementPoints +2 | 2 triggers: agent admiral |
| MerchantSkills | family | Merchant Skills | 1 |  | 3 triggers: faction leader |
| StrictlyReligious | family | Strictly Religious | 1 | Piety +1, Chivalry +1 | 2 triggers: not religion beastmen/evil/pagan; faction leader |
| StrictlyReligiousGeneral | family | Strictly Religious | 1 | Piety +1, Chivalry +1 | 2 triggers: faction leader |
| ThinksOfHisPeople | family | Thinks of His People | 1 |  | 3 triggers: faction leader |
| GreedyRuler | family | Greedy Ruler | 1 | Authority +2, LocalPopularity -3, TaxCollection +35, Chivalry -2, Piety -2 | 2 triggers: faction leader |
| GreedyRulerGeneral | family | Serving under a greedy ruler | 1 | LocalPopularity -2, TaxCollection +30, Chivalry -1 | 2 triggers: faction leader |
| WiseAdministrator | family | Wise Administrator | 1 |  | 8 triggers: faction leader |
| Protector | family | Protector of his people | 1 |  | 4 triggers: faction leader |
| ShadyConnections | family | Shady Connections | 1 |  | 2 triggers: faction leader |
| PassiveRuler | family | Passive Ruler | 1 |  | 2 triggers: faction leader |
| AbsentMinded | family | Absent Minded | 1 |  | 1 triggers: faction leader |
| AbsentMindedGeneral | family | Leader pays no attention | 1 | Loyalty -1 | 2 triggers: faction leader |
| Educated_Authority | family | Hidden > Hidden | 2 |  | 8 triggers: faction leader |
| Wantschool | family | Graduate > Senior > Junior > Sophomore > Freshman > Kindergarten | 6 |  | 2 triggers |
| WantsHigherEd | family | Scholar | 1 |  | 9 triggers: culture northern_european / culture middle_eastern |
| MilitaryInclination | family | Militarily Minded | 1 |  | 15 triggers: not religion beastmen/evil/pagan / religion pagan |
| GovernorInclination | family | Administratively Minded | 1 |  | 3 triggers |
| Military_Edu | family | Basic Military Education > Standard Military Education > Advanced Military Education > Master Strategist | 4 | Command +3, SiegeEngineering +15, TroopMorale +2, LineOfSight +3, Ambush +3, Loyalty -1, MovementPoints +10 | 28 triggers: not religion beastmen/evil/pagan / faction teutonic_order |
| Western_Edu | family | Basic Western Education > Bachelor of Arts > Masters Degree | 3 | SiegeEngineering +5, Trading +10, TaxCollection +10, Mining +10, Construction +10, Loyalty -2, Law +2, BattleSurgery +5, Piety +2 | 12 triggers: culture northern_european |
| Eastern_Edu | family | Basic Eastern Education > Bachelor of Arts > Masters Degree | 3 | SiegeEngineering +5, Piety +3, TaxCollection +10, LocalPopularity +2, Mining +10, Construction +10, Trading +5, Loyalty -1, Law +2 | 13 triggers: culture middle_eastern / faction mongols |
| Greek_Edu | family | Basic Dunedain Education > Bachelor of Arts > Masters Degree | 3 | SiegeEngineering +5, Trading +10, Law +2, TaxCollection +5, Mining +5, Construction +10, BattleSurgery +5, Piety +1 | 12 triggers: culture greek |
| Pagan_Edu | family | Basic Northern Education > Northern Schooling > Northern Lore-master > Northern Sage | 4 | Command +3, Loyalty -2, LineOfSight +5, MovementPoints +10, TroopMorale +2, Ambush +3, Law +1, TaxCollection +5 | 13 triggers: culture eastern_european / faction lithuania |
| MedicalSkill | family | Medical Training | 1 | BattleSurgery +5 | 1 triggers |
| Poet | family | Poet | 1 | LocalPopularity +1, TaxCollection -1 | 3 triggers: culture middle_eastern / not culture middle_eastern |
| AncillaryTeacher | family | Academic Teacher | 1 |  | 1 triggers |
| Ai_Boost | family | Ai Boost > Ai Boost Hard | 2 | Loyalty +1, TroopMorale +2, LocalPopularity +2, BattleSurgery +20, Command +2, MovementPoints +5, LineOfSight +10, SiegeEngineering +50 | 3 triggers |
| Ai_MoveFix | family | Hidden | 1 | MovementPoints +8 | 9 triggers |
| MathematicsSkill | family | Aptitude for Mathematics | 1 | SiegeEngineering +10, Trading +5, Construction +5 | 5 triggers: religion islam / religion catholic |
| InspiringSpeaker | family | Can Tell a Tale > Great Speaker > Inspirational Speaker | 3 | Law +2, TroopMorale +2, Command +1 | 12 triggers: religion polish / religion imperial |
| BoringSpeaker | family | Poor Speaker > Awkward Speaker > Incredibly Boring | 3 | Law -2, TroopMorale -2, Command -1 | 11 triggers: religion polish / religion imperial |
| Cultured | family | Cultured > Very Cultured | 2 | LocalPopularity +2, TroopMorale -1 | 10 triggers: religion islam / faction leader |
| Rabblerouser | family | Instigator > Agitator > Provoker > Leader of the Mob | 4 | LocalPopularity +4, Unrest +2 | 9 triggers: religion polish / religion imperial |
| Humane | family | Personal Loss > Doubts War's Point > War is Hell! | 3 | Command +1, Piety +1 | 3 triggers |
| Hardened | family | Hardened to Battle > Tempered by Violence > Twisted by Violence | 3 | HitPoints +2, TroopMorale -2, Piety -2, Chivalry -1 | 3 triggers |
| SeverelyWounded | family | Severely Wounded | 1 | MovementPoints -5, HitPoints -2 | 5 triggers |
| FactionFutureRegent | family | Heir Presumptive | 1 | PersonalSecurity +1 | 3 triggers |
| FactionRegent | family | Regent | 1 | Command +1, PersonalSecurity +2 | 1 triggers |
| NoHeirYet | family | Lacks a Legitimate Heir | 1 | Authority -2, LocalPopularity -1 | 43 triggers: faction england; faction leader / faction france; faction leader |
| EnviousOfHeir | family | Envies the Heir | 1 | Loyalty -1 | 5 triggers |
| RivalConquer_Constantinople | family | Conqueror of Constantinople | 1 | Command +2, Authority +2, TroopMorale +1 | 1 triggers: towns Constantinople |
| GreekConquer_Constantinople | family | Savior of Constantinople | 1 | Command +1, Authority +2, Law +1, TroopMorale +1 | 1 triggers: towns Constantinople |
| RivalConquer_Constantinople1 | family | Conqueror of Constantinople | 1 | Command +2, Authority +2, TroopMorale +1, Loyalty -1 | 1 triggers: towns Constantinople |
| GreekConquer_Constantinople1 | family | Saviour of Constantinople | 1 | Command +1, Authority +2, Law +1, TroopMorale +1, Loyalty -1 | 1 triggers: towns Constantinople |
| Visit_Jerusalem | family | Pilgrim to Jerusalem | 1 | Piety +3 | 6 triggers: religion polish; towns Jerusalem / religion imperial; towns Jerusalem |
| Visit_Jerusalem_orthodox | family | Pilgrim to Jerusalem | 1 | Piety +2 | 3 triggers: religion orthodox; towns Jerusalem / religion northmen; towns Jerusalem |
| Visit_Jerusalem_islamic | family | Pilgrim to Jerusalem | 1 | Piety +1 | 3 triggers: religion islam; towns Jerusalem / religion catholic; towns Jerusalem |
| Visit_Jerusalem2 | family | Pilgrim to Jerusalem | 1 | Piety -1, Loyalty -1 | 6 triggers: religion polish; towns Jerusalem / religion imperial; towns Jerusalem |
| Visit_Rome | family | Pilgrim to Rome | 1 | Piety +2 | 6 triggers: religion polish; towns Rome / religion imperial; towns Rome |
| Visit_Santiago | family | Pilgrim to el Camino de Santiago | 1 | Piety +2 | 6 triggers: religion polish; towns Leon / religion imperial; towns Leon |
| Visit_Constantinople | family | Visited Hagia Sophia | 1 | Piety +2 | 6 triggers: religion orthodox; towns Constantinople / religion northmen; towns Constantinople |
| Visit_Mecca | family | Pilgrimage to Mecca | 1 | Piety +3 | 6 triggers: religion islam; towns Mecca / religion catholic; towns Mecca |
| Visit_Medina2 | family | Hajj to Medina | 1 | Piety +1 | 6 triggers: religion islam; towns Medina / religion catholic; towns Medina |
| VendettaSet | family | Hidden | 1 |  | 112 triggers |
| VendettaVenice | family | Vendetta against the Easterlings of Rhun | 1 | Combat_V_Faction_Venice +1 | 5 triggers |
| VendettaSicily | family | Vendetta against the Gondorians | 1 | Combat_V_Faction_Sicily +1 | 5 triggers |
| VendettaMilan | family | Vendetta against the Rohirrim | 1 | Combat_V_Faction_Milan +1 | 5 triggers |
| VendettaPapal_States | family | Vendetta against the servants of the Dark Lord | 1 | Combat_V_Faction_Papal_States +1 | 5 triggers |
| VendettaDenmark | family | Vendetta against the Noldor | 1 | Combat_V_Faction_Denmark +1 | 5 triggers |
| VendettaEgypt | family | Vendetta against the Eldar | 1 | Combat_V_Faction_Egypt +1 | 5 triggers |
| VendettaScotland | family | Vendetta against the Men of Dale | 1 | Combat_V_Faction_Scotland +1 | 5 triggers |
| VendettaCumans | family | Vendetta against the Undead | 1 | Combat_V_Faction_Cumans +1 | 5 triggers |
| VendettaMongols | family | Vendetta against the Sindar | 1 | Combat_V_Faction_Mongols +1 | 5 triggers |
| VendettaTurks | family | Vendetta against the Rangers of Eriador | 1 | Combat_V_Faction_Turks +1 | 5 triggers |
| VendettaFrance | family | Vendetta against the Yrch | 1 | Combat_V_Faction_France +1 | 5 triggers |
| VendettaHRE | family | Vendetta against the Goblins | 1 | Combat_V_Faction_HRE +1 | 5 triggers |
| VendettaEngland | family | Vendetta against the Uruks | 1 | Combat_V_Faction_England +1 | 5 triggers |
| VendettaPortugal | family | Vendetta against the Ondonti | 1 | Combat_V_Faction_Portugal +1 | 5 triggers |
| VendettaPoland | family | Vendetta against the Commonwealth | 1 | Combat_V_Faction_Poland +1 | 5 triggers |
| VendettaByzantium | family | Vendetta against the Dunedain of Arnor | 1 | Combat_V_Faction_Byzantium +1 | 5 triggers |
| VendettaMoors | family | Vendetta against the Dwarves of Norgebor | 1 | Combat_V_Faction_Moors +1 | 5 triggers |
| VendettaRussia | family | Vendetta against the Thorns | 1 | Combat_V_Faction_Russia +1 | 5 triggers |
| VendettaSpain | family | Vendetta against the Haradrim | 1 | Combat_V_Faction_Spain +1 | 5 triggers |
| VendettaHungary | family | Vendetta against the Dawi of Alpen Luin | 1 | Combat_V_Faction_Hungary +1 | 5 triggers |
| VendettaAragon | family | Vendetta against the Swan Knights of Dol Amroth | 1 | Combat_V_Faction_Aragon +1 | 5 triggers |
| VendettaLithuania | family | Vendetta against Europa Individa | 1 | Combat_V_Faction_Lithuania +1 | 5 triggers |
| VendettaKievan_Rus | family | Vendetta against the Forest Hordes | 1 | Combat_V_Faction_Kievan_Rus +1 | 5 triggers |
| VendettaTeutonic_Order | family | Vendetta against the Dominion of the North | 1 | Combat_V_Faction_Teutonic_Order +1 | 5 triggers |
| VendettaTimurids | family | Vendetta against the Black Numenoreans of Adunaim | 1 | Combat_V_Faction_Timurids +1 | 5 triggers |
| VendettaNorway | family | Vendetta against the Dwarves of Lacon-Um | 1 | Combat_V_Faction_Norway +1 | 5 triggers |
| VendettaJerusalem | family | Vendetta against the Imperium of Man | 1 | Combat_V_Faction_Jerusalem +1 | 5 triggers |
| VendettaKwarezm | family | Vendetta against the Tanarukk | 1 | Combat_V_Faction_Kwarezm +1 | 5 triggers |
| Factionleader | family | Faction Leader | 1 | Authority +3, PersonalSecurity +3, Level +2, Fertility +2 | 1 triggers |
| Factionheir | family | Heir Apparent | 1 | PersonalSecurity +2, Level +1, Fertility +1 | 8 triggers |
| Exheir | family | Former Successor | 1 | Loyalty -1 | 3 triggers: faction leader |
| BattleDread | family | Winning First > Cruel and Cunning > Merciless Mauler > Field Tyrant > Warlord of Terror | 5 | Chivalry -5, Authority +2 | 11 triggers |
| BattleChivalry | family | Fair Fighter > Noble in Battle > Bastion of Chivalry > Champion of Honour > Blessed of Battle | 5 | Chivalry +5, Authority +2 | 12 triggers |
| CaptorChivalry | family | Respects the Enemy > Compassionate Victor > Quite Merciful > Merciful Champion | 4 | Chivalry +4 | 1 triggers |
| CaptorDread | family | Disrespects Prisoners > Lacks Compassion > Quite Merciless > Merciless Conqueror | 4 | Chivalry -4 | 1 triggers |
| RansomChivalry | family | Noble Commander > Honourable Commander > Caring Commander > Merciful Commander | 4 | Chivalry +4, TroopMorale +3 | 1 triggers |
| RansomDread | family | Grim Commander > Cold Commander > Harsh Commander > Merciless Commander | 4 | Chivalry -4, TroopMorale -3 | 1 triggers |
| VictorVirtue | family | Renowned Victor > Famous Victor > Conquering Hero | 3 | Authority +3, PersonalSecurity -2, LocalPopularity +3 | 9 triggers: towns Rome / not culture greek; towns Constantinople |
| Despoiler | family | Looter > Pillager > Sacker of Cities | 3 | Looting +30, Chivalry -1 | 7 triggers: faction leader |
| Genocide | family | Brutal Conqueror > Exterminator > Butcher | 3 | Chivalry -3, Piety -3, Unrest +2, Looting +40 | 1 triggers |
| FactionKiller | family | Conqueror > Great Conqueror > Legendary Conqueror > All Conquering | 4 | Authority +4, Command +3, Chivalry -4 | 28 triggers: faction leader |
| GoodCommander | family | Promising Commander > Aspiring Commander > Proven Commander > Great Commander > Legendary Commander | 5 | Command +5, Authority +2, MovementPoints +5, LineOfSight +5 | 27 triggers |
| BadCommander | family | Unproven Commander > Incompetent Commander > Pathetic Commander > Useless Commander | 4 | Command -5, MovementPoints -3, TroopMorale -2, Loyalty -2, Authority -2 | 6 triggers |
| Disciplinarian | family | Conscientious Trainer > Drillmaster > Harsh Taskmaster | 3 | Command +1, Authority +1, TroopMorale -2, MovementPoints +4, Law +1 | 8 triggers |
| BadDisciplinarian | family | Poor Disciplinarian > Easy on the Men > Way too Lenient | 3 | Command -1, Authority -1, TroopMorale +3, MovementPoints -3, Law -1 | 5 triggers |
| GoodInfantryGeneral | family | Good with Infantry > Skilled with Infantry > Infantry Master | 3 | InfantryCommand +3 | 4 triggers: faction spain / faction portugal |
| BadInfantryGeneral | family | Poor with Infantry > Inept with Infantry > Confused with Infantry | 3 | InfantryCommand -3 | 2 triggers |
| GoodCavalryGeneral | family | Good with Cavalry > Dangerous with Cavalry > Great Cavalry Commander | 3 | CavalryCommand +3 | 9 triggers: faction lithuania / faction cumans |
| BadCavalryGeneral | family | Poor with Cavalry > Inept with Cavalry > Shameful with Cavalry | 3 | CavalryCommand -3 | 3 triggers |
| NightBattleCapable | family | Night Fighter | 1 | NightBattle +1 | 9 triggers: faction lithuania / faction cumans |
| BattleScarred | family | Marks of War > Scarred > Terribly Scarred > Brutally Scarred | 4 | Authority +2, HitPoints +8 | 5 triggers |
| Berserker | family | Fierce in Battle > Crazy in Battle > Berserker | 3 | Chivalry -4, TroopMorale +3, Attack +3, Defence -3, HitPoints +4 | 8 triggers: faction denmark / faction norway |
| TooOldToFight | family | Beyond Battle | 1 | HitPoints -4, MovementPoints -3, TroopMorale -1, Command -1 | 3 triggers |
| FearsVenice | family | Wary of the Easterlings of Rhun > Fears the Easterlings of Rhun > Terrified of the Easterlings of Rhun | 3 | TroopMorale -1, Combat_V_Faction_Venice -3 | 2 triggers |
| HatesVenice | family | Dislikes the Easterlings of Rhun > Hates the Easterlings of Rhun > Loathes the Easterlings of Rhun | 3 | Combat_V_Faction_Venice +3 | 5 triggers |
| FearsSicily | family | Wary of the Gondorians > Fears the Gondorians > Terrified of the Gondorians | 3 | TroopMorale -1, Combat_V_Faction_Sicily -3 | 2 triggers |
| HatesSicily | family | Dislikes the Gondorians > Hates the Gondorians > Loathes the Gondorians | 3 | Combat_V_Faction_Sicily +3 | 5 triggers |
| FearsMilan | family | Wary of the Rohirrim > Fears the Rohirrim > Terrified of the Rohirrim | 3 | TroopMorale -1, Combat_V_Faction_Milan -3 | 2 triggers |
| HatesMilan | family | Dislikes the Rohirrim > Hates the Rohirrim > Loathes the Rohirrim | 3 | Combat_V_Faction_Milan +3 | 6 triggers: faction venice |
| FearsPapal_States | family | Wary of the servants of the Dark Lord > Fears the servants of the Dark Lord > Terrified of the servants of the Dark Lord | 3 | TroopMorale -1, Combat_V_Faction_Papal_States -3 | 2 triggers |
| HatesPapal_States | family | Dislikes the servants of the Dark Lord > Hates the servants of the Dark Lord > Loathes the servants of the Dark Lord | 3 | Combat_V_Faction_Papal_States +3 | 6 triggers |
| FearsDenmark | family | Wary of the Noldor > Fears the Noldor > Terrified of the Noldor | 3 | TroopMorale -1, Combat_V_Faction_Denmark -3 | 2 triggers |
| HatesDenmark | family | Dislikes the Noldor > Hates the Noldor > Loathes the Noldor | 3 | Combat_V_Faction_Denmark +3 | 5 triggers |
| FearsEgypt | family | Wary of the Eldar > Fears the Eldar > Terrified of the Eldar | 3 | TroopMorale -1, Combat_V_Faction_Egypt -3 | 2 triggers |
| HatesEgypt | family | Dislikes the Eldar > Hates the Eldar > Loathes the Eldar | 3 | Combat_V_Faction_Egypt +3 | 5 triggers |
| FearsScotland | family | Wary of the Men of Dale > Fears the Men of Dale > Terrified of the Men of Dale | 3 | TroopMorale -1, Combat_V_Faction_Scotland -3 | 2 triggers |
| HatesScotland | family | Dislikes the Men of Dale > Hates the Men of Dale > Loathes the Men of Dale | 3 | Combat_V_Faction_Scotland +3 | 6 triggers: faction england |
| FearsCumans | family | Wary of the Undead > Fears the Undead > Terrified of the Undead | 3 | TroopMorale -1, Combat_V_Faction_Cumans -3 | 2 triggers |
| HatesCumans | family | Dislikes the Undead > Hates the Undead > Loathes the Undead | 3 | Combat_V_Faction_Cumans +3 | 5 triggers |
| FearsMongols | family | Wary of the Sindar > Fears the Sindar > Terrified of the Sindar | 3 | TroopMorale -1, Combat_V_Faction_Mongols -3 | 2 triggers |
| HatesMongols | family | Dislikes the Sindar > Hates the Sindar > Loathes the Sindar | 3 | Combat_V_Faction_Mongols +3 | 5 triggers |
| FearsTurks | family | Wary of the Rangers of Eriador > Fears the Rangers of Eriador > Terrified of the Rangers of Eriador | 3 | TroopMorale -1, Combat_V_Faction_Turks -3 | 2 triggers |
| HatesTurks | family | Dislikes the Rangers of Eriador > Hates the Rangers of Eriador > Loathes the Rangers of Eriador | 3 | Combat_V_Faction_Turks +3 | 6 triggers: religion islam |
| FearsFrance | family | Wary of the Yrch > Fears the Yrch > Terrified of the Yrch | 3 | TroopMorale -1, Combat_V_Faction_France -3 | 2 triggers |
| HatesFrance | family | Dislikes the Yrch > Hates the Yrch > Loathes the Yrch | 3 | Combat_V_Faction_France +3 | 6 triggers: faction england |
| FearsHRE | family | Wary of the Goblins > Fears the Goblins > Terrified of the Goblins | 3 | TroopMorale -1, Combat_V_Faction_HRE -3 | 2 triggers |
| HatesHRE | family | Dislikes the Goblins > Hates the Goblins > Loathes the Goblins | 3 | Combat_V_Faction_HRE +3 | 6 triggers: faction poland |
| FearsEngland | family | Wary of the Uruks > Fears the Uruks > Terrified of the Uruks | 3 | TroopMorale -1, Combat_V_Faction_England -3 | 2 triggers |
| HatesEngland | family | Dislikes the Uruks > Hates the Uruks > Loathes the Uruks | 3 | Combat_V_Faction_England +3 | 7 triggers: faction scotland / faction france |
| FearsPortugal | family | Wary of the Ondonti > Fears the Ondonti > Terrified of the Ondonti | 3 | TroopMorale -1, Combat_V_Faction_Portugal -3 | 2 triggers |
| HatesPortugal | family | Dislikes the Ondonti > Hates the Ondonti > Loathes the Ondonti | 3 | Combat_V_Faction_Portugal +3 | 6 triggers: faction moors |
| FearsPoland | family | Wary of the Commonwealth > Fears the Commonwealth > Terrified of the Commonwealth | 3 | TroopMorale -1, Combat_V_Faction_Poland -3 | 2 triggers |
| HatesPoland | family | Dislikes the Commonwealth > Hates the Commonwealth > Loathes the Commonwealth | 3 | Combat_V_Faction_Poland +3 | 5 triggers |
| FearsByzantium | family | Wary of the Dunedain of Arnor > Fears the Dunedain of Arnor > Terrified of the Dunedain of Arnor | 3 | TroopMorale -1, Combat_V_Faction_Byzantium -3 | 2 triggers |
| HatesByzantium | family | Dislikes the Dunedain of Arnor > Hates the Dunedain of Arnor > Loathes the Dunedain of Arnor | 3 | Combat_V_Faction_Byzantium +3 | 5 triggers |
| FearsMoors | family | Wary of the Dwarves of Norgebor > Fears the Dwarves of Norgebor > Terrified of the Dwarves of Norgebor | 3 | TroopMorale -1, Combat_V_Faction_Moors -3 | 2 triggers |
| HatesMoors | family | Dislikes the Dwarves of Norgebor > Hates the Dwarves of Norgebor > Loathes the Dwarves of Norgebor | 3 | Combat_V_Faction_Moors +3 | 7 triggers: faction spain / faction portugal |
| FearsRussia | family | Wary of the Thorns > Fears the Thorns > Terrified of the Thorns | 3 | TroopMorale -1, Combat_V_Faction_Russia -3 | 2 triggers |
| HatesRussia | family | Dislikes the Thorns > Hates the Thorns > Loathes the Thorns | 3 | Combat_V_Faction_Russia +3 | 5 triggers |
| FearsSpain | family | Wary of the Haradrim > Fears the Haradrim > Terrified of the Haradrim | 3 | TroopMorale -1, Combat_V_Faction_Spain -3 | 2 triggers |
| HatesSpain | family | Dislikes the Haradrim > Hates the Haradrim > Loathes the Haradrim | 3 | Combat_V_Faction_Spain +3 | 6 triggers: faction moors |
| FearsHungary | family | Wary of the Dawi of Alpen Luin > Fears the Dawi of Alpen Luin > Terrified of the Dawi of Alpen Luin | 3 | TroopMorale -1, Combat_V_Faction_Hungary -3 | 2 triggers |
| HatesHungary | family | Dislikes the Dawi of Alpen Luin > Hates the Dawi of Alpen Luin > Loathes the Dawi of Alpen Luin | 3 | Combat_V_Faction_Hungary +3 | 5 triggers |
| FearsAragon | family | Wary of the Swan Knights of Dol Amroth > Fears the Swan Knights of Dol Amroth > Terrified of the Swan Knights of Dol Amroth | 3 | TroopMorale -1, Combat_V_Faction_Aragon -3 | 2 triggers |
| HatesAragon | family | Dislikes the Swan Knights of Dol Amroth > Hates the Swan Knights of Dol Amroth > Loathes the Swan Knights of Dol Amroth | 3 | Combat_V_Faction_Aragon +3 | 5 triggers |
| FearsLithuania | family | Wary of Europa Individa > Fears Europa Individa > Terrified of Europa Individa | 3 | TroopMorale -1, Combat_V_Faction_Lithuania -3 | 2 triggers |
| HatesLithuania | family | Dislikes Europa Individa > Hates Europa Individa > Loathes Europa Individa | 3 | Combat_V_Faction_Lithuania +3 | 5 triggers |
| FearsKievan_Rus | family | Wary of the Forest Hordes > Fears the Forest Hordes > Terrified of the Forest Hordes | 3 | TroopMorale -1, Combat_V_Faction_Kievan_Rus -3 | 2 triggers |
| HatesKievan_Rus | family | Dislikes the Forest Hordes > Hates the Forest Hordes > Loathes the Forest Hordes | 3 | Combat_V_Faction_Kievan_Rus +3 | 5 triggers |
| FearsTeutonic_Order | family | Wary of the Dominion of the North > Fears the Dominion of the North > Terrified of the Dominion of the North | 3 | TroopMorale -1, Combat_V_Faction_Teutonic_Order -3 | 2 triggers |
| HatesTeutonic_Order | family | Dislikes the Dominion of the North > Hates the Dominion of the North > Loathes the Dominion of the North | 3 | Combat_V_Faction_Teutonic_Order +3 | 5 triggers |
| FearsTimurids | family | Wary of the Black Numenoreans of Adunaim > Fears the Black Numenoreans of Adunaim > Terrified of the Black Numenoreans of Adunaim | 3 | TroopMorale -1, Combat_V_Faction_Timurids -3 | 2 triggers |
| HatesTimurids | family | Dislikes the Black Numenoreans of Adunaim > Hates the Black Numenoreans of Adunaim > Loathes the Black Numenoreans of Adunaim | 3 | Combat_V_Faction_Timurids +3 | 5 triggers |
| FearsNorway | family | Wary of the Dwarves of Lacon-Um > Fears the Dwarves of Lacon-Um > Terrified of the Dwarves of Lacon-Um | 3 | TroopMorale -1, Combat_V_Faction_Norway -3 | 2 triggers |
| HatesNorway | family | Dislikes the Dwarves of Lacon-Um > Hates the Dwarves of Lacon-Um > Loathes the Dwarves of Lacon-Um | 3 | Combat_V_Faction_Norway +3 | 5 triggers |
| FearsJerusalem | family | Wary of the Imperium of Man > Fears the Imperium of Man > Terrified of the Imperium of Man | 3 | TroopMorale -1, Combat_V_Faction_Jerusalem -3 | 2 triggers |
| HatesJerusalem | family | Dislikes the Imperium of Man > Hates the Imperium of Man > Loathes the Imperium of Man | 3 | Combat_V_Faction_Jerusalem +3 | 5 triggers |
| FearsKwarezm | family | Wary of the Tanarukk > Fears the Tanarukk > Terrified of the Tanarukk | 3 | TroopMorale -1, Combat_V_Faction_Kwarezm -3 | 2 triggers |
| HatesKwarezm | family | Dislikes the Tanarukk > Hates the Tanarukk > Loathes the Tanarukk | 3 | Combat_V_Faction_Kwarezm +3 | 5 triggers |
| ReligionStarter | family | General Religion | 1 | Piety +3 | 4 triggers |
| LoyaltyStarter | family | Loyalty Starting Value | 1 | Loyalty +5 | 4 triggers |
| Intelligent | family | Sharp > Intelligent > Genius | 3 | Command +2, Authority +3, Trading +10, TaxCollection +10 | 29 triggers: religion polish / religion imperial |
| NaturalMilitarySkill | family | Talent for Command > Natural Commander > Born to Command > Born Conqueror | 4 | Command +4 | 11 triggers |
| Drink | family | Social Drinker > Gets Merry > Steady Drinker > Drunken Heathen > Alcoholic > Paralytic | 6 | Command -5, Authority -5, TaxCollection -10 | 39 triggers: religion polish / religion imperial |
| Sobriety | family | Sensible Drinker > Sober > Abhors Drink | 3 | Command +1, TroopMorale -2, PersonalSecurity +2, LocalPopularity -2 | 25 triggers: religion polish / religion imperial |
| Feck | family | Strong Language > Foul Mouthed > Spits Venom > Utterly Profane | 4 | Chivalry -4, Piety -4, Loyalty -2, Authority -2, TroopMorale +4 | 10 triggers: faction scotland |
| Arse | family | Uninhibited > Shameful > Too Well Groomed > Shameless Queen | 4 | Command -3, Authority -5 | 5 triggers |
| Girls | family | Red Blooded > Womaniser > Adulterer > Lecherous Fiend > Sexual Predator | 5 | Chivalry -2, TroopMorale -2 | 28 triggers: religion polish / religion imperial |
| Brave | family | Brave > Dauntless > Courageous > Inspirationally Brave > Has no Fear | 5 | Authority +2, TroopMorale +2, HitPoints +3 | 16 triggers: faction england / faction france |
| Coward | family | Faltering Courage > Fears Conflict > Cowardly > Slave to Fear | 4 | TroopMorale -4 | 6 triggers |
| Slothful | family | Lazy > Too Comfortable > Slothful > Indolent Lump | 4 | Authority -2, MovementPoints -3, TaxCollection -15 | 6 triggers: faction leader |
| Energetic | family | Eager > Energetic > Driven > Blessed With Vigor | 4 | Authority +2, MovementPoints +4 | 9 triggers: faction leader / faction cumans |
| Xenophobia | family | Nervous of Outsiders > Distrusts Foreigners > Total Bigot | 3 | PublicSecurity +3 | 4 triggers |
| Xenophilia | family | Tolerant to Foreigners > Welcomes Outlanders > Fascinated by Foreigners | 3 | PublicSecurity -3 | 5 triggers |
| PublicAtheism | family | Religiously Improper > Humanist > Atheist > Despises Religion | 4 | Piety -5, Unrest +8 | 8 triggers |
| PublicFaith | family | Religiously Proper > Religiously Minded > Religiously Devout > Pious Ruler | 4 | Piety +5, LocalPopularity +2, Authority +1 | 33 triggers: faction leader / religion islam |
| GoodAdministrator | family | Budding Bureaucrat > Skilled Bureaucrat > Superb Administrator | 3 | Trading +10, Law +3 | 15 triggers: religion islam / religion catholic |
| BadAdministrator | family | Poor Administrator > Inefficient Administrator > Total Incompetence | 3 | Trading -10 | 3 triggers |
| LogisticalSkill | family | Understands Logistics > Logistics Expert > Logistician | 3 | TroopMorale +3, MovementPoints +3 | 6 triggers: faction lithuania / faction cumans |
| PoorLogistics | family | Poor Logistician | 1 | Command -1, TroopMorale -2, MovementPoints -2 | 1 triggers |
| Epicurean | family | Refined Tastes > Expensive Tastes > Exotic Tastes | 3 | Trading +10, BribeResistance -15 | 7 triggers |
| Stoic | family | Reserved > Stone Faced > Utterly Stoic | 3 | Loyalty +2, BribeResistance +30 | 7 triggers: faction hre |
| Austere | family | Severe > Austere > Severely Austere | 3 | Loyalty +2, BribeResistance +30, TaxCollection +10 | 6 triggers |
| Aesthetic | family | An Eye for Beauty > Admirer of Beauty > Aesthete | 3 | Command -3, BribeResistance -2, Squalor -2 | 10 triggers: religion islam |
| Ignorance | family | Ignorant > Sadly Ignorant > Blissfully Ignorant | 3 | Authority -2, Trading -10, TaxCollection -10 | 4 triggers |
| Gambling | family | Enjoys a Wager > Gambler > Problem Gambler > Slave to Luck | 4 | Trading -20, BribeResistance -4 | 9 triggers |
| SpyMaster | family | Espionage > Espionage Expert > Master of Espionage | 3 | Chivalry -1, PublicSecurity +2, TrainingAgents +6 | 2 triggers: faction leader |
| AssassinMaster | family | Open to Murder > Mixes with Killers > Master of Assassins | 3 | Chivalry -3, PersonalSecurity +2, TrainingAgents +5 | 2 triggers: faction leader |
| CounterSpy | family | Counter-Spy > Counter-Espionage > Spycatcher | 3 | Chivalry +1, LineOfSight +1, PublicSecurity +4 | 1 triggers |
| AssassinCatcher | family | Survivor > Blessed Survivor > Instinctive Survivor | 3 | Chivalry +2, LineOfSight +1, PersonalSecurity +4 | 1 triggers |
| LaxPersonalSecurity | all | Unconcerned > Lacks Caution > No Sense of Mortality | 3 | PersonalSecurity -4 | 2 triggers |
| HighPersonalSecurity | all | Mindful of Risks > Healthy Caution > Morbidly Mortal | 3 | PersonalSecurity +4 | 2 triggers |
| Trusting | family | Naive > Trusting > Overly Trusting | 3 | PersonalSecurity -3 | 3 triggers |
| Paranoia | family | Slow to Trust > Overly Suspicious > Paranoid > Completely Paranoid | 4 | Command -2, Authority -2, PersonalSecurity +4 | 5 triggers |
| Liar | family | Avoids the Truth > Bends the Truth > Liar > Pathological Liar | 4 | Authority -3 | 3 triggers |
| Embezzler | family | Deep Pockets > Fraudulent > Embezzler | 3 | TaxCollection -30 | 3 triggers |
| DeceiverVirtue | family | Convincing > Deceptive > Total Deceiver | 3 | Loyalty -3, Authority +3 | 9 triggers: faction leader |
| Upright | family | Honest > Trustworthy > Utterly Immaculate | 3 | Loyalty +3, BribeResistance +30, Law +6 | 14 triggers: religion polish / religion imperial |
| Corrupt | family | Dubious > Underhanded > Corrupt | 3 | Loyalty -2, BribeResistance -6, TaxCollection -30, Law -3 | 9 triggers: religion islam |
| Authoritarian | family | Firm Ruler > Strict Ruler > Total Authoritarian | 3 | Authority +2, Unrest +3, Law +6 | 4 triggers |
| NonAuthoritarian | family | Fair Ruler > Understanding Ruler > Liberal Leader | 3 | Authority -2, Unrest -6, Law -3 | 2 triggers |
| Disloyal | family | Speaks of Loyalty > Mixed Loyalties > Disloyal > Actively Disloyal | 4 | Chivalry -2, Loyalty -4 | 7 triggers |
| Loyal | family | Generally Loyal > Loyal > Very Loyal > Loyal Beyond Question | 4 | Chivalry +3, Loyalty +4 | 17 triggers |
| Cuckold | family | Trouble at Home > Cuckold > Laughing Stock > Lacks Manhood | 4 | Authority -4 | 2 triggers |
| GoodFarmer | family | Farming Knowledge > Rural Expert > Agriculturalist | 3 | Farming +3 | 2 triggers |
| GoodMiner | family | Mining Knowledge > Mining Expert > Geologist | 3 | Mining +30 | 3 triggers |
| GoodEngineer | family | Admires Technology > Mechanically Minded > Engineer | 3 | SiegeAttack +2, SiegeEngineering +60 | 3 triggers |
| BadEngineer | family | Questions Technology > Befuddled by Machines > Distrusts Evil Machinery! | 3 | SiegeAttack -3 | 1 triggers |
| GoodTrader | family | Understands Trade > Trader > Master Trader | 3 | Trading +30 | 15 triggers: faction venice / faction portugal |
| BadTrader | family | Fiscally Challenged > Incompetent Trader > Trading Liability | 3 | Trading -30 | 2 triggers |
| Just | family | A Sense of Justice > Just > Serves Justice | 3 | Chivalry +3, Law +3 | 1 triggers |
| Unjust | family | Swift to Judge > Lacks Justice > Unjust | 3 | Chivalry -3, Unrest +3 | 3 triggers |
| HarshJustice | family | Hard Justice > Harsh Justice > Severe Justice | 3 | Chivalry -1, Unrest +3, Law +6 | 6 triggers: faction hre |
| LenientJustice | family | Soft Judge > Merciful Judge > Kind Judge | 3 | Chivalry +1, Law -3 | 1 triggers |
| HarshRuler | family | Iron Fisted > Harsh Ruler > Cruel Ruler | 3 | Chivalry -3, PersonalSecurity -2, Squalor +2, Law +3 | 4 triggers |
| KindRuler | family | Reasonable Ruler > Kind Ruler > Benevolent Ruler | 3 | Chivalry +3, Squalor -3 | 4 triggers |
| GoodBuilder | family | Active Builder > Urban Planner > Great Builder | 3 | Construction +15, Squalor -3 | 10 triggers |
| BadBuilder | family | Not Constructive > Sloppy Builder > Abhors Construction | 3 | Construction -15, Squalor +3 | 2 triggers |
| Generous | family | Generous > Openly Giving > Overly Generous | 3 | Trading -5, TaxCollection -10 | 5 triggers: faction hre |
| Miserly | family | Mean with Money > Hoarder of Wealth > Miserly | 3 | Trading +5, TaxCollection +10, Squalor +3 | 7 triggers: faction scotland / faction leader |
| Noctophobia | family | Spooked at Night > Fear of the Dark > Noctophobic | 3 | NightBattle -3, PersonalSecurity +2 | 3 triggers |
| Noctophilia | family | Likes the Dark > Effective at Night > Nocturnal | 3 | NightBattle +3 | 2 triggers |
| Perverted | family | Sexually Liberated > Sexually Eccentric > Sexually Debauched > Sexually Perverse > Sexually Corrupt > Diabolically Degenerate | 6 | Piety -4, Authority -2, LocalPopularity -5 | 3 triggers |
| Scout | family | Adopts Scouting > Adept Scout > Reconnaissance Expert | 3 | LineOfSight +3 | 3 triggers: faction mongols |
| Inbred | family | A Bit Odd > Of Dubious Lineage > Inbred > Woefully Inbred > Spawn of Incest > Betrothed to Mother | 6 | Command -3, Authority -3, TaxCollection -15 | 11 triggers |
| Handsome | family | Handsome > Physically Attractive > Striking to Behold > Physically Flawless | 4 | Command -1, Authority +1, LocalPopularity +4 | 10 triggers |
| Ugly | family | Plain > A Bit Rough > Ugly > Repulsive to Behold > Cruelly Deformed | 5 | Fertility -3 | 12 triggers: faction england |
| Fertile | family | Virile > Fertile > Prolific | 3 | Fertility +3 | 6 triggers |
| Infertile | family | Effete > Infertile > Lame of Loin | 3 | Fertility -3 | 6 triggers |
| GoodTaxman | family | Good with Taxes > Thorough Taxman > Cruelly Exacting Taxman | 3 | TaxCollection +30, Unrest +2 | 2 triggers |
| BadTaxman | family | Poor with Taxes > Sloppy Taxman > Tax Farmer | 3 | TaxCollection -15 | 3 triggers |
| Superstitious | family | Silly Beliefs > Superstitious > Slave to Superstition | 3 | Piety -2, Authority -1, TroopMorale -2 | 6 triggers |
| Pragmatic | family | Mostly Rational > No Nonsense > Utterly Pragmatic | 3 | Authority +3, TroopMorale +2 | 3 triggers |
| ExpensiveTastes | family | Extravagant > Royally Extravagant > Wildly Extravagant | 3 | Construction -15, TaxCollection -30, Squalor -2 | 9 triggers |
| Cheapskate | family | Cheap > Tight > Total Cheapskate | 3 | Construction +15, TaxCollection +15, Squalor +3 | 3 triggers |
| Hypochondriac | family | Feeling Poorly > Delusions of Illness > Hypochondriac | 3 | TroopMorale -2, Attack -2, HitPoints -6 | 3 triggers |
| TouchedByTheGods | family | Servant of the Powers > Dramatic Visions > Vision of Prophecy | 3 | Piety +6 | 3 triggers: faction teutonic_order |
| Sane | family | Sane | 1 |  | 3 triggers |
| Insane | family | Dysfunctional > Quite Mad > Utterly Insane | 3 | Authority -4, TroopMorale -3 | 1 triggers |
| Deranged | family | Skewed View > Deranged > Dangerously Mad | 3 | Command -3, Authority -3, TroopMorale -2, Trading -10, TaxCollection -5 | 7 triggers |
| Bloodthirsty | family | Fine with Blood > Sanguinary > Bloodthirsty | 3 | Chivalry -3, Command -1, TroopMorale -3 | 7 triggers |
| Haemophobic | family | Un-Manly > Disgusted by Blood > Fears Blood | 3 | Authority -3, TroopMorale -3 | 2 triggers |
| Anger | family | Easily Riled > Seethes with Anger > Driven by Rage | 3 | Chivalry -2, Command +2, TroopMorale -2 | 6 triggers: faction hungary / faction spain |
| Lewd | family | Crude > Lewd > Shamelessly Lewd | 3 | Authority -3, BribeResistance -5 | 4 triggers |
| Prim | family | Proper Morals > Prim > Holier than Thou | 3 | Command -1, Authority +2, BribeResistance +4, Squalor -1, Unrest +3, Law +3 | 18 triggers: religion islam / religion catholic |
| Gregarious | family | Sociable > Gregarious > Everyone's Friend | 3 | TroopMorale +2, LocalPopularity +3 | 3 triggers |
| Introvert | family | Aloof > Introverted > Totally Closed | 3 | TroopMorale -2, LocalPopularity -3 | 4 triggers |
| Senile | family | Somewhat Senile > Senile > Totally Senile | 3 | Command -6, Authority -2 | 2 triggers |
| ContentGeneral | family | Feels Appreciated > Feels Respected > Feels Honoured | 3 | Loyalty +5 | 6 triggers: faction leader |
| DiscontentGeneral | family | Feels Unappreciated > Feels Disrespected > Feels Dishonoured | 3 | Loyalty -5 | 9 triggers: faction leader |
| ReligiousActivity | family | Religious > Dutifully Religious > Religiously Active > Devoutly Religious | 4 | Chivalry +2, Piety +4 | 37 triggers: religion islam / religion catholic |
| ReligiousInactivity | family | Neglects Religion > Religiously Ignorant | 2 | Piety -2 | 6 triggers |
| ForcedReligious | family | Conforming > Reverant > Godfearing | 3 | Piety +3, TroopMorale -1 | 1 triggers |
| FathersLegacy | family | Proud Legacy > Strong Legacy > Mighty Legacy | 3 | Authority +3 | 3 triggers |
| ChivalryLegacy | family | Chivalrous Father > Legacy of Chivalry | 2 | Chivalry +2 | 2 triggers |
| DreadLegacy | family | Dreaded Father > Legacy of Dread | 2 | Chivalry -2 | 2 triggers |
| StrategyDread | family | Mean Leader > Cruel Leader > Merciless Leader > Malevolent Leader > Tyranical Leader | 5 | Chivalry -5, Authority +3 | 19 triggers: faction leader |
| StrategyChivalry | family | Fair in Rule > Noble in Rule > Chivalrous in Rule > Honourable Ruler > Saintly Ruler | 5 | Chivalry +5, Authority +3 | 17 triggers: faction leader / faction france |
| Cursed | family | Hexxed > Cursed > Blighted > Damned | 4 | Piety -3, Command -4, Authority -2, TroopMorale -4 | 3 triggers |
| StrickenSilly | family | Warts > Flatulant > Boil-ridden | 3 | Piety +1, Command -3, Authority -2, TroopMorale -3 | 4 triggers |
| StrickenSerious | family | Wracking Cough > Evil Illness > Stricken Down | 3 | Piety +1, Command -3, Authority -1, TroopMorale -3 | 3 triggers |
| TourneyKnight | family | Tourney Entrant > Fair Jouster > Good Jouster > Knight of Renown > Tourney Champion | 5 | Chivalry +3, Authority +2, CavalryCommand +2 | 2 triggers |
| HorseRacer | family | Good Racer > Great Racer > Famous Racer | 3 | Authority +1, MovementPoints +3, CavalryCommand +1 | 1 triggers |
| Sailor | admiral | Competent Sailor > Fine Officer > Worthy Admiral > Great Admiral > Legendary Admiral | 5 | NavalCommand +5 | 2 triggers: agent admiral |
| Landlubber | admiral | Poor Navigator > No Naval Nouse > Total Landlubber | 3 | NavalCommand -3 | 1 triggers: agent admiral |
| FamousPirate | admiral | Dangerous Captain > Famous Pirate > Notorious Pirate | 3 | Loyalty -3, NavalCommand +3 | 3 triggers: faction slave; agent admiral |
| ofBulgariaName | family | of Bulgaria | 1 |  | - |
| NaturalDiplomatSkill | diplomat | Diplomatic Nature > Natural Mediator > Diplomatic Genius | 3 | Influence +3, LineOfSight +1 | 3 triggers: agent diplomat |
| GoodDiplomat | diplomat | Promising Diplomat > Good Diplomat > Very Diplomatic > Superb Diplomat > Master of Diplomacy | 5 | Influence +5, LineOfSight +1 | 2 triggers |
| BadDiplomat | diplomat | Awkward Diplomat > Poor Diplomat > Undiplomatic | 3 | Influence -3 | 2 triggers |
| SmoothTalker | diplomat | Stretches Loyalties > Breaks Loyalties > Changes Loyalties | 3 | Bribery +30 | 3 triggers: agent diplomat |
| Talkative | diplomat | Talkative > Gossips > Utterly Indiscreet | 3 | Influence -3, Bribery -5 | 2 triggers |
| Secretive | diplomat | Discreet > Secretive > Impossible to Read | 3 | Influence +3, Bribery +10 | 4 triggers: agent diplomat |
| Multilingual | diplomat | Bilingual > Multilingual > Translator | 3 | Influence +3, LineOfSight +1 | 5 triggers: agent diplomat |
| ReligiousTolerance | diplomat | Not Dogmatic > Respects other Religions > Open to all Religions | 3 | Influence +3 | 3 triggers: agent diplomat |
| ReligiousIntolerance | diplomat | Dogmatic Beliefs > Religiously Intolerant > Would-be-Inquisitor | 3 | Influence -3 | 3 triggers: agent diplomat |
| BraveDiplomat | diplomat | Calm > Sworn to Duty > Practically Dauntless | 3 | Influence +3, PersonalSecurity -1 | 1 triggers: agent diplomat |
| CowardDiplomat | diplomat | Somewhat Nervous > Feeling the Risks > Trusts Nobody | 3 | Influence -3, PersonalSecurity +2 | 1 triggers: agent diplomat |
| AgentPiety | princess, merchant, spy, assassin, diplomat | AgentPiety | 1 | Piety +10 | 1 triggers: agent diplomat |
| ArmyCost | family | Besieging Enemy > Besieging Enemy > Besieging Enemy > Besieging Enemy | 4 |  | 8 triggers |
| MajorCount | family | Great Victor > Great Victor > Great Victor > Great Victor > Great Victor > Great Victor ... | 9 | Piety +1, TroopMorale +2, HitPoints +1 | 1 triggers |
| HatesSvarta | family | Dislikes the Svartalfar > Hates the Svartalfar > Loathes the Svartalfar | 3 | Combat_V_Faction_Svarta +3 | 2 triggers |
| FearsSvarta | family | Wary of the Svartalfar > Fears the Svartalfar > Terrified of the Svartalfar | 3 | TroopMorale -1, Combat_V_Faction_Svarta -3 | 2 triggers |
| VendettaSvarta | family | Vendetta against the Svartalfar | 1 | Combat_V_Faction_Svarta +1 | 2 triggers |
| HatesDaemon | family | Dislikes the Hell Host > Hates the Hell Host > Loathes the Hell Host | 3 | Combat_V_Faction_Daemon +3 | 2 triggers |
| FearsDaemon | family | Wary of the Hell Host > Fears the Hell Host > Terrified of the Hell Host | 3 | TroopMorale -1, Combat_V_Faction_Daemon -3 | 2 triggers |
| VendettaDaemon | family | Vendetta against the Hell Host | 1 | Combat_V_Faction_Daemon +1 | 2 triggers |
| Blood_Gondor | family | Of Gondor Blood | 1 | Loyalty +1, Chivalry +1 | 2 triggers: faction sicily |
| Blood_Arnor | family | Of Arnor Blood | 1 | Loyalty +1, Chivalry +1 | 2 triggers: faction byzantium |
| Blood_Eriador | family | Of Eriador Blood | 1 | Loyalty +2 | 2 triggers: faction turks |
| Blood_Dale | family | Of Dale Blood | 1 | Loyalty +2 | 2 triggers: faction scotland |
| Blood_Rohan | family | Of Rohan Blood | 1 | Loyalty +2 | 2 triggers: faction milan |
| Blood_Rhun | family | Of Rhun Blood | 1 | Loyalty +1, Chivalry +1 | 2 triggers: faction venice |
| Blood_Harad | family | Of Harad Blood | 1 | Loyalty +1, Chivalry +1 | 2 triggers: faction spain |
| Blood_Eldar | family | Of Eldar Blood | 1 | Loyalty +5 | 2 triggers: faction egypt |
| Blood_Sindar | family | Of Sindar Blood | 1 | Loyalty +5 | 2 triggers: faction mongols |
| Blood_Noldor | family | Of Noldor Blood | 1 | Loyalty +5 | 2 triggers: faction denmark |
| Blood_DolAmroth | family | Of Dol Amroth Blood | 1 | Loyalty +1, Chivalry +1 | 2 triggers: faction aragon |
| Blood_AlpenLuin | family | Of Alpen Luin Blood | 1 | Loyalty +9 | 2 triggers: faction hungary |
| Blood_Norgebor | family | Of Norgebor Blood | 1 | Loyalty +9 | 2 triggers: faction moors |
| Blood_LaconUm | family | Of Lacon-Um Blood | 1 | Loyalty +9 | 2 triggers: faction norway |
| Blood_Uruk | family | Of Uruk Blood | 1 | Loyalty +4, Chivalry -4 | 2 triggers: faction england |
| Blood_Yrch | family | Of Yrch Blood | 1 | Loyalty +6, Chivalry -6 | 2 triggers: faction france |
| Blood_Goblin | family | Of Goblin Blood | 1 | Loyalty +2, Chivalry -2 | 2 triggers: faction hre |
| Blood_Ondonti | family | Of Ondonti Blood | 1 | Loyalty +3, Chivalry +2 | 2 triggers: faction portugal |
| Blood_Tanarukk | family | Of Tanarukk Blood | 1 | Loyalty +9, Chivalry -9 | 2 triggers: faction kwarezm |
| Blood_Undead | family | Of Undying Blood | 1 | Loyalty +9, Chivalry -9 | 2 triggers: faction cumans |
| Blood_Commonwealth | family | Of Commonwealth Blood | 1 | Loyalty +5, Chivalry +5 | 2 triggers: faction poland |
| Blood_Europa | family | Of Europa Individa Blood | 1 | Loyalty +5, Chivalry +5 | 2 triggers: faction lithuania |
| Blood_Thorns | family | Of Thorn Blood | 1 | Loyalty +3, Chivalry -2 | 2 triggers: faction russia |
| Blood_Adunaim | family | Of Adunaim Blood | 1 | Loyalty +2, Chivalry -3 | 2 triggers: faction timurids |
| Blood_Dominion | family | Of Dominion Blood | 1 | Loyalty +3, Chivalry -2 | 2 triggers: faction teutonic_order |
| Blood_ForestHordes | family | Of Forest Horde Blood | 1 | Loyalty +5, Chivalry -9 | 2 triggers: faction kievan_rus |
| Blood_Imperium | family | Of Imperium of Man Blood | 1 | Loyalty +5, Chivalry +5 | 2 triggers: faction jerusalem |
| Blood_Svartalfar | family | Of Svartalfar Blood | 1 | Loyalty +7, Chivalry -5 | 2 triggers: faction svarta |
| Blood_HellHost | family | Of Hell Host Blood | 1 | Loyalty +9, Chivalry -9 | 2 triggers: faction daemon |
| Species_Elven | family | Elf | 1 |  | 1 triggers: religion orthodox |
| Species_Dwarven | family | Dwarf | 1 |  | - |
| Species_Orcish | family | Orc | 1 |  | 1 triggers: religion catholic |
| Species_Dunedain | family | Dunedain | 1 |  | 1 triggers: religion islam |
| Species_Northman | family | Northman | 1 |  | 1 triggers: religion northmen |
| Species_Easterling | family | Easterling | 1 |  | 1 triggers: religion rhun |
| Species_Haradrim | family | Haradrim | 1 |  | 1 triggers: religion pagan |
| Species_Commonwealth | family | Commonwealth Man | 1 |  | 1 triggers: religion polish |
| Species_European | family | European | 1 |  | 1 triggers: religion european |
| Species_Imperial | family | Imperial | 1 |  | 1 triggers: religion imperial |
| Species_Beastman | family | Beastman | 1 |  | 1 triggers: religion beastmen |
| Species_Undead | family | Undead | 1 |  | 1 triggers: faction cumans; religion evil |
| Species_Daemon | family | Daemon | 1 |  | 1 triggers: faction daemon; religion evil |
| HatesDunedain | family | Dislikes the Dunedain > Hates the Dunedain > Loathes the Dunedain | 3 | TroopMorale -1, Combat_V_Religion_islam +3 | 4 triggers: not religion islam |
| FearsDunedain | family | Wary of the Dunedain > Fears the Dunedain > Terrified of the Dunedain | 3 | TroopMorale -2, Combat_V_Religion_islam -3 | 8 triggers: not religion islam |
| HatesOrks | family | Dislikes Orks > Hates Orks > Loathes Orks | 3 | TroopMorale -1, Combat_V_Religion_catholic +3 | 6 triggers: not religion catholic |
| FearsOrks | family | Wary of Orks > Fears Orks > Terrified of Orks | 3 | TroopMorale -2, Combat_V_Religion_catholic -3 | 12 triggers: not religion catholic |
| HatesElves | family | Dislikes Elves > Hates Elves > Loathes Elves | 3 | TroopMorale -1, Combat_V_Religion_orthodox +3 | 3 triggers: not religion orthodox |
| FearsElves | family | Wary of Elves > Fears Elves > Terrified of Elves | 3 | TroopMorale -2, Combat_V_Religion_orthodox -3 | 6 triggers: not religion orthodox |
| HatesHaradrim | family | Dislikes the Haradrim > Hates the Haradrim > Loathes the Haradrim | 3 | TroopMorale -1, Combat_V_Religion_pagan +3 | 1 triggers: not religion pagan |
| FearsHaradrim | family | Wary of the Haradrim > Fears the Haradrim > Terrified of the Haradrim | 3 | TroopMorale -2, Combat_V_Religion_pagan -3 | 2 triggers: not religion pagan |
| HatesDwarves | family | Dislikes Dwarves > Hates Dwarves > Loathes Dwarves | 3 | TroopMorale -1, Combat_V_Religion_dwarves +3 | 4 triggers: not religion dwarves |
| FearsDwarves | family | Wary of Dwarves > Fears Dwarves > Terrified of Dwarves | 3 | TroopMorale -2, Combat_V_Religion_dwarves -3 | 8 triggers: not religion dwarves |
| HatesNorthmen | family | Dislikes Northmen > Hates Northmen > Loathes Northmen | 3 | TroopMorale -1, Combat_V_Religion_northmen +3 | 5 triggers: not religion northmen |
| FearsNorthmen | family | Wary of Northmen > Fears Northmen > Terrified of Northmen | 3 | TroopMorale -2, Combat_V_Religion_northmen -3 | 10 triggers: not religion northmen |
| HatesEasterlings | family | Dislikes Easterlings > Hates Easterlings > Loathes Easterlings | 3 | TroopMorale -1, Combat_V_Religion_rhun +3 | 1 triggers: not religion rhun |
| FearsEasterlings | family | Wary of Easterlings > Fears Easterlings > Terrified of Easterlings | 3 | TroopMorale -2, Combat_V_Religion_rhun -3 | 2 triggers: not religion rhun |
| HatesCommonwealth | family | Dislikes the Commonwealth > Hates the Commonwealth > Loathes the Commonwealth | 3 | TroopMorale -1, Combat_V_Religion_polish +3 | 1 triggers: not religion polish |
| FearsCommonwealth | family | Wary of the Commonwealth > Fears the Commonwealth > Terrified of the Commonwealth | 3 | TroopMorale -2, Combat_V_Religion_polish -3 | 2 triggers: not religion polish |
| HatesEuropeans | family | Dislikes Europeans > Hates Europeans > Loathes Europeans | 3 | TroopMorale -1, Combat_V_Religion_european +3 | 1 triggers: not religion european |
| FearsEuropeans | family | Wary of Europeans > Fears Europeans > Terrified of Europeans | 3 | TroopMorale -2, Combat_V_Religion_european -3 | 2 triggers: not religion european |
| HatesImperials | family | Dislikes Imperials > Hates Imperials > Loathes Imperials | 3 | TroopMorale -1, Combat_V_Religion_imperial +3 | 1 triggers: not religion imperial |
| FearsImperials | family | Wary of Imperials > Fears Imperials > Terrified of Imperials | 3 | TroopMorale -2, Combat_V_Religion_imperial -3 | 2 triggers: not religion imperial |
| HatesBeastmen | family | Dislikes Beastmen > Hates Beastmen > Loathes Beastmen | 3 | TroopMorale -1, Combat_V_Religion_beastmen +3 | 1 triggers: not religion beastmen |
| FearsBeastmen | family | Wary of Beastmen > Fears Beastmen > Terrified of Beastmen | 3 | TroopMorale -2, Combat_V_Religion_beastmen -3 | 2 triggers: not religion beastmen |
| HatesDarkness | family | Dislikes the servants of Darkness > Hates the servants of Darkness > Loathes the servants of Darkness | 3 | TroopMorale -1, Combat_V_Religion_evil +3 | 2 triggers: not religion evil |
| FearsDarkness | family | Wary of the servants of Darkness > Fears the servants of Darkness > Terrified of the servants of Darkness | 3 | TroopMorale -2, Combat_V_Religion_evil -3 | 4 triggers: not religion evil |
| Polonus_Schooling | family | Polonus Pupil > Polonus Graduate > Polonus Scholar > Polonus Master | 4 | CavalryCommand +3, TroopMorale +2, Chivalry +3, TaxCollection -3, Law -1, SiegeEngineering -2, Farming +2, Piety +2, Loyalty +4 | 4 triggers |
| Roman_Schooling | family | Roman Pupil > Roman Graduate > Roman Scholar > Roman Master | 4 | InfantryCommand +3, TroopMorale +2, TaxCollection +4, Law +2, Chivalry -2, MovementPoints +20, SiegeEngineering +2, Piety -2, Loyalty +4 | 4 triggers |
| Burger_Schooling | family | Burger Pupil > Burger Graduate > Burger Scholar > Burger Master | 4 | InfantryCommand +3, Unrest -2, Squalor -2, Trading +4, Mining +4, Piety +2, Loyalty +4 | 4 triggers |
| British_Schooling | family | British Pupil > British Graduate > British Scholar > British Master | 4 | InfantryCommand +3, NavalCommand +3, TaxCollection +4, Law +2, Chivalry -2, Authority +2, Trading +4, Piety -2, Loyalty +4 | 4 triggers |
| Military_Career_Polish | family | Page > Squire > Knight > Flagbearer > Lieutenant > Colonel ... | 8 | Loyalty +3, Command +2, TroopMorale +2, PersonalSecurity +2, LocalPopularity +1, Authority +1 | 3 triggers: faction poland; faction leader / faction poland; agent family; faction leader |
| Dwarven_Edu | family | Basic Dwarven Education > Journeyman of the Halls > Master of the Halls | 3 | Mining +15, Construction +15, SiegeEngineering +15, Loyalty +2, TaxCollection +10, SiegeDefence +2 | 12 triggers: culture southern_european |
