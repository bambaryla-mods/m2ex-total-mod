# Faction relations at campaign start (SS6.3)

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Generated 2026-10-22 from the diplomacy section of `descr_strat.txt` (`faction_relationships` and `faction_standings`).

`*` = no settlements at start (arrives later by event/script). Peace is the default; the war/alliance matrix is symmetric.

## Factions

| # | Faction | Slot | At start on map |
|---|---|---|---|
| 1 | Clans of Lacon-Um | `norway` | yes |
| 2 | Clans of Uruks | `england` | no * |
| 3 | Commonwealth | `poland` | yes |
| 4 | Confederacy of City-States of the Noldor | `denmark` | yes |
| 5 | Dark Lord of Mordor | `papal_states` | yes |
| 6 | Dawi of Alpen Luin | `hungary` | yes |
| 7 | Dominion of Eldar | `egypt` | yes |
| 8 | Dominion of the North | `teutonic_order` | no * |
| 9 | Empire of Adunaim | `timurids` | no * |
| 10 | Europa Individa | `lithuania` | no * |
| 11 | Federation of Ondonti | `portugal` | no * |
| 12 | Forest Hordes | `kievan_rus` | yes |
| 13 | Goblins | `hre` | no * |
| 14 | Grand Duchy of Arnor | `turks` | yes |
| 15 | Hell Host | `daemon` | no * |
| 16 | Imperium of Man | `jerusalem` | no * |
| 17 | Kingdom of Arnor | `byzantium` | yes |
| 18 | Kingdom of Norgebor | `moors` | yes |
| 19 | Kingdom of Rohan | `milan` | yes |
| 20 | Kingdom of Sindar | `mongols` | yes |
| 21 | Legions of Yrch | `france` | no * |
| 22 | Principality of Dol Amroth | `aragon` | yes |
| 23 | Republic of Dale | `scotland` | yes |
| 24 | Rhûn Khanate | `venice` | yes |
| 25 | Stewardship of Gondor | `sicily` | yes |
| 26 | Svartalfar | `svarta` | no * |
| 27 | Tanarukk Realms | `kwarezm` | no * |
| 28 | The Undead Scourge | `cumans` | yes |
| 29 | Tribes of Harad | `spain` | yes |
| 30 | Tsardom of Thorns | `russia` | yes |
| 31 | Rebels | `slave` | yes |

## War / alliance matrix

**W** = at war, **A** = allied, **·** = peace (neither).

| |1|2|3|4|5|6|7|8|9|10|11|12|13|14|15|16|17|18|19|20|21|22|23|24|25|26|27|28|29|30|31|
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **1** Clans of Lacon-Um ||·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|A|·|·|·|·|·|W|·|·|W|
| **2** Clans of Uruks |·||·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **3** Commonwealth |·|·||·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **4** Confederacy of City-States of the Noldor |·|·|·||·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **5** Dark Lord of Mordor |·|·|·|·||·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **6** Dawi of Alpen Luin |·|·|·|·|·||·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|A|·|·|W|·|·|W|
| **7** Dominion of Eldar |·|·|·|·|·|·||·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **8** Dominion of the North |·|·|·|·|·|·|·||·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **9** Empire of Adunaim |·|·|·|·|·|·|·|·||·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **10** Europa Individa |·|·|·|·|·|·|·|·|·||·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **11** Federation of Ondonti |·|·|·|·|·|·|·|·|·|·||W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **12** Forest Hordes |W|W|W|W|W|W|W|W|W|W|W||W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|
| **13** Goblins |·|·|·|·|·|·|·|·|·|·|·|W||·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **14** Grand Duchy of Arnor |·|·|·|·|·|·|·|·|·|·|·|W|·||W|·|A|·|·|·|·|·|A|W|·|·|·|W|·|·|W|
| **15** Hell Host |W|W|W|W|W|W|W|W|W|W|W|W|W|W||W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|
| **16** Imperium of Man |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W||·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|
| **17** Kingdom of Arnor |·|·|·|·|·|·|·|·|·|·|·|W|·|A|W|·||·|·|·|·|·|·|W|·|·|·|W|·|·|W|
| **18** Kingdom of Norgebor |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·||·|A|·|·|·|·|·|·|·|W|·|·|W|
| **19** Kingdom of Rohan |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·||·|·|·|·|·|·|·|·|W|·|·|W|
| **20** Kingdom of Sindar |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|A|·||·|·|·|·|·|·|·|W|·|·|W|
| **21** Legions of Yrch |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·||·|·|·|·|·|·|W|·|·|W|
| **22** Principality of Dol Amroth |A|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·||·|·|·|·|·|W|·|·|W|
| **23** Republic of Dale |·|·|·|·|·|·|·|·|·|·|·|W|·|A|W|·|·|·|·|·|·|·||W|·|·|·|W|·|·|W|
| **24** Rhûn Khanate |·|·|·|·|·|·|·|·|·|·|·|W|·|W|W|·|W|·|·|·|·|·|W||·|·|·|W|·|·|W|
| **25** Stewardship of Gondor |·|·|·|·|·|A|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·||·|·|W|·|·|W|
| **26** Svartalfar |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·||·|W|·|·|W|
| **27** Tanarukk Realms |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·||W|·|·|W|
| **28** The Undead Scourge |W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W||W|W|W|
| **29** Tribes of Harad |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W||·|W|
| **30** Tsardom of Thorns |·|·|·|·|·|·|·|·|·|·|·|W|·|·|W|·|·|·|·|·|·|·|·|·|·|·|·|W|·||W|
| **31** Rebels |W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W|W||

## Standing matrix (row faction's attitude toward column faction)

Values from -1.0 (hostile) to +1.0 (friendly); **·** = not set (neutral 0). Rows are directed: the cell is how the ROW faction feels about the COLUMN faction.

| |1|2|3|4|5|6|7|8|9|10|11|12|13|14|15|16|17|18|19|20|21|22|23|24|25|26|27|28|29|30|31|
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **1** Clans of Lacon-Um ||·|-0.2|·|·|+0.4|·|·|·|·|·|-0.8|·|·|-0.9|·|·|+0.4|·|·|·|+0.8|·|·|·|-0.8|·|-0.8|·|·|-1.0|
| **2** Clans of Uruks |-0.8||-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.2|-0.8|-0.2|-0.8|-0.9|-0.8|-0.8|-0.8|-0.8|-0.8|-0.2|-0.8|-0.8|-0.8|-0.8|+0.4|-0.2|-0.8|-0.8|-0.8|-1.0|
| **3** Commonwealth |·|·||·|·|·|·|·|·|·|·|-0.8|·|·|-0.9|·|·|·|·|·|·|·|·|·|·|-0.4|·|-0.8|·|·|-1.0|
| **4** Confederacy of City-States of the Noldor |·|·|-0.2||·|·|·|·|·|·|·|-0.8|·|·|-0.9|·|·|·|·|·|·|·|·|·|·|-0.4|·|-0.8|·|·|-1.0|
| **5** Dark Lord of Mordor |·|·|-0.2|·||·|·|·|·|·|·|-0.8|·|·|-0.9|·|·|·|·|·|·|·|·|·|·|-0.4|·|-0.8|·|·|-1.0|
| **6** Dawi of Alpen Luin |+0.4|·|-0.2|·|·||·|·|·|·|·|-0.8|·|·|-0.9|·|·|+0.4|·|·|·|·|·|·|+0.8|-0.8|·|-0.8|·|·|-1.0|
| **7** Dominion of Eldar |·|·|-0.2|·|·|·||·|·|·|·|-0.8|·|·|-0.9|·|·|·|·|·|·|·|·|·|-0.4|-0.4|·|-0.8|·|·|-1.0|
| **8** Dominion of the North |-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8||+0.4|-0.8|-0.8|-0.8|-0.8|-0.8|-0.9|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.4|-0.8|-0.8|-0.8|+0.4|-1.0|
| **9** Empire of Adunaim |-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|+0.4||-0.8|-0.8|-0.8|-0.8|-0.8|-0.9|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.4|-0.8|-0.8|-0.8|+0.4|-1.0|
| **10** Europa Individa |-0.2|-0.2|+0.4|-0.8|-0.2|-0.2|-0.8|-0.2|-0.8||-0.2|-0.8|-0.2|+0.4|-0.9|-0.8|-0.8|-0.2|+0.4|-0.8|-0.2|-0.8|+0.4|-0.2|-0.8|-0.4|-0.2|-0.2|-0.2|-0.2|-1.0|
| **11** Federation of Ondonti |-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1||-0.8|-0.1|-0.1|-0.9|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.1|-0.4|-0.2|-0.8|-0.1|-0.1|-1.0|
| **12** Forest Hordes |-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9||-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.4|-0.9|-0.9|-0.9|-0.9|-1.0|
| **13** Goblins |-0.8|-0.2|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.2|-0.8||-0.8|-0.9|-0.8|-0.8|-0.8|-0.8|-0.8|-0.2|-0.8|-0.8|-0.8|-0.8|+0.4|-0.2|-0.8|-0.8|-0.8|-1.0|
| **14** Grand Duchy of Arnor |·|·|-0.2|·|·|·|·|·|·|·|·|-0.8|·||-0.9|·|+0.8|·|·|·|·|·|+0.8|-0.8|·|-0.4|·|-0.8|·|·|-1.0|
| **15** Hell Host |-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0||-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|
| **16** Imperium of Man |-0.8|-0.8|+0.4|-0.8|-0.2|-0.8|-0.8|-0.2|-0.2|-0.2|-0.8|-0.8|-0.8|-0.2|-0.9||-0.2|-0.8|-0.2|-0.8|-0.8|-0.2|-0.2|-0.2|-0.2|-0.4|-0.8|-0.8|-0.2|-0.2|-1.0|
| **17** Kingdom of Arnor |·|·|-0.2|·|·|·|·|·|·|·|·|-0.8|·|+0.8|-0.9|·||·|·|·|·|+0.4|·|-0.8|-0.4|-0.4|·|-0.8|·|·|-1.0|
| **18** Kingdom of Norgebor |+0.4|·|-0.2|·|·|+0.4|·|·|·|·|·|-0.8|·|·|-0.9|·|·||·|+0.8|·|·|·|·|·|-0.8|·|-0.8|·|·|-1.0|
| **19** Kingdom of Rohan |·|·|-0.2|·|·|·|·|·|·|·|·|-0.8|·|-0.4|-0.9|·|·|·||·|·|·|-0.4|·|·|-0.4|·|-0.8|·|·|-1.0|
| **20** Kingdom of Sindar |·|·|-0.2|·|·|·|·|·|·|·|·|-0.8|·|·|-0.9|·|·|+0.8|·||·|·|·|·|·|-0.4|·|-0.8|·|·|-1.0|
| **21** Legions of Yrch |-0.8|-0.2|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.2|-0.8|-0.2|-0.8|-0.9|-0.8|-0.8|-0.8|-0.8|-0.8||-0.8|-0.8|-0.8|-0.8|+0.4|-0.2|-0.8|-0.8|-0.8|-1.0|
| **22** Principality of Dol Amroth |+0.8|·|-0.2|·|·|·|·|·|·|·|·|-0.8|·|·|-0.9|·|·|·|·|·|·||·|·|·|-0.4|·|-0.8|·|·|-1.0|
| **23** Republic of Dale |·|·|-0.2|·|·|·|·|·|·|·|·|-0.8|·|+0.8|-0.9|·|·|·|-0.4|·|·|·||-0.8|·|-0.4|·|-0.8|·|·|-1.0|
| **24** Rhûn Khanate |·|·|-0.2|·|·|·|·|·|·|·|·|-0.8|·|-0.8|-0.9|·|-0.8|·|·|·|·|·|-0.8||·|-0.4|·|-0.8|+0.4|·|-1.0|
| **25** Stewardship of Gondor |·|·|-0.2|·|·|+0.8|-0.4|·|·|·|·|-0.8|·|·|-0.9|·|-0.4|·|·|·|·|+0.4|·|·||-0.4|·|-0.8|·|·|-1.0|
| **26** Svartalfar |-0.8|+0.4|-0.4|-0.4|-0.4|-0.8|-0.4|-0.4|-0.4|-0.4|-0.4|-0.4|+0.4|-0.4|-0.9|-0.4|-0.4|-0.8|-0.4|-0.4|+0.4|-0.4|-0.4|-0.4|-0.4||+0.4|-0.4|-0.4|-0.4|-1.0|
| **27** Tanarukk Realms |-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.8|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|-0.9|+0.4||-0.8|-0.9|-0.9|-1.0|
| **28** The Undead Scourge |-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-0.8|-1.0|-1.0|-0.9|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0||-1.0|-1.0|-1.0|
| **29** Tribes of Harad |·|·|-0.2|·|·|·|·|·|·|·|·|-0.8|·|·|-0.9|·|·|·|·|·|·|·|·|+0.4|·|-0.4|·|-0.8||·|-1.0|
| **30** Tsardom of Thorns |-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|+0.4|+0.4|-0.8|-0.8|-0.8|-0.8|-0.8|-0.9|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.8|-0.4|-0.8|-0.8|-0.8||-1.0|
| **31** Rebels |-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0|-1.0||

## Per-faction summary

| Faction | At war with | Allied with |
|---|---|---|
| Clans of Lacon-Um | Forest Hordes, Hell Host, The Undead Scourge, Rebels | Principality of Dol Amroth |
| Clans of Uruks | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Commonwealth | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Confederacy of City-States of the Noldor | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Dark Lord of Mordor | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Dawi of Alpen Luin | Forest Hordes, Hell Host, The Undead Scourge, Rebels | Stewardship of Gondor |
| Dominion of Eldar | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Dominion of the North | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Empire of Adunaim | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Europa Individa | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Federation of Ondonti | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Forest Hordes | Clans of Lacon-Um, Clans of Uruks, Commonwealth, Confederacy of City-States of the Noldor, Dark Lord of Mordor, Dawi of Alpen Luin, Dominion of Eldar, Dominion of the North, Empire of Adunaim, Europa Individa, Federation of Ondonti, Goblins, Grand Duchy of Arnor, Hell Host, Imperium of Man, Kingdom of Arnor, Kingdom of Norgebor, Kingdom of Rohan, Kingdom of Sindar, Legions of Yrch, Principality of Dol Amroth, Republic of Dale, Rhûn Khanate, Stewardship of Gondor, Svartalfar, Tanarukk Realms, The Undead Scourge, Tribes of Harad, Tsardom of Thorns, Rebels | - |
| Goblins | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Grand Duchy of Arnor | Forest Hordes, Hell Host, Rhûn Khanate, The Undead Scourge, Rebels | Kingdom of Arnor, Republic of Dale |
| Hell Host | Clans of Lacon-Um, Clans of Uruks, Commonwealth, Confederacy of City-States of the Noldor, Dark Lord of Mordor, Dawi of Alpen Luin, Dominion of Eldar, Dominion of the North, Empire of Adunaim, Europa Individa, Federation of Ondonti, Forest Hordes, Goblins, Grand Duchy of Arnor, Imperium of Man, Kingdom of Arnor, Kingdom of Norgebor, Kingdom of Rohan, Kingdom of Sindar, Legions of Yrch, Principality of Dol Amroth, Republic of Dale, Rhûn Khanate, Stewardship of Gondor, Svartalfar, Tanarukk Realms, The Undead Scourge, Tribes of Harad, Tsardom of Thorns, Rebels | - |
| Imperium of Man | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Kingdom of Arnor | Forest Hordes, Hell Host, Rhûn Khanate, The Undead Scourge, Rebels | Grand Duchy of Arnor |
| Kingdom of Norgebor | Forest Hordes, Hell Host, The Undead Scourge, Rebels | Kingdom of Sindar |
| Kingdom of Rohan | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Kingdom of Sindar | Forest Hordes, Hell Host, The Undead Scourge, Rebels | Kingdom of Norgebor |
| Legions of Yrch | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Principality of Dol Amroth | Forest Hordes, Hell Host, The Undead Scourge, Rebels | Clans of Lacon-Um |
| Republic of Dale | Forest Hordes, Hell Host, Rhûn Khanate, The Undead Scourge, Rebels | Grand Duchy of Arnor |
| Rhûn Khanate | Forest Hordes, Grand Duchy of Arnor, Hell Host, Kingdom of Arnor, Republic of Dale, The Undead Scourge, Rebels | - |
| Stewardship of Gondor | Forest Hordes, Hell Host, The Undead Scourge, Rebels | Dawi of Alpen Luin |
| Svartalfar | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Tanarukk Realms | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| The Undead Scourge | Clans of Lacon-Um, Clans of Uruks, Commonwealth, Confederacy of City-States of the Noldor, Dark Lord of Mordor, Dawi of Alpen Luin, Dominion of Eldar, Dominion of the North, Empire of Adunaim, Europa Individa, Federation of Ondonti, Forest Hordes, Goblins, Grand Duchy of Arnor, Hell Host, Imperium of Man, Kingdom of Arnor, Kingdom of Norgebor, Kingdom of Rohan, Kingdom of Sindar, Legions of Yrch, Principality of Dol Amroth, Republic of Dale, Rhûn Khanate, Stewardship of Gondor, Svartalfar, Tanarukk Realms, Tribes of Harad, Tsardom of Thorns, Rebels | - |
| Tribes of Harad | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Tsardom of Thorns | Forest Hordes, Hell Host, The Undead Scourge, Rebels | - |
| Rebels | Clans of Lacon-Um, Clans of Uruks, Commonwealth, Confederacy of City-States of the Noldor, Dark Lord of Mordor, Dawi of Alpen Luin, Dominion of Eldar, Dominion of the North, Empire of Adunaim, Europa Individa, Federation of Ondonti, Forest Hordes, Goblins, Grand Duchy of Arnor, Hell Host, Imperium of Man, Kingdom of Arnor, Kingdom of Norgebor, Kingdom of Rohan, Kingdom of Sindar, Legions of Yrch, Principality of Dol Amroth, Republic of Dale, Rhûn Khanate, Stewardship of Gondor, Svartalfar, Tanarukk Realms, The Undead Scourge, Tribes of Harad, Tsardom of Thorns | - |
