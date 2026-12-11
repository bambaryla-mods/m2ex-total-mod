# Units assigned to multiple factions (SS6.3)

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Source: `data\export_descr_unit.txt` (`ownership` line). Faction IDs are the internal ones; the in-game name is in brackets. The original faction is the first one listed in `ownership`.

Multi-faction ownership was collapsed to a single (first) faction for all units, **except**:
- units whose first faction is `slave` or whose name contains `merc` (case-insensitive) - intentionally shared mercenary/bandit-pool units, left untouched;
- `tdp_ferry` and `holk Spawn` - these are real recruitable warship types (not dead content here), so they were deliberately given ownership by **all 29 factions** instead of being collapsed or deleted.

`timurids` was stripped from the one unit that listed it (`Vampire skeleton`, which had 13 other owners already, so it was not left empty).

40 of 541 units are still shared.

| Unit | Factions it is assigned to | Original faction |
|---|---|---|
| Ithilien Rangers | slave (Rebels), sicily (Stewardship of Gondor) | slave (Rebels) |
| Master Rangers | slave (Rebels), sicily (Stewardship of Gondor) | slave (Rebels) |
| Vampire skeleton mount chaos | slave (Rebels), cumans (The Undead Locust) | slave (Rebels) |
| Grave guard | slave (Rebels), cumans (The Undead Locust) | slave (Rebels) |
| Hillmen | slave (Rebels), portugal (Angmar Domain), hre (Orcs of the Misty Mountains) | slave (Rebels) |
| Rhudaur Axemen | slave (Rebels), portugal (Angmar Domain) | slave (Rebels) |
| Rhudaur Scouts | slave (Rebels), portugal (Angmar Domain), hre (Orcs of the Misty Mountains) | slave (Rebels) |
| Variag Lancers | slave (Rebels), spain (Tribes of Harad), venice (Rhûn Khanate) | slave (Rebels) |
| Rhovanion Spearmen | slave (Rebels), scotland (Republic of Dale), byzantium (Kingdom of Arnor), sicily (Stewardship of Gondor) | slave (Rebels) |
| Rhovanion Hunters | slave (Rebels), scotland (Republic of Dale), byzantium (Kingdom of Arnor), sicily (Stewardship of Gondor) | slave (Rebels) |
| Rhovanion Rider | slave (Rebels), scotland (Republic of Dale), byzantium (Kingdom of Arnor), sicily (Stewardship of Gondor) | slave (Rebels) |
| Beorning | slave (Rebels), scotland (Republic of Dale), milan (Kingdom of Rohan), mongols (Woodland Realm), denmark (Lórien Elves) | slave (Rebels) |
| Dale Cavalry | slave (Rebels), moors (Dwarves of Erebor), scotland (Republic of Dale) | slave (Rebels) |
| holk Spawn | venice (Rhûn Khanate), sicily (Stewardship of Gondor), milan (Kingdom of Rohan), papal_states (Dark Lord of Mordor), denmark (Lórien Elves), egypt (Dominion of High Elves), scotland (Republic of Dale), cumans (The Undead Locust), mongols (Woodland Realm), turks (Grand Duchy of Arnor), france (Uruk-Hai Legions), hre (Orcs of the Misty Mountains), england (Hordes of Mordor), portugal (Angmar Domain), poland (Kingdom of Poland), byzantium (Kingdom of Arnor), moors (Dwarves of Erebor), russia (Republic of Novgorod), spain (Tribes of Harad), hungary (Dwarves of Ered Luin), aragon (Kingdom of Aragon), lithuania (Lithuania), kievan_rus (Grand Duchy of Kiev), teutonic_order (The Teutonic Order), timurids (Timurids), norway (Dwarves of Khazad-dûm), jerusalem (The Crusader States), kwarezm (Khwarezmian Empire), slave (Rebels) | venice (Rhûn Khanate) |
| Breeland Militia Spawn | slave (Rebels), turks (Grand Duchy of Arnor) | slave (Rebels) |
| Bree Archer Militia Spawn | slave (Rebels), turks (Grand Duchy of Arnor) | slave (Rebels) |
| Mordor Orcs Mercs | england (Hordes of Mordor), papal_states (Dark Lord of Mordor) | england (Hordes of Mordor) |
| Heavy Orcs Mercs | portugal (Angmar Domain), hre (Orcs of the Misty Mountains) | portugal (Angmar Domain) |
| Dunlendings Mercs | france (Uruk-Hai Legions), slave (Rebels) | france (Uruk-Hai Legions) |
| Goblin Orcs Mercs | hre (Orcs of the Misty Mountains), slave (Rebels) | hre (Orcs of the Misty Mountains) |
| Snaga Band Mercs | portugal (Angmar Domain), france (Uruk-Hai Legions), hre (Orcs of the Misty Mountains) | portugal (Angmar Domain) |
| Goblin Spears Mercs | portugal (Angmar Domain), hre (Orcs of the Misty Mountains) | portugal (Angmar Domain) |
| Snaga Skirmishers Mercs | hre (Orcs of the Misty Mountains), france (Uruk-Hai Legions), slave (Rebels) | hre (Orcs of the Misty Mountains) |
| Black Spiders Adult | slave (Rebels), england (Hordes of Mordor) | slave (Rebels) |
| Cave Trolls2 | slave (Rebels) | slave (Rebels) |
| Mercenary Wardogs | slave (Rebels), hre (Orcs of the Misty Mountains) | slave (Rebels) |
| Corsairs Mercs2 | slave (Rebels), england (Hordes of Mordor) | slave (Rebels) |
| Southron Spearmen Mercs2 | slave (Rebels), england (Hordes of Mordor) | slave (Rebels) |
| Harad Archers Mercs2 | slave (Rebels), england (Hordes of Mordor) | slave (Rebels) |
| Easterling Clansmen Mercs2 | slave (Rebels), england (Hordes of Mordor) | slave (Rebels) |
| Clansmen Spearmen | slave (Rebels), cumans (The Undead Locust) | slave (Rebels) |
| tdp_ferry | venice (Rhûn Khanate), sicily (Stewardship of Gondor), milan (Kingdom of Rohan), papal_states (Dark Lord of Mordor), denmark (Lórien Elves), egypt (Dominion of High Elves), scotland (Republic of Dale), cumans (The Undead Locust), mongols (Woodland Realm), turks (Grand Duchy of Arnor), france (Uruk-Hai Legions), hre (Orcs of the Misty Mountains), england (Hordes of Mordor), portugal (Angmar Domain), poland (Kingdom of Poland), byzantium (Kingdom of Arnor), moors (Dwarves of Erebor), russia (Republic of Novgorod), spain (Tribes of Harad), hungary (Dwarves of Ered Luin), aragon (Kingdom of Aragon), lithuania (Lithuania), kievan_rus (Grand Duchy of Kiev), teutonic_order (The Teutonic Order), timurids (Timurids), norway (Dwarves of Khazad-dûm), jerusalem (The Crusader States), kwarezm (Khwarezmian Empire), slave (Rebels) | venice (Rhûn Khanate) |
| djs_Elven_Rangers | slave (Rebels), turks (Grand Duchy of Arnor), byzantium (Kingdom of Arnor) | slave (Rebels) |
| pinnath spearmen | slave (Rebels), sicily (Stewardship of Gondor) | slave (Rebels) |
| Ranger Volunteers | slave (Rebels), turks (Grand Duchy of Arnor), byzantium (Kingdom of Arnor) | slave (Rebels) |
| Dunedain_sword_Volunteers | slave (Rebels), turks (Grand Duchy of Arnor), byzantium (Kingdom of Arnor) | slave (Rebels) |
| Triarii | slave (Rebels), poland (Kingdom of Poland) | slave (Rebels) |
| bord spe | slave (Rebels), poland (Kingdom of Poland) | slave (Rebels) |
| LuchnikiC | slave (Rebels), poland (Kingdom of Poland) | slave (Rebels) |
| Merc Cuirassiers | slave (Rebels), poland (Kingdom of Poland) | slave (Rebels) |
