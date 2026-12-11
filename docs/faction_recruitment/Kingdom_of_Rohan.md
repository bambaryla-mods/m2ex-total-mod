# Kingdom of Rohan

Faction slot: `milan` | Religion: `northmen`

Source: `data/export_descr_buildings.txt` (every `recruit_pool` line naming this faction), `data/world/maps/campaign/imperial_campaign/descr_mercenaries.txt`. Escalation turns from `descr_events.txt`.

## Part 1 - Regular recruitment by escalation tier

A unit is listed once, at the **earliest** tier where any building line allows it. "Where" is `building:level`, with the extra condition (region religion share / hidden resource) after the `|` if the line has one. Later sources of the same unit are in the last column. Lines with a max stack below 1 (placeholders that never produce a unit) are ignored.

Total: **21** distinct units.

### Tier 0 - from the start (no event needed) - 6 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Scouts | cavalry/light | equestrian:stables \| northmen ≥20% | T3, T7, T10 |
| Eorling Archers | infantry/missile | missiles:bowyer \| northmen ≥20% | T2, T7 |
| Eorling Militia | infantry/spearmen | barracks:town_watch \| northmen ≥20%<br>castle_barracks:mustering_hall \| northmen ≥20% | T3, T5, T8, T11 |
| Longboat | ship/light | castle_port:c_port<br>port:port | T4, T12 |
| Ballista | siege/missile | castle_siege:c_ballista_range<br>siege:ballista_range | T6, T10 |
| Catapult | siege/missile | cannon:gunsmith<br>castle_cannon:c_gunsmith | T6, T9, T10, T13 |

### Tier 2 - ESC_WATCHFIRES (turn 40, "Watchfires on the Border") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Dismounted Royal Kinsmen | infantry/missile | missiles:practice_range \| northmen ≥50% | T7, T12 |

### Tier 3 - ESC_ANGMAR (turn 55, "Shadows in the East") - 5 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Riders of the Westfold | cavalry/heavy | equestrian:knights_stables \| northmen ≥35% | T7, T10 |
| Rohan Riders | cavalry/heavy | equestrian:knights_stables \| northmen ≥20% | T7, T10 |
| Royal Kinsmen | cavalry/missile | equestrian:knights_stables \| northmen ≥50% | T7, T10 |
| Éored Horsearchers | cavalry/missile | equestrian:knights_stables \| northmen ≥65% | T7, T10 |
| Eorling Axemen | infantry/heavy | barracks:town_guard \| northmen ≥20%<br>castle_barracks:garrison_quarters \| northmen ≥20% | T5, T8, T11 |

### Tier 4 - ESC_SCOUTS (turn 70, "Scouts Return With Grim News") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Dragon Boat | ship/light | castle_port:c_shipwright<br>port:shipwright | T12 |

### Tier 5 - ESC_MORDOR (turn 85, "Fires in the North-West") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Eorling Swordsmen | infantry/heavy | barracks:city_watch \| northmen ≥65%<br>castle_barracks:drill_square \| northmen ≥65% | T8, T11 |
| Riddermark Axemen | infantry/heavy | barracks:city_watch \| northmen ≥35%<br>castle_barracks:drill_square \| northmen ≥35% | T8, T11 |

### Tier 7 - ESC_SVARTA (turn 115, "Old Grudges, New Wars") - 3 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Éored Heavy Lancers | cavalry/heavy | equestrian:barons_stables \| northmen ≥35% | T10 |
| Riddermark Skirmishers | cavalry/skirmish | equestrian:barons_stables \| northmen ≥50% | T10 |
| Helmingas | infantry/missile | missiles:archery_range \| northmen ≥50% | T12 |

### Tier 8 - ESC_LEVIES (turn 130, "Levies Called Up") - 2 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Dismounted Royal Guard | infantry/spearmen | barracks:militia_drill_square \| northmen ≥80%<br>castle_barracks:barracks \| northmen ≥80% | T11, T18 |
| Dismounted Éored Lancers | infantry/spearmen | barracks:militia_drill_square \| northmen ≥35%<br>castle_barracks:barracks \| northmen ≥35% | T11 |

### Tier 10 - ESC_STOCKPILES (turn 160, "Stockpiles of War") - 1 new

| Unit | Class | Where (earliest tier) | Also at later tiers |
|---|---|---|---|
| Royal Guard | cavalry/heavy | equestrian:earls_stables \| northmen ≥80% | T14 |

## Part 2 - Mercenaries (descr_mercenaries.txt)

Eligibility rule used: a unit line with `religions { ... }` is hireable by factions of those religions only; a line with no religions clause is open to everyone. This faction's religion is `northmen`. `crusading` = only while a crusade/jihad is active (as flagged in the file). Cost = hire cost, Max = pool cap, Init = starting pool, Exp = starting experience.

Total: **5** distinct mercenary units across **52** pools.

| Unit | Class | Cost | Max / Init | Exp | Crusade only | In EDU `ownership`? | Pools (regions) |
|---|---|---|---|---|---|---|---|
| Earls | cavalry/heavy | 1600 | 1 / 0 | 1 |  | no | Arabia_East, Persia2_East, Persia_East |
| Dale Cavalry | cavalry/light | 655 | 1 / 0 | 1 |  | no | Anatolia_East, Anatolia_Northmen_East, Armenia_East, Steppes2_East, Steppes2_EastEU, Steppes2_Northmen_EastEU, Steppes3_East, Steppes_EastEU, Steppes_Northmen_EastEU |
| Hillmen | infantry/spearmen | 320-385 | 3 / 2 | 0-2 |  | no | Burgundy, France, France_Elven, Netherlands, Netherlands_Other, North_Africa, North_Africa_Dwarven, Northern_Germany, Northern_Germany_Numenor, Northern_Italy, Northern_Italy_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Pyrenaes, Pyrenaes_Other, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Sicily, Sicily_East, Sicily_Other, Southern_Germany, Southern_Germany_Other, Spain, Spain_Elven |
| Rhudaur Pikemen | infantry/spearmen | 835-985 | 1 / 0 | 1-3 |  | no | Burgundy, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Southern_Germany, Southern_Germany_Other, West Balkans, West Balkans_Dwarven_EastEU, West Balkans_East, West Balkans_EastEU |
| Mercenary Galley | ship/light | 1000 | 1-2 / 1 | 0-1 |  | no | England_Wales, England_Wales_Other, France, France_Elven, Ireland, Netherlands, Netherlands_Other, Northern_Germany, Northern_Germany_Numenor, Norway, Norway_Other, Poland_EastEU, Prussia_EastEU, Prussia_Northmen_EastEU, Russia_EastEU, Russia_Northmen_EastEU, Scandinavia, Scandinavia_Dwarven, Scandinavia_Dwarven_EastEU, Scandinavia_EastEU, Scotland, Scotland_Elven |

