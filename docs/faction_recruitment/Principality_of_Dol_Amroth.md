# Principality of Dol Amroth

> History note (2026-12-04): this document predates the terminology rename. Old ids used here: `noldor` = the Galadhrim (now `galadhrim`), `eregion` = the Noldor (now `noldor`), `papal_states` = Mordor (removed from the map, the slot is dormant), religions `catholic` / `orthodox` / `islam` / `pagan` = now `orcish` / `elvish` / `eneidain` / `southron`. Glossary: `docs/TECHNICAL_NOTES.md`.

Faction slot: `aragon` | Religion: `islam`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **23** distinct units.

### Tier 0 - from the start (no event needed) - 13 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Amrothian Squires | cavalry/heavy | equestrian:stables \| islam ≥35% | T3, T7, T10 |
| Knights of the Tirith Aear | cavalry/heavy | equestrian:stables \| islam ≥50% | T3, T7, T10 |
| Sea-ward Lancers | cavalry/heavy | equestrian:stables \| islam ≥50% | T3, T7, T10 |
| Knights of Edhellond | cavalry/missile | equestrian:stables \| islam ≥35% | T3, T7, T10 |
| Haven Guard | infantry/heavy | castle_barracks:mustering_hall \| islam ≥35% | T3, T5, T8, T11 |
| Tirith Aear Wardens | infantry/heavy | castle_barracks:mustering_hall \| islam ≥65% | T3, T5, T8, T11, T18 |
| Amrothian Guardsmen | infantry/light | barracks:town_watch \| islam ≥20%<br>castle_barracks:mustering_hall \| islam ≥20% | T3, T5, T8, T11 |
| Gondor Militia | infantry/light | barracks:town_watch \| islam ≥20%<br>castle_barracks:mustering_hall \| islam ≥20% | T3, T5, T8, T11 |
| Amrothian Archers | infantry/missile | missiles:bowyer \| islam ≥65% | T2, T7, T12 |
| Coastal Wardens | infantry/missile | missiles:bowyer \| islam ≥65% | T2, T7, T12 |
| Númerrámar | ship/light | castle_port:c_port<br>port:port | T4, T12 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Trebuchet | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Nimrodel Mariners | infantry/missile | missiles:practice_range \| islam ≥65% | T7, T12 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 4 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Gondor Cavalry Militia | cavalry/light | equestrian:knights_stables \| islam ≥35% | T7, T10 |
| Amrothian Pikemen | infantry/spearmen | barracks:town_guard \| islam ≥65% | T5, T8, T11, T18 |
| Sea-ward Footmen | infantry/spearmen | barracks:town_guard \| islam ≥65%<br>castle_barracks:garrison_quarters \| islam ≥65% | T5, T8, T11, T18 |
| Sea-ward Spearmen | infantry/spearmen | barracks:town_guard \| islam ≥65%<br>castle_barracks:garrison_quarters \| islam ≥65% | T5, T8, T11, T18 |

### Tier 4 - ESC_SCOUTS (turn 70, "Scouts Return With Grim News") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Palarran | ship/light | castle_port:c_shipwright<br>port:shipwright | T12 |

### Tier 6 - ESC_GARRISONS (turn 100, "Garrisons Doubled") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Catapult | siege/missile | cannon:cannon_maker<br>castle_cannon:c_cannon_maker<br>castle_siege:c_catapult_range<br>siege:catapult_range | T9, T10, T13 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Knights of the Silver Swan | cavalry/heavy | equestrian:barons_stables \| islam ≥80% | T10, T14 |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Talon Knights | infantry/heavy | castle_barracks:barracks \| islam ≥80% | T11 |

### Tier 12 - ESC_MACHINES (turn 190, "Machines of Destruction") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Alcarondas | ship/light | castle_port:c_dockyard<br>port:dockyard |  |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `islam`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **9** distinct mercenary units across **62** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Amrothian Squires | cavalry/heavy | 795-980 | 1 / 0 | 1-2 |  | no | Burgundy, England_Wales, England_Wales_Other, France, France_Elven, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Gondor Cavalry | cavalry/heavy | 695-825 | 1 / 0 | 1-2 |  | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Armenia_East, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, Levant_East, Persia2_East, Persia_East, Steppes3_East, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Gondor Infantry | infantry/heavy | 280-390 | 3-4 / 2 | 0-4 |  | no | Burgundy, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, Netherlands, Netherlands_Other, Sardinia, Southern_Germany, Southern_Germany_Other, West_Greece_East, West_Greece_Other_East |
| Gondor Levy Swordsmen | infantry/light | 100-185 | 4 / 2 | 1 | some | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Crusaders_Path_East, East Balkans_Dwarven_EastEU, East Balkans_East, East Balkans_EastEU, East_Greece_Dwarven_East, East_Greece_East, Egypt_East, Levant_East, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Nubia_East, Persia2_East, Persia_East, Pyrenaes, Pyrenaes_Other, Spain, Spain_Elven, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU, West_Greece_East, West_Greece_Other_East |
| Peasants | infantry/light | 60 | 4 / 2 | 1-2 | yes | no | Anatolia_East, Anatolia_Northmen_East, Arabia_East, Crusaders_Path_East, Egypt_East, Levant_East, North_Africa, North_Africa_Dwarven, North_East_Africa, North_East_Africa_East, North_East_Africa_Numenor, Nubia_East, Persia2_East, Persia_East, Pyrenaes, Pyrenaes_Other, Spain, Spain_Elven |
| Axethrowers | infantry/skirmish | 680 | 2 / 1 | 1 |  | no | Northern_Italy, Northern_Italy_Other |
| Citadel Guard | infantry/spearmen | 1210 | 1 / 0 | 1 |  | no | Burgundy, Northern_Italy, Northern_Italy_Other |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |
| Ballista | siege/missile | 450 | 2 / 1 | 0 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Norway, Norway_Other, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven, Southern_Germany, Southern_Germany_Other |

