# Victory matrix: factions that must be defeated

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Pass 1. Put an `x` in a cell if the **row** faction must outlive (defeat) the **column** faction to win.
Diagonal cells are blocked with `-`. Column numbers match the legend below.

| # | Faction | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Clans of Lacon-Um (`norway`) | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 2 | Clans of Uruks (`england`) |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 3 | Commonwealth (`poland`) |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 4 | Dark Lord of Mordor (`papal_states`) |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 5 | Dawi of Alpen Luin (`hungary`) |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 6 | Dominion of Eldar (`egypt`) |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 7 | Dominion of the North (`teutonic_order`) |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 8 | Empire of Adunaim (`timurids`) |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 9 | Europa Individa (`lithuania`) |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 10 | Federation of Ondonti (`portugal`) |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 11 | Forest Hordes (`kievan_rus`) |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 12 | Goblins (`hre`) |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 13 | Grand Duchy of Arnor (`turks`) |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 14 | Hell Host (`daemon`) |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 15 | Imperium of Man (`jerusalem`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 16 | Kingdom of Arnor (`byzantium`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 17 | Kingdom of Norgebor (`moors`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |   |
| 18 | Kingdom of Rohan (`milan`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |   |
| 19 | Kingdom of Sindar (`mongols`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |   |
| 20 | Legions of Yrch (`france`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |   |
| 21 | Noldor City-States (`denmark`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |   |
| 22 | Principality of Dol Amroth (`aragon`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |   |
| 23 | Republic of Dale (`scotland`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |   |
| 24 | Rhûn Khanate (`venice`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |   |
| 25 | Stewardship of Gondor (`sicily`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |   |
| 26 | Svartálfar (`svarta`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |   |
| 27 | Tanarukk Realms (`kwarezm`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |   |
| 28 | The Undead Scourge (`cumans`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |   |
| 29 | Tribes of Harad (`spain`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |   |
| 30 | Tsardom of Thorns (`russia`) |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   |   | - |

## Legend

| # | Faction | File key |
|---|---|---|
| 1 | Clans of Lacon-Um | `norway` |
| 2 | Clans of Uruks | `england` |
| 3 | Commonwealth | `poland` |
| 4 | Dark Lord of Mordor | `papal_states` |
| 5 | Dawi of Alpen Luin | `hungary` |
| 6 | Dominion of Eldar | `egypt` |
| 7 | Dominion of the North | `teutonic_order` |
| 8 | Empire of Adunaim | `timurids` |
| 9 | Europa Individa | `lithuania` |
| 10 | Federation of Ondonti | `portugal` |
| 11 | Forest Hordes | `kievan_rus` |
| 12 | Goblins | `hre` |
| 13 | Grand Duchy of Arnor | `turks` |
| 14 | Hell Host | `daemon` |
| 15 | Imperium of Man | `jerusalem` |
| 16 | Kingdom of Arnor | `byzantium` |
| 17 | Kingdom of Norgebor | `moors` |
| 18 | Kingdom of Rohan | `milan` |
| 19 | Kingdom of Sindar | `mongols` |
| 20 | Legions of Yrch | `france` |
| 21 | Noldor City-States | `denmark` |
| 22 | Principality of Dol Amroth | `aragon` |
| 23 | Republic of Dale | `scotland` |
| 24 | Rhûn Khanate | `venice` |
| 25 | Stewardship of Gondor | `sicily` |
| 26 | Svartálfar | `svarta` |
| 27 | Tanarukk Realms | `kwarezm` |
| 28 | The Undead Scourge | `cumans` |
| 29 | Tribes of Harad | `spain` |
| 30 | Tsardom of Thorns | `russia` |

## Pass 2: provinces

| Faction | Provinces to hold (count) | Specific provinces |
|---|---|---|
| Clans of Lacon-Um | | |
| Clans of Uruks | | |
| Commonwealth | | |
| Dark Lord of Mordor | | |
| Dawi of Alpen Luin | | |
| Dominion of Eldar | | |
| Dominion of the North | | |
| Empire of Adunaim | | |
| Europa Individa | | |
| Federation of Ondonti | | |
| Forest Hordes | | |
| Goblins | | |
| Grand Duchy of Arnor | | |
| Hell Host | | |
| Imperium of Man | | |
| Kingdom of Arnor | | |
| Kingdom of Norgebor | | |
| Kingdom of Rohan | | |
| Kingdom of Sindar | | |
| Legions of Yrch | | |
| Noldor City-States | | |
| Principality of Dol Amroth | | |
| Republic of Dale | | |
| Rhûn Khanate | | |
| Stewardship of Gondor | | |
| Svartálfar | | |
| Tanarukk Realms | | |
| The Undead Scourge | | |
| Tribes of Harad | | |
| Tsardom of Thorns | | |
